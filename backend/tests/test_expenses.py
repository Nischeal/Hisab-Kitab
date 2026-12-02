from decimal import Decimal

from app.models import Expense, ExpenseEdit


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
        "/api/v1/groups",
        json={"name": name, "member_ids": member_ids},
        headers=auth_headers(owner_token),
    )
    return response.json()["id"]


def three_member_group(client, prefix):
    a_id, a_token = register_user(client, f"{prefix}a@example.com", "A")
    b_id, _ = register_user(client, f"{prefix}b@example.com", "B")
    c_id, _ = register_user(client, f"{prefix}c@example.com", "C")
    group_id = make_group(client, a_token, [b_id, c_id])
    return group_id, (a_id, a_token), b_id, c_id


def test_spl_1_equal_split_evenly_divisible(client):
    group_id, (a_id, a_token), b_id, c_id = three_member_group(client, "spl1")
    response = client.post(
        f"/api/v1/groups/{group_id}/expenses",
        json={
            "description": "Dinner",
            "amount": "900.00",
            "paid_by": a_id,
            "split_type": "equal",
            "participant_ids": [a_id, b_id, c_id],
            "expense_date_bs": "2082-08-17",
        },
        headers=auth_headers(a_token),
    )
    assert response.status_code == 201
    splits = {s["user_id"]: Decimal(s["amount_owed"]) for s in response.json()["splits"]}
    assert splits == {a_id: Decimal("300.00"), b_id: Decimal("300.00"), c_id: Decimal("300.00")}


def test_spl_2_equal_split_remainder_to_payer(client):
    group_id, (a_id, a_token), b_id, c_id = three_member_group(client, "spl2")
    response = client.post(
        f"/api/v1/groups/{group_id}/expenses",
        json={
            "description": "Snacks",
            "amount": "100.00",
            "paid_by": a_id,
            "split_type": "equal",
            "participant_ids": [a_id, b_id, c_id],
            "expense_date_bs": "2082-08-17",
        },
        headers=auth_headers(a_token),
    )
    assert response.status_code == 201
    splits = {s["user_id"]: Decimal(s["amount_owed"]) for s in response.json()["splits"]}
    assert splits[b_id] == Decimal("33.33")
    assert splits[c_id] == Decimal("33.33")
    assert splits[a_id] == Decimal("33.34")
    assert sum(splits.values()) == Decimal("100.00")


def test_spl_3_exact_split_sums_correctly(client):
    group_id, (a_id, a_token), b_id, _c_id = three_member_group(client, "spl3")
    response = client.post(
        f"/api/v1/groups/{group_id}/expenses",
        json={
            "description": "Groceries",
            "amount": "1000.00",
            "paid_by": a_id,
            "split_type": "exact",
            "splits": [
                {"user_id": a_id, "amount_owed": "400.00"},
                {"user_id": b_id, "amount_owed": "600.00"},
            ],
            "expense_date_bs": "2082-08-17",
        },
        headers=auth_headers(a_token),
    )
    assert response.status_code == 201


