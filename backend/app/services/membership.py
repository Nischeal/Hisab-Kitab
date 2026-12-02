import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import GroupMember


def is_group_member(db: Session, group_id: uuid.UUID, user_id: uuid.UUID) -> bool:
    stmt = select(GroupMember.id).where(
        GroupMember.group_id == group_id, GroupMember.user_id == user_id
    )
    return db.execute(stmt).first() is not None


def group_member_ids(db: Session, group_id: uuid.UUID) -> set[uuid.UUID]:
    stmt = select(GroupMember.user_id).where(GroupMember.group_id == group_id)
    return {row[0] for row in db.execute(stmt).all()}
