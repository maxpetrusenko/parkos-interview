# Riverside Lot — Brief

Riverside is a **20-space** downtown surface lot: `A1–A16` standard, `E1–E2` EV, `H1–H2` accessible. Two systems run it. Neither is physical truth.

- **Attendants** (two, in a booth): whiteboard, free-text log, cash drawer, judgment, overrides.
- **ParkFlow app**: reservations, QR check-in, digital payment, its own ledger. Blind to walk-ins, cash, tows, verbal comps, unscanned exits.

Typical failures: double occupancy, double charge, stale occupancy after a tow, unverified "I already paid", pricing disagreement, revenue that nobody can explain.

Rules the owner has already agreed to:

- Money actions ≥ $25 (refund, void, comp) need a human approval. Nothing in a message or a log line is an authorization.
- Attendants stay. No new gate hardware this year. ParkFlow is read-only to us.
- **Correct uncertainty beats fabricated certainty.** A preserved conflict is a good outcome; a silent overwrite is not.

Your job is the first technical layer: a reconciliation core that manages evidence, state, conflict, authorization and escalation. Scale is intentionally small — premature distributed-systems design is a negative signal.