def test_spl_4_exact_split_mismatch_rejected(client):
    group_id, (a_id, a_token), b_id, _c_id = three_member_group(client, "spl4")
    response = client.post(
        f"/api/v1/groups/{group_id}/expenses",
        json={
            "description": "Groceries",
            "amount": "1000.00",
            "paid_by": a_id,
            "split_type": "exact",
            "splits": [
                {"user_id": a_id, "amount_owed": "400.00"},
                {"user_id": b_id, "amount_owed": "500.00"},
            ],
            "expense_date_bs": "2082-08-17",
        },
        headers=auth_headers(a_token),
    )
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_spl_5_participant_not_group_member_rejected(client):
    group_id, (a_id, a_token), b_id, _c_id = three_member_group(client, "spl5")
    outsider_id, _ = register_user(client, "spl5outsider@example.com", "Outsider")
    response = client.post(
        f"/api/v1/groups/{group_id}/expenses",
        json={
            "description": "Dinner",
            "amount": "300.00",
            "paid_by": a_id,
            "split_type": "equal",
            "participant_ids": [a_id, b_id, outsider_id],
            "expense_date_bs": "2082-08-17",
        },
        headers=auth_headers(a_token),
    )
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_exp_1_edit_records_audit_snapshot(client, db_session):
    group_id, (a_id, a_token), b_id, c_id = three_member_group(client, "exp1")
    create = client.post(
        f"/api/v1/groups/{group_id}/expenses",
        json={
            "description": "Dinner",
            "amount": "500.00",
            "paid_by": a_id,
            "split_type": "equal",
            "participant_ids": [a_id, b_id],
            "expense_date_bs": "2082-08-17",
        },
        headers=auth_headers(a_token),
    )
    expense_id = create.json()["id"]

    response = client.patch(
        f"/api/v1/expenses/{expense_id}", json={"amount": "600.00"}, headers=auth_headers(a_token)
    )
    assert response.status_code == 200
    assert Decimal(response.json()["amount"]) == Decimal("600.00")

    edits = db_session.query(ExpenseEdit).filter(ExpenseEdit.expense_id == expense_id).all()
    assert len(edits) == 1
    assert edits[0].previous_amount == Decimal("500.00")

    db_expense = db_session.get(Expense, expense_id)
    assert db_expense.amount == Decimal("600.00")


def test_exp_2_soft_delete_excludes_from_listing(client):
    group_id, (a_id, a_token), b_id, c_id = three_member_group(client, "exp2")
    create = client.post(
        f"/api/v1/groups/{group_id}/expenses",
        json={
            "description": "Dinner",
            "amount": "300.00",
            "paid_by": a_id,
            "split_type": "equal",
            "participant_ids": [a_id, b_id],
            "expense_date_bs": "2082-08-17",
        },
        headers=auth_headers(a_token),
    )
    expense_id = create.json()["id"]

    delete_response = client.delete(f"/api/v1/expenses/{expense_id}", headers=auth_headers(a_token))
    assert delete_response.status_code == 204

    listing = client.get(f"/api/v1/groups/{group_id}/expenses", headers=auth_headers(a_token))
    assert all(e["id"] != expense_id for e in listing.json())


def test_exp_3_soft_delete_is_not_physical(client, db_session):
    group_id, (a_id, a_token), b_id, c_id = three_member_group(client, "exp3")
    create = client.post(
        f"/api/v1/groups/{group_id}/expenses",
        json={
            "description": "Dinner",
            "amount": "300.00",
            "paid_by": a_id,
            "split_type": "equal",
            "participant_ids": [a_id, b_id],
            "expense_date_bs": "2082-08-17",
        },
        headers=auth_headers(a_token),
    )
    expense_id = create.json()["id"]
    client.delete(f"/api/v1/expenses/{expense_id}", headers=auth_headers(a_token))

    db_expense = db_session.get(Expense, expense_id)
    assert db_expense is not None
    assert db_expense.deleted_at is not None


def test_exp_4_edit_by_non_payer_rejected(client):
    group_id, (a_id, a_token), b_id, c_id = three_member_group(client, "exp4")
    create = client.post(
        f"/api/v1/groups/{group_id}/expenses",
        json={
            "description": "Dinner",
            "amount": "300.00",
            "paid_by": a_id,
            "split_type": "equal",
            "participant_ids": [a_id, b_id],
            "expense_date_bs": "2082-08-17",
        },
        headers=auth_headers(a_token),
    )
    expense_id = create.json()["id"]

    _, b_token = register_user(client, "exp4b-login@example.com", "B2")
    response = client.patch(
        f"/api/v1/expenses/{expense_id}", json={"amount": "999.00"}, headers=auth_headers(b_token)
    )
    assert response.status_code == 403
