from datetime import datetime, timezone

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.db.database import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str] = mapped_column(String(180), unique=True, index=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(32), default="health_worker", nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    screenings: Mapped[list["Screening"]] = relationship(back_populates="screened_by_user")


class Patient(Base):
    """Synthetic/sample patient record (no real PII)."""

    __tablename__ = "patients"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    patient_code: Mapped[str] = mapped_column(String(40), unique=True, index=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    age: Mapped[int] = mapped_column(Integer, nullable=False)
    sex: Mapped[str] = mapped_column(String(20), default="unknown", nullable=False)
    village_or_district: Mapped[str] = mapped_column(String(150), nullable=False)
    diabetes_duration_years: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )

    screenings: Mapped[list["Screening"]] = relationship(
        back_populates="patient", order_by="Screening.screened_at.desc()"
    )


class ModelVersion(Base):
    __tablename__ = "model_versions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    version_tag: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    architecture: Mapped[str] = mapped_column(String(64), nullable=False)
    dataset_name: Mapped[str] = mapped_column(String(120), nullable=False)
    weights_path: Mapped[str] = mapped_column(String(255), nullable=False)
    metrics_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    trained_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    screenings: Mapped[list["Screening"]] = relationship(back_populates="model_version")


class Screening(Base):
    __tablename__ = "screenings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    patient_id: Mapped[int] = mapped_column(ForeignKey("patients.id"), index=True, nullable=False)
    screened_by_user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True, nullable=False)
    model_version_id: Mapped[int] = mapped_column(ForeignKey("model_versions.id"), nullable=False)

    original_image_path: Mapped[str] = mapped_column(String(255), nullable=False)
    gradcam_image_path: Mapped[str] = mapped_column(String(255), nullable=False)

    predicted_class: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    predicted_label: Mapped[str] = mapped_column(String(64), nullable=False)
    prob_class_0: Mapped[float] = mapped_column(Float, nullable=False)
    prob_class_1: Mapped[float] = mapped_column(Float, nullable=False)
    prob_class_2: Mapped[float] = mapped_column(Float, nullable=False)
    prob_class_3: Mapped[float] = mapped_column(Float, nullable=False)
    prob_class_4: Mapped[float] = mapped_column(Float, nullable=False)
    confidence_score: Mapped[float] = mapped_column(Float, nullable=False)

    image_quality_status: Mapped[str] = mapped_column(String(20), nullable=False)
    screening_guidance: Mapped[str] = mapped_column(Text, nullable=False)
    report_pdf_path: Mapped[str | None] = mapped_column(String(255), nullable=True)
    screened_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, index=True, nullable=False)

    patient: Mapped["Patient"] = relationship(back_populates="screenings")
    screened_by_user: Mapped["User"] = relationship(back_populates="screenings")
    model_version: Mapped["ModelVersion"] = relationship(back_populates="screenings")
