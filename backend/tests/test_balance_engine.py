import uuid
from decimal import Decimal

from hypothesis import given
from hypothesis import strategies as st

from app.services.balance_engine import (
    ExpenseEntry,
    SettlementEntry,
    balance_between,
    compute_net_balances,
    simplify_debts,
)

A, B, C = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()


def test_bal_1_simple_two_person_debt():
    expenses = [ExpenseEntry(paid_by=A, splits={A: Decimal("500"), B: Decimal("500")})]
    net = compute_net_balances(expenses, [])
    simplified = simplify_debts(net)
    assert balance_between(simplified, B, A) == Decimal("500")


def test_bal_2_already_balanced_group():
    expenses = [
        ExpenseEntry(paid_by=A, splits={A: Decimal("50"), B: Decimal("50")}),
        ExpenseEntry(paid_by=B, splits={A: Decimal("50"), B: Decimal("50")}),
    ]
    net = compute_net_balances(expenses, [])
    assert simplify_debts(net) == []


def test_bal_3_circular_debt_collapses():
    # A owes B 100; B owes C 100; C owes A 100 -> net balances all zero
    expenses = [
        ExpenseEntry(paid_by=B, splits={A: Decimal("100")}),
        ExpenseEntry(paid_by=C, splits={B: Decimal("100")}),
        ExpenseEntry(paid_by=A, splits={C: Decimal("100")}),
    ]
    net = compute_net_balances(expenses, [])
    assert net[A] == Decimal("0")
    assert net[B] == Decimal("0")
    assert net[C] == Decimal("0")
    assert simplify_debts(net) == []


def test_bal_4_transitive_simplification():
    # A owes B 100; B owes C 100 (B's net is 0) -> A owes C 100 directly
    expenses = [
        ExpenseEntry(paid_by=B, splits={A: Decimal("100")}),
        ExpenseEntry(paid_by=C, splits={B: Decimal("100")}),
    ]
    net = compute_net_balances(expenses, [])
    simplified = simplify_debts(net)
    assert simplified == [(A, C, Decimal("100"))]


def test_bal_7_confirmed_settlement_reduces_balance():
    expenses = [ExpenseEntry(paid_by=A, splits={A: Decimal("250"), B: Decimal("250")})]
    settlements = [SettlementEntry(from_user=B, to_user=A, amount=Decimal("250"))]
    net = compute_net_balances(expenses, settlements)
    assert net[A] == Decimal("0")
    assert net[B] == Decimal("0")
    assert simplify_debts(net) == []


@given(
    st.lists(
        st.tuples(
            st.sampled_from([A, B, C]),
            st.decimals(min_value=-1000, max_value=1000, places=2, allow_nan=False),
        ),
        min_size=1,
        max_size=12,
    )
)
def test_bal_5_conservation_invariant(deltas):
    net: dict[uuid.UUID, Decimal] = {A: Decimal("0"), B: Decimal("0"), C: Decimal("0")}
    for user_id, amount in deltas:
        net[user_id] += amount
    # force exact balance (sum to zero) by assigning the remainder to a sink user
    total = sum(net.values(), Decimal("0"))
    net[A] -= total

    simplified = simplify_debts(net)
    positive_sum = sum((amt for amt in net.values() if amt > 0), Decimal("0"))
    simplified_sum = sum((amt for _, _, amt in simplified), Decimal("0"))
    assert simplified_sum == positive_sum


@given(
    st.lists(
        st.tuples(
            st.sampled_from([A, B, C]),
            st.decimals(min_value=-1000, max_value=1000, places=2, allow_nan=False),
        ),
        min_size=1,
        max_size=12,
    )
)
def test_bal_6_sign_invariant(deltas):
    net: dict[uuid.UUID, Decimal] = {A: Decimal("0"), B: Decimal("0"), C: Decimal("0")}
    for user_id, amount in deltas:
        net[user_id] += amount
    total = sum(net.values(), Decimal("0"))
    net[A] -= total

    simplified = simplify_debts(net)
    for from_user, to_user, _amount in simplified:
        assert net[from_user] < 0, "a net creditor must never appear as a payer"
        assert net[to_user] > 0, "a net debtor must never appear as a payee"
