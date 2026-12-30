# Complete Data Flow

## End-to-End Screening Flow (Target Design)
1. **Login:** Health worker submits email and password -> `POST /api/v1/auth/login` -> FastAPI verifies bcrypt hash against MySQL `users` table -> returns signed JWT token.
2. **Patient Selection:** Worker creates or searches a synthetic patient (`DR-SMP-xxxx`) via `/api/v1/patients`.
3. **Image Upload:** Worker uploads retinal fundus image -> `POST /api/v1/screenings` (with `patient_id` and image file).
4. **Validation & Storage:** Backend checks JWT, file extension/MIME type, file size, corruption check (OpenCV/PIL), and basic quality metrics -> saves original image to `storage/originals/`.
5. **Preprocessing & Inference:** Shared preprocessing converts to RGB, crops/resizes, and normalizes -> EfficientNetB0 predicts probabilities `[p0, p1, p2, p3, p4]`.
6. **Explainability:** Grad-CAM computes feature map gradients for the predicted class -> overlays heatmap on original image -> saves to `storage/gradcam/`.
7. **Persistence:** Backend writes screening record (paths, predicted class, probabilities, `model_version_id`, disclaimer/guidance) to MySQL `screenings`.
8. **Display & PDF Report:** React displays Original + Grad-CAM side by side with probability chart. Clicking Download PDF calls `GET /api/v1/reports/{screening_id}/pdf` to stream a ReportLab PDF.

*Status: Planned workflow (to be implemented across Phases 3–5).*
