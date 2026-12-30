# Debugging Guide

Common issues and how to diagnose them quickly:

## 1. MySQL `(1045, "Access denied for user 'root'@'localhost' (using password: NO)")`
- **Cause:** `.env` is missing, or `DB_PASSWORD=` inside `.env` is empty/unsaved.
- **Fix:** Copy `.env.example` to `.env`, set `DB_PASSWORD=<your_password>`, save (`Ctrl+S`), and verify database exists: `CREATE DATABASE IF NOT EXISTS dr_screening_db;`.

## 2. `503 Service Unavailable`: Trained AI model weights not found
- **Cause:** No `.keras` file exists at `MODEL_PATH` (`./ai_model/saved_models/efficientnetb0_dr_v1.keras`).
- **Fix:** Train the model on Kaggle GPU using [`ai_model/notebooks/README_KAGGLE_COLAB.md`](../ai_model/notebooks/README_KAGGLE_COLAB.md) and place the `.keras` file in `ai_model/saved_models/`.

## 3. `422 Unprocessable Content`: Image failed quality checks
- **Cause:** Uploaded image is smaller than `64×64`, completely blank/dark, overexposed, or severely blurry (`blur_score < 15`).
- **Fix:** Upload a clear retinal fundus image (`.jpg`, `.jpeg`, or `.png`).

## 4. `401 Unauthorized` on `/original` or `/gradcam` images in Browser
- **Cause:** Plain `<img>` tags do not send `Authorization: Bearer <token>`.
- **Fix:** Always render protected images using [`ProtectedImage.jsx`](../frontend/src/components/ProtectedImage.jsx), which fetches blobs via Axios with the JWT header.

## 5. CORS Blocked in Browser Console
- **Cause:** Frontend URL does not match `CORS_ORIGINS` in `.env` (e.g., `http://localhost:5173` vs `http://127.0.0.1:5173`).
- **Fix:** Add both origins comma-separated in `.env`: `CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173`.
