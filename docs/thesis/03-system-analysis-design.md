# Chapter 3: System Analysis and Design

## 3.1 Methodology

The system was designed decision-first: scope, data model, and API contracts were settled and recorded (see `docs/decisions.md`, decisions 001–013) before any implementation began, so that the data model, API, and academic documentation stay in sync rather than drifting apart as the project evolves. Design proceeded in the order: scope and feature boundaries → entity-relationship model → system architecture → process flows (DFD) → API contracts, each stage building on the one before it.

## 3.2 Requirements

### 3.2.1 Functional Requirements

- FR1: Users can register and log in with email or phone plus password.
- FR2: Users can create groups and add members to a group.
- FR3: Users can record an expense against a group, split equally among selected members or by exact amounts.
- FR4: The system computes, per group, the net amount each member owes or is owed relative to every other member, simplified to a minimum set of payments.
- FR5: Users can initiate a settlement; the server computes the amount from the current balance (not a client-supplied figure) and submits it via eSewa's sandbox payment API, automatically marking it confirmed upon eSewa's verified callback, with no manual confirmation step.
- FR6: All currency values are displayed in NPR; all expense dates are displayed in Bikram Sambat.
- FR7: Users can view previously-loaded groups and expenses, and create new expenses, without an active network connection; such changes sync when connectivity returns.
- FR8: The payer can edit or soft-delete an expense after creation; every edit is recorded in an audit trail, and a deleted expense is excluded from balances but never physically removed from the database.

### 3.2.2 Non-Functional Requirements

- NFR1 (Usability): Core flows (add expense, view balance, settle up) should be reachable within 2-3 taps from the group screen.
- NFR2 (Data integrity): Split amounts for an expense must always sum to the expense total; enforced at both client validation and server validation.
- NFR3 (Offline resilience): Expense creation while offline must not be lost; it is queued and retried, idempotently (decision 006, see §4 for the idempotency mechanism).
- NFR4 (Security): Passwords are stored as salted hashes, never plaintext; API access requires a valid JWT.
- NFR5 (Financial record integrity): Expenses are never hard-deleted; corrections happen via edit (with an audit trail) or soft-delete, so a group's financial history is always reconstructable. Settlement amounts are always server-computed from actual balances, never accepted from the client (decision 011).
- NFR6 (Idempotent external callbacks): Handlers for externally-triggered events (the eSewa payment callback) must tolerate at-least-once delivery without reprocessing or duplicating side effects (decision 012).

## 3.3 System Architecture

The system follows a client-server architecture: a Flutter mobile client communicates with a Python REST API backed by PostgreSQL. The client maintains a local cache and a queue of pending writes to support offline use (FR7); the backend exposes stateless, JWT-authenticated endpoints and owns all balance/debt-simplification logic so the client never has to reconcile balances independently across devices.

```mermaid
flowchart TB
    subgraph Client["Flutter Mobile App"]
        UI["UI Layer (screens, widgets)"]
        LocalCache["Local Cache (SQLite/Hive)\ngroups, expenses, queued writes"]
        SyncEngine["Sync Engine\n(queued-write replay on reconnect)"]
        Checkout["eSewa Sandbox Checkout\n(webview form POST)"]
    end

    subgraph Backend["Python REST API"]
        AuthSvc["Auth Service\n(register/login, JWT issue+verify)"]
        GroupSvc["Group/Expense Service\n(CRUD, split validation)"]
        BalanceSvc["Balance Engine\n(pairwise net + debt simplification)"]
        SettleSvc["Settlement Service\n(initiate payment, verify callback)"]
    end

    DB[("PostgreSQL\nusers, groups, group_members,\nexpenses, expense_splits, settlements")]
    Esewa[("eSewa Sandbox API\n(rc-epay.esewa.com.np)")]

    UI --> LocalCache
    UI --> Checkout
    LocalCache --> SyncEngine
    SyncEngine -- "HTTPS + JWT" --> AuthSvc
    SyncEngine -- "HTTPS + JWT" --> GroupSvc
    UI -- "HTTPS + JWT" --> BalanceSvc
    UI -- "HTTPS + JWT" --> SettleSvc

    AuthSvc --> DB
    GroupSvc --> DB
    BalanceSvc --> DB
    SettleSvc --> DB

    SettleSvc -- "1. initiate payment" --> Esewa
    Esewa -- "2. checkout form fields" --> SettleSvc
    Checkout -- "3. user completes payment" --> Esewa
    Esewa -- "4. callback: refId, status" --> SettleSvc
```

The Balance Engine is deliberately a backend-only responsibility: balances are derived from `expenses`/`expense_splits`/`settlements` at query time rather than cached on the client or stored as a column, so a client never displays a balance computed from stale or partially-synced local data (addresses NFR2).

## 3.4 Data Flow Diagrams

### 3.4.1 Level 0 (Context Diagram)

```mermaid
flowchart LR
    User(["User (Group Member)"])
    System["Hisab Kitab System"]
    Esewa(["eSewa Sandbox\n(payment gateway)"])

    User -- "Registers, creates groups,\nadds expenses, views balances" --> System
    System -- "Balances, expense history,\nsettlement status" --> User
    User -- "Completes sandbox checkout" --> Esewa
    Esewa -- "Payment callback\n(verified, auto-confirmed)" --> System
```

