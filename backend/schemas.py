from datetime import datetime

from pydantic import BaseModel, ConfigDict


class CreateAuditRequest(BaseModel):
    title: str


class SubmitObservationRequest(BaseModel):
    raw_text: str


class SelectParaphraseRequest(BaseModel):
    selected_text: str


class DocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    filename: str
    created_at: datetime


class ObservationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    raw_text: str
    paraphrase_options: list[str] | None
    selected_text: str | None
    severity_score: float | None
    severity_rationale: str | None


class ChecklistItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    question_text: str
    category: str | None
    order_index: int
    observation: ObservationOut | None


class AuditOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    title: str
    status: str
    created_at: datetime
    executive_summary: str | None
    summary_generated_at: datetime | None


class AuditDetailOut(AuditOut):
    documents: list[DocumentOut]
    checklist_items: list[ChecklistItemOut]
