# Code Explanation

## 1. AI/ML & Preprocessing (`ai_model/`)
- **`ai_model/dataset/eda_and_split.py`:** Validates image readability, computes MD5 and perceptual `dHash`, and splits into Train/Val/Test using `StratifiedGroupKFold` so near-duplicate images never cross splits. Computes class weights solely from training labels.
- **`ai_model/preprocessing/image_pipeline.py`:** Shared by training and live FastAPI inference. Decodes bytes safely, converts BGR→RGB, assesses blur/brightness/contrast/resolution, crops black camera borders, resizes to `224×224`, and applies architecture-specific scaling (`[0, 255]` for EfficientNetB0, `[0, 1]` for baseline CNN, Caffe BGR mean-subtraction for ResNet50).
- **`ai_model/training/models.py`:** Defines the 3-block `baseline_cnn` and flat Functional transfer-learning builders (`EfficientNetB0`, `ResNet50`) with `unfreeze_top_layers()` keeping `BatchNormalization` frozen during fine-tuning.
- **`ai_model/explainability/gradcam.py`:** Computes `tf.GradientTape` gradients of the predicted class score w.r.t. the last 4D conv layer, global-average-pools weights, applies ReLU, and blends a `JET` overlay onto the preprocessed RGB image.

## 2. Backend (`backend/app/`)
- **`core/config.py` & `core/security.py`:** Pydantic `BaseSettings` reading `.env`, salted bcrypt hashing (`pwdlib`), HS256 JWT tokens (`PyJWT`), and `get_current_user` / `require_admin` FastAPI dependencies.
- **`db/database.py` & `models/models.py`:** SQLAlchemy 2.0 ORM definitions (`User`, `Patient`, `ModelVersion`, `Screening`) and scoped `get_db()` dependency.
- **`services/screening_service.py`:** Orchestrates file extension/size/corruption checks, quality assessment, lazy model loading (`ModelManager`), inference, Grad-CAM generation, UUID-safe file storage, and guidance text.
- **`services/pdf_report.py`:** ReportLab generator embedding sample metadata, 5-class probabilities, side-by-side Original & Grad-CAM images, guidance, and disclaimer.

## 3. Frontend (`frontend/src/`)
- **`api/client.js` & `context/AuthContext.jsx`:** Axios client attaching JWTs automatically via request interceptor, plus React auth state management.
- **`components/ProtectedImage.jsx`:** Downloads JWT-protected image endpoints as blobs and cleans up `URL.createObjectURL` on unmount.
- **`pages/`:** Modular pages for Login, Dashboard (Chart.js), Patients (synthetic CRUD + history), New Screening (upload + preview), Result (probabilities + side-by-side Grad-CAM + PDF download), History, and Admin Users.
