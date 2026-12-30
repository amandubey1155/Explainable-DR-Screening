"""
Comprehensive Multi-Class Evaluation Metrics for Imbalanced Medical Screening.

Computes:
- Overall accuracy
- Macro & weighted Precision, Recall, F1-score
- Per-class Precision, Recall (Sensitivity), Specificity, F1-score, Support
- Confusion Matrix
- Multi-class One-vs-Rest ROC-AUC (macro & per-class)
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    roc_auc_score,
    roc_curve,
)
from sklearn.preprocessing import label_binarize

DR_LABELS = [
    "0: No DR",
    "1: Mild",
    "2: Moderate",
    "3: Severe",
    "4: Proliferative DR",
]


def compute_per_class_specificity(cm: np.ndarray) -> list[float]:
    """
    Compute One-vs-Rest Specificity = TN / (TN + FP) for each class from confusion matrix.
    """
    total = cm.sum()
    specificities: list[float] = []
    for idx in range(cm.shape[0]):
        tp = cm[idx, idx]
        fp = cm[:, idx].sum() - tp
        fn = cm[idx, :].sum() - tp
        tn = total - (tp + fp + fn)
        spec = float(tn / (tn + fp)) if (tn + fp) > 0 else 0.0
        specificities.append(round(spec, 4))
    return specificities


def evaluate_predictions(
    y_true: np.ndarray,
    y_prob: np.ndarray,
    class_indices: tuple[int, ...] = (0, 1, 2, 3, 4),
) -> dict:
    """Compute full evaluation dictionary from true labels and predicted probabilities."""
    y_true = np.asarray(y_true, dtype=int)
    y_prob = np.asarray(y_prob, dtype=float)
    y_pred = np.argmax(y_prob, axis=1)

    cm = confusion_matrix(y_true, y_pred, labels=list(class_indices))
    specificities = compute_per_class_specificity(cm)

    report = classification_report(
        y_true,
        y_pred,
        labels=list(class_indices),
        output_dict=True,
        zero_division=0,
    )

    # Multi-class ROC-AUC (safe even if a tiny test slice misses one class)
    per_class_roc_auc: dict[str, float | None] = {}
    y_true_bin = label_binarize(y_true, classes=list(class_indices))
    valid_aucs: list[float] = []
    for idx, cls in enumerate(class_indices):
        col = y_true_bin[:, idx]
        if len(np.unique(col)) == 2:
            auc_val = float(roc_auc_score(col, y_prob[:, idx]))
            per_class_roc_auc[str(cls)] = round(auc_val, 4)
            valid_aucs.append(auc_val)
        else:
            per_class_roc_auc[str(cls)] = None

    macro_roc_auc = round(float(np.mean(valid_aucs)), 4) if valid_aucs else None

    per_class_metrics = {}
    for idx, cls in enumerate(class_indices):
        cls_key = str(cls)
        cls_rep = report.get(cls_key, {})
        per_class_metrics[cls_key] = {
            "label": DR_LABELS[idx] if idx < len(DR_LABELS) else cls_key,
            "precision": round(float(cls_rep.get("precision", 0.0)), 4),
            "recall_sensitivity": round(float(cls_rep.get("recall", 0.0)), 4),
            "specificity": specificities[idx],
            "f1_score": round(float(cls_rep.get("f1-score", 0.0)), 4),
            "roc_auc": per_class_roc_auc[cls_key],
            "support": int(cls_rep.get("support", 0)),
        }

    return {
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "macro_avg": {
            "precision": round(float(report["macro avg"]["precision"]), 4),
            "recall_sensitivity": round(float(report["macro avg"]["recall"]), 4),
            "f1_score": round(float(report["macro avg"]["f1-score"]), 4),
            "specificity": round(float(np.mean(specificities)), 4),
            "roc_auc": macro_roc_auc,
        },
        "weighted_avg": {
            "precision": round(float(report["weighted avg"]["precision"]), 4),
            "recall_sensitivity": round(float(report["weighted avg"]["recall"]), 4),
            "f1_score": round(float(report["weighted avg"]["f1-score"]), 4),
        },
        "per_class": per_class_metrics,
        "confusion_matrix": cm.tolist(),
    }


def save_evaluation_artifacts(
    y_true: np.ndarray,
    y_prob: np.ndarray,
    output_dir: Path,
    prefix: str = "model",
) -> dict:
    """Compute metrics and save metrics JSON, confusion matrix plot, and ROC curves."""
    output_dir.mkdir(parents=True, exist_ok=True)
    metrics = evaluate_predictions(y_true, y_prob)

    with open(output_dir / f"{prefix}_metrics.json", "w", encoding="utf-8") as f:
        json.dump(metrics, f, indent=2)

    cm = np.array(metrics["confusion_matrix"])
    fig, ax = plt.subplots(figsize=(6.5, 5.5))
    im = ax.imshow(cm, cmap="Blues")
    fig.colorbar(im, ax=ax)
    ax.set_xticks(range(len(DR_LABELS)))
    ax.set_yticks(range(len(DR_LABELS)))
    ax.set_xticklabels(DR_LABELS, rotation=25, ha="right", fontsize=8)
    ax.set_yticklabels(DR_LABELS, fontsize=8)
    ax.set_xlabel("Predicted Class")
    ax.set_ylabel("True Class")
    ax.set_title(f"Confusion Matrix ({prefix})")
    for i in range(cm.shape[0]):
        for j in range(cm.shape[1]):
            ax.text(j, i, str(cm[i, j]), ha="center", va="center", color="black")
    fig.tight_layout()
    fig.savefig(output_dir / f"{prefix}_confusion_matrix.png", dpi=150)
    plt.close(fig)

    # Multi-class OvR ROC curves
    y_true_bin = label_binarize(y_true, classes=[0, 1, 2, 3, 4])
    fig, ax = plt.subplots(figsize=(6.5, 5.0))
    for idx, label in enumerate(DR_LABELS):
        if len(np.unique(y_true_bin[:, idx])) == 2:
            fpr, tpr, _ = roc_curve(y_true_bin[:, idx], y_prob[:, idx])
            auc_val = metrics["per_class"][str(idx)]["roc_auc"]
            ax.plot(fpr, tpr, label=f"{label} (AUC={auc_val})")
    ax.plot([0, 1], [0, 1], "k--", alpha=0.5)
    ax.set_xlabel("False Positive Rate (1 - Specificity)")
    ax.set_ylabel("True Positive Rate (Sensitivity)")
    ax.set_title(f"One-vs-Rest ROC Curves ({prefix})")
    ax.legend(fontsize=8, loc="lower right")
    fig.tight_layout()
    fig.savefig(output_dir / f"{prefix}_roc_curves.png", dpi=150)
    plt.close(fig)

    return metrics
