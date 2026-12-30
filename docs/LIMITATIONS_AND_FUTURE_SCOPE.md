# Limitations and Future Scope

## Current Limitations (Be Honest in Viva & Reports)
1. **Academic Prototype — Not Clinically Validated:** Never tested in prospective clinical trials or approved by medical regulators (CDSCO/FDA).
2. **Dataset Constraints:**
   - APTOS 2019 `train.csv` lacks patient IDs, so perceptual `dHash` prevents duplicate-image leakage rather than paired left/right eye patient grouping.
   - Public datasets differ from real rural clinic photos in camera models, lighting, pupil dilation, and image artifacts.
3. **Grad-CAM Interpretability Limits:**
   - Grad-CAM highlights coarse spatial regions (`7×7` upsampled to `224×224`) that influenced the model's prediction; it does **not** segment exact lesions or prove clinical correctness.
4. **No Non-Retinal Gatekeeper Classifier:** Basic quality checks catch blur, darkness, and blank frames, but do not yet run a separate binary classifier to reject arbitrary non-eye photos (e.g., selfies).
5. **Local Storage & Connectivity:** Assumes internet/LAN connectivity to the FastAPI server; ultra-remote areas without connectivity would need offline edge inference (e.g., TensorFlow Lite).

## Future Scope
1. **Cross-Dataset External Validation:** Evaluate trained models on **Messidor-2** and **EyePACS** (respecting patient-level grouping and licensing).
2. **Ordinal / Quadratic Weighted Kappa (QWK) Optimization:** Treat DR severity `0→4` as ordered stages rather than purely independent categories.
3. **Mobile / Edge Offline Mode:** Convert EfficientNetB0 to **TensorFlow Lite (TFLite)** for Android screening apps used by ASHA / PHC workers offline, syncing later.
4. **Multi-Language UI:** Add Hindi and regional Indian language support for rural clinic usability.
5. **Human-in-the-Loop Tele-Ophthalmology:** Allow specialist ophthalmologists to log in, review flagged Grade 2–4 cases, and record confirmed feedback.
