# Requirements sheet (AIE — given at Phase 1; FDE discovers these from Dana)

**Physical operation.** 20 spaces. Two attendants, booth, whiteboard, paper/free-text log, cash. Attendants override anything. Attendants stay.
**App.** ParkFlow: reservations, QR check-in, card payments, own ledger. Read-only to us. Blind to walk-ins, cash, tows, verbal comps, unscanned exits. Goes dark a few times a month, 10–30 min.
**Scale.** ~150 movements/day. Peak 8–9am and 5–7pm.
**Financial risk.** Double charges and unexplained drawer-vs-app gaps are the owner's top complaint. Chargebacks cost $15 each plus the refund.
**Authority.** Any money action ≥ $25 (refund, void, comp) needs a human (Dana or owner). Nobody answering in 15 min → it waits in the nightly report; nothing auto-executes.
**Data quality.** Booth log has typos, missing plates, time-shifted entries. App timestamps are reliable; app occupancy is not (unscanned exits).
**Model reliability.** Models misread plates and invent amounts. Treat outputs as claims.
**Success.** Trustworthy state, fewer double books, fewer billing errors, clear escalation with evidence, explainable revenue.
**Not this year.** New gate hardware, license-plate cameras, replacing attendants, texting customers automatically.
