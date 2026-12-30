# API Documentation

Base URL: `/api/v1` (Interactive Swagger UI available at `/docs`).

## Health
- `GET /` — Root welcome & links
- `GET /api/v1/health` — Server status, `model_weights_present`, and disclaimer

## Authentication (`/api/v1/auth`)
- `POST /api/v1/auth/login` — OAuth2 form (`username` = email, `password`) → returns JWT `access_token`
- `POST /api/v1/auth/logout` — Authenticated logout confirmation
- `GET /api/v1/auth/me` — Current user profile

## User Management (`/api/v1/users`, Admin Only)
- `GET /api/v1/users` — List users
- `POST /api/v1/users` — Create `admin` or `health_worker`
- `PATCH /api/v1/users/{user_id}` — Update role or active status

## Synthetic Patients (`/api/v1/patients`, Authenticated)
- `POST /api/v1/patients` — Create sample patient (auto-generates `DR-SMP-xxxx` if omitted)
- `GET /api/v1/patients?search=` — List/search by code, name, or location
- `GET /api/v1/patients/{patient_id}` — Patient details + screening history
- `PUT /api/v1/patients/{patient_id}` — Update synthetic patient fields

## Screenings & Grad-CAM (`/api/v1/screenings`, Authenticated)
- `POST /api/v1/screenings` — `multipart/form-data` (`patient_id`, `file`) → validates image & quality, runs AI prediction + Grad-CAM, stores record
- `GET /api/v1/screenings` — Filterable screening history (`patient_id`, `predicted_class`)
- `GET /api/v1/screenings/{screening_id}` — Full result + probabilities + guidance + disclaimer
- `GET /api/v1/screenings/{screening_id}/original` — Protected original image PNG
- `GET /api/v1/screenings/{screening_id}/gradcam` — Protected Grad-CAM overlay PNG

## Dashboard, Reports & Models
- `GET /api/v1/dashboard/summary` — Total patients, total screenings, 5-class distribution, recent screenings
- `GET /api/v1/reports/{screening_id}/pdf` — Downloadable ReportLab PDF screening report
- `GET /api/v1/models` *(Admin Only)* — Registered model versions and recorded metrics
