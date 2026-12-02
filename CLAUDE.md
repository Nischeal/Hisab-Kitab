# Hisab Kitab

Nepali bill-splitting app (Splitwise-style), built as a semester project with an accompanying thesis. See `docs/decisions.md` for the full decision log and `docs/thesis/` for the thesis chapters, schema, and diagrams.

## Stack

- **Frontend**: Flutter (repo root — `lib/`, `pubspec.yaml`)
- **Backend**: Python / FastAPI + SQLAlchemy + Alembic + PostgreSQL, in `backend/`

## Backend: setup and verify

```
cd backend
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
docker compose up -d db db_test   # dev DB on :5432, test DB on :5433
alembic upgrade head              # apply migrations to the dev DB
python -m pytest                  # run the test suite (uses db_test on :5433)
```

If `docker compose` fails with a permission error, your user isn't in the `docker` group — run `sudo usermod -aG docker $USER` and open a new shell.

## Conventions

- Every non-trivial design/scope decision is logged in `docs/decisions.md`, numbered sequentially; newest supersedes, cites the number it supersedes.
- The schema, API contracts, and diagrams in `docs/thesis/` are the source of truth for what the backend implements — SQLAlchemy models and Alembic migrations should match `docs/thesis/schema/raw-schema.sql` exactly, not diverge from it.
- The test plan in `docs/thesis/05-testing-and-results.md` is written test-first; implementation work flips its `Status` column from `Pending` to `Pass`/`Fail` as each case is implemented, rather than writing tests after the fact.
- **No AI attribution** in commit messages or PR descriptions in this repo (no `Co-Authored-By: Claude...` or similar trailers).
