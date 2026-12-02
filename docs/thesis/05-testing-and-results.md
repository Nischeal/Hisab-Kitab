# Chapter 5: Testing and Results

## 5.1 Test Strategy

Test cases were designed before implementation (test-first), targeting each functional/non-functional requirement from Chapter 3 at the level most likely to catch a real defect:

- **Unit tests** for pure, stateless logic: the balance/debt-simplification engine (FR4, decision 009) and split validation (FR3, decision 003). These are deterministic functions with no I/O, so property/invariant-based tests are used alongside example-based ones — the goal is to check the *properties* a correct result must have, not just a handful of hand-picked inputs, since debt simplification has a combinatorial input space (§2.4: the general minimum-transaction-count version is NP-complete).
- **Integration tests** for anything touching the database or crossing a service boundary: expense CRUD with soft-delete (FR8), the settlement initiate/callback flow (FR5, decisions 010-012), and offline sync idempotency (FR7, decision 006).
- **Manual/exploratory testing** for the Flutter client's offline behavior and the actual eSewa sandbox checkout UI, since these depend on real network conditions and a third-party test environment that's awkward to fully automate.

Results below are recorded as test cases are implemented and run; `Status` is `Pending` until actual implementation exists (see `docs/thesis/status.md`).

## 5.2 Auth (Integration)

Added during backend scaffolding M1 — FR1 wasn't broken into explicit test cases in the original plan; these supplement it.

| ID | Case | Input | Expected | Status |
| :--- | :--- | :--- | :--- | :--- |
| AUTH-1 | Register success | Valid name/email/password | `201`, token returned | Pass |
| AUTH-2 | Duplicate email rejected | Register twice with same email | `409 ALREADY_EXISTS` | Pass |
| AUTH-3 | Login success | Correct identifier/password | `200`, token + user returned | Pass |
| AUTH-4 | Login wrong password rejected | Correct identifier, wrong password | `401 INVALID_CREDENTIALS` | Pass |
| AUTH-5 | Protected route without JWT rejected | No `Authorization` header | `403` | Pass |
| AUTH-6 | Protected route with valid JWT succeeds | Valid bearer token | `200` | Pass |
| AUTH-7 | Register without email or phone rejected | Neither field provided | `400 VALIDATION_ERROR` | Pass |

## 5.3 Groups (Integration)

Added during backend scaffolding M2 — FR2 wasn't broken into explicit test cases in the original plan; these supplement it.

| ID | Case | Input | Expected | Status |
| :--- | :--- | :--- | :--- | :--- |
| GROUP-1 | Create group with members | Creator + one other member_id | `201`, members list contains both | Pass |
| GROUP-2 | List own groups only | Two users each create a group | `GET /groups` for user A returns only A's group | Pass |
| GROUP-3 | Get group detail | Valid group, member requesting | `200` with group name + members | Pass |
| GROUP-4 | Non-member denied | A member of a different group requests this group's detail | `403 FORBIDDEN` | Pass |
| GROUP-5 | Unknown member_id rejected | `member_ids` includes a UUID with no matching user | `400 VALIDATION_ERROR`, group not created | Pass |
| GROUP-6 | Get nonexistent group | Random UUID | `404 NOT_FOUND` | Pass |

## 5.4 Balance Engine (Unit)

BAL-1..7 are pure unit tests against `app/services/balance_engine.py` (`compute_net_balances` + `simplify_debts`), no DB. BAL-8/9 need real soft-deleted/settlement data, so they're integration tests (`tests/test_balances_integration.py`) run through the actual API — settlements are written directly via the DB session since the settlement API itself doesn't exist until M5.

