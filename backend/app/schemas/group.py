import uuid
from datetime import datetime

from pydantic import BaseModel

from app.schemas.auth import UserOut


class GroupCreateRequest(BaseModel):
    name: str
    member_ids: list[uuid.UUID] = []


class GroupOut(BaseModel):
    id: uuid.UUID
    name: str
    created_by: uuid.UUID
    created_at: datetime
    members: list[UserOut]

    model_config = {"from_attributes": True}


class GroupSummaryOut(BaseModel):
    id: uuid.UUID
    name: str
    created_at: datetime

    model_config = {"from_attributes": True}
