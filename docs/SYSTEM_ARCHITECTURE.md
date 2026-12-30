# System Architecture

## High-Level Components
1. **Frontend (`frontend/`):** React.js + Tailwind CSS + Axios + Chart.js. Runs in the browser; communicates strictly over REST APIs.
2. **Backend (`backend/`):** FastAPI + Uvicorn + Pydantic + SQLAlchemy. Handles authentication, validation, MySQL CRUD, AI inference orchestration, and PDF generation.
3. **AI/ML Pipeline (`ai_model/`):** Offline training & evaluation (TensorFlow/Keras, OpenCV, Scikit-learn, Grad-CAM). Saves versioned `.keras` models for FastAPI to load at startup.
4. **Database (MySQL):** Stores structured relational metadata (`users`, `patients`, `model_versions`, `screenings`).
5. **File Storage (`storage/`):** Stores uploaded original retinal images, Grad-CAM overlays, and generated PDF reports.

## Key Architectural Principles
- **Offline Training vs. Online Inference:** Training happens separately in `ai_model/` (Phase 3); the FastAPI server loads saved weights for fast single-image predictions.
- **No Raw Image Blobs in MySQL:** Only file paths are stored in SQL tables to keep the database fast and backups small.
- **Authenticated Media Access:** Stored images are served via protected FastAPI routes, not an open public directory.

*Status: Architecture approved in Phase 1; implementation begins in Phases 3–5.*
