import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import get_current_user
from app.errors import ApiError
from app.models import User
from app.schemas.balance import BalancesOut, PairwiseBalance
from app.services.balance_engine import compute_net_balances, simplify_debts
from app.services.balance_loader import load_group_balance_inputs
from app.services.membership import is_group_member

router = APIRouter(tags=["balances"])


@router.get("/groups/{group_id}/balances", response_model=BalancesOut)
def get_balances(
    group_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> BalancesOut:
    if not is_group_member(db, group_id, current_user.id):
        raise ApiError(403, "FORBIDDEN", "You are not a member of this group")

    expenses, settlements = load_group_balance_inputs(db, group_id)
    net_balances = compute_net_balances(expenses, settlements)
    simplified = simplify_debts(net_balances)

    return BalancesOut(
        pairwise=[
            PairwiseBalance(from_user=f, to_user=t, amount=amt) for f, t, amt in simplified
        ]
    )
