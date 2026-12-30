# Convolutional Neural Networks (CNN) Explained

## 1. What Is a CNN?
A **Convolutional Neural Network (CNN)** is a deep learning architecture built specifically for images. Instead of flattening pixels into a giant list (which loses 2D spatial layout), a CNN slides small learnable filters across the image to detect patterns step by step.

## 2. Core Building Blocks (Used in [`models.py`](../ai_model/training/models.py))
- **Conv2D (Convolution Layer):** Slides small `3×3` filters across the image to detect edges, blood vessel curves, microaneurysms, and exudate textures.
- **ReLU Activation:** Turns negative filter responses to `0` (`max(0, x)`), introducing non-linearity so the network can combine simple edges into complex lesion shapes.
- **BatchNormalization:** Keeps activations centered and scaled during training so gradient descent stays stable and fast.
- **MaxPooling2D:** Shrinks spatial size (e.g., `224×224 → 112×112`), reducing computation and making features tolerant to slight shifts in camera position.
- **GlobalAveragePooling2D (GAP):** Averages each final feature map into one number, drastically reducing parameter count and overfitting compared to huge `Flatten + Dense` layers.
- **Dropout:** Randomly zeroes 30% of connections during training so the network cannot memorize single training images.
- **Softmax Output (`Dense(5)`):** Outputs 5 probabilities (Classes `0`–`4`) summing to `1.0`.

## 3. Baseline CNN Role
Before jumping to large pre-trained models, we define a simple 3-block `build_baseline_cnn()` to measure how much transfer learning actually improves performance.
