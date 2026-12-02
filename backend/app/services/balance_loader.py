import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Expense, ExpenseSplit, Settlement
from app.services.balance_engine import ExpenseEntry, SettlementEntry


def load_group_balance_inputs(
    db: Session, group_id: uuid.UUID
) -> tuple[list[ExpenseEntry], list[SettlementEntry]]:
    """Loads non-deleted expenses (decision 013) and confirmed-only settlements
    (decision 011) for a group, as plain data for the pure balance engine."""
    expense_rows = db.execute(
        select(Expense).where(Expense.group_id == group_id, Expense.deleted_at.is_(None))
    ).scalars().all()

    expenses: list[ExpenseEntry] = []
    for expense in expense_rows:
        splits = db.execute(
            select(ExpenseSplit).where(ExpenseSplit.expense_id == expense.id)
        ).scalars().all()
        expenses.append(
            ExpenseEntry(
                paid_by=expense.paid_by,
                splits={s.user_id: s.amount_owed for s in splits},
            )
        )

    settlement_rows = db.execute(
        select(Settlement).where(Settlement.group_id == group_id, Settlement.status == "confirmed")
    ).scalars().all()
    settlements = [
        SettlementEntry(from_user=s.from_user, to_user=s.to_user, amount=s.amount)
        for s in settlement_rows
    ]

    return expenses, settlements
