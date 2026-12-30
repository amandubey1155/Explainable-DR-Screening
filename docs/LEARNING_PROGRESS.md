# Learning Progress

## Completed Milestones
- **Phase 1:** Project Understanding, Architecture, Data Flow, Schema & Roadmap.
- **Phase 2:** Environment Setup (`.venv`, FastAPI, React + Vite + Tailwind, Git, MySQL port verified).
- **Phase 3:** Leakage-free `dHash` + `StratifiedGroupKFold` splitter, shared preprocessing & quality checks, Baseline CNN, EfficientNetB0 & ResNet50 transfer learning, full imbalanced metrics, and Grad-CAM explainability.
- **Phase 4:** FastAPI + MySQL ORM + salted bcrypt/JWT + RBAC + synthetic patient CRUD + upload/inference/Grad-CAM + ReportLab PDF.
- **Phase 5:** React + Tailwind + Axios + Chart.js UI + blob-based `ProtectedImage` + side-by-side Grad-CAM view.
- **Phase 6:** Comprehensive unit + end-to-end integration tests (`15 passed`), live Uvicorn CORS check, and React production build check.
- **Phase 7:** Dockerfiles, Nginx SPA config, `docker-compose.yml`, and complete 27-document knowledge base including Viva & Interview Q&A.

## Remaining User Actions for Live Demo
1. Run `ai_model/notebooks/README_KAGGLE_COLAB.md` on Kaggle GPU to generate real APTOS 2019 `efficientnetb0_dr_v1.keras` weights and record actual experimental metrics in `docs/MODEL_EVALUATION.md`.
2. Ensure `.env` has your MySQL password and run `python -m backend.app.db.init_db`.
