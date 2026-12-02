import uuid
from datetime import datetime, timezone
from decimal import Decimal

from fastapi import APIRouter, Depends, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import get_current_user
from app.errors import ApiError
from app.models import Expense, ExpenseEdit, ExpenseSplit, Group, User
from app.schemas.expense import ExpenseCreateRequest, ExpenseOut, ExpensePatchRequest
from app.services.membership import group_member_ids, is_group_member
from app.services.splits import SplitValidationError, resolve_equal_split, resolve_exact_split

router = APIRouter(tags=["expenses"])


def _load_expense_out(db: Session, expense: Expense) -> ExpenseOut:
    db.refresh(expense)
    return ExpenseOut.model_validate(expense, from_attributes=True)


def _apply_splits(db: Session, db_expense: Expense, shares: dict[uuid.UUID, Decimal]) -> None:
    db.query(ExpenseSplit).filter(ExpenseSplit.expense_id == db_expense.id).delete()
    for user_id, amount_owed in shares.items():
        db.add(ExpenseSplit(expense_id=db_expense.id, user_id=user_id, amount_owed=amount_owed))


@router.post(
    "/groups/{group_id}/expenses", response_model=ExpenseOut, status_code=status.HTTP_201_CREATED
)
def create_expense(
    group_id: uuid.UUID,
    body: ExpenseCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ExpenseOut:
    if db.get(Group, group_id) is None:
        raise ApiError(404, "NOT_FOUND", "Group not found")
    if not is_group_member(db, group_id, current_user.id):
        raise ApiError(403, "FORBIDDEN", "You are not a member of this group")

    members = group_member_ids(db, group_id)
    if body.paid_by not in members:
        raise ApiError(400, "VALIDATION_ERROR", "paid_by must be a member of this group")

    try:
        if body.split_type == "equal":
            participant_ids = body.participant_ids or []
            if not set(participant_ids) <= members:
                raise SplitValidationError("All participants must be members of this group")
            shares = resolve_equal_split(body.amount, participant_ids, body.paid_by)
        else:
            splits = [(s.user_id, s.amount_owed) for s in (body.splits or [])]
            participant_ids = [user_id for user_id, _ in splits]
            if not set(participant_ids) <= members:
                raise SplitValidationError("All participants must be members of this group")
            shares = resolve_exact_split(body.amount, splits)
    except SplitValidationError as exc:
        raise ApiError(400, "VALIDATION_ERROR", str(exc))

    expense = Expense(
        group_id=group_id,
        paid_by=body.paid_by,
        description=body.description,
        amount=body.amount,
        split_type=body.split_type,
        expense_date_bs=body.expense_date_bs,
    )
    if body.id is not None:
        expense.id = body.id
    db.add(expense)
    db.flush()

    _apply_splits(db, expense, shares)
    db.commit()

    return _load_expense_out(db, expense)


@router.get("/groups/{group_id}/expenses", response_model=list[ExpenseOut])
def list_expenses(
    group_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[ExpenseOut]:
    if not is_group_member(db, group_id, current_user.id):
        raise ApiError(403, "FORBIDDEN", "You are not a member of this group")

    stmt = (
        select(Expense)
        .where(Expense.group_id == group_id, Expense.deleted_at.is_(None))
        .order_by(Expense.created_at.desc())
    )
    expenses = db.execute(stmt).scalars().all()
    return [_load_expense_out(db, e) for e in expenses]


def _get_owned_expense(db: Session, expense_id: uuid.UUID, current_user: User) -> Expense:
    expense = db.get(Expense, expense_id)
    if expense is None or expense.deleted_at is not None:
        raise ApiError(404, "NOT_FOUND", "Expense not found")
    if expense.paid_by != current_user.id:
        raise ApiError(403, "FORBIDDEN", "Only the payer can modify this expense")
    return expense


@router.patch("/expenses/{expense_id}", response_model=ExpenseOut)
def patch_expense(
    expense_id: uuid.UUID,
    body: ExpensePatchRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ExpenseOut:
    expense = _get_owned_expense(db, expense_id, current_user)

    db.add(
        ExpenseEdit(
            expense_id=expense.id,
            edited_by=current_user.id,
            previous_description=expense.description,
            previous_amount=expense.amount,
            previous_split_type=expense.split_type,
            previous_expense_date_bs=expense.expense_date_bs,
        )
    )

    new_amount = body.amount if body.amount is not None else expense.amount
    new_split_type = body.split_type if body.split_type is not None else expense.split_type

    if body.description is not None:
        expense.description = body.description
    if body.expense_date_bs is not None:
        expense.expense_date_bs = body.expense_date_bs
    expense.amount = new_amount
    expense.split_type = new_split_type
    expense.updated_at = datetime.now(timezone.utc)

    members = group_member_ids(db, expense.group_id)

    if body.participant_ids is not None or body.splits is not None or body.amount is not None:
        try:
            if new_split_type == "equal":
                participant_ids = body.participant_ids
                if participant_ids is None:
                    existing = db.query(ExpenseSplit).filter(ExpenseSplit.expense_id == expense.id).all()
                    participant_ids = [s.user_id for s in existing]
                if not set(participant_ids) <= members:
                    raise SplitValidationError("All participants must be members of this group")
                shares = resolve_equal_split(new_amount, participant_ids, expense.paid_by)
            else:
                if body.splits is not None:
                    splits = [(s.user_id, s.amount_owed) for s in body.splits]
                else:
                    existing = db.query(ExpenseSplit).filter(ExpenseSplit.expense_id == expense.id).all()
                    splits = [(s.user_id, s.amount_owed) for s in existing]
                participant_ids = [user_id for user_id, _ in splits]
                if not set(participant_ids) <= members:
                    raise SplitValidationError("All participants must be members of this group")
                shares = resolve_exact_split(new_amount, splits)
        except SplitValidationError as exc:
            raise ApiError(400, "VALIDATION_ERROR", str(exc))

        _apply_splits(db, expense, shares)

    db.commit()
    return _load_expense_out(db, expense)


@router.delete("/expenses/{expense_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_expense(
    expense_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> None:
    expense = _get_owned_expense(db, expense_id, current_user)
    expense.deleted_at = datetime.now(timezone.utc)
    db.commit()
