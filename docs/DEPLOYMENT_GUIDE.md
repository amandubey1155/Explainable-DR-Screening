# Deployment Guide

## 1. Environment Variables
Before deploying locally or via Docker, configure `.env` from `.env.example` (never commit `.env` to Git):
- `JWT_SECRET_KEY`: 64-character random hex secret
- `DB_PASSWORD`: MySQL password
- `DB_HOST`: `127.0.0.1` locally, or `db` inside Docker Compose
- `MODEL_PATH`: `./ai_model/saved_models/efficientnetb0_dr_v1.keras`
- `CORS_ORIGINS`: Allowed frontend origin(s), e.g., `http://localhost:5173`

## 2. Docker Compose Setup (Once Docker Desktop Is Installed)
`docker-compose.yml` orchestrates three containers:
1. **`db` (`mysql:8.0`):** Database with persistent `mysql_data` volume and `mysqladmin ping` healthcheck.
2. **`backend` (`backend/Dockerfile`):** Python 3.13 + FastAPI + TensorFlow inference server on port `8000`. Mounts `./storage` and `./ai_model/saved_models` so uploads and trained `.keras` weights persist outside the container.
3. **`frontend` (`frontend/Dockerfile`):** Multi-stage Node build → lightweight Nginx serving React SPA with `try_files $uri $uri/ /index.html` on port `5173`.

Commands:
```powershell
docker compose up --build -d
docker compose exec backend python -m backend.app.db.init_db
```
*(Note: Docker Desktop was not installed on the development machine during initial setup, so Dockerfiles were authored following standard practices and should be built/verified once Docker Desktop is installed.)*

## 3. Cloud Deployment Options (Basic Overview)
- **Frontend:** Vercel, Netlify, or Cloudflare Pages (static React build with `VITE_API_BASE_URL` pointing to backend HTTPS URL).
- **Backend + AI Inference:** Render, Railway, AWS EC2, or Azure App Service (containerized FastAPI with at least 2 GB RAM for TensorFlow).
- **Database & Media:** Managed MySQL (AWS RDS / Aiven / Railway MySQL) and Object Storage (AWS S3 / Cloudflare R2) instead of local `./storage`.
- **Production Hardening Checklist:** Enable HTTPS, set `DEBUG=false`, restrict `CORS_ORIGINS` to your production domain, and rotate `JWT_SECRET_KEY`.
