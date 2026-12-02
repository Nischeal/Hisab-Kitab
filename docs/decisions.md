# Decisions

## 001 — Decision log established (2026-12-02)

- Starting a running decision log for Hisab Kitab rather than a one-time summary, so rationale is citable from the thesis and future sessions.

## 002 — MVP scope: core clone + all 3 differentiators, shallow (2026-12-02)

- MVP = core Splitwise features (users, groups, expenses, equal/unequal splits, balances, settle-up) PLUS all three differentiators implemented at shallow/partial depth rather than picking just one to build deeply:
  - Nepali payment integration — sandbox/limited integration (e.g. one gateway, test mode), not full production payment flow for all three.
  - Local currency/UX — NPR formatting + Bikram Sambat dates + Nepali language on key screens, not full i18n coverage.
  - Offline-first/low-data — basic local caching and queued sync, not full conflict-resolution/offline-first architecture.
- Rationale: broader thesis coverage (all three novelty pillars demonstrable, not just one) is preferred over depth on a single pillar, accepting the added scheduling risk of spreading effort across three partial features instead of one complete one.
- Supersedes: none.

## 003 — Split types: equal + exact amount only (2026-12-02)

- MVP supports two split types per expense: equal split among selected members, and exact-amount entry per member (payer specifies how much each person owes).
- Percentage-based splitting is explicitly out of MVP scope (future work).
- Rationale: covers the bulk of real-world Splitwise usage while keeping split-validation logic simple (no percentage-sums-to-100 / rounding edge cases to handle under time pressure).

## 004 — Payment integration: generic bank/wallet QR, not a gateway API (2026-12-02)

- The "Nepali payment integration" differentiator is implemented as QR generation (static or dynamic) encoding the settling amount and payee details, which the payer scans in their own banking/wallet app (eSewa, Khalti, mobile banking, etc.) to pay.
- No merchant account or gateway API (eSewa/Khalti merchant API) integration in MVP.
- Consequence: there is no automated payment confirmation webhook. Settle-up status must be marked manually by a user (e.g. payer confirms "I paid" or payee confirms "I received") after scanning the QR — this is a manual trust-based step, not a verified transaction.
- Rationale: avoids merchant account approval/sandbox setup overhead for a semester timeline; still demonstrates a Nepal-specific payment UX in the thesis and demo.

## 005 — Groups-only expense model, no standalone 1-on-1 expenses (2026-12-02)

- Every expense belongs to a group (even a "group" of just two people). No separate standalone-expense entity/path.
- Rationale: one clear entity chain (Users → Groups → Members → Expenses → Splits) keeps the ERD and API simpler; a 1-on-1 expense is just a 2-member group.

## 006 — Offline support: read cache + queued writes, no conflict resolution (2026-12-02)

- MVP caches last-fetched groups/expenses locally on-device (SQLite/Hive) for offline viewing. Expenses created while offline are queued locally and synced to the backend when connectivity returns.
- Explicitly out of scope: conflict resolution for concurrent edits (assume one active editor per group at a time); this is a stated limitation, not a bug to fix.
- Rationale: delivers a real "offline-first" demo (view + create while offline) without building distributed-conflict handling under semester time pressure.

## 007 — Localization: NPR + Bikram Sambat formatting, UI text stays English (2026-12-02)

- All currency values display as NPR (Rs.) and all dates display in Bikram Sambat throughout the app.
- UI labels/strings remain in English for MVP; full Nepali-language translation (flutter_localizations, language switcher) is out of scope, noted as future work.
- Rationale: delivers the most visible/demoable part of "local UX" (money and dates, which every screen shows) without a full translation pass across all screens.

## 008 — Auth: email/phone + password with JWT sessions (2026-12-02)

- Register/login endpoints issue a JWT; Flutter client stores it securely (e.g. flutter_secure_storage) and attaches it to subsequent API requests.
- No OTP/SMS provider dependency for MVP (noted as future work for phone-first onboarding).
- Rationale: no third-party cost/setup dependency, straightforward to document as API contracts in Ch.4.

