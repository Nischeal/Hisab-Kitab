import uuid
from decimal import Decimal

from pydantic import BaseModel


class PairwiseBalance(BaseModel):
    from_user: uuid.UUID
    to_user: uuid.UUID
    amount: Decimal


class BalancesOut(BaseModel):
    pairwise: list[PairwiseBalance]
