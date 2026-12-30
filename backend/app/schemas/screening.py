from datetime import datetime

from pydantic import BaseModel, ConfigDict


class ScreeningOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    patient_id: int
    screened_by_user_id: int
    model_version_id: int
    predicted_class: int
    predicted_label: str
    prob_class_0: float
    prob_class_1: float
    prob_class_2: float
    prob_class_3: float
    prob_class_4: float
    confidence_score: float
    image_quality_status: str
    screening_guidance: str
    screened_at: datetime


class ScreeningDetailOut(ScreeningOut):
    patient_code: str
    patient_name: str
    village_or_district: str
    model_version_tag: str
    original_image_url: str
    gradcam_image_url: str
    gradcam_explanation: str
    disclaimer: str


class ClassCountOut(BaseModel):
    class_id: int
    label: str
    count: int


class RecentScreeningItem(BaseModel):
    id: int
    patient_id: int
    patient_code: str
    patient_name: str
    predicted_class: int
    predicted_label: str
    confidence_score: float
    screened_at: datetime


class DashboardSummaryOut(BaseModel):
    total_patients: int
    total_screenings: int
    class_distribution: list[ClassCountOut]
    recent_screenings: list[RecentScreeningItem]
    disclaimer: str


class ModelVersionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    version_tag: str
    architecture: str
    dataset_name: str
    weights_path: str
    metrics_json: dict | None
    is_active: bool
    trained_at: datetime
