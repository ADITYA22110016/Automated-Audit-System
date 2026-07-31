"""Full-workflow integration test against the real FastAPI app: create audit
-> upload document -> generate checklist -> submit observation -> optimize
-> select -> severity -> generate summary. LLM calls are mocked, but the DB
is a real (temporary) SQLite file, so the full persistence path is
genuinely exercised, not just the request/response shapes.
"""
import pymupdf
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.main import app
from db import Base, get_db
from tests.conftest import FakeLLM, json_response


@pytest.fixture
def client(tmp_path):
    db_path = tmp_path / "test_audit.db"
    engine = create_engine(f"sqlite:///{db_path}", connect_args={"check_same_thread": False})
    test_session_local = sessionmaker(bind=engine, autoflush=False, autocommit=False)

    import models  # noqa: F401  (registers models on Base.metadata before create_all)

    Base.metadata.create_all(bind=engine)

    def override_get_db():
        session = test_session_local()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture
def sample_pdf(tmp_path):
    path = tmp_path / "policy.pdf"
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text((72, 72), "Security Policy")
    page.insert_text((72, 100), "All employees must use multi-factor authentication.")
    doc.save(str(path))
    doc.close()
    return path


def test_full_audit_workflow(client, sample_pdf, monkeypatch):
    checklist_response = json_response(
        {"items": [{"question": "Is MFA enforced?", "category": "Access Control"}]}
    )
    paraphrase_response = json_response({"options": ["A", "B", "C"]})
    severity_response = json_response({"severity": 0.6, "rationale": "Partially enforced."})
    summary_response = json_response(
        {"summary": "Overall compliance is reasonable with one gap in MFA enforcement."}
    )

    fake_llm = FakeLLM([checklist_response, paraphrase_response, severity_response, summary_response])
    monkeypatch.setattr("backend.main.get_llm", lambda: fake_llm)

    resp = client.post("/api/audits", json={"title": "Q1 IT Security Audit"})
    assert resp.status_code == 200
    audit_id = resp.json()["id"]

    with open(sample_pdf, "rb") as f:
        resp = client.post(
            f"/api/audits/{audit_id}/documents", files={"file": ("policy.pdf", f, "application/pdf")}
        )
    assert resp.status_code == 200
    assert len(resp.json()["documents"]) == 1

    resp = client.post(f"/api/audits/{audit_id}/checklist/generate")
    assert resp.status_code == 200
    items = resp.json()["checklist_items"]
    assert len(items) == 1
    item_id = items[0]["id"]
    assert items[0]["question_text"] == "Is MFA enforced?"

    resp = client.post(f"/api/checklist/{item_id}/observations", json={"raw_text": "mfa not always used"})
    assert resp.status_code == 200
    observation = resp.json()
    assert observation["paraphrase_options"] == ["A", "B", "C"]
    observation_id = observation["id"]

    resp = client.post(f"/api/observations/{observation_id}/select", json={"selected_text": "B"})
    assert resp.status_code == 200
    assert resp.json()["selected_text"] == "B"

    resp = client.post(f"/api/observations/{observation_id}/severity")
    assert resp.status_code == 200
    assert resp.json()["severity_score"] == 0.6

    resp = client.post(f"/api/audits/{audit_id}/summary/generate")
    assert resp.status_code == 200
    assert "gap" in resp.json()["executive_summary"].lower()

    resp = client.get(f"/api/audits/{audit_id}")
    assert resp.status_code == 200
    data = resp.json()
    assert data["title"] == "Q1 IT Security Audit"
    assert data["executive_summary"] is not None
    assert len(data["checklist_items"]) == 1
    assert data["checklist_items"][0]["observation"]["severity_score"] == 0.6


def test_upload_rejects_non_pdf(client):
    resp = client.post("/api/audits", json={"title": "Test"})
    audit_id = resp.json()["id"]
    resp = client.post(f"/api/audits/{audit_id}/documents", files={"file": ("notes.txt", b"hello", "text/plain")})
    assert resp.status_code == 400


def test_generate_checklist_requires_a_document(client):
    resp = client.post("/api/audits", json={"title": "Test"})
    audit_id = resp.json()["id"]
    resp = client.post(f"/api/audits/{audit_id}/checklist/generate")
    assert resp.status_code == 400


def test_404_for_missing_audit(client):
    resp = client.get("/api/audits/99999")
    assert resp.status_code == 404


def test_list_audits_returns_created_audits(client):
    client.post("/api/audits", json={"title": "Audit A"})
    client.post("/api/audits", json={"title": "Audit B"})
    resp = client.get("/api/audits")
    assert resp.status_code == 200
    titles = {a["title"] for a in resp.json()}
    assert titles == {"Audit A", "Audit B"}
