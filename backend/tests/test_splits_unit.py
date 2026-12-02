import uuid
from decimal import Decimal

import pytest

from app.services.splits import SplitValidationError, resolve_equal_split, resolve_exact_split

A, B, C = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()


def test_spl_1_unit_equal_split_evenly_divisible():
    shares = resolve_equal_split(Decimal("900.00"), [A, B, C], paid_by=A)
    assert shares == {A: Decimal("300.00"), B: Decimal("300.00"), C: Decimal("300.00")}


def test_spl_2_unit_equal_split_remainder_to_payer():
    shares = resolve_equal_split(Decimal("100.00"), [A, B, C], paid_by=A)
    assert shares[B] == Decimal("33.33")
    assert shares[C] == Decimal("33.33")
    assert shares[A] == Decimal("33.34")
    assert sum(shares.values()) == Decimal("100.00")


def test_spl_3_unit_exact_split_sums_correctly():
    shares = resolve_exact_split(Decimal("1000.00"), [(A, Decimal("400.00")), (B, Decimal("600.00"))])
    assert shares == {A: Decimal("400.00"), B: Decimal("600.00")}


def test_spl_4_unit_exact_split_mismatch_rejected():
    with pytest.raises(SplitValidationError):
        resolve_exact_split(Decimal("1000.00"), [(A, Decimal("400.00")), (B, Decimal("500.00"))])


def test_equal_split_rejects_payer_not_in_participants():
    with pytest.raises(SplitValidationError):
        resolve_equal_split(Decimal("300.00"), [B, C], paid_by=A)


def test_equal_split_rejects_duplicate_participants():
    with pytest.raises(SplitValidationError):
        resolve_equal_split(Decimal("300.00"), [A, A, B], paid_by=A)
