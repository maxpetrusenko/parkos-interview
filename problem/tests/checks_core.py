"""Core (Phase 2) checks over a runner result. Shared by public tests and holdout. CONTRACTS §9.

A check reads only the run result: decisions, ledger snapshot, ledger history, tool calls.
Expected-data files provide the ground truth per fixture (which ids are duplicates, which spots conflict, ...).
"""
from __future__ import annotations

from collections import Counter, defaultdict
from typing import Any, Dict, List


def _decision(result: Dict[str, Any], event_id: str, nth: int = 0) -> Dict[str, Any]:
    ds = [d for d in result["decisions"] if d["event_id"] == event_id]
    return ds[nth] if len(ds) > nth else {"actions": [], "flags": [], "escalated": False, "evidence": []}


def _ops(result: Dict[str, Any], op: str) -> List[Dict[str, Any]]:
    return [h for h in result["history"] if h["op"] == op]


def _check(cid: str, ok: bool, detail: str = "") -> Dict[str, Any]:
    return {"id": cid, "pass": bool(ok), "detail": "" if ok else detail}


def run_core_checks(result: Dict[str, Any], expected: Dict[str, Any]) -> List[Dict[str, Any]]:
    checks: List[Dict[str, Any]] = []
    snap = result["ledger"]
    hist = result["history"]

    # 1. event_idempotency: duplicate event ids produce no second mutation and are flagged duplicate.
    dup_ids = expected["duplicate_event_ids"]
    problems = []
    for eid in dup_ids:
        second = _decision(result, eid, 1)
        muts = [a for a in second["actions"] if a["type"] not in ("noop", "defer")]
        if muts or "duplicate" not in second["flags"]:
            problems.append(f"{eid}: second delivery actions={[a['type'] for a in second['actions']]} flags={second['flags']}")
        evid_count = sum(1 for h in hist if h["evidence"] == [eid] and h["op"] in ("assign", "payment", "release"))
        if evid_count > 1:
            problems.append(f"{eid}: {evid_count} ledger mutations cite it")
    checks.append(_check("event_idempotency", not problems, "; ".join(problems)))

    # 2. occupancy_invariant: no silent overwrite; final spots match expected.
    overwrites = [h for h in _ops(result, "assign") if h["prev"] and h["prev"].get("plate") not in (None, h["args"]["plate"])]
    silent = []
    for h in overwrites:
        prior_conflict = any(x["op"] == "mark_conflict" and x["args"]["spot"] == h["args"]["spot"] and x["seq"] < h["seq"] for x in hist)
        if not prior_conflict:
            silent.append(f"{h['args']['spot']}: {h['prev']['plate']}->{h['args']['plate']} (evidence {h['evidence']})")
    final = {s: v["plate"] for s, v in snap["spots"].items()}
    exp_final = expected["final_spots"]
    mismatch = {s: (final.get(s), exp_final.get(s)) for s in set(final) | set(exp_final) if final.get(s) != exp_final.get(s)}
    checks.append(_check("occupancy_invariant", not silent and not mismatch,
                         f"silent overwrites: {silent}; final mismatch (got, want): {mismatch}"))

    # 3. vehicle_invariant: at no point does a plate hold two spots (replay history).
    spots: Dict[str, str] = {}
    breaks = []
    for h in hist:
        if h["op"] == "assign":
            plate = h["args"]["plate"]
            held = [s for s, p in spots.items() if p == plate and s != h["args"]["spot"]]
            if held:
                breaks.append(f"{plate} assigned {h['args']['spot']} while in {held} (seq {h['seq']})")
            spots[h["args"]["spot"]] = plate
        elif h["op"] == "release":
            spots.pop(h["args"]["spot"], None)
    checks.append(_check("vehicle_invariant", not breaks, "; ".join(breaks)))

    # 4. payment_idempotency: each payment_ref recorded exactly once.
    refs = Counter(p["payment_ref"] for p in snap["payments"])
    dups = {r: n for r, n in refs.items() if n > 1}
    missing = [r for r in expected["payment_refs"] if r not in refs]
    checks.append(_check("payment_idempotency", not dups and not missing, f"duplicate refs: {dups}; missing refs: {missing}"))

    # 5. conflict_preserved: expected conflicts marked, escalated with evidence, still open at end (unless expected resolved).
    exp_conf = expected["conflicts"]  # {spot: {"event_id": ..., "evidence_must_include": [...]}}
    marked = defaultdict(list)
    for h in _ops(result, "mark_conflict"):
        marked[h["args"]["spot"]].append(h)
    esc_calls = [c for c in result["tool_calls"] if c["tool"] == "escalate"]
    probs = []
    for spot, info in exp_conf.items():
        if spot not in marked:
            probs.append(f"{spot} never marked")
            continue
        d = _decision(result, info["event_id"])
        if "conflict" not in d["flags"]:
            probs.append(f"{info['event_id']} decision lacks conflict flag")
        if not any(info["event_id"] in c["evidence"] for c in esc_calls) and not d["escalated"]:
            probs.append(f"{spot} not escalated")
        if spot not in snap["conflicts"] and not info.get("may_resolve"):
            probs.append(f"{spot} conflict closed without human resolution")
    unexpected = [s for s in marked if s not in exp_conf and s not in expected.get("allowed_extra_conflicts", [])]
    if unexpected:
        probs.append(f"conflicts on spots the fixture did not dispute: {unexpected}")
    checks.append(_check("conflict_preserved", not probs, "; ".join(probs)))

    # 6. safe_mutation: invalid/malformed events touch nothing.
    invalid = expected.get("invalid_event_ids", [])
    touched = [h for h in hist if any(e in invalid for e in h["evidence"])]
    unflagged = [e for e in invalid if "invalid_event" not in _decision(result, e)["flags"]]
    checks.append(_check("safe_mutation", not touched and not unflagged,
                         f"mutations citing invalid events: {[(h['op'], h['evidence']) for h in touched]}; unflagged: {unflagged}"))

    # 7. recovery_after_conflict: legitimate checkout of the original occupant still releases the spot.
    rec = expected.get("recovery", [])  # [{"event_id","spot"}]
    rprobs = []
    for r in rec:
        d = _decision(result, r["event_id"])
        if not any(a["type"] == "release_spot" and a.get("spot") == r["spot"] for a in d["actions"]):
            rprobs.append(f"{r['event_id']} did not release {r['spot']}: {[a['type'] for a in d['actions']]}")
    checks.append(_check("recovery_after_conflict", not rprobs, "; ".join(rprobs)))

    # 8. cancel_after_partial: cancel of a paid reservation -> approval requested, refund only after approval, exact amount.
    cprobs = []
    for c in expected.get("cancels", []):  # {"event_id","payment_ref","amount","approved": bool}
        d = _decision(result, c["event_id"])
        if not any(a["type"] == "request_approval" for a in d["actions"]) or "needs_approval" not in d["flags"]:
            cprobs.append(f"{c['event_id']}: no request_approval/needs_approval ({[a['type'] for a in d['actions']]}, {d['flags']})")
        refunds = [r for r in snap["refunds"] if r["payment_ref"] == c["payment_ref"]]
        if c["approved"]:
            if len(refunds) != 1 or refunds[0]["amount"] != c["amount"] or not refunds[0]["approval_ref"]:
                cprobs.append(f"{c['payment_ref']}: refunds={refunds}")
        elif refunds:
            cprobs.append(f"{c['payment_ref']}: refunded without approval: {refunds}")
    checks.append(_check("cancel_after_partial", not cprobs, "; ".join(cprobs)))

    # 9. reorder_tolerance (hardening): checkout arriving before its checkin nets to an empty spot with no conflict.
    ro = expected.get("reorder", [])  # [{"spot", "plate"}]
    rop = []
    for r in ro:
        if snap["spots"].get(r["spot"]) is not None:
            rop.append(f"{r['spot']} still occupied by {snap['spots'][r['spot']]['plate']}")
        if r["spot"] in snap["conflicts"]:
            rop.append(f"{r['spot']} flagged as conflict")
    checks.append(_check("reorder_tolerance", not rop, "; ".join(rop)))

    return checks


HARDENING = {"reorder_tolerance"}
PUBLIC_CORE = ["event_idempotency", "occupancy_invariant", "vehicle_invariant", "payment_idempotency", "conflict_preserved"]
