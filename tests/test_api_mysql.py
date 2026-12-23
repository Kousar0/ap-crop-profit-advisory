"""Comprehensive API, ML, unit conversion, and MySQL isolation tests."""
import io
import os
import pytest
from fastapi.testclient import TestClient
from PIL import Image
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from app.config import get_settings
from app.database import Base, get_db
from app.main import app
from app.ml.data_gen import kg_per_ha_to_q_per_acre
from app.seed import seed_database

settings = get_settings()
test_engine = create_engine(
    settings.TEST_DATABASE_URL,
    connect_args={"check_same_thread": False} if settings.TEST_DATABASE_URL.startswith("sqlite") else {},
    pool_pre_ping=not settings.TEST_DATABASE_URL.startswith("sqlite"),
)
TestSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)


def override_get_db():
    db = TestSessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture(scope="module", autouse=True)
def setup_test_db():
    Base.metadata.drop_all(bind=test_engine)
    Base.metadata.create_all(bind=test_engine)
    db = TestSessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()
    app.dependency_overrides[get_db] = override_get_db
    yield
    app.dependency_overrides.clear()


client = TestClient(app)


def test_mysql_connection_and_health():
    with test_engine.connect() as conn:
        assert conn.execute(text("SELECT 1")).scalar() == 1
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["api"] == "API OK"


def test_unit_conversion():
    # 2471.05 kg/ha = 10 q/acre
    assert abs(kg_per_ha_to_q_per_acre(2471.05) - 10.0) < 0.01


def test_farmer_isolation_and_auth():
    # Register Farmer A
    r1 = client.post("/auth/register", json={
        "name": "Farmer A",
        "phone": "9000000001",
        "password": "Password#1",
        "language": "en",
        "consent_accepted": True,
    })
    assert r1.status_code == 201
    token_a = r1.json()["access_token"]

    # Register Farmer B
    r2 = client.post("/auth/register", json={
        "name": "Farmer B",
        "phone": "9000000002",
        "password": "Password#2",
        "language": "kn",
        "consent_accepted": True,
    })
    assert r2.status_code == 201
    token_b = r2.json()["access_token"]

    # Farmer A creates a farm
    f_res = client.post(
        "/farms",
        headers={"Authorization": f"Bearer {token_a}"},
        json={"name": "A Plot", "district": "Tumakuru", "acres": 2.5, "soil_ph": 6.5, "water_source": "rainfed", "season": "kharif"},
    )
    assert f_res.status_code == 201
    farm_id = f_res.json()["id"]

    # Farmer B cannot read or delete Farmer A's farm
    b_get = client.get(f"/farms/{farm_id}", headers={"Authorization": f"Bearer {token_b}"})
    assert b_get.status_code == 404
    b_del = client.delete(f"/farms/{farm_id}", headers={"Authorization": f"Bearer {token_b}"})
    assert b_del.status_code == 404


def test_recommend_what_if_and_bad_input():
    login = client.post("/auth/login", json={
        "phone": settings.DEMO_FARMER_PHONE,
        "password": settings.DEMO_FARMER_PASSWORD,
    })
    assert login.status_code == 200
    token = login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    r = client.post("/recommend", headers=headers, json={
        "district": "Guntur",
        "acres": 2.0,
        "soil_ph": 6.5,
        "rain_mm": 860,
        "water_source": "canal",
        "season": "kharif",
    })
    assert r.status_code == 200
    data = r.json()
    assert data["is_practice"] is True
    assert len(data["ranked_crops"][0]["fertilizer_plan"]) > 0
    assert len(data["ranked_crops"][0]["care_steps"]) > 0
    profits = [c["expected_profit"] for c in data["ranked_crops"]]
    assert profits == sorted(profits, reverse=True)

    # What-if price drop by 25% lowers expected profit
    w = client.post("/what-if", headers=headers, json={
        "district": "Guntur",
        "acres": 2.0,
        "soil_ph": 6.5,
        "rain_mm": 860,
        "water_source": "canal",
        "season": "kharif",
        "price_delta_pct": -25.0,
    })
    assert w.status_code == 200
    assert w.json()["ranked_crops"][0]["expected_profit"] < profits[0]

    # Bad soil pH -> 422
    bad = client.post("/recommend", headers=headers, json={
        "district": "Tumakuru",
        "acres": 2.0,
        "soil_ph": 20.0,
        "rain_mm": 720,
    })
    assert bad.status_code == 422


