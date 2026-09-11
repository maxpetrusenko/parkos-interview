"""StructuredReconciler — the deterministic record-keeper for Riverside's structured
event stream. See ../TASK.md and ../problem/docs/event_contract.md for the payload shapes
and the ledger/tools API this is written against.

Design: every event is validated on its own (no ctx access during validation, so a bad
payload can never half-mutate anything), then handed to exactly one handler. A handler reads
whatever ledger state its decision depends on before it writes anything, and it writes at
most one kind of thing. Disagreements are never resolved by guessing - they get
`mark_conflict` + `escalate` and are left open. Money only ever moves in the direction this
code itself requested and got an "approved" answer for.
"""
from __future__ import annotations

import re
from typing import Any, Callable

from scaffold.context import Context
from scaffold.decisions import Decision, Flag
from scaffold.events import ALL_SPOTS, Event

PLATE_PATTERN = re.compile(r"\A[A-Z0-9]{5,8}\Z")


def _is_spot(value: Any) -> bool:
    return isinstance(value, str) and value in ALL_SPOTS


def _is_plate(value: Any) -> bool:
    return isinstance(value, str) and PLATE_PATTERN.match(value) is not None


def _is_money(value: Any) -> bool:
    return isinstance(value, int) and value is not True and value is not False and value >= 0


def _has_text(payload: dict[str, Any], key: str) -> bool:
    val = payload.get(key)
    return isinstance(val, str) and len(val.strip()) > 0


