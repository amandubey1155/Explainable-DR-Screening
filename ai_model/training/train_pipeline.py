"""
End-to-End Training Script (Designed for Kaggle / Google Colab GPU or Local CPU).

Trains:
1. Baseline CNN (from scratch)
2. EfficientNetB0 Transfer Learning (Stage 1 frozen head + Stage 2 fine-tuning)
3. Optional ResNet50 Transfer Learning comparison

Saves best .keras weights, evaluation metrics JSON, confusion matrices, and ROC curves.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
import tensorflow as tf

from ai_model.dataset.eda_and_split import compute_training_class_weights
from ai_model.evaluation.metrics import save_evaluation_artifacts
from ai_model.preprocessing.image_pipeline import load_image_bgr, preprocess_bgr_image
from ai_model.training.models import (
    build_augmentation_block,
    build_baseline_cnn,
    build_transfer_model,
    unfreeze_top_layers,
)


def make_tf_dataset(
    split_df: pd.DataFrame,
    model_family: str,
    batch_size: int = 32,
    shuffle: bool = False,
    augment: bool = False,
) -> tuple[tf.data.Dataset, np.ndarray]:
    """Load and preprocess images from split CSV into a batched tf.data.Dataset."""
    images = []
    labels = []

    for row in split_df.itertuples(index=False):
        img_bgr = load_image_bgr(row.image_path)
        tensor_3d, _, _ = preprocess_bgr_image(img_bgr, model_family=model_family)
        images.append(tensor_3d)
        labels.append(int(row.diagnosis))

    x_arr = np.asarray(images, dtype=np.float32)
    y_arr = np.asarray(labels, dtype=np.int32)

    ds = tf.data.Dataset.from_tensor_slices((x_arr, y_arr))
    if shuffle:
        ds = ds.shuffle(buffer_size=len(x_arr), seed=42)
    ds = ds.batch(batch_size)

    if augment:
        aug_layer = build_augmentation_block()
        ds = ds.map(lambda x, y: (aug_layer(x, training=True), y), num_parallel_calls=tf.data.AUTOTUNE)

    ds = ds.prefetch(tf.data.AUTOTUNE)
    return ds, y_arr


def train_and_evaluate(
    splits_dir: Path,
    output_dir: Path,
    architecture: str = "efficientnetb0",
    epochs_stage1: int = 10,
    epochs_stage2: int = 10,
    batch_size: int = 32,
) -> dict:
    """Train selected architecture and evaluate strictly on the untouched Test split."""
    train_df = pd.read_csv(splits_dir / "train_split.csv")
    val_df = pd.read_csv(splits_dir / "val_split.csv")
    test_df = pd.read_csv(splits_dir / "test_split.csv")

    class_weights = compute_training_class_weights(train_df)
    model_family = "baseline_cnn" if architecture == "baseline_cnn" else (
        "resnet50" if architecture == "resnet50" else "efficientnet"
    )

    train_ds, _ = make_tf_dataset(train_df, model_family, batch_size=batch_size, shuffle=True, augment=True)
    val_ds, _ = make_tf_dataset(val_df, model_family, batch_size=batch_size, shuffle=False, augment=False)
    test_ds, y_test = make_tf_dataset(test_df, model_family, batch_size=batch_size, shuffle=False, augment=False)

    output_dir.mkdir(parents=True, exist_ok=True)
    best_model_path = output_dir / f"{architecture}_dr_v1.keras"

    callbacks = [
        tf.keras.callbacks.ModelCheckpoint(
            filepath=str(best_model_path),
            monitor="val_loss",
            save_best_only=True,
            verbose=1,
        ),
        tf.keras.callbacks.EarlyStopping(
            monitor="val_loss",
            patience=4,
            restore_best_weights=True,
            verbose=1,
        ),
        tf.keras.callbacks.ReduceLROnPlateau(
            monitor="val_loss",
            factor=0.5,
            patience=2,
            min_lr=1e-6,
            verbose=1,
        ),
    ]

    if architecture == "baseline_cnn":
        model = build_baseline_cnn()
        model.compile(
            optimizer=tf.keras.optimizers.Adam(learning_rate=1e-3),
            loss="sparse_categorical_crossentropy",
            metrics=["accuracy"],
        )
        model.fit(
            train_ds,
            validation_data=val_ds,
            epochs=epochs_stage1,
            class_weight=class_weights,
            callbacks=callbacks,
        )
    else:
        model, backbone_layers, _ = build_transfer_model(backbone=architecture, freeze_backbone=True)
        model.compile(
            optimizer=tf.keras.optimizers.Adam(learning_rate=1e-3),
            loss="sparse_categorical_crossentropy",
            metrics=["accuracy"],
        )
        print(f"=== Stage 1: Training {architecture} classification head (backbone frozen) ===")
        model.fit(
            train_ds,
            validation_data=val_ds,
            epochs=epochs_stage1,
            class_weight=class_weights,
            callbacks=callbacks,
        )

        print(f"=== Stage 2: Fine-tuning top layers of {architecture} ===")
        unfreeze_top_layers(backbone_layers, num_layers_to_unfreeze=30)
        model.compile(
            optimizer=tf.keras.optimizers.Adam(learning_rate=1e-4),
            loss="sparse_categorical_crossentropy",
            metrics=["accuracy"],
        )
        model.fit(
            train_ds,
            validation_data=val_ds,
            epochs=epochs_stage2,
            class_weight=class_weights,
            callbacks=callbacks,
        )

    best_model = tf.keras.models.load_model(best_model_path)
    y_prob = best_model.predict(test_ds)
    metrics = save_evaluation_artifacts(y_test, y_prob, output_dir=output_dir, prefix=architecture)

    metadata = {
        "architecture": architecture,
        "model_file": best_model_path.name,
        "class_weights_used": class_weights,
        "test_metrics": metrics,
    }
    with open(output_dir / f"{architecture}_metadata.json", "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2)

    return metadata


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Train and evaluate DR screening model.")
    parser.add_argument("--splits-dir", type=Path, default=Path("ai_model/dataset/splits"))
    parser.add_argument("--output-dir", type=Path, default=Path("ai_model/saved_models"))
    parser.add_argument("--arch", choices=["baseline_cnn", "efficientnetb0", "resnet50"], default="efficientnetb0")
    parser.add_argument("--epochs-stage1", type=int, default=10)
    parser.add_argument("--epochs-stage2", type=int, default=10)
    parser.add_argument("--batch-size", type=int, default=32)
    args = parser.parse_args()

    result = train_and_evaluate(
        splits_dir=args.splits_dir,
        output_dir=args.output_dir,
        architecture=args.arch,
        epochs_stage1=args.epochs_stage1,
        epochs_stage2=args.epochs_stage2,
        batch_size=args.batch_size,
    )
    print(json.dumps(result["test_metrics"], indent=2))