| ID | Case | Input | Expected | Status |
| :--- | :--- | :--- | :--- | :--- |
| BAL-1 | Simple two-person debt | A paid 1000, split equally with B | B owes A 500 | Pass |
| BAL-2 | Already balanced group | Every member's net is 0 | No settlements suggested (empty result) | Pass |
| BAL-3 | Circular debt collapses | A owes B 100, B owes C 100, C owes A 100 (net balances all 0) | No settlements suggested — not 3 separate payments | Pass |
| BAL-4 | Transitive simplification | A owes B 100; B owes C 100 (B's net is 0) | Result is "A owes C 100" directly, not "A owes B" + "B owes C" | Pass |
| BAL-5 | Conservation invariant (property test) | Randomly generated net-balance deltas across 3 members, forced to sum to zero | Sum of all suggested settlement amounts equals sum of all positive net balances | Pass |
| BAL-6 | Sign invariant (property test) | Same generation as BAL-5 | No member with a net-positive balance appears as a payer (`from_user`); no member with a net-negative balance appears as a payee (`to_user`) | Pass |
| BAL-7 | Confirmed settlement reduces balance | A owes B 500; a confirmed settlement of 500 from A to B exists | Net balance between A and B is 0 | Pass |
| BAL-8 | Pending/failed settlement does not affect balance | Same as BAL-7 but settlement status is `pending` or `failed` | Net balance is unchanged (still 500) — confirms decision 011's premise that only confirmed settlements count | Pass |
| BAL-9 | Soft-deleted expense excluded | An expense is soft-deleted (decision 013) | Balance computation ignores it entirely, as if it never existed | Pass |

## 5.5 Split Validation (Unit + Integration)

SPL-1 through SPL-4 are tested twice: as pure unit tests directly against `app/services/splits.py` (no DB — `tests/test_splits_unit.py`), and again at the API level through `POST /groups/{group_id}/expenses` (`tests/test_expenses.py`), since the original plan's "Unit" label undersold what was actually needed — the membership cross-check in SPL-5 is inherently an integration concern (it needs `group_members` data), so that one is integration-only.

| ID | Case | Input | Expected | Status |
| :--- | :--- | :--- | :--- | :--- |
| SPL-1 | Equal split, evenly divisible | 900 split among 3 members | Each owes exactly 300 | Pass |
| SPL-2 | Equal split, remainder assignment | 100 split among 3 members (33.33 repeating) | Each non-payer share rounds to 33.33; remainder assigned to payer per decision 003's resolution rule | Pass |
| SPL-3 | Exact split sums correctly | Splits of 400 + 600 for amount 1000 | Accepted | Pass |
| SPL-4 | Exact split sum mismatch rejected | Splits of 400 + 500 for amount 1000 | `400 VALIDATION_ERROR`, expense not created | Pass |
| SPL-5 | Participant not a group member rejected | Split includes a user_id not in `group_members` | `400 VALIDATION_ERROR` (server-side cross-check, §3.4.2) | Pass |

## 5.6 Settlement Flow (Integration)

| ID | Case | Input | Expected | Status |
| :--- | :--- | :--- | :--- | :--- |
| SET-1 | Settlement amount is server-computed | Client POSTs `{from_user, to_user}` with no amount, actual balance is 350 | Settlement created with `amount=350`; eSewa initiate call uses 350 | Pending |
| SET-2 | Zero-balance settlement rejected | `from_user`/`to_user` pair has net balance 0 | `400 VALIDATION_ERROR`, no settlement row created (decision 011) | Pending |
| SET-3 | Wrong-direction settlement rejected | `from_user` is actually owed money by `to_user`, not the reverse | `400 VALIDATION_ERROR` | Pending |
| SET-4 | Successful callback confirms settlement | eSewa callback with success status and a `refId` | `status='confirmed'`, `gateway_ref=refId`, `confirmed_at` set | Pending |
| SET-5 | Duplicate callback is a no-op | Same successful callback (same `refId`) delivered twice | Second call returns the existing `confirmed` state unchanged; `confirmed_at` does not change between the two responses (decision 012) | Pending |
| SET-6 | Callback after failure is a no-op | Settlement already `status='failed'`; a late success callback arrives | State remains `failed` (first terminal state wins — once resolved, idempotency check short-circuits regardless of the new callback's content) | Pending |
| SET-7 | Failed sandbox payment recorded | eSewa callback reports cancellation/failure | `status='failed'`, `gateway_ref` set if provided | Pending |

## 5.7 Expense Edit / Soft-Delete (Integration)

| ID | Case | Input | Expected | Status |
| :--- | :--- | :--- | :--- | :--- |
| EXP-1 | Edit records audit snapshot | PATCH amount from 500 to 600 | New `expense_edits` row with `previous_amount=500`; `expenses.amount=600`, `updated_at` bumped | Pass |
| EXP-2 | Soft-delete excludes from listing | DELETE an expense, then GET group expenses | Deleted expense absent from the response | Pass |
| EXP-3 | Soft-delete is not physical | Same as EXP-2 | Row still exists in `expenses` table with `deleted_at` set (verified at DB level, not via API) | Pass |
| EXP-4 | Edit by non-payer rejected | A group member who is not `paid_by` attempts PATCH | `403 Forbidden` | Pass |

## 5.8 Offline Sync (Integration)

| ID | Case | Input | Expected | Status |
| :--- | :--- | :--- | :--- | :--- |
| OFF-1 | Client-generated UUID accepted once | POST expense with a client-supplied `id` while "offline", then synced | Expense created with that exact `id` | Pending |
| OFF-2 | Retry with same ID is idempotent | Same request replayed (simulating a retried queued write after a flaky reconnect) | No duplicate expense created; second response returns the already-created expense | Pending |
| OFF-3 | Read cache serves data with no connection | App opened in airplane mode after a prior successful sync | Previously loaded groups/expenses/balances are visible | Pending |

## 5.9 Manual/Exploratory Test Checklist

- [ ] eSewa sandbox checkout completes end-to-end from the Flutter webview (real sandbox credentials, not mocked).
- [ ] App remains usable (no crash, clear messaging) when connectivity drops mid-session.
- [ ] Bikram Sambat dates and NPR formatting are visually correct across all screens showing an amount or date.
- [ ] Concurrent-edit scenario (decision 006's stated limitation) is demonstrated and documented as a known limitation, not silently broken.

## 5.10 Results Summary

Pending implementation. This section will be populated with pass/fail counts and any defects found/fixed, once Chapters 4's implementation exists to run these cases against.
