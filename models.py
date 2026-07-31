from datetime import UTC, datetime

from sqlalchemy import JSON, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from db import Base


def _now() -> datetime:
    return datetime.now(UTC)


class Audit(Base):
    __tablename__ = "audits"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    title: Mapped[str] = mapped_column(String(255))
    status: Mapped[str] = mapped_column(String(32), default="draft")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_now)
    executive_summary: Mapped[str | None] = mapped_column(Text, default=None)
    summary_generated_at: Mapped[datetime | None] = mapped_column(DateTime, default=None)

    documents: Mapped[list["Document"]] = relationship(back_populates="audit", cascade="all, delete-orphan")
    checklist_items: Mapped[list["ChecklistItem"]] = relationship(
        back_populates="audit", cascade="all, delete-orphan", order_by="ChecklistItem.order_index"
    )


class Document(Base):
    __tablename__ = "documents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    audit_id: Mapped[int] = mapped_column(ForeignKey("audits.id"))
    filename: Mapped[str] = mapped_column(String(255))
    extracted_text: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_now)

    audit: Mapped[Audit] = relationship(back_populates="documents")


class ChecklistItem(Base):
    __tablename__ = "checklist_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    audit_id: Mapped[int] = mapped_column(ForeignKey("audits.id"))
    question_text: Mapped[str] = mapped_column(Text)
    category: Mapped[str | None] = mapped_column(String(120), default=None)
    order_index: Mapped[int] = mapped_column(Integer, default=0)

    audit: Mapped[Audit] = relationship(back_populates="checklist_items")
    observation: Mapped["Observation | None"] = relationship(
        back_populates="checklist_item", cascade="all, delete-orphan", uselist=False
    )


class Observation(Base):
    __tablename__ = "observations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    checklist_item_id: Mapped[int] = mapped_column(ForeignKey("checklist_items.id"), unique=True)
    raw_text: Mapped[str] = mapped_column(Text)
    paraphrase_options: Mapped[list | None] = mapped_column(JSON, default=None)
    selected_text: Mapped[str | None] = mapped_column(Text, default=None)
    severity_score: Mapped[float | None] = mapped_column(Float, default=None)
    severity_rationale: Mapped[str | None] = mapped_column(Text, default=None)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_now)

    checklist_item: Mapped[ChecklistItem] = relationship(back_populates="observation")
