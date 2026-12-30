# Database Design (MySQL)

Database Name: `dr_screening_db`

## Planned Tables

### 1. `users`
- `id` (INT, PK, Auto Increment)
- `full_name` (VARCHAR)
- `email` (VARCHAR, UNIQUE)
- `password_hash` (VARCHAR)
- `role` (ENUM: `admin`, `health_worker`)
- `is_active` (BOOLEAN)
- `created_at` (DATETIME)

### 2. `patients` *(Synthetic/Sample Data Only)*
- `id` (INT, PK, Auto Increment)
- `patient_code` (VARCHAR, UNIQUE, e.g., `DR-SMP-0001`)
- `full_name` (VARCHAR — synthetic)
- `age` (INT)
- `sex` (ENUM: `male`, `female`, `other`, `unknown`)
- `village_or_district` (VARCHAR — synthetic)
- `diabetes_duration_years` (INT)
- `notes` (TEXT)
- `created_at`, `updated_at` (DATETIME)

### 3. `model_versions`
- `id` (INT, PK, Auto Increment)
- `version_tag` (VARCHAR, UNIQUE, e.g., `efficientnetb0_v1`)
- `architecture` (VARCHAR)
- `dataset_name` (VARCHAR)
- `weights_path` (VARCHAR)
- `metrics_json` (JSON — actual recorded evaluation metrics)
- `is_active` (BOOLEAN)
- `trained_at` (DATETIME)

### 4. `screenings`
- `id` (INT, PK, Auto Increment)
- `patient_id` (INT, FK -> `patients.id`)
- `screened_by_user_id` (INT, FK -> `users.id`)
- `model_version_id` (INT, FK -> `model_versions.id`)
- `original_image_path` (VARCHAR)
- `gradcam_image_path` (VARCHAR)
- `predicted_class` (TINYINT, 0–4)
- `predicted_label` (VARCHAR)
- `prob_class_0` .. `prob_class_4` (FLOAT)
- `confidence_score` (FLOAT)
- `image_quality_status` (VARCHAR: `pass`, `warning`, `fail`)
- `screening_guidance` (TEXT)
- `report_pdf_path` (VARCHAR, nullable)
- `screened_at` (DATETIME)

*Status: Schema implemented in [`backend/app/models/models.py`](../backend/app/models/models.py) and tested via SQLAlchemy ORM; MySQL table creation runs via `python -m backend.app.db.init_db`.*
