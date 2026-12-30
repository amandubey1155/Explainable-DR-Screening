import numpy as np

from ai_model.evaluation.metrics import evaluate_predictions
from ai_model.explainability.gradcam import (
    compute_gradcam_heatmap,
    create_gradcam_overlay,
    create_side_by_side_image,
)
from ai_model.training.models import (
    build_baseline_cnn,
    build_transfer_model,
    unfreeze_top_layers,
)


def test_baseline_cnn_and_gradcam_end_to_end():
    model = build_baseline_cnn()
    batch = np.random.rand(1, 224, 224, 3).astype(np.float32)
    preds = model.predict(batch, verbose=0)

    assert preds.shape == (1, 5)
    assert np.isclose(preds.sum(), 1.0, atol=1e-4)

    heatmap = compute_gradcam_heatmap(model, batch, class_index=int(np.argmax(preds[0])))
    assert heatmap.ndim == 2
    assert 0.0 <= heatmap.min() <= heatmap.max() <= 1.0

    orig_rgb = np.random.randint(0, 255, size=(224, 224, 3), dtype=np.uint8)
    overlay = create_gradcam_overlay(orig_rgb, heatmap)
    side_by_side = create_side_by_side_image(orig_rgb, overlay, gap_px=10)
    assert overlay.shape == (224, 224, 3)
    assert side_by_side.shape == (224, 224 * 2 + 10, 3)


def test_efficientnetb0_transfer_model_builds_and_runs_gradcam():
    # weights=None keeps unit tests fast and offline; training uses weights="imagenet"
    model, backbone_layers, last_conv = build_transfer_model(
        backbone="efficientnetb0",
        weights=None,
        freeze_backbone=True,
    )
    assert last_conv == "top_conv"
    assert all(not layer.trainable for layer in backbone_layers)

    unfreeze_top_layers(backbone_layers, num_layers_to_unfreeze=20)
    assert any(layer.trainable for layer in backbone_layers[-20:])

    batch = np.random.uniform(0, 255, size=(1, 224, 224, 3)).astype(np.float32)
    preds = model.predict(batch, verbose=0)
    assert preds.shape == (1, 5)

    heatmap = compute_gradcam_heatmap(model, batch, class_index=2, last_conv_layer_name=last_conv)
    assert heatmap.shape == (7, 7)
    assert 0.0 <= heatmap.min() <= heatmap.max() <= 1.0


def test_evaluation_metrics_compute_sensitivity_specificity_and_auc():
    y_true = np.array([0, 0, 1, 2, 3, 4, 0, 2, 4, 1])
    y_prob = np.array(
        [
            [0.8, 0.1, 0.05, 0.03, 0.02],
            [0.7, 0.2, 0.05, 0.03, 0.02],
            [0.1, 0.7, 0.1, 0.05, 0.05],
            [0.1, 0.1, 0.6, 0.1, 0.1],
            [0.05, 0.05, 0.1, 0.7, 0.1],
            [0.05, 0.05, 0.05, 0.15, 0.7],
            [0.9, 0.05, 0.02, 0.02, 0.01],
            [0.1, 0.1, 0.65, 0.1, 0.05],
            [0.05, 0.05, 0.1, 0.2, 0.6],
            [0.2, 0.6, 0.1, 0.05, 0.05],
        ]
    )
    metrics = evaluate_predictions(y_true, y_prob)
    assert metrics["accuracy"] == 1.0
    assert metrics["macro_avg"]["roc_auc"] == 1.0
    assert metrics["per_class"]["4"]["recall_sensitivity"] == 1.0
    assert metrics["per_class"]["4"]["specificity"] == 1.0
