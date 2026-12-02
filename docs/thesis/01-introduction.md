# Chapter 1: Introduction

## 1.1 Background

Shared expenses are a routine part of group living and travel in Nepal — hostel and mess bills split among roommates, trip costs divided among friends, shared household purchases. These are typically tracked informally: a notebook, a shared spreadsheet, or memory. International tools such as Splitwise address the general problem of tracking who-owes-whom in a group, but they are not built around how money actually moves in Nepal. Settling a balance in Splitwise ends at a number on screen; the actual payment still has to happen through whatever channel the two people agree on, with no record fed back into the app. Dates, currency formatting, and connectivity assumptions are also designed for a different context than a Nepali user's day-to-day data and banking habits.

**Hisab Kitab** ("accounts/reckoning" in Nepali) is a bill-splitting application that keeps the core value of tools like Splitwise — tracking shared group expenses and computing who owes whom — while addressing three gaps a generic clone would leave open: how a user actually pays what they owe, how currency and dates are presented, and how the app behaves without a reliable data connection.

## 1.2 Problem Statement

Existing bill-splitting applications solve the accounting problem (recording expenses, computing balances) but leave three problems unresolved for a Nepali user:

1. **Settlement is disconnected from local payment methods.** A computed balance does not translate into an actual payment without the user leaving the app and coordinating manually; there is no record of *how* a debt was settled.
2. **Currency and date presentation assumes a non-Nepali context.** Amounts are not shown in NPR by convention, and dates are tracked in the Gregorian (AD) calendar rather than the Bikram Sambat (BS) calendar in common use for everyday reckoning in Nepal.
3. **Connectivity is assumed to be reliable.** Group expense entry and viewing typically require an active connection, which does not match intermittent or costly mobile data access, a common condition for students and shared-living groups.

This project builds a bill-splitting application that treats these three gaps as first-class design requirements rather than secondary features.

## 1.3 Objectives

1. Design and implement a group expense-tracking system supporting equal and exact-amount splitting, with pairwise balance computation and debt simplification (minimum set of payments to settle a group).
2. Implement a settlement flow against eSewa's sandbox payment API for the computed amount, with automatic confirmation recorded against the group's history once eSewa verifies the transaction.
3. Display all currency values in NPR and all dates in Bikram Sambat throughout the application.
4. Implement offline support allowing a user to view previously loaded group/expense data and create new expenses without an active connection, syncing queued changes once connectivity returns.
5. Ensure financial-record integrity: settlement amounts are always server-computed from actual balances rather than trusted from client input, expenses are corrected via edit or soft-delete (never a hard delete) with an audit trail, and externally-triggered events (the payment callback) are handled idempotently.
6. Document the system's design (data model, architecture, API contracts) and evaluate it against defined test cases.

## 1.4 Scope and Limitations

**In scope:**
- User registration/login (email or phone + password), group creation and membership, expense entry with equal/exact splitting and edit/soft-delete with an audit trail, pairwise balance computation with debt simplification, eSewa sandbox settlement (server-computed amount) with automatic, idempotent callback-driven confirmation, NPR/Bikram Sambat formatting, offline viewing and queued expense creation.

**Out of scope (stated limitations, not defects):**
- Percentage-based or itemized (receipt-line) splitting.
- Production gateway credentials and merchants beyond eSewa — the system integrates eSewa's publicly documented sandbox/test-mode API only; Khalti, IME Pay, and real-money transactions are future work.
- Full Nepali-language UI translation — UI text remains in English; only currency and date values are localized.
- Conflict resolution for concurrent offline edits to the same group — the system assumes one active editor per group at a time.
- Standalone (non-group) one-on-one expenses — every expense belongs to a group, including two-person groups.

These boundaries were set deliberately to keep all three differentiating features (payments, localization, offline support) demonstrable within a semester timeline, rather than building one of them to full production depth at the expense of the others.

## 1.5 Report Organization

Chapter 2 reviews existing bill-splitting tools and related work, identifying the specific gap this project fills. Chapter 3 presents the system architecture, data model (ERD, data dictionary), and process diagrams (DFD). Chapter 4 documents implementation details: core algorithms (balance computation, split validation) and API contracts. Chapter 5 presents test cases and results. Chapter 6 concludes with achieved objectives, limitations encountered, and future scope.
