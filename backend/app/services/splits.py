import uuid
from decimal import ROUND_DOWN, Decimal

TWO_PLACES = Decimal("0.01")


class SplitValidationError(ValueError):
    pass


def resolve_equal_split(
    amount: Decimal, participant_ids: list[uuid.UUID], paid_by: uuid.UUID
) -> dict[uuid.UUID, Decimal]:
    """Equal split among participant_ids; paid_by must be one of them (decision 003).
    Each share is floored to 2dp; the rounding remainder is assigned to paid_by
    (SPL-2)."""
    if paid_by not in participant_ids:
        raise SplitValidationError("paid_by must be included in participant_ids for an equal split")
    if len(set(participant_ids)) != len(participant_ids):
        raise SplitValidationError("participant_ids must not contain duplicates")

    n = len(participant_ids)
    base_share = (amount / n).quantize(TWO_PLACES, rounding=ROUND_DOWN)
    shares = {user_id: base_share for user_id in participant_ids}

    remainder = amount - (base_share * n)
    shares[paid_by] += remainder
    return shares


def resolve_exact_split(
    amount: Decimal, splits: list[tuple[uuid.UUID, Decimal]]
) -> dict[uuid.UUID, Decimal]:
    """Exact split: provided amounts must sum exactly to the expense amount (SPL-3/SPL-4)."""
    user_ids = [user_id for user_id, _ in splits]
    if len(set(user_ids)) != len(user_ids):
        raise SplitValidationError("splits must not contain duplicate user_ids")

    total = sum((amt for _, amt in splits), Decimal("0"))
    if total != amount:
        raise SplitValidationError(f"splits sum to {total}, expected {amount}")

    return {user_id: amt for user_id, amt in splits}
