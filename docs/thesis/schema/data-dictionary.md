# Data Dictionary

Normalized to 3NF. All primary keys are UUIDs (generated client- or server-side) to support offline-created records (decision 006) without ID collisions once synced.

## users

| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| id | UUID | PK | Unique user identifier |
| name | VARCHAR(100) | NOT NULL | Display name |
| email | VARCHAR(255) | UNIQUE, NULLABLE | Login identifier (email or phone required, decision 008) |
| phone | VARCHAR(20) | UNIQUE, NULLABLE | Login identifier (email or phone required) |
| password_hash | VARCHAR(255) | NOT NULL | Bcrypt/argon2 hash, never plaintext |
| created_at | DATETIME | NOT NULL, DEFAULT now | Account creation timestamp |

## groups

| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| id | UUID | PK | Unique group identifier |
| name | VARCHAR(100) | NOT NULL | Group display name (e.g. "Hostel Mess", "Pokhara Trip") |
| created_by | UUID | FK → users.id, NOT NULL | Group creator |
| created_at | DATETIME | NOT NULL, DEFAULT now | Group creation timestamp |

## group_members

Junction table resolving the many-to-many between users and groups (decision 005: every expense belongs to a group).

| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| id | UUID | PK | Unique membership record id |
| group_id | UUID | FK → groups.id, NOT NULL | Group being joined |
| user_id | UUID | FK → users.id, NOT NULL | Member |
| joined_at | DATETIME | NOT NULL, DEFAULT now | When the user joined the group |

Constraint: UNIQUE(group_id, user_id) — a user can't join the same group twice.

## expenses

| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| id | UUID | PK | Unique expense identifier |
| group_id | UUID | FK → groups.id, NOT NULL | Group the expense belongs to |
| paid_by | UUID | FK → users.id, NOT NULL | Member who paid upfront |
| description | VARCHAR(255) | NOT NULL | What the expense was for |
| amount | DECIMAL(12,2) | NOT NULL, > 0 | Total amount in NPR |
| split_type | ENUM('equal','exact') | NOT NULL | Splitting method (decision 003) |
| expense_date_bs | VARCHAR(10) | NOT NULL | Bikram Sambat date, "YYYY-MM-DD" BS (decision 007) |
| created_at | DATETIME | NOT NULL, DEFAULT now | Record creation timestamp (server/sync time) |
| updated_at | DATETIME | NOT NULL, DEFAULT now | Last edit timestamp (decision 013) |
| deleted_at | DATETIME | NULLABLE | Soft-delete marker; non-null excludes the expense from balances and default listing (decision 013). Never a hard DELETE. |

## expense_edits

Audit trail of prior top-level expense state, written before each edit (decision 013). Split-level history is not separately versioned in MVP.

| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| id | UUID | PK | Unique edit-record identifier |
| expense_id | UUID | FK → expenses.id, NOT NULL | Expense that was edited |
| edited_by | UUID | FK → users.id, NOT NULL | Member who made the edit |
| previous_description | VARCHAR(255) | NOT NULL | Description before this edit |
| previous_amount | DECIMAL(12,2) | NOT NULL | Amount before this edit |
| previous_split_type | ENUM('equal','exact') | NOT NULL | Split type before this edit |
| previous_expense_date_bs | VARCHAR(10) | NOT NULL | Expense date (BS) before this edit |
| edited_at | DATETIME | NOT NULL, DEFAULT now | When this edit occurred |

## expense_splits

One row per member's share of an expense; sum of amount_owed for an expense must equal expenses.amount.

| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| id | UUID | PK | Unique split identifier |
| expense_id | UUID | FK → expenses.id, NOT NULL | Parent expense |
| user_id | UUID | FK → users.id, NOT NULL | Member who owes this share |
| amount_owed | DECIMAL(12,2) | NOT NULL, >= 0 | This member's share in NPR |

Constraint: UNIQUE(expense_id, user_id) — one split row per member per expense.

## settlements

Records a settle-up attempt between two members in a group, via eSewa's sandbox payment API with an automatic confirmation callback (decision 010, supersedes decision 004's QR approach).

| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| id | UUID | PK | Unique settlement identifier |
| group_id | UUID | FK → groups.id, NOT NULL | Group this settlement belongs to |
| from_user | UUID | FK → users.id, NOT NULL | Member paying |
| to_user | UUID | FK → users.id, NOT NULL | Member receiving |
| amount | DECIMAL(12,2) | NOT NULL, > 0 | Amount settled, in NPR. Server-computed from the current pairwise balance at initiation time, not client-supplied (decision 011) |
| method | ENUM('esewa') | NOT NULL, DEFAULT 'esewa' | Settlement method; only eSewa sandbox in MVP (decision 010); other gateways are future work |
| status | ENUM('pending','confirmed','failed') | NOT NULL, DEFAULT 'pending' | `confirmed` is set automatically by eSewa's verification callback, not a manual step; `failed` covers a callback reporting an unsuccessful/cancelled payment |
| gateway_ref | VARCHAR(100) | NULLABLE | eSewa's transaction reference/UUID from the sandbox callback, stored as verifiable evidence of the transaction (decision 010) |
| created_at | DATETIME | NOT NULL, DEFAULT now | When the sandbox payment was initiated |
| confirmed_at | DATETIME | NULLABLE | When eSewa's callback confirmed the payment |

## Derived data (not stored)

**Net balances** are computed at query time, not persisted: for each group, sum `expense_splits.amount_owed` owed by each member to the payer of each expense **where `expenses.deleted_at IS NULL`** (decision 013), net against any `settlements` with `status='confirmed'`, then apply debt simplification (decision 009). This avoids a stored-balance column going stale/out of sync with the expense/settlement history, and ensures soft-deleted expenses never affect balances or settlement amounts (decision 011).
