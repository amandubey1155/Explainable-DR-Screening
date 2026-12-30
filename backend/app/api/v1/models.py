from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.core.security import require_admin
from backend.app.db.database import get_db
from backend.app.models.models import ModelVersion, User
from backend.app.schemas.screening import ModelVersionOut

router = APIRouter(prefix="/models", tags=["Model Versions"])


@router.get("", response_model=list[ModelVersionOut])
def list_models(
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
) -> list[ModelVersionOut]:
    rows = db.scalars(select(ModelVersion).order_by(ModelVersion.trained_at.desc())).all()
    return [ModelVersionOut.model_validate(m) for m in rows]
