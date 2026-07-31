"""FastAPI backend for the Compliance Audit Copilot: plain REST endpoints
(no WebSocket/agent loop needed — this is four independent, linear,
structured-output LLM calls behind a CRUD-shaped audit workflow, not a
multi-step agentic system).
"""
from contextlib import asynccontextmanager
from datetime import UTC, datetime

from fastapi import Depends, FastAPI, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

import models
from backend.schemas import (
    AuditDetailOut,
    AuditOut,
    CreateAuditRequest,
    ObservationOut,
    SelectParaphraseRequest,
    SubmitObservationRequest,
)
from config import settings
from db import get_db, init_db
from features.checklist import generate_checklist
from features.observation import optimize_observation
from features.severity import score_severity
from features.summary import Finding, generate_summary
from llm import get_llm
from pdf_extraction import extract_text

SUPPORTED_SUFFIXES = (".pdf",)


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(title="Compliance Audit Copilot API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


def _get_audit_or_404(db: Session, audit_id: int) -> models.Audit:
    audit = db.get(models.Audit, audit_id)
    if audit is None:
        raise HTTPException(404, f"Audit {audit_id} not found")
    return audit


def _get_checklist_item_or_404(db: Session, item_id: int) -> models.ChecklistItem:
    item = db.get(models.ChecklistItem, item_id)
    if item is None:
        raise HTTPException(404, f"Checklist item {item_id} not found")
    return item


def _get_observation_or_404(db: Session, observation_id: int) -> models.Observation:
    obs = db.get(models.Observation, observation_id)
    if obs is None:
        raise HTTPException(404, f"Observation {observation_id} not found")
    return obs


@app.get("/api/health")
async def health():
    return {"status": "ok"}


@app.post("/api/audits", response_model=AuditOut)
async def create_audit(payload: CreateAuditRequest, db: Session = Depends(get_db)):
    audit = models.Audit(title=payload.title)
    db.add(audit)
    db.commit()
    db.refresh(audit)
    return audit


@app.get("/api/audits", response_model=list[AuditOut])
async def list_audits(db: Session = Depends(get_db)):
    return db.query(models.Audit).order_by(models.Audit.created_at.desc()).all()


@app.get("/api/audits/{audit_id}", response_model=AuditDetailOut)
async def get_audit(audit_id: int, db: Session = Depends(get_db)):
    return _get_audit_or_404(db, audit_id)


@app.post("/api/audits/{audit_id}/documents", response_model=AuditDetailOut)
async def upload_document(audit_id: int, file: UploadFile, db: Session = Depends(get_db)):
    audit = _get_audit_or_404(db, audit_id)
    if not file.filename or not file.filename.lower().endswith(SUPPORTED_SUFFIXES):
        raise HTTPException(400, "Only .pdf files are supported.")

    dest = settings.uploads_path / f"{audit_id}_{file.filename}"
    dest.write_bytes(await file.read())

    try:
        text = extract_text(dest)
    except Exception as e:
        raise HTTPException(400, f"Failed to extract text: {e}") from e

    document = models.Document(audit_id=audit_id, filename=file.filename, extracted_text=text)
    db.add(document)
    db.commit()
    db.refresh(audit)
    return audit


@app.post("/api/audits/{audit_id}/checklist/generate", response_model=AuditDetailOut)
async def generate_checklist_endpoint(audit_id: int, db: Session = Depends(get_db)):
    audit = _get_audit_or_404(db, audit_id)
    if not audit.documents:
        raise HTTPException(400, "Upload at least one document before generating a checklist.")

    combined_text = "\n\n---\n\n".join(doc.extracted_text for doc in audit.documents)

    llm = get_llm()
    try:
        items = generate_checklist(llm, combined_text)
    except Exception as e:
        raise HTTPException(502, f"Checklist generation failed: {e}") from e

    # Regenerating replaces the previous checklist (and, via cascade, any
    # observations against it) — simplest consistent behavior for a demo.
    for existing in list(audit.checklist_items):
        db.delete(existing)
    db.flush()

    for i, item in enumerate(items):
        db.add(models.ChecklistItem(audit_id=audit_id, question_text=item.question, category=item.category, order_index=i))

    db.commit()
    db.refresh(audit)
    return audit


@app.post("/api/checklist/{item_id}/observations", response_model=ObservationOut)
async def submit_observation(item_id: int, payload: SubmitObservationRequest, db: Session = Depends(get_db)):
    item = _get_checklist_item_or_404(db, item_id)

    llm = get_llm()
    try:
        options = optimize_observation(llm, item.question_text, payload.raw_text)
    except Exception as e:
        raise HTTPException(502, f"Observation optimization failed: {e}") from e

    observation = item.observation
    if observation is None:
        observation = models.Observation(checklist_item_id=item_id, raw_text=payload.raw_text)
        db.add(observation)
    else:
        # A resubmitted raw observation invalidates any prior selection/severity.
        observation.raw_text = payload.raw_text
        observation.selected_text = None
        observation.severity_score = None
        observation.severity_rationale = None

    observation.paraphrase_options = options
    db.commit()
    db.refresh(observation)
    return observation


@app.post("/api/observations/{observation_id}/select", response_model=ObservationOut)
async def select_paraphrase(observation_id: int, payload: SelectParaphraseRequest, db: Session = Depends(get_db)):
    observation = _get_observation_or_404(db, observation_id)
    observation.selected_text = payload.selected_text
    db.commit()
    db.refresh(observation)
    return observation


@app.post("/api/observations/{observation_id}/severity", response_model=ObservationOut)
async def compute_severity(observation_id: int, db: Session = Depends(get_db)):
    observation = _get_observation_or_404(db, observation_id)
    question = observation.checklist_item.question_text
    observation_text = observation.selected_text or observation.raw_text

    llm = get_llm()
    try:
        result = score_severity(llm, question, observation_text)
    except Exception as e:
        raise HTTPException(502, f"Severity scoring failed: {e}") from e

    observation.severity_score = result.severity
    observation.severity_rationale = result.rationale
    db.commit()
    db.refresh(observation)
    return observation


@app.post("/api/audits/{audit_id}/summary/generate", response_model=AuditDetailOut)
async def generate_summary_endpoint(audit_id: int, db: Session = Depends(get_db)):
    audit = _get_audit_or_404(db, audit_id)
    findings = [
        Finding(
            question=item.question_text,
            observation=item.observation.selected_text or item.observation.raw_text,
            severity=item.observation.severity_score,
        )
        for item in audit.checklist_items
        if item.observation is not None
    ]
    if not findings:
        raise HTTPException(400, "Add at least one observation before generating a summary.")

    llm = get_llm()
    try:
        summary = generate_summary(llm, findings)
    except Exception as e:
        raise HTTPException(502, f"Summary generation failed: {e}") from e

    audit.executive_summary = summary
    audit.summary_generated_at = datetime.now(UTC)
    db.commit()
    db.refresh(audit)
    return audit
