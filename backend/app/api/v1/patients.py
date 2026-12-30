from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from backend.app.core.security import get_current_user
from backend.app.db.database import get_db
from backend.app.models.models import Patient, User
from backend.app.schemas.patient import PatientCreate, PatientDetailOut, PatientOut, PatientUpdate

router = APIRouter(prefix="/patients", tags=["Patient Management (Synthetic)"])


def _generate_sample_code(db: Session) -> str:
    max_id = db.scalar(select(func.max(Patient.id))) or 0
    return f"DR-SMP-{max_id + 1:04d}"


@router.post("", response_model=PatientOut, status_code=status.HTTP_201_CREATED)
def create_patient(
    payload: PatientCreate,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> PatientOut:
    code = (payload.patient_code or _generate_sample_code(db)).strip().upper()
    existing = db.scalar(select(Patient).where(Patient.patient_code == code))
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Patient code '{code}' already exists.",
        )

    patient = Patient(
        patient_code=code,
        full_name=payload.full_name.strip(),
        age=payload.age,
        sex=payload.sex,
        village_or_district=payload.village_or_district.strip(),
        diabetes_duration_years=payload.diabetes_duration_years,
        notes=payload.notes.strip() if payload.notes else None,
    )
    db.add(patient)
    db.commit()
    db.refresh(patient)
    return PatientOut.model_validate(patient)


@router.get("", response_model=list[PatientOut])
def list_patients(
    search: str | None = Query(default=None, max_length=120),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> list[PatientOut]:
    stmt = select(Patient).order_by(Patient.created_at.desc())
    if search and search.strip():
        pattern = f"%{search.strip()}%"
        stmt = stmt.where(
            or_(
                Patient.patient_code.ilike(pattern),
                Patient.full_name.ilike(pattern),
                Patient.village_or_district.ilike(pattern),
            )
        )
    patients = db.scalars(stmt.offset(offset).limit(limit)).all()
    return [PatientOut.model_validate(p) for p in patients]


@router.get("/{patient_id}", response_model=PatientDetailOut)
def get_patient(
    patient_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> PatientDetailOut:
    patient = db.scalar(
        select(Patient)
        .options(selectinload(Patient.screenings))
        .where(Patient.id == patient_id)
    )
    if patient is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient not found.")
    return PatientDetailOut.model_validate(patient)


@router.put("/{patient_id}", response_model=PatientOut)
def update_patient(
    patient_id: int,
    payload: PatientUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> PatientOut:
    patient = db.get(Patient, patient_id)
    if patient is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient not found.")

    update_data = payload.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        if isinstance(value, str):
            value = value.strip()
        setattr(patient, field, value)

    db.commit()
    db.refresh(patient)
    return PatientOut.model_validate(patient)
