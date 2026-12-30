# Requirements

## Functional Requirements (Planned)
1. **Authentication & Users:** Login, logout, bcrypt password hashing, JWT tokens, role-based access (`admin`, `health_worker`).
2. **Patient Management:** Create, view, search, and update synthetic/sample patient records; view screening history.
3. **Retinal Image Upload:** Validate file type, size, readability, and basic image quality; store safely outside DB.
4. **Preprocessing:** Crop borders, RGB conversion, resize, normalize, training-only augmentation.
5. **AI/ML Prediction:** 5-class DR screening (`0`–`4`) using EfficientNetB0 transfer learning (plus ResNet50 comparison).
6. **Explainable AI:** Grad-CAM heatmap generation and side-by-side display with non-diagnostic explanation.
7. **Screening Results & Dashboard:** Probabilities, guidance, disclaimer, summary totals, charts, recent screenings.
8. **PDF Report Generation:** Downloadable report with sample ID, date, prediction, probabilities, original & Grad-CAM images, and disclaimer.

## Software Requirements
- Windows 10/11 (or Linux/macOS)
- Python 3.13 (64-bit) with virtual environment
- Node.js 24.x & npm 12.x
- MySQL Server 8.0
- Git, VS Code, Postman, Docker Desktop (Phase 7)

## Hardware Requirements
- Development & CPU inference: 8–16 GB RAM, modern multi-core CPU
- Local GPU acceleration note: User machine has NVIDIA GeForce RTX 3050 6GB Laptop GPU (note: TensorFlow >= 2.11 requires WSL2 or Google Colab/Kaggle for GPU training on Windows).
