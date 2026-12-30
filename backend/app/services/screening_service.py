"""
Screening Inference, Image Validation, Safe Storage & Grad-CAM Orchestration Service.
"""

from __future__ import annotations

import json
import uuid
from pathlib import Path

import cv2
import numpy as np
import tensorflow as tf
from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from ai_model.explainability.gradcam import (
    compute_gradcam_heatmap,
    create_gradcam_overlay,
)
from ai_model.preprocessing.image_pipeline import decode_image_bytes, preprocess_bgr_image
from backend.app.core.config import settings
from backend.app.models.models import ModelVersion

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png"}
MAX_IMAGE_BYTES = 10 * 1024 * 1024  # 10 MB

DR_CLASS_LABELS = {
    0: "No Diabetic Retinopathy",
    1: "Mild",
    2: "Moderate",
    3: "Severe",
    4: "Proliferative Diabetic Retinopathy",
}

SCREENING_GUIDANCE = {
    0: (
        "No obvious DR features flagged by the prototype model. Continue routine annual "
        "retinal checkups as advised by a healthcare professional."
    ),
    1: (
        "Possible early (Mild) retinal changes flagged. Recommend follow-up screening and "
        "blood sugar monitoring; consult a qualified eye care specialist."
    ),
    2: (
        "Moderate DR pattern flagged by the prototype model. Refer patient to an "
        "ophthalmologist for dilated eye examination."
    ),
    3: (
        "High-priority (Severe) DR pattern flagged. Prompt referral to an ophthalmologist "
        "is recommended for specialist clinical assessment."
    ),
    4: (
        "Urgent-priority (Proliferative DR) pattern flagged. Immediate referral to an "
        "ophthalmologist/retina specialist is strongly advised."
    ),
}

DISCLAIMER_TEXT = (
    "Academic Screening Prototype Only: This AI output and Grad-CAM heatmap are NOT a "
    "clinically validated medical diagnosis. All screening results must be reviewed by a "
    "qualified ophthalmologist before clinical decisions."
)

GRADCAM_EXPLANATION = (
    "Warmer colors (red/yellow) highlight retinal regions that had higher influence on "
    "the model's predicted category. Grad-CAM explains model attention only—it does NOT "
    "prove the presence of a specific clinical lesion or confirm diagnostic accuracy."
)


class ModelManager:
    """Lazy-loading wrapper around the trained Keras DR classification model."""

    def __init__(self) -> None:
        self._model: tf.keras.Model | None = None
        self._loaded_path: str | None = None
        self._model_family: str = "efficientnet"

    def _infer_family(self, model: tf.keras.Model, model_path: Path) -> str:
        name = f"{model.name} {model_path.name}".lower()
        if "resnet50" in name:
            return "resnet50"
        if "baseline" in name:
            return "baseline_cnn"
        return "efficientnet"

    def is_model_available(self) -> bool:
        return Path(settings.MODEL_PATH).exists()

    def get_model(self) -> tuple[tf.keras.Model, str]:
        model_path = Path(settings.MODEL_PATH)
        if not model_path.exists():
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=(
                    f"Trained AI model weights not found at '{model_path}'. "
                    "Complete Phase 3 training and place the .keras file at MODEL_PATH."
                ),
            )

        resolved = str(model_path.resolve())
        if self._model is None or self._loaded_path != resolved:
            self._model = tf.keras.models.load_model(resolved)
            self._loaded_path = resolved
            self._model_family = self._infer_family(self._model, model_path)

        return self._model, self._model_family

    def clear_cache(self) -> None:
        self._model = None
        self._loaded_path = None


model_manager = ModelManager()


def get_or_create_active_model_version(db: Session) -> ModelVersion:
    """Ensure the active MODEL_VERSION_TAG exists in `model_versions` table."""
    mv = db.scalar(select(ModelVersion).where(ModelVersion.version_tag == settings.MODEL_VERSION_TAG))
    if mv is not None:
        return mv

    model_path = Path(settings.MODEL_PATH)
    metrics_json = None
    meta_candidate = model_path.with_name(model_path.stem.replace("_dr_v1", "") + "_metadata.json")
    if meta_candidate.exists():
        try:
            with open(meta_candidate, "r", encoding="utf-8") as f:
                metrics_json = json.load(f).get("test_metrics")
        except Exception:
            metrics_json = None

    mv = ModelVersion(
        version_tag=settings.MODEL_VERSION_TAG,
        architecture="EfficientNetB0" if "efficientnet" in settings.MODEL_VERSION_TAG.lower() else "CNN",
        dataset_name="APTOS 2019",
        weights_path=str(model_path),
        metrics_json=metrics_json,
        is_active=True,
    )
    db.add(mv)
    db.commit()
    db.refresh(mv)
    return mv


def validate_and_run_screening(filename: str, image_bytes: bytes) -> dict:
    """
    Validate uploaded file, check retinal image quality, run prediction + Grad-CAM,
    and save original + Grad-CAM overlay images safely to STORAGE_DIR.
    """
    ext = Path(filename or "").suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file format '{ext}'. Allowed formats: .jpg, .jpeg, .png.",
        )

    if len(image_bytes) == 0:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Uploaded file is empty.")

    if len(image_bytes) > MAX_IMAGE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Image exceeds maximum allowed size of 10 MB.",
        )

    try:
        img_bgr = decode_image_bytes(image_bytes)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    model, model_family = model_manager.get_model()

    preprocessed_3d, display_rgb_224, quality = preprocess_bgr_image(
        img_bgr,
        model_family=model_family,
    )
    if quality.status == "fail":
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail={
                "message": "Uploaded image failed basic quality checks.",
                "quality_report": quality.to_dict(),
            },
        )

    batch = np.expand_dims(preprocessed_3d, axis=0)
    probs = model.predict(batch, verbose=0)[0]
    probs = [float(p) for p in probs]
    predicted_class = int(np.argmax(probs))
    confidence = float(probs[predicted_class])

    heatmap = compute_gradcam_heatmap(model, batch, class_index=predicted_class)
    overlay_rgb = create_gradcam_overlay(display_rgb_224, heatmap, alpha=0.4)

    # Save files safely under UUID names (never trusting user filenames on disk)
    storage_root = Path(settings.STORAGE_DIR)
    originals_dir = storage_root / "originals"
    gradcam_dir = storage_root / "gradcam"
    originals_dir.mkdir(parents=True, exist_ok=True)
    gradcam_dir.mkdir(parents=True, exist_ok=True)

    uid = uuid.uuid4().hex
    original_path = originals_dir / f"{uid}_orig.png"
    gradcam_path = gradcam_dir / f"{uid}_gradcam.png"

    cv2.imwrite(str(original_path), cv2.cvtColor(display_rgb_224, cv2.COLOR_RGB2BGR))
    cv2.imwrite(str(gradcam_path), cv2.cvtColor(overlay_rgb, cv2.COLOR_RGB2BGR))

    guidance = SCREENING_GUIDANCE[predicted_class]
    if quality.status == "warning":
        guidance = f"[Image Quality Warning: {'; '.join(quality.reasons)}] " + guidance

    return {
        "original_image_path": str(original_path),
        "gradcam_image_path": str(gradcam_path),
        "predicted_class": predicted_class,
        "predicted_label": DR_CLASS_LABELS[predicted_class],
        "probabilities": probs,
        "confidence_score": round(confidence, 4),
        "image_quality_status": quality.status,
        "screening_guidance": guidance,
    }
