import cv2
import numpy as np
import pytest

from ai_model.preprocessing.image_pipeline import (
    assess_image_quality,
    bgr_to_rgb,
    crop_black_borders,
    decode_image_bytes,
    normalize_for_model,
    preprocess_bgr_image,
)


def _make_synthetic_retinal_bgr(size: int = 320) -> np.ndarray:
    """Create a synthetic image resembling a bright circular retina on a dark frame."""
    img = np.zeros((size, size, 3), dtype=np.uint8)
    center = (size // 2, size // 2)
    cv2.circle(img, center, size // 3, (40, 90, 180), -1)  # BGR reddish-orange disc
    cv2.circle(img, (center[0] - 25, center[1]), 14, (180, 220, 240), -1)  # optic disc
    cv2.line(img, (center[0] - 60, center[1] - 20), (center[0] + 60, center[1] + 30), (20, 30, 120), 2)
    cv2.line(img, (center[0] - 50, center[1] + 40), (center[0] + 55, center[1] - 35), (20, 30, 120), 2)
    return img


def test_decode_rejects_corrupted_bytes():
    with pytest.raises(ValueError, match="corrupted"):
        decode_image_bytes(b"not-a-valid-image-file")

    with pytest.raises(ValueError, match="empty"):
        decode_image_bytes(b"")


def test_bgr_to_rgb_swaps_red_and_blue():
    bgr = np.array([[[10, 20, 30]]], dtype=np.uint8)
    rgb = bgr_to_rgb(bgr)
    assert tuple(rgb[0, 0]) == (30, 20, 10)


def test_crop_black_borders_reduces_dark_padding():
    img = np.zeros((300, 300, 3), dtype=np.uint8)
    img[75:225, 75:225] = 120
    cropped = crop_black_borders(img, tol=10)
    assert cropped.shape[0] == 150
    assert cropped.shape[1] == 150


def test_quality_check_flags_blank_dark_image_as_fail():
    dark = np.zeros((256, 256, 3), dtype=np.uint8)
    report = assess_image_quality(dark)
    assert report.status == "fail"
    assert len(report.reasons) >= 1


def test_preprocess_pipeline_returns_expected_shapes_and_scales():
    bgr = _make_synthetic_retinal_bgr(320)

    eff_input, display_rgb, quality = preprocess_bgr_image(bgr, model_family="efficientnet")
    assert eff_input.shape == (224, 224, 3)
    assert display_rgb.shape == (224, 224, 3)
    assert eff_input.dtype == np.float32
    assert eff_input.max() > 1.0  # EfficientNet keeps [0, 255]
    assert quality.status in ("pass", "warning")

    cnn_input = normalize_for_model(display_rgb, model_family="baseline_cnn")
    assert 0.0 <= cnn_input.min() <= cnn_input.max() <= 1.0
