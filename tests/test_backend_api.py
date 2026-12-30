from pathlib import Path

import cv2
import numpy as np
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from ai_model.training.models import build_baseline_cnn
from backend.app.core.config import settings
from backend.app.core.security import hash_password
from backend.app.db.database import Base, get_db
from backend.app.main import app
from backend.app.models.models import User
from backend.app.services.screening_service import model_manager


def _make_retinal_png_bytes() -> bytes:
    img = np.zeros((280, 280, 3), dtype=np.uint8)
    cv2.circle(img, (140, 140), 100, (45, 95, 190), -1)
    cv2.circle(img, (115, 135), 14, (190, 225, 245), -1)
    cv2.line(img, (90, 120), (195, 165), (20, 30, 120), 2)
    ok, buf = cv2.imencode(".png", img)
    assert ok
    return buf.tobytes()


@pytest.fixture()
def api_client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    # Isolated SQLite test DB so tests never touch local MySQL
    db_file = tmp_path / "test_dr.db"
    engine = create_engine(f"sqlite:///{db_file}", connect_args={"check_same_thread": False})
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    # Save a lightweight untrained Keras model to tmp_path for end-to-end inference testing
    test_model_path = tmp_path / "baseline_cnn_dr_v1.keras"
    model = build_baseline_cnn()
    model.save(test_model_path)

    monkeypatch.setattr(settings, "STORAGE_DIR", str(tmp_path / "storage"))
    monkeypatch.setattr(settings, "MODEL_PATH", str(test_model_path))
    monkeypatch.setattr(settings, "MODEL_VERSION_TAG", "baseline_cnn_test_v1")
    model_manager.clear_cache()

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    with TestingSessionLocal() as db:
        db.add(
            User(
                full_name="Test Admin",
                email="admin@test.local",
                password_hash=hash_password("AdminPass123"),
                role="admin",
                is_active=True,
            )
        )
        db.add(
            User(
                full_name="Rural Health Worker",
                email="worker@test.local",
                password_hash=hash_password("WorkerPass123"),
                role="health_worker",
                is_active=True,
            )
        )
        db.commit()

    yield TestClient(app)

    app.dependency_overrides.clear()
    model_manager.clear_cache()


def _login_headers(client: TestClient, email: str, password: str) -> dict[str, str]:
    res = client.post("/api/v1/auth/login", data={"username": email, "password": password})
    assert res.status_code == 200
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_auth_and_rbac_enforcement(api_client: TestClient):
    # Wrong password rejected
    bad = api_client.post(
        "/api/v1/auth/login",
        data={"username": "admin@test.local", "password": "wrong"},
    )
    assert bad.status_code == 401

    worker_headers = _login_headers(api_client, "worker@test.local", "WorkerPass123")
    admin_headers = _login_headers(api_client, "admin@test.local", "AdminPass123")

    # Worker can view /me, cannot list/create users (RBAC 403)
    assert api_client.get("/api/v1/auth/me", headers=worker_headers).status_code == 200
    assert api_client.get("/api/v1/users", headers=worker_headers).status_code == 403

    # Admin can list users
    users_res = api_client.get("/api/v1/users", headers=admin_headers)
    assert users_res.status_code == 200
    assert len(users_res.json()) == 2


def test_patient_screening_gradcam_dashboard_and_pdf_flow(api_client: TestClient):
    headers = _login_headers(api_client, "worker@test.local", "WorkerPass123")

    # 1. Create synthetic patient
    p_res = api_client.post(
        "/api/v1/patients",
        headers=headers,
        json={
            "full_name": "Sample Patient One",
            "age": 54,
            "sex": "female",
            "village_or_district": "Sample Block A",
            "diabetes_duration_years": 8,
        },
    )
    assert p_res.status_code == 201
    patient = p_res.json()
    assert patient["patient_code"].startswith("DR-SMP-")

    # 2. Search patient
    search_res = api_client.get("/api/v1/patients?search=Sample", headers=headers)
    assert search_res.status_code == 200
    assert len(search_res.json()) == 1

    # 3. Reject unsupported file extension & corrupted image
    bad_ext = api_client.post(
        "/api/v1/screenings",
        headers=headers,
        data={"patient_id": str(patient["id"])},
        files={"file": ("notes.txt", b"hello", "text/plain")},
    )
    assert bad_ext.status_code == 400

    bad_bytes = api_client.post(
        "/api/v1/screenings",
        headers=headers,
        data={"patient_id": str(patient["id"])},
        files={"file": ("corrupt.png", b"not-a-png", "image/png")},
    )
    assert bad_bytes.status_code == 400

    # 4. Reject pitch-black blank frame via quality check
    dark_img = np.zeros((240, 240, 3), dtype=np.uint8)
    _, dark_buf = cv2.imencode(".png", dark_img)
    dark_res = api_client.post(
        "/api/v1/screenings",
        headers=headers,
        data={"patient_id": str(patient["id"])},
        files={"file": ("dark.png", dark_buf.tobytes(), "image/png")},
    )
    assert dark_res.status_code == 422

    # 5. Valid synthetic retinal image -> inference + Grad-CAM + DB persistence
    png_bytes = _make_retinal_png_bytes()
    scr_res = api_client.post(
        "/api/v1/screenings",
        headers=headers,
        data={"patient_id": str(patient["id"])},
        files={"file": ("retina.png", png_bytes, "image/png")},
    )
    assert scr_res.status_code == 201
    scr = scr_res.json()
    assert 0 <= scr["predicted_class"] <= 4
    prob_sum = (
        scr["prob_class_0"]
        + scr["prob_class_1"]
        + scr["prob_class_2"]
        + scr["prob_class_3"]
        + scr["prob_class_4"]
    )
    assert np.isclose(prob_sum, 1.0, atol=1e-3)
    assert "academic screening prototype" in scr["disclaimer"].lower()

    # 6. Authenticated original & Grad-CAM image endpoints
    assert api_client.get(scr["original_image_url"]).status_code == 401
    assert api_client.get(scr["original_image_url"], headers=headers).status_code == 200
    assert api_client.get(scr["gradcam_image_url"], headers=headers).status_code == 200

    # 7. Dashboard summary reflects counts
    dash_res = api_client.get("/api/v1/dashboard/summary", headers=headers)
    assert dash_res.status_code == 200
    dash = dash_res.json()
    assert dash["total_patients"] == 1
    assert dash["total_screenings"] == 1
    assert len(dash["class_distribution"]) == 5

    # 8. Downloadable PDF report
    pdf_res = api_client.get(f"/api/v1/reports/{scr['id']}/pdf", headers=headers)
    assert pdf_res.status_code == 200
    assert pdf_res.headers["content-type"] == "application/pdf"
    assert pdf_res.content.startswith(b"%PDF")
