from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from backend.app.core.security import get_current_user
from backend.app.db.database import get_db
from backend.app.models.models import Patient, Screening, User
from backend.app.schemas.screening import ScreeningDetailOut, ScreeningOut
from backend.app.services.screening_service import (
    DISCLAIMER_TEXT,
    GRADCAM_EXPLANATION,
    get_or_create_active_model_version,
    validate_and_run_screening,
)

router = APIRouter(prefix="/screenings", tags=["Retinal Screenings & Grad-CAM"])


def _to_detail_out(screening: Screening) -> ScreeningDetailOut:
    return ScreeningDetailOut(
        id=screening.id,
        patient_id=screening.patient_id,
        screened_by_user_id=screening.screened_by_user_id,
        model_version_id=screening.model_version_id,
        predicted_class=screening.predicted_class,
        predicted_label=screening.predicted_label,
        prob_class_0=screening.prob_class_0,
        prob_class_1=screening.prob_class_1,
        prob_class_2=screening.prob_class_2,
        prob_class_3=screening.prob_class_3,
        prob_class_4=screening.prob_class_4,
        confidence_score=screening.confidence_score,
        image_quality_status=screening.image_quality_status,
        screening_guidance=screening.screening_guidance,
        screened_at=screening.screened_at,
        patient_code=screening.patient.patient_code,
        patient_name=screening.patient.full_name,
        village_or_district=screening.patient.village_or_district,
        model_version_tag=screening.model_version.version_tag,
        original_image_url=f"/api/v1/screenings/{screening.id}/original",
        gradcam_image_url=f"/api/v1/screenings/{screening.id}/gradcam",
        gradcam_explanation=GRADCAM_EXPLANATION,
        disclaimer=DISCLAIMER_TEXT,
    )


@router.post("", response_model=ScreeningDetailOut, status_code=status.HTTP_201_CREATED)
async def create_screening(
    patient_id: int = Form(...),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ScreeningDetailOut:
    patient = db.get(Patient, patient_id)
    if patient is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient not found.")

    image_bytes = await file.read()
    result = validate_and_run_screening(file.filename or "", image_bytes)
    model_version = get_or_create_active_model_version(db)
    probs = result["probabilities"]

    screening = Screening(
        patient_id=patient.id,
        screened_by_user_id=current_user.id,
        model_version_id=model_version.id,
        original_image_path=result["original_image_path"],
        gradcam_image_path=result["gradcam_image_path"],
        predicted_class=result["predicted_class"],
        predicted_label=result["predicted_label"],
        prob_class_0=probs[0],
        prob_class_1=probs[1],
        prob_class_2=probs[2],
        prob_class_3=probs[3],
        prob_class_4=probs[4],
        confidence_score=result["confidence_score"],
        image_quality_status=result["image_quality_status"],
        screening_guidance=result["screening_guidance"],
    )
    db.add(screening)
    db.commit()
    db.refresh(screening)

    screening = db.scalar(
        select(Screening)
        .options(selectinload(Screening.patient), selectinload(Screening.model_version))
        .where(Screening.id == screening.id)
    )
    return _to_detail_out(screening)


@router.get("", response_model=list[ScreeningDetailOut])
def list_screenings(
    patient_id: int | None = Query(default=None),
    predicted_class: int | None = Query(default=None, ge=0, le=4),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> list[ScreeningDetailOut]:
    stmt = (
        select(Screening)
        .options(selectinload(Screening.patient), selectinload(Screening.model_version))
        .order_by(Screening.screened_at.desc())
    )
    if patient_id is not None:
        stmt = stmt.where(Screening.patient_id == patient_id)
    if predicted_class is not None:
        stmt = stmt.where(Screening.predicted_class == predicted_class)

    rows = db.scalars(stmt.offset(offset).limit(limit)).all()
    return [_to_detail_out(row) for row in rows]


@router.get("/{screening_id}", response_model=ScreeningDetailOut)
def get_screening(
    screening_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> ScreeningDetailOut:
    screening = db.scalar(
        select(Screening)
        .options(selectinload(Screening.patient), selectinload(Screening.model_version))
        .where(Screening.id == screening_id)
    )
    if screening is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Screening record not found.")
    return _to_detail_out(screening)


def _serve_image_file(file_path_str: str) -> FileResponse:
    path = Path(file_path_str)
    if not path.exists():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Stored image file not found.")
    return FileResponse(path, media_type="image/png")


@router.get("/{screening_id}/original")
def get_original_image(
    screening_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> FileResponse:
    screening = db.get(Screening, screening_id)
    if screening is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Screening record not found.")
    return _serve_image_file(screening.original_image_path)


@router.get("/{screening_id}/gradcam")
def get_gradcam_image(
    screening_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> FileResponse:
    screening = db.get(Screening, screening_id)
    if screening is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Screening record not found.")
    return _serve_image_file(screening.gradcam_image_path)
