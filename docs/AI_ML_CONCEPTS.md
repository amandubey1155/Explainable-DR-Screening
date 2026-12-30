# AI & ML Concepts

## 1. Supervised Multi-Class Classification
Our model learns a mapping from an input **retinal fundus image** $X$ to one of **5 severity classes** $y \in \{0, 1, 2, 3, 4\}$:
- `0`: No Diabetic Retinopathy
- `1`: Mild
- `2`: Moderate
- `3`: Severe
- `4`: Proliferative DR

The final output layer uses **Softmax**, converting 5 raw scores (logits) into probabilities that sum to `1.0` (`100%`).

## 2. Dataset Licensing & Provenance
1. **APTOS 2019 Blindness Detection (Primary Dataset):**
   - **Source:** Aravind Eye Hospital (India) & Asia Pacific Tele-Ophthalmology Society via Kaggle.
   - **Use Terms:** Kaggle competition rules restrict usage to non-commercial research, education, and competition participation; raw images must not be redistributed outside Kaggle.
   - **Size:** 3,662 labeled training images (`train.csv`). (Competition `test.csv` labels are private, so we split the 3,662 labeled images into Train/Val/Test.)
2. **EyePACS (Kaggle 2015 DR Detection — Investigated Optional Expansion):**
   - **Source:** EyePACS, LLC & California Healthcare Foundation (~35,126 labeled training images).
   - **Notes:** Includes patient IDs with left/right eye pairs (`<patient_id>_left.jpeg`), requiring patient-level grouped splitting. Non-commercial research use only.
3. **Messidor / Messidor-2 (Investigated External Benchmark):**
   - **Source:** Messidor program partners / ADCIS.
   - **Terms:** Free for non-commercial academic/educational use; requires explicit acknowledgment (`"Kindly provided by the Messidor program partners"`) and citation (Decencière et al., 2014).

## 3. Data Leakage & How We Prevent It
**Data leakage** happens when information from Validation or Test data influences Training—producing unrealistically high test metrics that fail in the real world.
- **Augmentation Leakage:** Fixed by splitting Train/Val/Test *before* any augmentation, and augmenting **only** the training set.
- **Duplicate / Near-Duplicate Leakage:** APTOS 2019 `train.csv` lacks patient IDs, so we compute **perceptual difference hashes (`dHash`)** and use `StratifiedGroupKFold` so duplicate/near-duplicate images stay in a single split. *(Limitation: without patient IDs, two different eyes from the same patient cannot be explicitly grouped.)*
- **Class Weight Leakage:** Class weights are computed strictly from `train_split.csv`, never from `val` or `test`.

## 4. Handling Class Imbalance
Medical screening datasets contain far more healthy images (`Class 0`) than advanced cases (`Class 3` or `Class 4`).
- **Balanced Class Weights:** Assigns higher penalty weight to rare classes during loss calculation (`n_samples / (n_classes * class_count)`), discouraging the model from ignoring minority classes.
- **Metrics Beyond Accuracy:** Evaluated using Precision, Recall (Sensitivity), Specificity, F1-score, Confusion Matrix, ROC-AUC, and macro/weighted averages.
