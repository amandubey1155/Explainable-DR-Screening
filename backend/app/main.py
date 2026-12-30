from fastapi import APIRouter, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.app.api.v1 import auth, dashboard, models, patients, reports, screenings, users
from backend.app.core.config import settings
from backend.app.services.screening_service import DISCLAIMER_TEXT, model_manager

app = FastAPI(
    title=settings.APP_NAME,
    version="0.2.0",
    description=(
        "Academic Diabetic Retinopathy screening prototype using CNN transfer learning "
        "and Grad-CAM. Not for clinical diagnosis."
    ),
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

api_v1 = APIRouter(prefix="/api/v1")
api_v1.include_router(auth.router)
api_v1.include_router(users.router)
api_v1.include_router(patients.router)
api_v1.include_router(screenings.router)
api_v1.include_router(reports.router)
api_v1.include_router(dashboard.router)
api_v1.include_router(models.router)


@app.get("/")
def root() -> dict:
    """Friendly root response pointing to interactive docs and health check."""
    return {
        "app": settings.APP_NAME,
        "docs_url": "/docs",
        "health_url": "/api/v1/health",
        "disclaimer": DISCLAIMER_TEXT,
    }


@api_v1.get("/health", tags=["Health"])
def health_check() -> dict:
    """Verify that the FastAPI server is running and report AI model availability."""
    return {
        "status": "ok",
        "app": settings.APP_NAME,
        "environment": settings.APP_ENV,
        "model_weights_present": model_manager.is_model_available(),
        "model_path": settings.MODEL_PATH,
        "disclaimer": DISCLAIMER_TEXT,
    }


app.include_router(api_v1)
