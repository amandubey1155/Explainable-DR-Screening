"""
CNN Architectures for 5-Class Diabetic Retinopathy Screening:
1. Baseline CNN (trained from scratch for comparison)
2. EfficientNetB0 (primary transfer learning model)
3. ResNet50 (secondary transfer learning comparison model)
"""

from __future__ import annotations

from typing import Literal

import tensorflow as tf
from tensorflow.keras import layers, models

NUM_CLASSES = 5
INPUT_SHAPE = (224, 224, 3)


def build_augmentation_block() -> tf.keras.Sequential:
    """
    Training-only augmentation block.

    Uses gentle geometric & brightness transforms safe for retinal fundus images.
    """
    return tf.keras.Sequential(
        [
            layers.RandomFlip("horizontal_and_vertical"),
            layers.RandomRotation(0.05),
            layers.RandomZoom(0.1),
            layers.RandomContrast(0.1),
        ],
        name="retinal_augmentation",
    )


def build_baseline_cnn(
    input_shape: tuple[int, int, int] = INPUT_SHAPE,
    num_classes: int = NUM_CLASSES,
) -> tf.keras.Model:
    """
    Simple 3-block CNN trained from scratch as our performance baseline.

    Expects inputs normalized to [0.0, 1.0].
    """
    inputs = layers.Input(shape=input_shape, name="image_input")
    x = layers.Conv2D(32, 3, padding="same", activation="relu", name="conv1")(inputs)
    x = layers.BatchNormalization(name="bn1")(x)
    x = layers.MaxPooling2D(name="pool1")(x)

    x = layers.Conv2D(64, 3, padding="same", activation="relu", name="conv2")(x)
    x = layers.BatchNormalization(name="bn2")(x)
    x = layers.MaxPooling2D(name="pool2")(x)

    x = layers.Conv2D(128, 3, padding="same", activation="relu", name="last_conv")(x)
    x = layers.BatchNormalization(name="bn3")(x)
    x = layers.GlobalAveragePooling2D(name="gap")(x)
    x = layers.Dropout(0.3, name="dropout")(x)
    outputs = layers.Dense(num_classes, activation="softmax", name="predictions")(x)

    return models.Model(inputs=inputs, outputs=outputs, name="baseline_cnn")


def build_transfer_model(
    backbone: Literal["efficientnetb0", "resnet50"] = "efficientnetb0",
    input_shape: tuple[int, int, int] = INPUT_SHAPE,
    num_classes: int = NUM_CLASSES,
    weights: str | None = "imagenet",
    freeze_backbone: bool = True,
) -> tuple[tf.keras.Model, list[tf.keras.layers.Layer], str]:
    """
    Build a flat Functional transfer-learning model using EfficientNetB0 or ResNet50.

    Connecting directly to base_model.input / base_model.output keeps the conv layers
    at the top level of the graph so Grad-CAM can inspect the last conv layer cleanly.

    Returns:
        (model, backbone_layers, last_conv_layer_name)
    """
    if backbone == "efficientnetb0":
        base_model = tf.keras.applications.EfficientNetB0(
            include_top=False,
            weights=weights,
            input_shape=input_shape,
        )
        last_conv_name = "top_conv"
    elif backbone == "resnet50":
        base_model = tf.keras.applications.ResNet50(
            include_top=False,
            weights=weights,
            input_shape=input_shape,
        )
        last_conv_name = "conv5_block3_out"
    else:
        raise ValueError(f"Unsupported backbone: {backbone}")

    backbone_layers = list(base_model.layers)
    if freeze_backbone:
        for layer in backbone_layers:
            layer.trainable = False

    x = base_model.output
    x = layers.GlobalAveragePooling2D(name="gap")(x)
    x = layers.Dropout(0.3, name="head_dropout")(x)
    outputs = layers.Dense(num_classes, activation="softmax", name="predictions")(x)

    model = models.Model(inputs=base_model.input, outputs=outputs, name=f"{backbone}_dr")
    return model, backbone_layers, last_conv_name


def unfreeze_top_layers(
    backbone_layers: list[tf.keras.layers.Layer],
    num_layers_to_unfreeze: int = 30,
) -> None:
    """
    Stage 2 fine-tuning helper: unfreeze only the top N backbone layers while keeping
    BatchNormalization layers frozen (prevents unstable batch stats on small batches).
    """
    for layer in backbone_layers[:-num_layers_to_unfreeze]:
        layer.trainable = False

    for layer in backbone_layers[-num_layers_to_unfreeze:]:
        if isinstance(layer, layers.BatchNormalization):
            layer.trainable = False
        else:
            layer.trainable = True
