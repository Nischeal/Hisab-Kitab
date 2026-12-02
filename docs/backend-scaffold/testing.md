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