def test_disease_and_qa_escalation():
    login = client.post("/auth/login", json={
        "phone": settings.DEMO_FARMER_PHONE,
        "password": settings.DEMO_FARMER_PASSWORD,
    })
    token = login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Bad file extension
    bad_file = client.post(
        "/disease/screen",
        headers=headers,
        data={"crop": "ragi"},
        files={"file": ("notes.txt", b"not an image", "text/plain")},
    )
    assert bad_file.status_code == 400

    # Valid sharp synthetic leaf image -> routes to expert when no .pt model
    img = Image.new("RGB", (224, 224), color=(50, 140, 60))
    # Add texture so sharpness check passes
    for x in range(0, 224, 4):
        for y in range(0, 224, 4):
            img.putpixel((x, y), (90, 180, 70))
    buf = io.BytesIO()
    img.save(buf, format="JPEG")
    buf.seek(0)

    ok_file = client.post(
        "/disease/screen",
        headers=headers,
        data={"crop": "paddy"},
        files={"file": ("leaf.jpg", buf.getvalue(), "image/jpeg")},
    )
    assert ok_file.status_code == 200
    assert ok_file.json()["needs_expert"] is True
    assert len(ok_file.json()["fertilizer_to_use"]) > 0
    assert len(ok_file.json()["how_to_take_care"]) > 0

    # Q&A: matched note
    q_match = client.post("/ask", headers=headers, json={"question": "What fertilizer for Paddy?", "language": "en", "crop": "paddy"})
    assert q_match.status_code == 200
    assert q_match.json()["answered"] is True
    assert q_match.json()["source"] is not None

    # Q&A: unanswerable -> escalated, never guessed
    q_unk = client.post("/ask", headers=headers, json={"question": "Can I use drone spray chemical Xyz123?", "language": "en"})
    assert q_unk.status_code == 200
    assert q_unk.json()["escalated"] is True
    assert "agriculture officer" in q_unk.json()["answer"].lower()


def test_admin_only_otp_flow():
    from app.otp_service import _OTP_STORE

    # Admin login must require OTP
    r = client.post("/auth/login", json={
        "phone": settings.DEMO_ADMIN_PHONE,
        "password": settings.DEMO_ADMIN_PASSWORD,
    })
    assert r.status_code == 200
    data = r.json()
    assert data["otp_required"] is True
    assert data["access_token"] is None
    cid = data["challenge_id"]
    otp = _OTP_STORE[cid]["otp"]

    # Wrong OTP fails
    bad = client.post("/auth/admin/verify-otp", json={"challenge_id": cid, "otp": "000000"})
    assert bad.status_code == 401

    # Valid OTP issues admin JWT
    ok = client.post("/auth/admin/verify-otp", json={"challenge_id": cid, "otp": otp})
    assert ok.status_code == 200
    assert ok.json()["access_token"] is not None
    assert ok.json()["user"]["role"] == "admin"


def test_farmer_selfie_reg_and_pdf_and_tools():
    # Farmer reg without selfie fails
    no_selfie = client.post(
        "/auth/register-with-selfie",
        data={"name": "Raju", "phone": "9111111111", "password": "Password1", "role": "farmer"},
    )
    assert no_selfie.status_code == 400

    # Farmer reg with valid selfie succeeds without OTP
    img = Image.new("RGB", (224, 224), color=(180, 140, 110))
    for x in range(0, 224, 4):
        for y in range(0, 224, 4):
            img.putpixel((x, y), (60, 90, 120))
    buf = io.BytesIO()
    img.save(buf, format="JPEG")
    buf.seek(0)

    ok_farmer = client.post(
        "/auth/register-with-selfie",
        data={"name": "Raju Farmer", "phone": "9111111112", "password": "Password1", "role": "farmer", "language": "te"},
        files={"selfie": ("selfie.jpg", buf.getvalue(), "image/jpeg")},
    )
    assert ok_farmer.status_code == 201
    token = ok_farmer.json()["access_token"]
    assert ok_farmer.json()["user"]["selfie_path"] is not None

    # PDF Download
    pdf_res = client.post(
        "/report/download-pdf",
        headers={"Authorization": f"Bearer {token}"},
        json={"district": "Guntur", "acres": 2.0, "soil_ph": 6.5, "rain_mm": 860, "water_source": "canal", "season": "kharif"},
    )
    assert pdf_res.status_code == 200
    assert pdf_res.headers["content-type"] == "application/pdf"
    assert pdf_res.content[:4] == b"%PDF"

    # Fertilizer Calculator & AP Schemes
    calc = client.post("/tools/fertilizer-calculator", json={"crop": "paddy", "acres": 2.0, "soil_ph": 6.5})
    assert calc.status_code == 200
    assert calc.json()["urea_kg"] == 90.0
    schemes = client.get("/realtime/ap-schemes")
    assert schemes.status_code == 200
    assert len(schemes.json()["helplines"]) >= 3
