# Backend Scaffold — Plan

Status: in progress — M1-M4 done, M5-M6 on hold (frontend work takes priority for now)
Branch: feat/backend-scaffold

## Goal

Build the Python REST API backend (FastAPI + SQLAlchemy + Alembic + Postgres) against the already-designed schema (`docs/thesis/schema/raw-schema.sql`), API contracts (`docs/thesis/schema/api-contracts.md`), and decisions 001–013 in `docs/decisions.md`. Implemented test-first against the 27-case plan in `docs/thesis/05-testing-and-results.md` — each milestone below flips a group of those cases from Pending to Pass, and the file is updated in place as that happens.

## Reusable assets

| Asset | Path | How it's reused |
| :--- | :--- | :--- |
| Full schema (7 tables) | `docs/thesis/schema/raw-schema.sql` | Source of truth for the Alembic initial migration — SQLAlchemy models mirror these columns/constraints exactly, not redesigned |
| API contract | `docs/thesis/schema/api-contracts.md` | Source of truth for every endpoint's request/response shape |
| Data dictionary | `docs/thesis/schema/data-dictionary.md` | Per-column rationale, used to decide validation rules (e.g. CHECK constraints → Pydantic validators) |
| Test case table | `docs/thesis/05-testing-and-results.md` | Test IDs (BAL-, SPL-, SET-, EXP-, OFF-) map directly to pytest test function names |

No existing backend code to reuse — this is a from-scratch scaffold (first backend code in the repo).

## Project layout (established in M1, used throughout)

```
backend/
  app/
    main.py            # FastAPI app, router registration
    config.py           # env-based settings (DB URL, JWT secret, eSewa sandbox creds)
    db.py                # SQLAlchemy engine/session
    auth.py              # password hashing, JWT issue/verify
    models/              # SQLAlchemy ORM models, one module per table
    schemas/             # Pydantic request/response models
    routers/             # one module per resource (auth, groups, expenses, balances, settlements)
    services/
      balance_engine.py   # pure function, no DB/I/O — net balance + debt simplification
      esewa_client.py      # sandbox initiate/verify HTTP calls
  alembic/
    versions/
  tests/
    conftest.py           # DB fixtures (Postgres test DB, transactional rollback per test)
    test_auth.py
    test_groups.py
    test_expenses.py
    test_balance_engine.py   # no DB fixture needed — pure function tests
    test_settlements.py
  requirements.txt
  alembic.ini
  docker-compose.yml     # local Postgres for dev + tests
  .env.example
```

**Why the balance engine has no DB dependency**: it's designed as a pure function (list of expenses/splits/settlements in, list of simplified payments out), so BAL-1..9 (including the property-based tests) run as fast, deterministic unit tests with no database at all — matching the test strategy in Chapter 5 §5.1.

**Test DB strategy**: integration tests (groups, expenses, settlements, offline-idempotency) run against a real Postgres instance (via `docker-compose.yml`, a disposable `hisab_kitab_test` database), each test wrapped in a transaction that's rolled back — not SQLite, since the schema uses Postgres-specific `gen_random_uuid()` and this avoids a dialect-compatibility gap between test and prod.

A root `CLAUDE.md` will be added in M1 recording the stack and verify commands (`cd backend && python -m pytest`), so this and future sessions have one place to check instead of re-deriving it.

## Milestones

### M1 — Project scaffold + Auth (FR1)
- [x] Scaffold `backend/` layout above; `requirements.txt` (fastapi, uvicorn, sqlalchemy, alembic, psycopg2-binary, pyjwt, bcrypt, pydantic-settings, pytest, httpx, hypothesis) — switched from passlib to bcrypt directly (see note below)
- [x] `docker-compose.yml` with a Postgres service for local dev/test (plus a separate `db_test` service on :5433)
- [x] Alembic initial migration creating all 7 tables exactly per `raw-schema.sql`, including the `ck_users_identifier` CHECK constraint
- [x] SQLAlchemy models for all 7 tables (even though only `users` has endpoints yet) — the full schema is already designed, so the migration and models are written once, not incrementally re-migrated per milestone
- [x] `POST /auth/register`, `POST /auth/login` per `api-contracts.md`; JWT issue/verify; password hashing (bcrypt directly)
- [x] Root `CLAUDE.md` recording stack + verify command
- [x] Tests: AUTH-1 through AUTH-7 (register success, duplicate email rejected, login success, login wrong password rejected, protected-route-without-JWT rejected, protected-route-with-JWT succeeds, register-without-contact rejected) — added to `05-testing-and-results.md` as new §5.2
- [x] Verify: `python -m pytest` passes (7/7); `alembic upgrade head` runs cleanly against the docker-compose Postgres, idempotent on rerun
- [x] testing.md section

