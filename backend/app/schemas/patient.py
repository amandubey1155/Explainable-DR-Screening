from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class PatientCreate(BaseModel):
    patient_code: str | None = Field(default=None, max_length=40, description="Optional synthetic ID e.g. DR-SMP-0001")
    full_name: str = Field(..., min_length=2, max_length=120, description="Synthetic/sample name only")
    age: int = Field(..., ge=1, le=120)
    sex: Literal["male", "female", "other", "unknown"] = "unknown"
    village_or_district: str = Field(..., min_length=2, max_length=150)
    diabetes_duration_years: int = Field(default=0, ge=0, le=90)
    notes: str | None = Field(default=None, max_length=1000)


class PatientUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=120)
    age: int | None = Field(default=None, ge=1, le=120)
    sex: Literal["male", "female", "other", "unknown"] | None = None
    village_or_district: str | None = Field(default=None, min_length=2, max_length=150)
    diabetes_duration_years: int | None = Field(default=None, ge=0, le=90)
    notes: str | None = Field(default=None, max_length=1000)


class ScreeningSummaryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    predicted_class: int
    predicted_label: str
    confidence_score: float
    image_quality_status: str
    screened_at: datetime


class PatientOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    patient_code: str
    full_name: str
    age: int
    sex: str
    village_or_district: str
    diabetes_duration_years: int
    notes: str | None
    created_at: datetime
    updated_at: datetime


class PatientDetailOut(PatientOut):
    screenings: list[ScreeningSummaryOut] = []
