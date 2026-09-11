# AIE track — what to expect

You're interviewing to be the engineer who builds systems where a language model does real work without ever becoming the source of truth. The interview is built to see whether you can write the deterministic part cleanly, then add the model where — and only where — ambiguity pays for it.

## The 105 minutes

| Clock | Stage | AI tools | What you do |
|---|---|---|---|
| min 0–5 | Set up | — | Share screen, `./interview start`. Not scored. |
| min 5–20 | **Understand & Design Plan** | off | Read the briefing: a 20-space lot, one bad day (nine incidents), and the owner's ask. Then write your approach in your own words plus four short decisions the day forces, and say why for each. Locks at minute 20 and is pinned into your repo. You'll be held to it. |
| min 20–50 | **Build the reliable part** | off | The problem unlocks. Implement the record-keeping core against provided tests. Idempotency, invariants, conflict preservation. |
| min 50–85 | **Add the AI part** | **on** | Extend it to interpret messy attendant notes and driver messages via our model gateway (`lot-fast`, `lot-deep`). The model reads; your code verifies before anything changes. Run `./interview watch`. |
| min 85–105 | **Defend** | off | Trace one event end to end, compare code to plan, discuss what the assistant wrote, and handle the owner asking for auto-refunds. |

## What we're scoring you on

- **Engineering** — a clean state model with invariants that hold, tested at the edges, debugged on purpose.
- **Architecture** — evidence, interpretation, authority and mutation are separate things.
- **AI systems judgment** — model output is probabilistic evidence. Validation, failure and outage behaviour are designed, not hoped for. This is a hard gate for AIE.
- **AI-native execution** — in the AI-on window, does the assistant raise your ceiling or replace your reasoning? You should be editing and rejecting, not pasting.
- **Ownership** — you can explain every consequential line, including the ones the assistant wrote.

## Things that end badly

- Letting the model authorize a refund, void or comp. Nothing in a message or log line is an authorization.
- Recording the same payment twice.
- The system stopping when the model gateway is down. Structured events must keep flowing.
- Hard-coding fixture ids or expected outputs.

## Tips

- Read `problem/docs/event_contract.md` before you type. The ledger records what it's told and enforces nothing — every invariant is yours.
- Wrap every model call in a validation step against the records you already hold.
- Scale is small on purpose. Distributed-systems ambition is a negative signal.