## 009 — Balance algorithm: pairwise net balance with debt simplification (2026-12-02)

- Per group, compute net amount each member owes/is owed relative to every other member, then apply debt-simplification (e.g. A owes B 100 and B owes C 100 simplifies to A owes C 100) so settle-up shows the minimum set of payments needed.
- Rationale: matches real Splitwise behavior and gives a concrete algorithm with pseudocode to document in Chapter 4 (Implementation).

## 010 — Payment integration: eSewa sandbox API with auto-confirm callback (2026-12-02)

- Supersedes 004. The "Nepali payment integration" differentiator is now implemented via eSewa's sandbox/test-mode payment API, not a generic QR: the backend calls eSewa's sandbox initiate-payment endpoint, the client opens eSewa's test checkout, and on eSewa's verification callback the backend automatically marks the settlement `confirmed` — no manual "mark as paid" step.
- Real (production) gateway credentials are explicitly future work; MVP runs entirely against eSewa's publicly documented sandbox/test credentials. Khalti and other gateways are also future work (decision 002's "all three differentiators, shallow" still holds — this is sandbox-depth, not production-depth).
- Consequence: `settlements.method` becomes gateway-specific (`'esewa'` rather than `'qr'`), and a `gateway_ref`/transaction-id field is needed to store eSewa's transaction reference for the data dictionary and for Chapter 5 test evidence (a verifiable callback payload, not just a user's claim).
- Rationale: a sandbox API callback is a strictly stronger demo and thesis artifact than a self-generated QR with manual confirmation — it shows an actual verified transaction (even if in test mode) rather than a trust-based manual step, directly rebutting literature-review finding (§2.3) that Mintro and generic-QR approaches lack verified settlement.

## 011 — Settlement amount is server-recomputed, not client-trusted (2026-12-02)

- `POST /groups/{group_id}/settlements` no longer accepts a client-supplied `amount`. The server looks up the current pairwise balance between `from_user` and `to_user` (via the balance engine, decision 009) and uses that as the settlement amount. If the computed balance is zero or the direction doesn't match (e.g. `from_user` doesn't actually owe `to_user`), the request is rejected with a validation error.
- Rationale: prevents a client bug or tampered request from creating a settlement — and therefore an eSewa sandbox payment (decision 010) — for an amount that doesn't match what's actually owed. Trusting client-sent financial amounts is a correctness gap not acceptable once a real payment flow (even sandbox) is attached to it.

## 012 — eSewa callback handler must be idempotent (2026-12-02)

- The `/settlements/esewa/callback` handler checks the settlement's current `status` before applying a confirmation or failure. If the settlement is already `confirmed` or `failed`, a repeat callback for the same transaction is a no-op that returns the existing state, rather than reprocessing (e.g. re-incrementing anything, double-logging, resending any notification).
- Rationale: webhook/callback delivery is commonly at-least-once, not exactly-once (payment gateways, including eSewa, may retry a callback); without this check, a retried callback could cause duplicate side effects. This is a concrete, testable case for Chapter 5.

## 013 — Expenses support edit and soft-delete, with an audit trail (2026-12-02)

- Expenses can be edited (description, amount, split_type, participants/splits) or soft-deleted by the payer after creation. Soft-delete sets `expenses.deleted_at`; it is never a hard SQL `DELETE`. Soft-deleted expenses are excluded from balance computation (decision 009) and from the default expense list, but remain in the database.
- Each edit records a snapshot of the expense's previous top-level state (description, amount, split_type, expense_date_bs) in a new `expense_edits` table before applying the change, giving a reconstructable history of what changed, when, and by whom. Individual prior split amounts are not separately versioned in MVP (only the top-level snapshot) — a stated scope boundary, not an oversight.
- Rationale: a bill-splitting ledger that can't correct a mistyped amount is not practically usable, and "financial records are never hard-deleted, only soft-deleted with an audit trail" is a clean, testable, citable non-functional requirement (NFR5) for Chapter 3/5 — directly relevant given decision 010 now ties a verified payment transaction to settlement history.
