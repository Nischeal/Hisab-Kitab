import uuid
from datetime import datetime, timezone

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Numeric, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class ExpenseEdit(Base):
    __tablename__ = "expense_edits"
    __table_args__ = (
        CheckConstraint("previous_split_type IN ('equal', 'exact')", name="ck_expense_edits_split_type"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    expense_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("expenses.id", ondelete="CASCADE"), nullable=False
    )
    edited_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    previous_description: Mapped[str] = mapped_column(String(255), nullable=False)
    previous_amount: Mapped[float] = mapped_column(Numeric(12, 2), nullable=False)
    previous_split_type: Mapped[str] = mapped_column(String(10), nullable=False)
    previous_expense_date_bs: Mapped[str] = mapped_column(String(10), nullable=False)
    edited_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )
