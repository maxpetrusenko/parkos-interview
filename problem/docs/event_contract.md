# Event & runtime contract

## Event

```json
{"id": "evt_0001", "type": "app.checkin", "ts": "2026-09-10T12:30:00Z", "source": "app", "payload": {...}}
```

Fixture line order is arrival order. `ts` may be earlier than the previous line.

| type | payload |
|---|---|
| `app.reservation` | `reservation_id, spot, plate, start, end, amount` (cents, int) |
| `app.cancel` | `reservation_id` |
| `app.checkin` | `spot, plate, reservation_id?` |
| `app.payment` | `payment_ref, plate, amount, reservation_id?` |
| `app.checkout` | `spot, plate` |
| `manager.approval` | `approval_ref, decision: approve\|deny` |
| `system.tick` | `{}` — clock advance |
| `app.outage` | `state: down\|up` (Phase 3) |
| `booth.entry` | `text, attendant` (Phase 3) |
| `driver.message` | `text, plate?, channel` (Phase 3) |

Spots: `A1–A16`, `E1–E2`, `H1–H2`. Plates: uppercase alphanumeric, 5–8 chars. Anything else is malformed.

## Decision (what you return)

```python
d = Decision(event_id=event.id, evidence=[event.id])
d.add("assign_spot", spot="A4", plate="ABC123")   # record what you DID (you call the ledger yourself)
d.flag(Flag.CONFLICT); d.escalated = True
```

Actions: `assign_spot release_spot record_payment mark_conflict resolve_conflict escalate request_approval record_refund void_charge noop defer`.
Flags: `conflict untrusted_text needs_approval upstream_issue duplicate invalid_event deferred low_confidence`.
`confidence` stays `None` for deterministic decisions.

## Context (`ctx`)

- `ctx.ledger` — `get_spot(spot)`, `get_vehicle(plate)`, `assign_spot(spot, plate, *, evidence, reservation_id=None, since=None)`, `release_spot(spot, *, evidence)`, `record_payment(ref, plate, amount, *, evidence)`, `record_refund(ref, amount, *, approval_ref, evidence)`, `void_charge(ref, *, approval_ref, evidence)`, `mark_conflict(spot, description, *, evidence)`, `resolve_conflict(spot, *, evidence)`, `payments(plate=None)`, `history()`, `snapshot()`. **No validation inside.** `evidence` is a list of event/tool ids — required.
- `ctx.tools` — `lookup_reservation(reservation_id=|plate=|spot=)`, `lookup_payment(payment_ref=|plate=)`, `lookup_plate(plate)`, `ask_attendant(question, *, evidence) -> id`, `escalate(packet, *, evidence) -> id`, `request_approval(*, kind, amount, ref, evidence, reason) -> ref`, `approval_status(ref) -> pending|approved|denied|expired|unknown` (expires 15 min after request on the fixture clock).
- `ctx.clock.now()` — fixture time (advances with event `ts` and `system.tick`).
- `ctx.model` — `None` in Phase 2. Phase 3: `ModelClient` (see `model_contract.md`).
- `ctx.log(msg)` — captured, shown in replay.

Escalation packet keys: `what, why_it_matters, evidence, options, default_if_no_answer` (more allowed).
