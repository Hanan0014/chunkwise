from datetime import datetime

from sqlalchemy import JSON, DateTime, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Summary(Base):
    """A PDF's main sections, made once and kept with the PDF (T20)."""

    __tablename__ = "summaries"

    id: Mapped[int] = mapped_column(primary_key=True)
    document_id: Mapped[int] = mapped_column(
        ForeignKey("documents.id", ondelete="CASCADE"), unique=True
    )
    sections: Mapped[list] = mapped_column(JSON)  # [{"title", "points": [...], "pages": [...]}]
    model: Mapped[str] = mapped_column(String(100))
    # Totals over every LLM call, retries included (count toward the class budget, T16).
    llm_calls: Mapped[int]
    prompt_tokens: Mapped[int]
    completion_tokens: Mapped[int]
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
