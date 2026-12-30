# Installation Guide

This guide documents the exact setup steps verified for Phase 2 on Windows.

## 1. Prerequisites
- **Python 3.13 (64-bit)** (used for TensorFlow + FastAPI compatibility)
- **Node.js (v24.x) & npm**
- **MySQL Server 8.0**
- **Git**

## 2. Backend & AI Virtual Environment
```powershell
cd "C:\Users\Aman Dubey\OneDrive\Desktop\Project\Explainable-DR-Screening"
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r backend\requirements.txt -r ai_model\requirements.txt
```

## 3. Environment Variables
Copy `.env.example` to `.env` and fill in your local `DB_PASSWORD` and a strong `JWT_SECRET_KEY`. Never commit `.env` to Git.

## 4. Frontend Dependencies
```powershell
cd frontend
npm install
```

## 5. Verification Commands
- Run backend tests: `pytest`
- Start FastAPI dev server: `uvicorn backend.app.main:app --reload`
- Start React dev server: `npm run dev` (inside `frontend/`)
