# B.Tech Project Viva Questions & Answers

### 1. Why did you choose this project?
Rural India faces a severe shortage of ophthalmologists while diabetes prevalence is rising. Delayed screening causes preventable blindness. Our prototype demonstrates how an accessible web dashboard, an EfficientNetB0 screening model, and Grad-CAM visual explanations can support triage workflows—while clearly flagging that it is not a clinical diagnosis.

### 2. Why did you select EfficientNetB0 over training a CNN from scratch?
Training a deep CNN from scratch on ~3,662 images (APTOS 2019) overfits quickly. EfficientNetB0 uses **transfer learning** from 1.4M ImageNet images and achieves strong accuracy with ~5.3M backbone parameters (much lighter than ResNet50's ~25.6M), making CPU inference fast on regular clinic servers.

### 3. Why is accuracy alone insufficient for Diabetic Retinopathy?
DR datasets are imbalanced—most images are `Class 0 (No DR)`. A model predicting `Class 0` for every patient could score ~70% accuracy while missing 100% of Severe/Proliferative DR cases (`Recall = 0%`). Therefore we evaluate Precision, Recall (Sensitivity), Specificity, F1-score, Macro averages, Confusion Matrix, and ROC-AUC.

### 4. How did you prevent data leakage?
1. Split Train/Val/Test **before** augmentation; augmented only Training data.
2. Computed perceptual `dHash` fingerprints and split with `StratifiedGroupKFold` so identical/near-identical images never span across splits.
3. Computed class weights strictly from `train_split.csv`.

### 5. What does Grad-CAM do, and what is its biggest limitation?
Grad-CAM uses gradients flowing into the last convolutional layer (`top_conv` in EfficientNetB0) to build a heatmap showing which spatial regions pushed the model toward its predicted class. **Limitation:** It shows *where the model looked*, not proof that a clinical lesion exists or that the prediction is right.

### 6. Why store images in `storage/` and paths in MySQL instead of storing images inside MySQL?
Storing megabyte-sized images as SQL BLOBs bloats the database, slows queries and backups, and makes web streaming harder. Storing UUID file paths in MySQL and image files in `storage/` keeps MySQL fast and allows authenticated FastAPI streaming.

### 7. Why does React use `ProtectedImage.jsx` instead of `<img src="...">`?
Our image endpoints require a JWT `Authorization: Bearer` header. Standard `<img src>` requests do not send custom headers, so Axios downloads the image as a `blob` with the token and renders it via `URL.createObjectURL()`.

### 8. Is this system ready for hospital deployment?
**No.** It is an academic prototype trained/tested on public datasets, not clinically validated or regulator-approved (CDSCO/FDA). Every prediction requires review by a qualified ophthalmologist.
