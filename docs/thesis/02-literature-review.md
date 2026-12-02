# Chapter 2: Literature Review

## 2.1 Overview

This chapter reviews two categories of existing systems relevant to Hisab Kitab: (a) general-purpose group expense-tracking applications, exemplified by Splitwise and its direct alternatives, and (b) Nepal-specific digital wallets and apps that offer a bill-splitting feature. It also reviews the technical literature behind two of the project's core design problems: debt simplification and offline-first synchronization. The chapter closes with a comparison table and the specific gap this project addresses.

## 2.2 General-Purpose Group Expense Trackers

**Splitwise** is the dominant reference application in this space: users form groups, log shared expenses, and the app computes a net balance per member, simplifying debts to a minimal set of payments. Settlement itself happens outside the app — Splitwise records that a payment occurred but does not move money (Splitwise does integrate PayPal/Venmo in some regions, but these are US/EU-centric payment rails, not available in Nepal).

Several alternatives extend or simplify this model:
- **Tricount** offers unlimited free groups; sources disagree on whether it has genuine offline support, and no source confirms Nepal-relevant settlement (UPI-based settlement is reported as unavailable in at least one review) (tricount.com, 2025; alternativeto.net).
- **Splid** is consistently reported as working fully offline, including creating a group without an account — the strongest offline claim found among general trackers — but has no reported local-payment integration (apps.apple.com Splid listing).
- **Settle Up** targets cross-border trip groups (multi-currency), again with no Nepal-specific settlement path.

None of these reviewed general trackers display Bikram Sambat dates or integrate with a Nepali payment method; settlement in all of them ends at "mark as paid," same as Splitwise.

## 2.3 Nepal-Specific Bill-Splitting Features

Three Nepal-relevant products were identified, falling into two distinct patterns:

**Wallet-embedded split-and-pay** (Hamro Pay, Namaste Pay): both are features bolted onto an existing mobile wallet, not standalone expense trackers. Namaste Pay's "Split Bills" (launched December 2022) lets a user split one bill — equally or by custom amount — among other Namaste Pay users by phone number; each participant gets a payment request they settle with a tap, within the wallet itself (nepalitelecom.com, 2022; ictframe.com, 2022). Hamro Pay's "Split and Pay" is reported similarly. The defining limitation for both: settlement is immediate and tied to a single bill-splitting moment, not a persisted ledger of a group's expenses over time, and every participant must already hold an account with that specific wallet.

**Standalone expense tracker with splitting** (Mintro): a Nepal-built app (ONE SPACE DEV, Pokhara) advertising offline operation, Nepali language, Bikram Sambat calendar, and a bill-splitting feature that computes the minimum number of payments to settle a group — the same debt-simplification goal as Splitwise (Google Play, Mintro listing). This is the closest direct competitor found to Hisab Kitab's intended feature set. However: it is a first-release app from a single small developer with no independent reviews found, its listing makes no claim of eSewa/Khalti/QR payment integration — settlement appears to remain a manual "mark as paid" step same as Splitwise — and its offline/sync architecture is not documented anywhere publicly available, so it cannot be compared on that dimension beyond the marketing claim of "works offline."

## 2.4 Debt Simplification Algorithms

The standard practical approach reported across multiple implementation write-ups is: reduce every group member to a single net balance (total paid minus total owed), then greedily match the largest debtor against the largest creditor until all balances reach zero (geeksforgeeks.org; medium.com/@mithunmk93). A more rigorous framing treats this as a min-cost flow / max-flow problem, and at least one analysis shows the general minimum-transaction-count version of the problem is NP-complete by reduction from Partition/Subset-Sum (Irpan, 2016; medium.com/javarevisited). In practice, the greedy net-balance method is reported to get close to optimal in typical (small) group sizes, and is used in Hisab Kitab's balance engine (decision 009) for that reason — it is simple to implement, test, and explain, and group sizes in the target use case (hostel/trip groups) are small enough that the gap to a true optimum is not practically significant.

## 2.5 Offline-First Architecture

The foundational reference for offline-capable, user-owned data is Kleppmann et al.'s "Local-first software: you own your data, in spite of the cloud" (Onward! 2019), which argues the primary copy of data should live on the user's device, with sync — potentially via CRDTs — layered on top rather than treating the server as the sole source of truth (inkandswitch.com, 2019). Later tutorials covering practical mobile sync describe three mainstream conflict-handling strategies: last-write-wins (simple, can silently lose data), client-side merge prompts (accurate but overwhelms users under frequent conflicts), and server-authoritative reconciliation with client-generated idempotency keys for safe retry of queued writes (dev.to/odunayo_dada; dzone.com, offline-first sync).

