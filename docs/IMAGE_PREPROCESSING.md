# Image Preprocessing Explained

Every operation in [`image_pipeline.py`](../ai_model/preprocessing/image_pipeline.py) exists to improve signal quality and prevent subtle bugs.

## 1. Safe Byte Decoding & Corruption Handling
- **What:** `cv2.imdecode` converts uploaded bytes into pixel matrices.
- **Why:** Prevents malicious or corrupted non-image files from crashing the backend server.

## 2. BGR → RGB Conversion
- **What:** Swaps Blue and Red channels.
- **Why:** OpenCV reads images as **BGR**, whereas Keras pre-trained models (`EfficientNetB0`, `ResNet50`) were trained on **RGB** images. Passing BGR to an RGB model confuses red hemorrhages with blue artifacts.

## 3. Black Border Cropping
- **What:** Removes dark empty rectangular margins around the circular retinal field of view.
- **Why:** Different retinal cameras leave different-sized black borders. Cropping focuses the CNN's 224×224 pixels on the retina itself.

## 4. Image Quality Checks
- **Resolution check:** Rejects tiny unusable thumbnails (`< 64×64`).
- **Brightness & Contrast checks:** Flags pitch-dark, washed-out, or blank frames.
- **Sharpness check (Laplacian variance):** Detects severe blur (`fail`) or mild blur (`warning`).

## 5. Resizing (`224 × 224`)
- **What:** Resizes images to `(224, 224)` using `INTER_AREA` when shrinking.
- **Why:** Neural networks require fixed tensor dimensions for batching; `INTER_AREA` preserves small blood vessels better than nearest-neighbor resizing.

## 6. Model-Specific Normalization
- **`EfficientNetB0` (Keras):** Expects `float32` values in `[0, 255]` because its built-in `Rescaling` layer normalizes internally.
- **`Baseline CNN`:** Scales pixels to `[0.0, 1.0]` (`x / 255.0`) for stable gradient descent.
- **`ResNet50`:** Zero-centers pixels around ImageNet channel means in BGR order.

## 7. Training-Only Augmentation
Applied **only** during training (never validation/test/inference):
- Horizontal & vertical flips, mild rotation (±15°), slight zoom (±10%), mild brightness/contrast shifts.
- Aggressive hue shifting is avoided because lesion colors (red microaneurysms/hemorrhages vs. yellow hard exudates) carry diagnostic meaning.
