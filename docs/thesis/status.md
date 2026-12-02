# Hisab Kitab — Thesis & Build Status

Project: Hisab Kitab — Nepali bill-splitting app (Splitwise-style)
Stack: Flutter (frontend) + Python REST API (backend)
Novelty angle: Nepali payment integration (eSewa sandbox API, auto-confirmed), NPR + Bikram Sambat + Nepali-language UX, offline-first/low-data design

| Chapter / Section | Status | Linked Diagrams | Code Synced |
| :--- | :--- | :--- | :--- |
| Ch 1: Introduction | ✅ Drafted (updated for decision 010) | — | — |
| Ch 2: Literature Review | ✅ Drafted (web research, Dec 2026; updated for decision 010) | — | — |
| Ch 3: System Design | ✅ Drafted (prose + diagrams; updated for decision 010) | ERD, Architecture, DFD-0, DFD-1 all done | raw-schema.sql drafted, not yet applied to a real DB |
| Ch 4: Implementation | 📝 API contracts drafted (eSewa sandbox initiate+callback) | api-contracts.md done | Flutter scaffold only (no backend yet) |
| Ch 5: Testing | 📝 Test plan drafted (27 cases), execution pending | — | No tests yet — plan precedes code (test-first) |
| Ch 6: Conclusion | ⏳ Pending | — | — |

## Settled scope (see docs/decisions.md 001-013)
Users → Groups → Members → Expenses → Splits, equal/exact splitting with edit/soft-delete + audit trail (013), pairwise balance with debt simplification, JWT auth, eSewa sandbox settle-up with server-computed amount (011) and idempotent auto-confirm callback (010, 012; supersedes the earlier QR-based manual design, 004), NPR/Bikram-Sambat formatting (English UI text), offline read-cache + queued writes (no conflict resolution).

## Next logical step
Chapters 1, 2, and 3 are drafted and reflect decisions 010-013 (eSewa sandbox settlement, server-computed settlement amount, idempotent callback, expense edit/soft-delete with audit trail) across all diagrams, schema, and API contracts. Real gateway credentials and Khalti/IME Pay support remain explicit future work. Important finding from Ch.2 research: Mintro (Nepal app) and wallet-embedded "Split Bills" features in Namaste Pay/Hamro Pay are closer prior art than initially assumed — worth a hands-on look at those apps before the viva, since Ch.2 is built from app-store listings and press coverage, not firsthand testing.

Chapter 5's test plan (27 test cases across balance engine, split validation, settlement flow, expense edit/delete, offline sync) is now drafted test-first, before any code exists — see `docs/thesis/05-testing-and-results.md`. This is the natural spec to build the Python backend against test-first (TDD): backend scaffolding via `/my-planner` should implement each milestone against its corresponding test-case rows, flipping their Status from Pending to Pass/Fail as it goes, rather than writing tests after the fact. Chapter 4 (Implementation prose/pseudocode) and Chapter 6 (Conclusion) remain fully pending and depend on real implementation + results.

Remaining:
- `/my-planner` — scaffold the Python backend (milestoned: auth → groups/expenses → balances → settlements) against raw-schema.sql and api-contracts.md. This is the biggest remaining lane of work and unblocks Chapters 4-5 (Implementation, Testing) with real results instead of placeholders.
