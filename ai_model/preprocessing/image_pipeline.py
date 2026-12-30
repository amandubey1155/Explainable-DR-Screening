"""
Shared Retinal Image Preprocessing & Quality Check Pipeline.

Used identically during:
1. Offline Training & Evaluation (Phase 3)
2. Online FastAPI Inference (Phase 4)

Keeping one shared module prevents training-serving skew.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Literal

import cv2
import numpy as np

DEFAULT_IMAGE_SIZE = (224, 224)

# Quality thresholds (calibrated for retinal screening safety checks)
MIN_RESOLUTION = 64
BLUR_FAIL_THRESHOLD = 15.0
BLUR_WARN_THRESHOLD = 45.0
DARK_FAIL_THRESHOLD = 15.0
BRIGHT_FAIL_THRESHOLD = 240.0
CONTRAST_FAIL_THRESHOLD = 8.0


@dataclass
class QualityReport:
    status: Literal["pass", "warning", "fail"]
    width: int
    height: int
    blur_score: float
    mean_brightness: float
    contrast_std: float
    reasons: list[str]

    def to_dict(self) -> dict:
        return asdict(self)


def decode_image_bytes(image_bytes: bytes) -> np.ndarray:
    """Safely decode raw uploaded bytes into a BGR OpenCV image array."""
    if not image_bytes:
        raise ValueError("Uploaded file is empty.")

    np_buffer = np.frombuffer(image_bytes, dtype=np.uint8)
    img_bgr = cv2.imdecode(np_buffer, cv2.IMREAD_COLOR)
    if img_bgr is None or img_bgr.size == 0:
        raise ValueError("File is corrupted or is not a supported image format.")
    return img_bgr


def load_image_bgr(image_path: str) -> np.ndarray:
    """Read an image file from disk and validate it is non-empty."""
    img_bgr = cv2.imread(image_path, cv2.IMREAD_COLOR)
    if img_bgr is None or img_bgr.size == 0:
        raise ValueError(f"Could not read image at {image_path}")
    return img_bgr


def bgr_to_rgb(img_bgr: np.ndarray) -> np.ndarray:
    """Convert OpenCV BGR channel order to standard RGB expected by Keras/TensorFlow."""
    return cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)


def crop_black_borders(img_rgb: np.ndarray, tol: int = 10) -> np.ndarray:
    """
    Trim surrounding black camera margins around the circular retinal field of view.

    Falls back to the original image if the crop would remove everything.
    """
    gray = cv2.cvtColor(img_rgb, cv2.COLOR_RGB2GRAY)
    mask = gray > tol
    if not np.any(mask):
        return img_rgb

    rows = np.any(mask, axis=1)
    cols = np.any(mask, axis=0)
    cropped = img_rgb[np.ix_(rows, cols)]
    if cropped.shape[0] < MIN_RESOLUTION or cropped.shape[1] < MIN_RESOLUTION:
        return img_rgb
    return cropped


def assess_image_quality(img_rgb: np.ndarray) -> QualityReport:
    """
    Evaluate basic image quality: resolution, focus sharpness (Laplacian variance),
    brightness, and contrast.
    """
    height, width = img_rgb.shape[:2]
    gray = cv2.cvtColor(img_rgb, cv2.COLOR_RGB2GRAY)

    blur_score = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    mean_brightness = float(np.mean(gray))
    contrast_std = float(np.std(gray))

    reasons: list[str] = []
    status: Literal["pass", "warning", "fail"] = "pass"

    if width < MIN_RESOLUTION or height < MIN_RESOLUTION:
        status = "fail"
        reasons.append(f"Image resolution too small ({width}x{height}); minimum is {MIN_RESOLUTION}x{MIN_RESOLUTION}.")

    if contrast_std < CONTRAST_FAIL_THRESHOLD:
        status = "fail"
        reasons.append("Image has near-zero contrast (blank or solid frame).")

    if mean_brightness < DARK_FAIL_THRESHOLD:
        status = "fail"
        reasons.append("Image is severely underexposed (too dark).")
    elif mean_brightness > BRIGHT_FAIL_THRESHOLD:
        status = "fail"
        reasons.append("Image is severely overexposed (washed out).")

    if blur_score < BLUR_FAIL_THRESHOLD:
        status = "fail"
        reasons.append("Image is severely blurred / out of focus.")
    elif blur_score < BLUR_WARN_THRESHOLD and status != "fail":
        status = "warning"
        reasons.append("Image appears slightly blurry; screening confidence may be affected.")

    if not reasons:
        reasons.append("Image passed basic resolution, brightness, contrast, and sharpness checks.")

    return QualityReport(
        status=status,
        width=int(width),
        height=int(height),
        blur_score=round(blur_score, 2),
        mean_brightness=round(mean_brightness, 2),
        contrast_std=round(contrast_std, 2),
        reasons=reasons,
    )


def resize_rgb(img_rgb: np.ndarray, target_size: tuple[int, int] = DEFAULT_IMAGE_SIZE) -> np.ndarray:
    """
    Resize RGB image to target (width, height).

    Uses INTER_AREA when downsampling to reduce aliasing on small retinal vessels.
    """
    h, w = img_rgb.shape[:2]
    target_w, target_h = target_size
    interp = cv2.INTER_AREA if (w > target_w or h > target_h) else cv2.INTER_CUBIC
    return cv2.resize(img_rgb, (target_w, target_h), interpolation=interp)


def normalize_for_model(
    img_rgb: np.ndarray,
    model_family: Literal["efficientnet", "resnet50", "baseline_cnn"] = "efficientnet",
) -> np.ndarray:
    """
    Convert uint8 RGB image [0, 255] to the exact float32 scale expected by each architecture.

    - efficientnet: keeps [0, 255] float32 because Keras EfficientNetB0 includes internal rescaling.
    - baseline_cnn: scales to [0.0, 1.0] float32.
    - resnet50: subtracts ImageNet channel means in BGR order (Caffe style), matching keras.applications.resnet50.preprocess_input.
    """
    arr = img_rgb.astype(np.float32)
    if model_family == "efficientnet":
        return arr
    if model_family == "baseline_cnn":
        return arr / 255.0
    if model_family == "resnet50":
        # Convert RGB -> BGR and subtract ImageNet means [103.939, 116.779, 123.68]
        bgr = arr[..., ::-1].copy()
        bgr[..., 0] -= 103.939
        bgr[..., 1] -= 116.779
        bgr[..., 2] -= 123.68
        return bgr
    raise ValueError(f"Unsupported model_family: {model_family}")


def preprocess_bgr_image(
    img_bgr: np.ndarray,
    target_size: tuple[int, int] = DEFAULT_IMAGE_SIZE,
    model_family: Literal["efficientnet", "resnet50", "baseline_cnn"] = "efficientnet",
) -> tuple[np.ndarray, np.ndarray, QualityReport]:
    """
    Full preprocessing pipeline for a single BGR image:
    1. Convert BGR -> RGB
    2. Assess image quality on original RGB
    3. Crop black camera borders
    4. Resize to target_size (default 224x224)
    5. Normalize for the chosen model family

    Returns:
        (model_input_tensor_3d, display_rgb_224, quality_report)
    """
    rgb = bgr_to_rgb(img_bgr)
    quality = assess_image_quality(rgb)
    cropped = crop_black_borders(rgb)
    resized_rgb = resize_rgb(cropped, target_size=target_size)
    normalized = normalize_for_model(resized_rgb, model_family=model_family)
    return normalized, resized_rgb, quality
