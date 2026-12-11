"""SQLAlchemy models for Asset Viewer."""

from datetime import datetime

from sqlalchemy import DateTime, Integer, Text
from sqlalchemy import text as sql_text
from sqlalchemy.orm import Mapped, mapped_column

from src.database import Base


class TestNote(Base):
    """Free-text note saved in the app database."""

    __tablename__ = "test_notes"
    __table_args__ = ({"info": {"ontology": "test-note"}},)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=sql_text("now()")
    )