**Deviations from the original milestone text** (plan-change protocol, logged here since they're implementation detail, not scope changes):
- `passlib[bcrypt]` → plain `bcrypt` library: passlib 1.7.4 is incompatible with bcrypt ≥4.1's API (`module 'bcrypt' has no attribute '__about__'`, then a password-length ValueError) — a real bug caught by the AUTH-1 test, not a stylistic choice. passlib is unmaintained upstream; bcrypt directly is simpler and avoids pinning an old transitive dependency indefinitely.
- Added a global `HTTPException` handler in `main.py`: FastAPI's default behavior wraps a raised exception's `detail` under a `{"detail": ...}` key, which silently violated the `{"error": {"code", "message"}}` shape from `api-contracts.md` — caught by AUTH-7 failing until fixed.
- `sudo apt install python3.12-venv` and `sudo usermod -aG docker $USER` were one-time environment prerequisites the user ran themselves (no sudo access from here); noted in `CLAUDE.md` setup steps for future reference.

### M2 — Groups & membership (FR2)
- [x] `POST /groups`, `GET /groups`, `GET /groups/{group_id}` per `api-contracts.md`
- [x] Membership check helper (`app/services/membership.py`, used by later milestones' split/settlement validation)
- [x] Tests: GROUP-1 through GROUP-6 (create with members, list own only, get detail, non-member denied, unknown member_id rejected, nonexistent group → 404) — added to `05-testing-and-results.md` as §5.3
- [x] Verify + testing.md section

No deviations this milestone — matched the plan as written.

### M3 — Expenses: create/list/edit/soft-delete (FR3, FR8, decisions 003, 013)
- [x] `POST /groups/{group_id}/expenses` (equal + exact split, server-side sum validation, group-membership cross-check), `GET /groups/{group_id}/expenses` (excludes soft-deleted), `PATCH /expenses/{expense_id}` (writes `expense_edits` snapshot first), `DELETE /expenses/{expense_id}` (soft-delete only)
- [x] Tests: SPL-1..5, EXP-1..4 (flips these 9 rows in `05-testing-and-results.md` from Pending to Pass)
- [x] Verify + testing.md section

**Deviations** (plan-change protocol):
- Chapter 5 labeled SPL-1..5 as "Unit" tests, but the plan only wrote API-level tests for them. Added genuine pure-function unit tests (`tests/test_splits_unit.py`, no DB) for `app/services/splits.py` directly, alongside the existing API-level tests — the §5.5 heading and note were updated to reflect both layers rather than silently relabeling the Pending rows to Pass without the unit coverage the plan actually promised.
- Added a `splits` SQLAlchemy relationship (`Expense.splits` / `ExpenseSplit.expense`) that wasn't explicitly called out in the plan — needed for `ExpenseOut`'s response shape (api-contracts.md expects splits embedded in the expense response) to serialize from the ORM object. No schema/migration change (relationship is Python-side only).

### M4 — Balance engine (FR4, decision 009)
- [x] `services/balance_engine.py`: pure function — net balance + greedy debt-simplification (§2.4); `services/balance_loader.py` bridges DB rows to its plain-data input
- [x] `GET /groups/{group_id}/balances` wiring the engine to real expense/split/settlement data, filtering `deleted_at IS NULL` and `status='confirmed'` settlements
- [x] Tests: BAL-1 through BAL-9, including hypothesis-based property tests for BAL-5 (conservation) and BAL-6 (sign invariant) (flips 9 rows)
- [x] Verify + testing.md section

**Deviations**:
- BAL-5/6's property tests generate random *net-balance deltas* directly (forced to sum to zero) rather than random *expenses/splits* as the original Ch.5 wording suggested. `compute_net_balances` is a thin linear pass before `simplify_debts` does the actual interesting work, so testing `simplify_debts` directly against arbitrary net-balance dicts is a more general property test than generating expenses first — but it is a narrower "input" than literally described, so the Ch.5 wording was corrected to say what was actually tested rather than leaving the stronger-but-different claim unstated.
- BAL-8/9 are integration tests that write a `Settlement` row directly via the DB session (`db_session` fixture), since the settlement-creation API doesn't exist until M5. This is temporary scaffolding for the test, not a workaround in the production code path.

### M5 — Settlement flow with eSewa sandbox (FR5, decisions 010, 011, 012)
- [ ] `services/esewa_client.py`: sandbox initiate-payment + verify calls against eSewa's documented test endpoints
- [ ] `POST /groups/{group_id}/settlements` (server-computes amount from the balance engine, rejects zero/wrong-direction per decision 011)
- [ ] `POST /settlements/esewa/callback` (idempotency check first per decision 012, then verify + mark confirmed/failed)
- [ ] Tests: SET-1 through SET-7, with the eSewa HTTP calls mocked (httpx mock) for deterministic CI runs, plus one manual-checklist item for the real sandbox checkout (§5.7, not automated) (flips 7 rows)
- [ ] Verify + testing.md section

### M6 — Offline sync idempotency (FR7 backend half, decision 006)
- [ ] Extend `POST /groups/{group_id}/expenses` to accept an optional client-supplied `id`; if that `id` already exists, return the existing expense instead of erroring or duplicating
- [ ] Tests: OFF-1, OFF-2 (flips 2 rows; OFF-3 is Flutter-side local cache, out of this plan's scope — noted as a follow-up task once the Flutter client work starts)
- [ ] Verify + testing.md section

## Open questions

None blocking M1. If eSewa's actual sandbox documentation (to be read in M5) differs materially from the assumed request/response shape in `api-contracts.md`, that's a plan-change-protocol pause at that point, not now.
