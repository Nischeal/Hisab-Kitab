# API Contracts

Base URL: `/api/v1`. Auth: `Authorization: Bearer <JWT>` header on all endpoints except register/login.

## Auth

### POST /auth/register
Request:
```json
{ "name": "Ram Shrestha", "email": "ram@example.com", "phone": null, "password": "secret123" }
```
Response `201`:
```json
{ "id": "uuid", "name": "Ram Shrestha", "email": "ram@example.com", "token": "jwt..." }
```

### POST /auth/login
Request: `{ "identifier": "ram@example.com", "password": "secret123" }`
Response `200`: `{ "token": "jwt...", "user": { "id": "uuid", "name": "Ram Shrestha" } }`

## Groups

### POST /groups
Request: `{ "name": "Pokhara Trip", "member_ids": ["uuid1", "uuid2"] }`
Response `201`: `{ "id": "uuid", "name": "Pokhara Trip", "members": [ ... ] }`

### GET /groups
Response `200`: list of groups the authenticated user is a member of.

### GET /groups/{group_id}
Response `200`: group detail including members list.

## Expenses

### POST /groups/{group_id}/expenses
Request (equal split):
```json
{
  "description": "Dinner",
  "amount": 1200.00,
  "paid_by": "uuid",
  "split_type": "equal",
  "participant_ids": ["uuid1", "uuid2", "uuid3"],
  "expense_date_bs": "2082-08-17"
}
```
Request (exact split):
```json
{
  "description": "Groceries",
  "amount": 1000.00,
  "paid_by": "uuid",
  "split_type": "exact",
  "splits": [ { "user_id": "uuid1", "amount_owed": 400.00 }, { "user_id": "uuid2", "amount_owed": 600.00 } ],
  "expense_date_bs": "2082-08-17"
}
```
Validation: for `exact`, sum of `splits[].amount_owed` must equal `amount` (400 error otherwise). For `equal`, server derives even shares from `participant_ids`, with any rounding remainder assigned to `paid_by`.

Response `201`: created expense with resolved `expense_splits`.

Offline note: client may generate the expense's `id` (UUID) locally and queue this request; server accepts a client-supplied `id` if provided and not already present (idempotent retry-safe), per decision 006.

### GET /groups/{group_id}/expenses
Response `200`: list of non-deleted expenses in the group (`deleted_at IS NULL`), newest first.

### PATCH /expenses/{expense_id}
Authenticated as the expense's `paid_by` user.
Request: any subset of `{ description, amount, split_type, participant_ids | splits, expense_date_bs }`.

Server behavior: before applying changes, inserts a row into `expense_edits` with the expense's current (pre-edit) top-level values, then updates `expenses` (bumping `updated_at`) and replaces its `expense_splits` if the split changed. Re-validates split sums per decision 003.

Response `200`: the updated expense with its current splits.

### DELETE /expenses/{expense_id}
Authenticated as the expense's `paid_by` user. Sets `deleted_at = now()` — never a hard delete (decision 013). The expense is excluded from `GET /groups/{group_id}/expenses` and from all balance computation from this point on.

Response `204`.

## Balances

### GET /groups/{group_id}/balances
Response `200`:
```json
{
  "pairwise": [
    { "from_user": "uuid1", "to_user": "uuid2", "amount": 350.00 }
  ]
}
```
Computed per decision 009: net balances per pair, simplified so the list is the minimum set of payments needed, netting against any `settlements` with `status=confirmed`.

## Settlements

Implemented against eSewa's sandbox/test payment API (decision 010, supersedes the earlier generic-QR design). Settlement is a two-step flow: initiate (server calls eSewa sandbox, returns a checkout URL/form to the client) and callback (eSewa redirects/notifies the server, which verifies and marks the settlement).

### POST /groups/{group_id}/settlements
Request: `{ "from_user": "uuid1", "to_user": "uuid2" }` — note: no `amount` field (decision 011). The server looks up the current pairwise balance between `from_user` and `to_user` (via the balance engine) and uses that as the settlement amount; if the computed balance is zero, or `from_user` does not actually owe `to_user`, the request is rejected with a `400 VALIDATION_ERROR`.

Server then calls eSewa's sandbox initiate-payment endpoint with the computed amount and a unique product/transaction code (derived from the settlement's `id`), then returns the sandbox checkout details to the client.

Response `201`:
```json
{
  "id": "uuid",
  "status": "pending",
  "method": "esewa",
  "esewa_checkout": {
    "payment_url": "https://rc-epay.esewa.com.np/api/epay/main/v2/form",
    "fields": { "amt": 350.00, "txAmt": 0, "pid": "settlement-uuid", "scd": "EPAYTEST", "su": "...", "fu": "..." }
  }
}
```
The Flutter client opens `payment_url` with `fields` as a form POST (eSewa's sandbox checkout flow) inside a webview.

### POST /settlements/esewa/callback
Called by eSewa (success or failure redirect/webhook) after the user completes or cancels payment in the sandbox checkout — not called directly by the Flutter client.

Request (from eSewa): includes `pid` (the settlement id), `refId` (eSewa's transaction reference), and a status indicator.

Server behavior: **idempotency check first** (decision 012) — if the settlement's current `status` is already `confirmed` or `failed`, the handler returns that existing state immediately and does not reprocess (eSewa, like most payment webhooks, may deliver this callback more than once for the same transaction). Otherwise, it verifies the transaction against eSewa's sandbox verification endpoint using `refId`, then:
- On success: sets `status='confirmed'`, `gateway_ref=refId`, `confirmed_at=now()`.
- On failure/cancellation: sets `status='failed'`, `gateway_ref=refId` if present.

Response `200`: `{ "id": "uuid", "status": "confirmed", "gateway_ref": "...", "confirmed_at": "2026-12-03T10:00:00Z" }`

No manual "mark as paid" endpoint exists in this design — confirmation is driven entirely by eSewa's callback, which is the verifiable evidence used in Chapter 5 testing (an actual sandbox transaction reference, not a self-reported claim).

## Error format

All errors: `{ "error": { "code": "VALIDATION_ERROR", "message": "..." } }` with appropriate 4xx/5xx status.