Hisab Kitab's offline design (decision 006) deliberately avoids full CRDT-based merge: it uses client-generated UUIDs as idempotency keys for queued expense creation (server-authoritative reconciliation, the third strategy above) and explicitly assumes one active editor per group at a time, sidestepping concurrent-edit conflict resolution rather than solving it — a scoped, documented limitation rather than an attempt at the harder general problem.

## 2.6 Comparison Table

| System | Persistent group ledger | Debt simplification | Nepal payment settlement | NPR/BS formatting | Documented offline support |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Splitwise | Yes | Yes | No | No | Partial (region-dependent, undocumented) |
| Tricount | Yes | Yes | No | No | Disputed in sources |
| Splid | Yes (per-trip) | Yes | No | No | Yes (strongest claim found) |
| Namaste Pay "Split Bills" | No (single-bill, not persisted) | No (one-shot split, not ongoing balances) | Yes (within its own wallet only) | Unclear | N/A (wallet app) |
| Hamro Pay "Split and Pay" | No (single-bill) | No | Yes (within its own wallet only) | Unclear | N/A (wallet app) |
| Mintro | Yes | Yes (claimed) | No (no gateway/QR integration found) | Yes (claimed) | Yes (claimed, undocumented) |
| **Hisab Kitab (this project)** | Yes | Yes | Yes (eSewa sandbox, verified callback) | Yes | Yes (documented: cache + queued writes) |

## 2.7 Research Gap

No reviewed system combines all three properties Hisab Kitab targets:

1. A **persistent, multi-expense group ledger** with debt-simplified balances (present in Splitwise/Tricount/Splid/Mintro, absent from the wallet-embedded split features, which settle one bill at a time and discard the ledger).
2. **Nepal-specific payment settlement with a verifiable transaction record, layered on top of a persistent ledger.** The wallet-embedded apps (Namaste Pay, Hamro Pay) do have verified, in-wallet settlement, but no ongoing ledger — settlement is the whole feature, not a step within a larger group-expense history. Mintro and the generic-QR trackers (Splitwise, Tricount, Splid) have the ledger but no verified settlement — confirmation is a manual, trust-based step with no transaction evidence. Hisab Kitab combines both: a persistent ledger (like Splitwise/Mintro) where settlement produces a verifiable `gateway_ref` from eSewa's sandbox callback (like the wallet-embedded apps), rather than either a self-reported "mark as paid" or a one-shot split with no history (decision 010, superseding an earlier generic-QR design, decision 004). The honest limitation is that this is currently single-gateway (eSewa sandbox only, decision 010) and test-mode, not multi-wallet or production-money, unlike Namaste Pay/Hamro Pay's live, albeit wallet-locked, settlement.
3. **A documented offline architecture** — Mintro is the only other system claiming Nepal-specific localization alongside offline support, but its sync mechanism is not published; Hisab Kitab's cache-plus-queued-writes design with idempotent client-generated IDs (§2.5, decision 006) is specified and testable (Chapter 5).

This project's contribution is therefore not a novel algorithm (the debt-simplification method is a known, documented approach, §2.4) but a specific, documented combination of a persistent group ledger, verifiable gateway-confirmed settlement, and offline-first design — a combination not found together in any system reviewed above, with multi-gateway/production support identified as concrete future work (Chapter 6).

## References

- Splitwise alternatives comparison, lilachbullock.com / alternativeto.net / tricount.com blog (2025)
- "Algorithm Behind Splitwise's Debt Simplification Feature," medium.com/@mithunmk93
- "Minimize Cash Flow among a given set of friends," geeksforgeeks.org
- Irpan, A. (2016). "May 10" [debt simplification complexity analysis]. alexirpan.com
- Kleppmann, M., Wiggins, A., van Hardenberg, P., McGranaghan, M. (2019). "Local-first software: you own your data, in spite of the cloud." Onward! 2019. inkandswitch.com/local-first
- "Offline First: Sync & Conflict Resolution," dzone.com
- Odunayo Dada, "Offline-First Mobile App Architecture: Syncing, Caching, and Conflict Resolution," dev.to
- Mintro: Expense Tracker, Google Play Store listing, ONE SPACE DEV (Pokhara, Nepal)
- "Namaste Pay Launches 'Split Bills' Option," nepalitelecom.com / ictframe.com (2022)
- Hamro Pay App Store listing and khabarhub.com coverage of "Split and Pay"
- Splid – Split group bills, Apple App Store listing
