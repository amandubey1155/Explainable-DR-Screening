# Explainable AI for Diabetic Retinopathy Screening in Rural India

> **Academic Prototype Disclaimer:** This application is a B.Tech major project prototype built for educational and screening-workflow demonstration purposes only. It is **not** a clinically validated medical device and must **not** be used for medical diagnosis.

## Project Status

- [x] Phase 1: Project Understanding, Architecture & Planning
- [x] Phase 2: Environment Setup
- [x] Phase 3: Dataset & AI/ML Development *(pipeline, evaluation & Grad-CAM verified; run `ai_model/notebooks/README_KAGGLE_COLAB.md` on Kaggle GPU for APTOS 2019 weights)*
- [x] Phase 4: Backend Development (FastAPI + MySQL)
- [x] Phase 5: Frontend Development (React + Tailwind)
- [x] Phase 6: Integration & End-to-End Testing *(15 Pytest tests passing)*
- [x] Phase 7: Docker Deployment & Final Documentation

## Quick Start (Local Development)
1. Configure MySQL and `.env` (copy `.env.example` → `.env`, set `DB_PASSWORD` and `JWT_SECRET_KEY`, create `dr_screening_db`).
2. Initialize tables & first admin user:
   ```powershell
   .\.venv\Scripts\python.exe -m backend.app.db.init_db
   ```
3. Start FastAPI backend:
   ```powershell
   .\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --reload
   ```
4. Start React frontend (second terminal):
   ```powershell
   cd frontend
   npm run dev
   ```
5. Run automated tests:
   ```powershell
   .\.venv\Scripts\python.exe -m pytest -v
   ```

## Demonstration Workflow (For Project Review & Viva)
1. **Sign In** at `http://localhost:5173/login` using the admin or health worker account.
2. **Add Synthetic Patient** (`DR-SMP-xxxx`) on the **Patients** page (never enter real patient PII).
3. **Upload Retinal Fundus Image** on **New Screening** (demonstrate quality check rejection on a dark/blank image, then upload a valid retinal image).
4. **Explain Screening Result:** Show predicted DR class (`0–4`), 5-class probabilities chart, **Original vs. Grad-CAM** side-by-side comparison, and explain Grad-CAM's limitations.
5. **Download PDF Report** and inspect the generated clinical-style prototype report with embedded images and disclaimer.
6. **Review Dashboard** totals, Chart.js distribution charts, and recent screenings.

## Documentation
All 27 architecture, ML, API, security, debugging, deployment, and viva preparation guides live in [`docs/`](./docs).
