from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from backend.app.core.security import get_current_user
from backend.app.db.database import get_db
from backend.app.models.models import Screening, User
from backend.app.services.pdf_report import generate_screening_pdf

router = APIRouter(prefix="/reports", tags=["PDF Reports"])


@router.get("/{screening_id}/pdf")
def download_screening_pdf(
    screening_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> FileResponse:
    screening = db.scalar(
        select(Screening)
        .options(selectinload(Screening.patient), selectinload(Screening.model_version))
        .where(Screening.id == screening_id)
    )
    if screening is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Screening record not found.")

    pdf_path = generate_screening_pdf(screening)
    screening.report_pdf_path = str(pdf_path)
    db.commit()

    return FileResponse(
        path=pdf_path,
        media_type="application/pdf",
        filename=f"{screening.patient.patient_code}_screening_{screening.id}.pdf",
    )
