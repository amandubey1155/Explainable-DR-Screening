# Transfer Learning Explained

## 1. What Is Transfer Learning?
Training a deep CNN from scratch requires tens or hundreds of thousands of images. **Transfer learning** starts with a model already trained on **1.4 million ImageNet photos** (`EfficientNetB0` or `ResNet50`)—which already knows how to detect edges, circles, textures, and color contrasts—and adapts it to retinal fundus images.

## 2. Why EfficientNetB0 Was Selected
- **Accuracy-to-Parameter Efficiency:** EfficientNet scales depth, width, and input resolution together (*compound scaling*), achieving strong accuracy with far fewer parameters (~5.3M backbone parameters) than ResNet50 (~25.6M).
- **Rural / Lightweight Inference Fit:** Smaller model size means faster predictions on standard CPUs at clinic servers.
- **ResNet50 Comparison:** Kept as an optional secondary backbone in `build_transfer_model(backbone="resnet50")` for experimental benchmarking.

## 3. Two-Stage Training Strategy
1. **Stage 1 (Feature Extraction — Backbone Frozen):** Freeze ImageNet weights and train only the new 5-class classification head (`lr=1e-3`). Prevents large random initial gradients from destroying useful pre-trained filters.
2. **Stage 2 (Fine-Tuning — Top 30 Layers Unfrozen):** Unfreeze the top convolutional layers with a 10× smaller learning rate (`lr=1e-4`), **while keeping `BatchNormalization` layers frozen** so small batch statistics stay stable.
