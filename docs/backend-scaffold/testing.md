# Backend Scaffold — Manual Testing Guide

One section per milestone, filled in as each completes.

## M1 — Project scaffold + Auth

Setup (one-time, if not already running):
```
cd backend
docker compose up -d db db_test
. .venv/bin/activate
alembic upgrade head
```

### Automated
`python -m pytest -v` from `backend/` — 7/7 pass (`tests/test_auth.py`).

### Manual check
1. Start the API: `cd backend && . .venv/bin/activate && uvicorn app.main:app --reload`
2. Open `http://localhost:8000/docs` — Swagger UI should show `POST /api/v1/auth/register`, `POST /api/v1/auth/login`, `GET /api/v1/me`.
3. In Swagger, `POST /api/v1/auth/register` with `{"name": "Test User", "email": "test@example.com", "password": "secret123"}` → expect `201` with a `token` field.
4. Copy the token, click "Authorize" in Swagger, paste as `Bearer <token>`, then call `GET /api/v1/me` → expect `200` with your name.
5. Call `GET /api/v1/me` without authorizing → expect `403`.

## M2 — Groups & membership

### Automated
`python -m pytest -v` — 13/13 pass (`tests/test_auth.py` + `tests/test_groups.py`).

### Manual check
1. With the API running and two registered users (A, B — see M1 steps), authorize as A.
2. `POST /api/v1/groups` with `{"name": "Trip", "member_ids": ["<B's id>"]}` → expect `201`, `members` contains both A and B.
3. `GET /api/v1/groups` as A → expect the list to include "Trip".
4. `GET /api/v1/groups` as a third user who isn't a member → expect an empty list (not an error).
5. `GET /api/v1/groups/{group_id}` as that third user → expect `403`.

## M3 — Expenses: create/list/edit/soft-delete

### Automated
`python -m pytest -v` — 28/28 pass (`test_auth`, `test_groups`, `test_expenses`, `test_splits_unit`).

### Manual check
1. With group "Trip" (members A, B) from M2, authorize as A.
2. `POST /api/v1/groups/{group_id}/expenses` with `{"description": "Dinner", "amount": "100.00", "paid_by": "<A>", "split_type": "equal", "participant_ids": ["<A>", "<B>"], "expense_date_bs": "2082-08-17"}` → expect `201`, splits sum to 100.00 with the odd cent on A (the payer).
3. `GET /api/v1/groups/{group_id}/expenses` → expect the new expense listed.
4. `PATCH /api/v1/expenses/{expense_id}` with `{"amount": "150.00"}` as A → expect `200`, splits recomputed against the new amount.
5. `DELETE /api/v1/expenses/{expense_id}` as A → expect `204`; re-run step 3 → expense no longer listed.
6. Repeat step 4 as B (not the payer) → expect `403`.

## M4 — Balance engine

### Automated
`python -m pytest -v` — 37/37 pass (adds `test_balance_engine.py`, `test_balances_integration.py`).

### Manual check
1. With group "Trip" (A, B), create an expense: A pays 1000.00, equal split between A and B.
2. `GET /api/v1/groups/{group_id}/balances` as A → expect `{"pairwise": [{"from_user": "<B>", "to_user": "<A>", "amount": "500.00"}]}`.
3. Add a third member C, have B pay a 100.00 expense split equally between B and C → B's net and C's net shift; re-check `/balances` and confirm the suggested payments still net out correctly (debt-simplified, not one row per expense).