The context diagram reflects decision 010: settlement is mediated by eSewa's sandbox API rather than happening entirely outside the system. This is why settlement confirmation (§3.4.2, process 5.0) is driven by eSewa's callback rather than a manual user action — a change from the project's earlier generic-QR design (decision 004, superseded).

### 3.4.2 Level 1 (Process Decomposition)

```mermaid
flowchart TB
    User(["User"])

    P1["1.0 Manage Auth\n(register/login, issue JWT)"]
    P2["2.0 Manage Groups\n(create group, add/remove members)"]
    P3["3.0 Manage Expenses\n(add expense, validate splits)"]
    P4["4.0 Compute Balances\n(pairwise net + debt simplification)"]
    P5["5.0 Settle Up\n(initiate eSewa sandbox payment,\nverify callback, auto-confirm)"]

    D1[("D1 users")]
    D2[("D2 groups / group_members")]
    D3[("D3 expenses / expense_splits")]
    D4[("D4 settlements")]

    Esewa(["eSewa Sandbox"])

    User -- "credentials" --> P1
    P1 -- "JWT" --> User
    P1 <--> D1

    User -- "group name, member list" --> P2
    P2 <--> D2
    P2 -- "membership check" --> D1

    User -- "expense: amount, payer,\nsplit_type, members" --> P3
    P3 -- "validated splits" --> D3
    P3 -- "membership check" --> D2

    User -- "request balances" --> P4
    D3 --> P4
    D4 --> P4
    P4 -- "net balances per member" --> User

    User -- "initiate settle-up" --> P5
    P5 -- "checkout form (payment_url, fields)" --> User
    User -- "completes sandbox checkout" --> Esewa
    Esewa -- "callback: refId, status" --> P5
    P5 <--> D4
```

Process 3.0 depends on process 2.0's data store (group membership) to validate that split participants are actually group members before accepting an expense — this cross-check is the server-side half of NFR2.

## 3.5 Entity-Relationship Model

```mermaid
erDiagram
    USERS ||--o{ GROUP_MEMBERS : joins
    GROUPS ||--o{ GROUP_MEMBERS : has
    GROUPS ||--o{ EXPENSES : contains
    USERS ||--o{ EXPENSES : pays
    EXPENSES ||--o{ EXPENSE_SPLITS : splits_into
    USERS ||--o{ EXPENSE_SPLITS : owes
    GROUPS ||--o{ SETTLEMENTS : records
    USERS ||--o{ SETTLEMENTS : pays_settlement
    USERS ||--o{ SETTLEMENTS : receives_settlement
    EXPENSES ||--o{ EXPENSE_EDITS : has_edit_history
    USERS ||--o{ EXPENSE_EDITS : made_edit
```

(Full attribute-level ERD: `docs/thesis/diagrams/erd.mmd`.)

The schema is normalized to 3NF across seven entities: `users`, `groups`, `group_members` (resolves the users↔groups many-to-many), `expenses`, `expense_splits` (one row per member's share, resolving the expenses↔users many-to-many), `settlements`, and `expense_edits` (audit trail, decision 013). Primary keys are UUIDs rather than auto-increment integers specifically so a client can generate an expense's ID while offline and have it accepted idempotently once synced (FR7, NFR3) — an auto-increment scheme would require the server to assign the ID, which isn't possible before connectivity exists.

Balances are intentionally **not** a stored column on any entity; §3.3 explains why. Balance computation also filters out any expense with a non-null `deleted_at` (decision 013, NFR5), and a settlement's amount is computed from this same balance query rather than trusted from client input (decision 011). The full column-level data dictionary, including constraints and per-field rationale, is in `docs/thesis/schema/data-dictionary.md`, and the corresponding PostgreSQL DDL is in `docs/thesis/schema/raw-schema.sql`.

## 3.6 Design Rationale Summary

| Design decision | Section | Addresses |
| :--- | :--- | :--- |
| UUID primary keys | 3.5 | FR7, NFR3 (offline-created records) |
| Balance computed, not stored | 3.3, 3.5 | NFR2 (no stale-balance bugs) |
| Groups-only expense model (decision 005) | 3.5 | Simplicity — one entity chain, no nullable foreign keys |
| eSewa sandbox settlement, auto-confirm callback (decision 010, supersedes 004) | 3.4.1, 3.4.2 | Verified settlement evidence (`gateway_ref`); no manual confirmation step; production gateway credentials remain future work |
| Server-side split validation (decision 003) | 3.2.2, 3.4.2 | NFR2 (splits must sum to total) |
| Server-computed settlement amount, not client-supplied (decision 011) | 3.5 | NFR5 (financial record integrity) |
| Idempotent eSewa callback handling (decision 012) | 3.4.2 | NFR6 (tolerates at-least-once webhook delivery) |
| Soft-delete + audit trail for expenses (decision 013) | 3.5 | NFR5 (financial record integrity); FR8 |
