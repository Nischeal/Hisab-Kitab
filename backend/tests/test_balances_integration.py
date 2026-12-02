from decimal import Decimal

from app.models import Settlement


def register_user(client, email, name="User"):
    response = client.post(
        "/api/v1/auth/register", json={"name": name, "email": email, "password": "secret123"}
    )
    body = response.json()
    return body["id"], body["token"]


def auth_headers(token):
    return {"Authorization": f"Bearer {token}"}


def make_group(client, owner_token, member_ids, name="Group"):
    response = client.post(
        "/api/v1/groups", json={"name": name, "member_ids": member_ids}, headers=auth_headers(owner_token)
    )
    return response.json()["id"]


def test_bal_8_pending_settlement_does_not_affect_balance(client, db_session):
    a_id, a_token = register_user(client, "bal8a@example.com", "A")
    b_id, _ = register_user(client, "bal8b@example.com", "B")
    group_id = make_group(client, a_token, [b_id])

    client.post(
        f"/api/v1/groups/{group_id}/expenses",
        json={
            "description": "Dinner",
            "amount": "1000.00",
            "paid_by": a_id,
            "split_type": "equal",
            "participant_ids": [a_id, b_id],
            "expense_date_bs": "2082-08-17",
        },
        headers=auth_headers(a_token),
    )

    db_session.add(
        Settlement(
            group_id=group_id, from_user=b_id, to_user=a_id, amount=Decimal("500.00"), status="pending"
        )
    )
    db_session.commit()

    response = client.get(f"/api/v1/groups/{group_id}/balances", headers=auth_headers(a_token))
    pairwise = response.json()["pairwise"]
    assert len(pairwise) == 1
    assert pairwise[0]["from_user"] == b_id
    assert Decimal(pairwise[0]["amount"]) == Decimal("500.00")


def test_bal_9_soft_deleted_expense_excluded_from_balance(client):
    a_id, a_token = register_user(client, "bal9a@example.com", "A")
    b_id, _ = register_user(client, "bal9b@example.com", "B")
    group_id = make_group(client, a_token, [b_id])

    create = client.post(
        f"/api/v1/groups/{group_id}/expenses",
        json={
            "description": "Dinner",
            "amount": "1000.00",
            "paid_by": a_id,
            "split_type": "equal",
            "participant_ids": [a_id, b_id],
            "expense_date_bs": "2082-08-17",
        },
        headers=auth_headers(a_token),
    )
    expense_id = create.json()["id"]

    client.delete(f"/api/v1/expenses/{expense_id}", headers=auth_headers(a_token))

    response = client.get(f"/api/v1/groups/{group_id}/balances", headers=auth_headers(a_token))
    assert response.json()["pairwise"] == []
