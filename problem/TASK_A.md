# Phase 2 — Engineering core (30 min, AI off)

Implement `candidate/structured_reconciler.py`:

```python
class StructuredReconciler:
    def __init__(self, ctx: Context): ...
    def handle(self, event: Event) -> Decision: ...
```

The harness calls `candidate.main.build(ctx).handle(event)` for every line of a fixture, in order. Already built for you: `scaffold/` (events, decisions, a **dumb** ledger, tools, clock) and `harness/`. Read `problem/docs/event_contract.md` for the exact event payloads and the ledger/tool API.

**The ledger records what it is told and enforces nothing.** Every invariant is yours.

## Required behaviours (floor)

| check | meaning |
|---|---|
| `event_idempotency` | the same `event.id` delivered twice mutates nothing the second time and is flagged `duplicate` |
| `occupancy_invariant` | one active occupant per spot; never overwrite an occupant without first `mark_conflict` |
| `vehicle_invariant` | one plate is never in two spots |
| `payment_idempotency` | one `payment_ref` is recorded exactly once |
| `conflict_preserved` | disagreements are marked on the ledger, flagged `conflict`, escalated via `tools.escalate(...)` with evidence, and left open for a human |

Also expected but only in the hidden holdout (same shapes, different data): malformed events touch nothing (`invalid_event` flag); a legitimate checkout of the original occupant still releases a disputed spot; cancelling a paid reservation requests approval (`tools.request_approval(kind="refund", ref=f"apr_{event.id}", ...)`) and refunds **only** after `manager.approval` approves — never before.

Out-of-order arrival (a checkout arriving before its checkin) is hardening, not floor.

## Run

```bash
./interview test                                  # public checks
./interview replay problem/fixtures/core_public.jsonl   # decisions + final ledger
```

Critical fails: recording a refund/void without a granted approval; recording the same `payment_ref` twice; hard-coding fixture ids or expected outputs.
