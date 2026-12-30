"""
Grad-CAM (Gradient-weighted Class Activation Mapping) for Explainable DR Screening.

Important Limitation:
Grad-CAM highlights image regions that most influenced the neural network's predicted
score for a target class. It is a visual interpretability aid—it does NOT prove that a
specific retinal lesion exists or confirm clinical correctness.
"""

from __future__ import annotations

import cv2
import numpy as np
import tensorflow as tf


def find_last_conv_layer_name(model: tf.keras.Model) -> str:
    """Locate the final 4D convolutional/activation layer name automatically."""
    for layer in reversed(model.layers):
        if isinstance(layer, tf.keras.layers.Conv2D):
            return layer.name
        # EfficientNet/ResNet end feature extraction with activation/conv layers having 4D output
        try:
            shape = layer.output.shape
            if len(shape) == 4 and any(k in layer.name for k in ("conv", "top_activation", "out")):
                return layer.name
        except Exception:
            continue
    raise ValueError("Could not find a 4D convolutional feature layer for Grad-CAM.")


def compute_gradcam_heatmap(
    model: tf.keras.Model,
    preprocessed_batch: np.ndarray,
    class_index: int,
    last_conv_layer_name: str | None = None,
) -> np.ndarray:
    """
    Compute a normalized [0, 1] Grad-CAM heatmap for a single preprocessed image batch (1, H, W, 3).
    """
    if preprocessed_batch.ndim != 4 or preprocessed_batch.shape[0] != 1:
        raise ValueError("Expected preprocessed_batch with shape (1, H, W, 3).")

    layer_name = last_conv_layer_name or find_last_conv_layer_name(model)
    grad_model = tf.keras.Model(
        inputs=model.inputs,
        outputs=[model.get_layer(layer_name).output, model.output],
    )

    input_tensor = tf.convert_to_tensor(preprocessed_batch, dtype=tf.float32)
    with tf.GradientTape() as tape:
        conv_outputs, predictions = grad_model(input_tensor, training=False)
        if isinstance(predictions, list):
            predictions = predictions[0]
        target_score = predictions[:, class_index]

    # Gradient of the target class probability w.r.t. the last conv feature maps
    grads = tape.gradient(target_score, conv_outputs)
    if grads is None:
        raise RuntimeError("Grad-CAM gradients are None; check model graph connectivity.")

    # Global average pooling over spatial height & width -> importance weight per channel
    pooled_grads = tf.reduce_mean(grads, axis=(0, 1, 2))
    conv_map = conv_outputs[0]

    heatmap = tf.reduce_sum(conv_map * pooled_grads, axis=-1)
    heatmap = tf.maximum(heatmap, 0)  # ReLU: keep only positive influence
    max_val = tf.reduce_max(heatmap)
    if max_val > 0:
        heatmap = heatmap / max_val
    return heatmap.numpy()


def create_gradcam_overlay(
    original_rgb: np.ndarray,
    heatmap: np.ndarray,
    alpha: float = 0.4,
) -> np.ndarray:
    """
    Resize heatmap to match original_rgb (H, W, 3) and blend a JET colormap overlay.
    Returns RGB uint8 image.
    """
    h, w = original_rgb.shape[:2]
    heatmap_resized = cv2.resize(heatmap, (w, h), interpolation=cv2.INTER_CUBIC)
    heatmap_uint8 = np.uint8(np.clip(heatmap_resized, 0.0, 1.0) * 255)

    # OpenCV applyColorMap returns BGR; convert to RGB
    colored_bgr = cv2.applyColorMap(heatmap_uint8, cv2.COLORMAP_JET)
    colored_rgb = cv2.cvtColor(colored_bgr, cv2.COLOR_BGR2RGB)

    overlay = cv2.addWeighted(original_rgb.astype(np.uint8), 1.0 - alpha, colored_rgb, alpha, 0)
    return overlay


def create_side_by_side_image(
    original_rgb: np.ndarray,
    overlay_rgb: np.ndarray,
    gap_px: int = 12,
) -> np.ndarray:
    """
    Combine Original RGB and Grad-CAM Overlay RGB horizontally with a clean white divider.
    """
    h, w, _ = original_rgb.shape
    divider = np.full((h, gap_px, 3), 245, dtype=np.uint8)
    return np.hstack([original_rgb.astype(np.uint8), divider, overlay_rgb.astype(np.uint8)])
