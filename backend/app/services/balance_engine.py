import uuid
from collections import defaultdict
from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True)
class ExpenseEntry:
    paid_by: uuid.UUID
    splits: dict[uuid.UUID, Decimal]


@dataclass(frozen=True)
class SettlementEntry:
    from_user: uuid.UUID
    to_user: uuid.UUID
    amount: Decimal


def compute_net_balances(
    expenses: list[ExpenseEntry], confirmed_settlements: list[SettlementEntry]
) -> dict[uuid.UUID, Decimal]:
    """Net balance per user: positive = net creditor (owed money), negative = net
    debtor (owes money). Pure function — no DB access (decision 009).

    Only pass already-filtered data: non-deleted expenses (decision 013) and
    settlements with status='confirmed' (decision 011) — this function trusts
    its input and does no filtering of its own.
    """
    net: dict[uuid.UUID, Decimal] = defaultdict(lambda: Decimal("0"))

    for expense in expenses:
        total = sum(expense.splits.values(), Decimal("0"))
        net[expense.paid_by] += total
        for user_id, amount_owed in expense.splits.items():
            net[user_id] -= amount_owed

    for settlement in confirmed_settlements:
        net[settlement.from_user] += settlement.amount
        net[settlement.to_user] -= settlement.amount

    return dict(net)


def simplify_debts(
    net_balances: dict[uuid.UUID, Decimal]
) -> list[tuple[uuid.UUID, uuid.UUID, Decimal]]:
    """Greedy minimum-transaction debt simplification (§2.4): repeatedly match the
    largest debtor against the largest creditor. Returns a list of
    (from_user, to_user, amount) — from_user owes to_user amount."""
    creditors = [[user_id, amt] for user_id, amt in net_balances.items() if amt > 0]
    debtors = [[user_id, -amt] for user_id, amt in net_balances.items() if amt < 0]
    creditors.sort(key=lambda row: row[1], reverse=True)
    debtors.sort(key=lambda row: row[1], reverse=True)

    result: list[tuple[uuid.UUID, uuid.UUID, Decimal]] = []
    i, j = 0, 0
    while i < len(debtors) and j < len(creditors):
        debtor_id, debtor_amt = debtors[i]
        creditor_id, creditor_amt = creditors[j]
        pay = min(debtor_amt, creditor_amt)
        if pay > 0:
            result.append((debtor_id, creditor_id, pay))
        debtors[i][1] -= pay
        creditors[j][1] -= pay
        if debtors[i][1] == 0:
            i += 1
        if creditors[j][1] == 0:
            j += 1
    return result


def balance_between(
    simplified: list[tuple[uuid.UUID, uuid.UUID, Decimal]],
    from_user: uuid.UUID,
    to_user: uuid.UUID,
) -> Decimal:
    """Amount from_user currently owes to_user per the simplified result, or 0 if
    no such direct transaction is suggested (decision 011)."""
    for f, t, amount in simplified:
        if f == from_user and t == to_user:
            return amount
    return Decimal("0")
