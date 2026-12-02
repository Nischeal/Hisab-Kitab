import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, field_validator, model_validator


class SplitInput(BaseModel):
    user_id: uuid.UUID
    amount_owed: Decimal


class ExpenseCreateRequest(BaseModel):
    description: str
    amount: Decimal
    paid_by: uuid.UUID
    split_type: str
    expense_date_bs: str
    participant_ids: list[uuid.UUID] | None = None
    splits: list[SplitInput] | None = None
    id: uuid.UUID | None = None  # client-supplied, for offline idempotency (decision 006 / M6)

    @field_validator("split_type")
    @classmethod
    def valid_split_type(cls, v: str) -> str:
        if v not in ("equal", "exact"):
            raise ValueError("split_type must be 'equal' or 'exact'")
        return v

    @field_validator("amount")
    @classmethod
    def amount_positive(cls, v: Decimal) -> Decimal:
        if v <= 0:
            raise ValueError("amount must be positive")
        return v

    @model_validator(mode="after")
    def shape_matches_split_type(self):
        if self.split_type == "equal" and not self.participant_ids:
            raise ValueError("participant_ids is required for split_type 'equal'")
        if self.split_type == "exact" and not self.splits:
            raise ValueError("splits is required for split_type 'exact'")
        return self


class ExpenseSplitOut(BaseModel):
    user_id: uuid.UUID
    amount_owed: Decimal

    model_config = {"from_attributes": True}


class ExpenseOut(BaseModel):
    id: uuid.UUID
    group_id: uuid.UUID
    paid_by: uuid.UUID
    description: str
    amount: Decimal
    split_type: str
    expense_date_bs: str
    created_at: datetime
    updated_at: datetime
    splits: list[ExpenseSplitOut]

    model_config = {"from_attributes": True}


class ExpensePatchRequest(BaseModel):
    description: str | None = None
    amount: Decimal | None = None
    split_type: str | None = None
    expense_date_bs: str | None = None
    participant_ids: list[uuid.UUID] | None = None
    splits: list[SplitInput] | None = None
