import uuid

from fastapi import APIRouter, Depends, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import get_current_user
from app.errors import ApiError
from app.models import Group, GroupMember, User
from app.schemas.auth import UserOut
from app.schemas.group import GroupCreateRequest, GroupOut, GroupSummaryOut
from app.services.membership import is_group_member

router = APIRouter(prefix="/groups", tags=["groups"])


def _group_out(db: Session, group: Group) -> GroupOut:
    member_ids = [row[0] for row in db.execute(
        select(GroupMember.user_id).where(GroupMember.group_id == group.id)
    ).all()]
    members = db.execute(select(User).where(User.id.in_(member_ids))).scalars().all()
    return GroupOut(
        id=group.id,
        name=group.name,
        created_by=group.created_by,
        created_at=group.created_at,
        members=[UserOut.model_validate(m) for m in members],
    )


@router.post("", response_model=GroupOut, status_code=status.HTTP_201_CREATED)
def create_group(
    body: GroupCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> GroupOut:
    member_ids: set[uuid.UUID] = set(body.member_ids) | {current_user.id}

    found = db.execute(select(User.id).where(User.id.in_(member_ids))).scalars().all()
    missing = member_ids - set(found)
    if missing:
        raise ApiError(400, "VALIDATION_ERROR", f"Unknown user_id(s): {', '.join(str(m) for m in missing)}")

    group = Group(name=body.name, created_by=current_user.id)
    db.add(group)
    db.flush()

    for user_id in member_ids:
        db.add(GroupMember(group_id=group.id, user_id=user_id))
    db.commit()
    db.refresh(group)

    return _group_out(db, group)


@router.get("", response_model=list[GroupSummaryOut])
def list_groups(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[GroupSummaryOut]:
    stmt = (
        select(Group)
        .join(GroupMember, GroupMember.group_id == Group.id)
        .where(GroupMember.user_id == current_user.id)
    )
    groups = db.execute(stmt).scalars().all()
    return [GroupSummaryOut.model_validate(g) for g in groups]


@router.get("/{group_id}", response_model=GroupOut)
def get_group(
    group_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> GroupOut:
    group = db.get(Group, group_id)
    if group is None:
        raise ApiError(404, "NOT_FOUND", "Group not found")
    if not is_group_member(db, group_id, current_user.id):
        raise ApiError(403, "FORBIDDEN", "You are not a member of this group")

    return _group_out(db, group)
