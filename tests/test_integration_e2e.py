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


def _make_retinal_png_bytes(size: int = 280, seed: int = 1) -> bytes:
    rng = np.random.default_rng(seed)
    img = np.zeros((size, size, 3), dtype=np.uint8)
    center = (size // 2, size // 2)
    cv2.circle(img, center, size // 3, (40, 90, 185), -1)
    cv2.circle(img, (center[0] - 20, center[1]), 14, (195, 225, 245), -1)
    cv2.line(img, (center[0] - 50, center[1] - 20), (center[0] + 60, center[1] + 25), (20, 35, 130), 2)
    noise = rng.integers(0, 8, size=img.shape, dtype=np.uint8)
    img = cv2.add(img, noise)
    ok, buf = cv2.imencode(".png", img)
    assert ok
    return buf.tobytes()


@pytest.fixture()
def e2e_client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    db_file = tmp_path / "e2e_dr.db"
    engine = create_engine(f"sqlite:///{db_file}", connect_args={"check_same_thread": False})
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    model_path = tmp_path / "baseline_cnn_dr_v1.keras"
    build_baseline_cnn().save(model_path)

    monkeypatch.setattr(settings, "STORAGE_DIR", str(tmp_path / "storage"))
    monkeypatch.setattr(settings, "MODEL_PATH", str(model_path))
    monkeypatch.setattr(settings, "MODEL_VERSION_TAG", "baseline_e2e_v1")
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
                full_name="Clinic Admin",
                email="admin@e2e.local",
                password_hash=hash_password("AdminPass123"),
                role="admin",
                is_active=True,
            )
        )
        db.commit()

    yield TestClient(app), model_path

    app.dependency_overrides.clear()
    model_manager.clear_cache()


def _auth_header(client: TestClient, email: str, password: str) -> dict[str, str]:
    res = client.post("/api/v1/auth/login", data={"username": email, "password": password})
    assert res.status_code == 200
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def test_user_lifecycle_and_error_handling(e2e_client):
    client, _ = e2e_client
    admin_headers = _auth_header(client, "admin@e2e.local", "AdminPass123")

    # Root and health endpoints
    assert client.get("/").status_code == 200
    health = client.get("/api/v1/health").json()
    assert health["model_weights_present"] is True

    # Create health worker
    create_res = client.post(
        "/api/v1/users",
        headers=admin_headers,
        json={
            "full_name": "PHC Nurse",
            "email": "nurse@e2e.local",
            "password": "NursePass123",
            "role": "health_worker",
        },
    )
    assert create_res.status_code == 201
    nurse_id = create_res.json()["id"]

    # Duplicate email returns 409 Conflict
    dup_res = client.post(
        "/api/v1/users",
        headers=admin_headers,
        json={
            "full_name": "PHC Nurse Dup",
            "email": "nurse@e2e.local",
            "password": "NursePass123",
            "role": "health_worker",
        },
    )
    assert dup_res.status_code == 409

    # Admin cannot deactivate own account
    me = client.get("/api/v1/auth/me", headers=admin_headers).json()
    self_deact = client.patch(
        f"/api/v1/users/{me['id']}",
        headers=admin_headers,
        json={"is_active": False},
    )
    assert self_deact.status_code == 400

    # New worker logs in and logs out
    nurse_headers = _auth_header(client, "nurse@e2e.local", "NursePass123")
    assert client.post("/api/v1/auth/logout", headers=nurse_headers).status_code == 200

    # Deactivate worker -> login blocked (403) and existing token rejected (401)
    assert (
        client.patch(
            f"/api/v1/users/{nurse_id}",
            headers=admin_headers,
            json={"is_active": False},
        ).status_code
        == 200
    )
    assert (
        client.post(
            "/api/v1/auth/login",
            data={"username": "nurse@e2e.local", "password": "NursePass123"},
        ).status_code
        == 403
    )
    assert client.get("/api/v1/auth/me", headers=nurse_headers).status_code == 401


def test_patient_crud_screening_filters_and_edge_cases(e2e_client):
    client, model_path = e2e_client
    headers = _auth_header(client, "admin@e2e.local", "AdminPass123")

    # Create two synthetic patients (one explicit code, one auto-generated)
    p1 = client.post(
        "/api/v1/patients",
        headers=headers,
        json={
            "patient_code": "DR-SMP-9001",
            "full_name": "Sample Alpha",
            "age": 60,
            "sex": "male",
            "village_or_district": "District North",
            "diabetes_duration_years": 12,
        },
    )
    assert p1.status_code == 201
    p1_id = p1.json()["id"]

    # Duplicate patient_code returns 409
    dup_p = client.post(
        "/api/v1/patients",
        headers=headers,
        json={
            "patient_code": "DR-SMP-9001",
            "full_name": "Sample Dup",
            "age": 50,
            "sex": "female",
            "village_or_district": "District North",
            "diabetes_duration_years": 4,
        },
    )
    assert dup_p.status_code == 409

    # Update patient and verify persistence
    upd = client.put(
        f"/api/v1/patients/{p1_id}",
        headers=headers,
        json={"age": 61, "notes": "Sample synthetic follow-up"},
    )
    assert upd.status_code == 200
    assert upd.json()["age"] == 61

    # Non-existent patient / screening / report return 404
    assert client.get("/api/v1/patients/99999", headers=headers).status_code == 404
    assert client.get("/api/v1/screenings/99999", headers=headers).status_code == 404
    assert client.get("/api/v1/reports/99999/pdf", headers=headers).status_code == 404

    # Screening against missing patient returns 404
    png_bytes = _make_retinal_png_bytes()
    missing_patient_scr = client.post(
        "/api/v1/screenings",
        headers=headers,
        data={"patient_id": "99999"},
        files={"file": ("retina.png", png_bytes, "image/png")},
    )
    assert missing_patient_scr.status_code == 404

    # Tiny 32x32 image fails quality check (422)
    tiny_img = np.full((32, 32, 3), 120, dtype=np.uint8)
    _, tiny_buf = cv2.imencode(".png", tiny_img)
    tiny_res = client.post(
        "/api/v1/screenings",
        headers=headers,
        data={"patient_id": str(p1_id)},
        files={"file": ("tiny.png", tiny_buf.tobytes(), "image/png")},
    )
    assert tiny_res.status_code == 422

    # Run valid screening
    scr_res = client.post(
        "/api/v1/screenings",
        headers=headers,
        data={"patient_id": str(p1_id)},
        files={"file": ("retina.png", png_bytes, "image/png")},
    )
    assert scr_res.status_code == 201
    scr = scr_res.json()

    # Patient detail now includes screening history
    p_detail = client.get(f"/api/v1/patients/{p1_id}", headers=headers).json()
    assert len(p_detail["screenings"]) == 1
    assert p_detail["screenings"][0]["id"] == scr["id"]

    # Screening list filters & models registry
    filtered = client.get(
        f"/api/v1/screenings?patient_id={p1_id}&predicted_class={scr['predicted_class']}",
        headers=headers,
    )
    assert filtered.status_code == 200
    assert len(filtered.json()) == 1

    models_res = client.get("/api/v1/models", headers=headers)
    assert models_res.status_code == 200
    assert len(models_res.json()) == 1

    # Missing model weights cleanly return 503 instead of crashing or faking predictions
    model_path.unlink()
    model_manager.clear_cache()
    no_model = client.post(
        "/api/v1/screenings",
        headers=headers,
        data={"patient_id": str(p1_id)},
        files={"file": ("retina.png", png_bytes, "image/png")},
    )
    assert no_model.status_code == 503
