# File-by-File Guide

| Path | Role |
| :--- | :--- |
| `.env.example` / `.gitignore` | Environment variable template and Git ignore rules |
| `ai_model/dataset/eda_and_split.py` | Image verification, `dHash` deduplication, leakage-free Train/Val/Test split |
| `ai_model/preprocessing/image_pipeline.py` | Shared image decoding, quality checks, border crop, resize, normalization |
| `ai_model/training/models.py` | Baseline CNN, EfficientNetB0, and ResNet50 model builders |
| `ai_model/training/train_pipeline.py` | 2-stage training loop with callbacks and test evaluation export |
| `ai_model/evaluation/metrics.py` | Precision, Recall, Specificity, F1, Confusion Matrix, OvR ROC-AUC |
| `ai_model/explainability/gradcam.py` | Grad-CAM heatmap computation and RGB overlay helper |
| `ai_model/notebooks/README_KAGGLE_COLAB.md` | Free GPU training guide on Kaggle Notebooks |
| `backend/app/core/config.py` | `.env` configuration and MySQL URL builder |
| `backend/app/core/security.py` | Bcrypt password hashing, JWT creation/verification, RBAC dependencies |
| `backend/app/db/database.py` & `init_db.py` | SQLAlchemy engine, `get_db`, and CLI table + admin initializer |
| `backend/app/models/models.py` | `users`, `patients`, `model_versions`, `screenings` ORM tables |
| `backend/app/schemas/` | Pydantic request/response validation schemas |
| `backend/app/services/screening_service.py` | Upload validation, inference, Grad-CAM storage orchestration |
| `backend/app/services/pdf_report.py` | ReportLab PDF screening report builder |
| `backend/app/api/v1/` | REST endpoints (`auth`, `users`, `patients`, `screenings`, `reports`, `dashboard`, `models`) |
| `backend/app/main.py` | FastAPI app, CORS middleware, `/api/v1` router, `/health` |
| `frontend/src/api/client.js` | Axios client, JWT interceptor, API wrappers |
| `frontend/src/context/AuthContext.jsx` | Authentication context and localStorage session state |
| `frontend/src/components/` | `DisclaimerBanner`, `Layout`, `ProtectedImage` |
| `frontend/src/pages/` | `LoginPage`, `DashboardPage`, `PatientsPage`, `NewScreeningPage`, `ScreeningResultPage`, `HistoryPage`, `UsersPage` |
| `tests/` | Automated Pytest unit and end-to-end integration tests |
| `backend/Dockerfile`, `frontend/Dockerfile`, `frontend/nginx.conf`, `docker-compose.yml` | Containerized deployment setup for Backend, Frontend (Nginx), and MySQL 8.0 |
