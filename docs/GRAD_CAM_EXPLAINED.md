# Grad-CAM (Gradient-weighted Class Activation Mapping) Explained

## 1. What Is Grad-CAM?
**Grad-CAM** creates a visual heatmap showing *which regions of the input image* pushed a CNN most strongly toward a particular class prediction.

## 2. How It Works (Step-by-Step in [`gradcam.py`](../ai_model/explainability/gradcam.py))
1. Pass the preprocessed retinal image through the CNN and capture both:
   - The 4D spatial feature maps from the **last convolutional layer** (e.g., `top_conv` in EfficientNetB0, shape `7×7×1280`), and
   - The final 5-class output score for target class $c$.
2. Use `tf.GradientTape` to compute gradients $\frac{\partial y^c}{\partial A^k}$ (how sensitive class $c$'s score is to each feature channel $k$).
3. Global-average-pool those gradients to get an importance weight $\alpha_k^c$ per channel.
4. Compute weighted sum $\sum_k \alpha_k^c A^k$, apply **ReLU** (keep positive evidence only), and normalize to `[0, 1]`.
5. Resize the `7×7` map to `224×224`, apply a color map (`JET`), and blend onto the original RGB image side by side.

## 3. Critical Limitation (Always Communicate!)
> **Grad-CAM highlights regions influencing the model's prediction. It does NOT prove that a specific lesion exists or establish clinical correctness.** Even a wrong prediction produces a heatmap!
