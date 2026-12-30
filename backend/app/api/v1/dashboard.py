from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from backend.app.core.security import get_current_user
from backend.app.db.database import get_db
from backend.app.models.models import Patient, Screening, User
from backend.app.schemas.screening import ClassCountOut, DashboardSummaryOut, RecentScreeningItem
from backend.app.services.screening_service import DISCLAIMER_TEXT, DR_CLASS_LABELS

router = APIRouter(prefix="/dashboard", tags=["Healthcare Dashboard"])


@router.get("/summary", response_model=DashboardSummaryOut)
def get_dashboard_summary(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> DashboardSummaryOut:
    total_patients = db.scalar(select(func.count(Patient.id))) or 0
    total_screenings = db.scalar(select(func.count(Screening.id))) or 0

    grouped = db.execute(
        select(Screening.predicted_class, func.count(Screening.id)).group_by(Screening.predicted_class)
    ).all()
    counts_map = {cls_id: cnt for cls_id, cnt in grouped}

    class_distribution = [
        ClassCountOut(
            class_id=cls_id,
            label=DR_CLASS_LABELS[cls_id],
            count=int(counts_map.get(cls_id, 0)),
        )
        for cls_id in range(5)
    ]

    recent_rows = db.scalars(
        select(Screening)
        .options(selectinload(Screening.patient))
        .order_by(Screening.screened_at.desc())
        .limit(8)
    ).all()

    recent_items = [
        RecentScreeningItem(
            id=row.id,
            patient_id=row.patient_id,
            patient_code=row.patient.patient_code,
            patient_name=row.patient.full_name,
            predicted_class=row.predicted_class,
            predicted_label=row.predicted_label,
            confidence_score=row.confidence_score,
            screened_at=row.screened_at,
        )
        for row in recent_rows
    ]

    return DashboardSummaryOut(
        total_patients=int(total_patients),
        total_screenings=int(total_screenings),
        class_distribution=class_distribution,
        recent_screenings=recent_items,
        disclaimer=DISCLAIMER_TEXT,
    )
