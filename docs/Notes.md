# Solution notes

How `structured_reconciler.py` and `unstructured_handler.py` work, and why.

## StructuredReconciler

`handle()` checks the event id first (duplicate, noop), validates the payload with no ledger access, then dispatches. Validating before any read keeps a bad event from half-mutating state.

Each handler writes one kind of thing. A check-in either assigns a spot or marks a conflict, never both. Conflicts are never resolved by picking a side: `mark_conflict` plus `escalate`, then stop. Exception: the actual current occupant of a spot checking out always releases it, conflict or not, since the departing car isn't the disputed claim.

Refunds only happen in the `manager.approval` handler, for an `approval_ref` this code requested itself. `cancel` never refunds directly, only requests approval. That's the only way "no refund without approval" holds when the request and the answer are separate events.

## UnstructuredHandler

Model output is a claim, checked against the ledger before it can change anything, except cash. `towed`/`left` both need the ledger to already show that plate at that spot. A verified tow releases the spot (an attendant did it; verification is the safety check). A verified `left` only marks the spot uncertain (a text report of leaving isn't the same evidence as a physical tow). `parked` always escalates, even onto an empty spot, since there's no ledger fact to check it against. Cash is the one claim trusted directly, gated on a confidence floor, because ParkFlow can't see cash at all and the booth log is the only record that will ever exist.

## Bugs found

First attempt: 25/27 on a harder dataset. Two real bugs, both missed by the easy fixture.

- Reservation validation checked `reservation_id`, `spot`, `plate`, `start`, `amount`, and forgot `end`. A malformed reservation passed as valid.
- `approval_status()` only marks an approval `expired` when something asks. `Tools.observe()` only flips `pending → approved`. So an approval that timed out with nothing checking on it, then got a late "approve", read as on-time. Fixed by having `system.tick` poll every open approval's status, forcing the expiry check before a late answer can land.

Also worth flagging: `TASK.md` calls out-of-order checkout-before-checkin "hardening, not floor," but the public fixture tests it through `occupancy_invariant`, which is floor. Reorder handling is required in practice here.

## Tradeoffs

- Cash bypasses verification, everything else doesn't. Two trust models in one file, on purpose.
- A verified `left` claim still escalates instead of releasing. Cost: a real departure waits on a human. Traded against a wrong claim silently freeing an occupied spot.
- `system.tick` scans every open approval, O(n) per tick. Fine at this scale; the brief flags premature scale work as a negative signal.
- The `try/except` around dispatch is a backstop, not the real defense. Validation should catch everything; the catch exists for gaps like the `end`-field bug.

## Not done

No real model gateway wiring beyond what `scaffold/model.py` already has. Verified `unstructured_handler.py` against the real `ModelResponse` shape with a script kept outside the repo, not a live call.

Deleted the original `reconcile()` stub instead of fixing it. It had a syntax error and no caller anywhere in the repo.