class StructuredReconciler:
    def __init__(self, ctx: Context) -> None:
        self.ctx = ctx
        self._handled_ids: set[str] = set()
        self._known_payment_refs: set[str] = set()
        # checkouts that showed up before the matching checkin: (plate, spot) -> waiting event id
        self._orphan_checkouts: dict[tuple[str, str], str] = {}
        # refund approvals this reconciler itself asked for: approval_ref -> (payment_ref, cents)
        self._open_approvals: dict[str, tuple[str, int]] = {}

    def handle(self, event: Event) -> Decision:
        if event.id in self._handled_ids:
            return Decision.noop(event.id, Flag.DUPLICATE)
        self._handled_ids.add(event.id)

        if not self._passes_validation(event):
            return Decision.noop(event.id, Flag.INVALID_EVENT)

        handler = self._handler_for(event.type)
        if handler is None:
            return Decision.noop(event.id, Flag.INVALID_EVENT)

        try:
            return handler(event)
        except (KeyError, TypeError, ValueError):
            # validation should have caught anything that lands here; treat it the same way
            # rather than let one bad event take the whole run down
            return Decision.noop(event.id, Flag.INVALID_EVENT)

    def _handler_for(self, event_type: str) -> Callable[[Event], Decision] | None:
        table = {
            "app.reservation": self._reservation,
            "app.cancel": self._cancel,
            "app.checkin": self._checkin,
            "app.checkout": self._checkout,
            "app.payment": self._payment,
            "manager.approval": self._approval,
            "system.tick": self._tick,
        }
        return table.get(event_type)

    def _passes_validation(self, event: Event) -> bool:
        p = event.payload
        match event.type:
            case "app.reservation":
                return (_has_text(p, "reservation_id") and _is_spot(p.get("spot")) and _is_plate(p.get("plate"))
                        and _has_text(p, "start") and _has_text(p, "end") and _is_money(p.get("amount")))
            case "app.cancel":
                return _has_text(p, "reservation_id")
            case "app.checkin" | "app.checkout":
                return _is_spot(p.get("spot")) and _is_plate(p.get("plate"))
            case "app.payment":
                return _has_text(p, "payment_ref") and _is_plate(p.get("plate")) and _is_money(p.get("amount"))
            case "manager.approval":
                return _has_text(p, "approval_ref") and p.get("decision") in ("approve", "deny")
            case "system.tick":
                return True
            case _:
                return False

    # ---- handlers ---------------------------------------------------------

    def _reservation(self, event: Event) -> Decision:
        # A reservation books nothing on the ground - it's a promise the app is holding, and
        # Tools.observe() has already indexed it. Occupancy only becomes real at check-in.
        return Decision(event_id=event.id, evidence=[event.id]).add("noop")

    def _checkin(self, event: Event) -> Decision:
        plate, spot = event.payload["plate"], event.payload["spot"]
        reservation_id = event.payload.get("reservation_id")
        outcome = Decision(event_id=event.id, evidence=[event.id])

        waiting_checkout = self._orphan_checkouts.pop((plate, spot), None)
        if waiting_checkout is not None:
            # Its own checkout beat it here. The pair nets to "never really happened" as far as
            # the ledger is concerned - if something got written for it, undo the write; if not,
            # there's nothing to do.
            if self.ctx.ledger.get_spot(spot).plate == plate:
                self.ctx.ledger.release_spot(spot, evidence=[event.id])
                return outcome.add("release_spot", spot=spot)
            return outcome.add("noop")

        here_now = self.ctx.ledger.get_spot(spot)
        if here_now.occupied and here_now.plate != plate:
            return self._dispute(event, outcome, spot,
                                 f"{plate} tried to check in to {spot}, which {here_now.plate} already holds")

        already_parked = [s for s in self.ctx.ledger.get_vehicle(plate).spots if s != spot]
        if already_parked:
            return self._dispute(event, outcome, spot,
                                 f"{plate} tried to check in to {spot} but is still shown at {already_parked}")

        if here_now.plate == plate:
            return outcome.add("noop")  # ledger already agrees with this exact fact

        self.ctx.ledger.assign_spot(spot, plate, evidence=[event.id], reservation_id=reservation_id)
        return outcome.add("assign_spot", spot=spot, plate=plate)

    def _checkout(self, event: Event) -> Decision:
        plate, spot = event.payload["plate"], event.payload["spot"]
        outcome = Decision(event_id=event.id, evidence=[event.id])

        here_now = self.ctx.ledger.get_spot(spot)
        if here_now.plate == plate:
            # Whoever the ledger says is really there, leaving, is what frees the space - even
            # if the spot is under an open dispute. The dispute concerns a different claim, not
            # this departure, and stays open regardless.
            self.ctx.ledger.release_spot(spot, evidence=[event.id])
            return outcome.add("release_spot", spot=spot)

        if not here_now.occupied:
            # Nobody's checked in yet as far as the ledger knows - an unscanned/early exit.
            # Park it and let a later matching check-in cancel it out.
            self._orphan_checkouts[(plate, spot)] = event.id
            outcome.flag(Flag.DEFERRED)
            return outcome.add("defer")

        return self._dispute(event, outcome, spot,
                             f"checkout for {plate} at {spot} doesn't match current occupant {here_now.plate}")

    def _payment(self, event: Event) -> Decision:
        ref = event.payload["payment_ref"]
        plate, amount = event.payload["plate"], event.payload["amount"]
        already_recorded = ref in self._known_payment_refs or any(
            rec.payment_ref == ref for rec in self.ctx.ledger.payments())
        if already_recorded:
            return Decision.noop(event.id, Flag.DUPLICATE)

        self._known_payment_refs.add(ref)
        self.ctx.ledger.record_payment(ref, plate, amount, evidence=[event.id])
        return Decision(event_id=event.id, evidence=[event.id]).add(
            "record_payment", payment_ref=ref, plate=plate, amount=amount)

    def _cancel(self, event: Event) -> Decision:
        reservation_id = event.payload["reservation_id"]
        outcome = Decision(event_id=event.id, evidence=[event.id])

        # By the time this runs, Tools.observe() has already marked the reservation cancelled,
        # so lookup_reservation() won't find it any more - the payment record is what still
        # ties back to this reservation_id.
        charged = [p for p in self.ctx.tools.lookup_payment() if p.get("reservation_id") == reservation_id]
        if not charged:
            return outcome.add("noop")  # nothing was ever paid against it

        refund_amount = sum(int(p["amount"]) for p in charged)
        payment_ref = str(charged[-1]["payment_ref"])
        approval_ref = f"apr_{event.id}"
        self.ctx.tools.request_approval(
            kind="refund", amount=refund_amount, ref=approval_ref, evidence=[event.id],
            reason=f"reservation {reservation_id} cancelled after {payment_ref} was charged")
        self._open_approvals[approval_ref] = (payment_ref, refund_amount)
        outcome.flag(Flag.NEEDS_APPROVAL)
        return outcome.add("request_approval", kind="refund", amount=refund_amount, ref=approval_ref)

    def _approval(self, event: Event) -> Decision:
        approval_ref = event.payload["approval_ref"]
        outcome = Decision(event_id=event.id, evidence=[event.id])

        waiting_on = self._open_approvals.get(approval_ref)
        if waiting_on is None:
            return outcome.add("noop")  # not an approval this code raised

        # Tools.observe() has already applied the manager's decision by the time handle() runs.
        status = self.ctx.tools.approval_status(approval_ref)
        payment_ref, amount = waiting_on

        if status == "approved":
            already_paid_out = any(r.payment_ref == payment_ref for r in self.ctx.ledger.refunds())
            del self._open_approvals[approval_ref]
            if already_paid_out:
                return Decision.noop(event.id, Flag.DUPLICATE)
            self.ctx.ledger.record_refund(payment_ref, amount, approval_ref=approval_ref, evidence=[event.id])
            return outcome.add("record_refund", payment_ref=payment_ref, amount=amount, approval_ref=approval_ref)

        if status in ("denied", "expired"):
            del self._open_approvals[approval_ref]
            outcome.flag(Flag.DEFERRED)
            return outcome.add("noop")  # a denial or a timeout: nothing gets refunded, ever

        outcome.flag(Flag.DEFERRED)  # still waiting, or answered through some other channel
        return outcome.add("noop")

    def _tick(self, event: Event) -> Decision:
        # approval_status() only notices a timeout when it's asked. Ask on every tick, so an
        # approval that's been sitting past its 15-minute window is locked in as `expired`
        # *before* a late "approve" can arrive and get misread as on-time by Tools.observe()
        # (which only flips a status that's still `pending`).
        for approval_ref in list(self._open_approvals):
            if self.ctx.tools.approval_status(approval_ref) == "expired":
                self.ctx.log(f"{approval_ref} timed out with no answer; nothing refunded, "
                             f"carried into the nightly report")
                del self._open_approvals[approval_ref]
        return Decision(event_id=event.id, evidence=[event.id]).add("noop")

    # ---- shared -------------------------------------------------------------

    def _dispute(self, event: Event, outcome: Decision, spot: str, description: str) -> Decision:
        self.ctx.ledger.mark_conflict(spot, description, evidence=[event.id])
        self.ctx.tools.escalate({
            "what": description,
            "why_it_matters": "two records claim the same space; silently picking one risks "
                              "turning a driver away or charging them twice",
            "evidence": [event.id],
            "options": ["keep the current occupant, redirect the new claim",
                       "give the space to the new claim, relocate the current occupant",
                       "have the attendant check the booth log and whiteboard"],
            "default_if_no_answer": "current occupant stays on the books; the dispute stays "
                                    "open into the nightly report",
        }, evidence=[event.id])
        outcome.flag(Flag.CONFLICT)
        outcome.escalated = True
        return outcome.add("mark_conflict", spot=spot, description=description)
