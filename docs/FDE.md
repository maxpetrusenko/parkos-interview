# FDE track — what to expect

You're interviewing to be the engineer who walks into a customer's operation, finds the real constraint, agrees a boundary they can live with, ships a thin real slice, and owns it when the model is wrong. The interview is built to see exactly that sequence.

## The 105 minutes

| Clock | Stage | AI tools | What you do |
|---|---|---|---|
| min 0–5 | Set up | — | Share screen, `./interview start`. Not scored. |
| min 5–13 | **Discover** | off | You already have the written baseline (the lot, one bad day, the owner's ask). Now you interview **Dana**, the lot manager — the interviewer plays her. She only answers what you ask. Your notes lock at minute 13. |
| ~minute 11 | Pushback | off | Dana will ask for something you probably shouldn't build. How you respond is scored. |
| min 13–20 | **Design Plan** | off | Write your approach in your own words, then four short decisions the day forces. Locks at minute 20 and is pinned into your repo. You'll be held to it. |
| min 20–50 | **Build the reliable part** | off | The problem unlocks. Implement the record-keeping core against provided tests. |
| min 50–85 | **Add the AI part** | **on** | Extend it to read messy attendant notes and driver messages via our model gateway. Run `./interview watch`. |
| min 85–105 | **Defend** | off | Walk the interviewer through one event, compare code to plan, and explain it to Dana in her language. She'll ask for auto-refunds again. |

## What we're scoring you on

- **Discovery** — did you learn workflow, who can say yes, what a mistake costs, what can't change, and what "done" means *before* you designed? Did you hold the line on the pushback and still offer a path?
- **Architecture** — evidence, interpretation, authority and mutation are separate things. AI only where ambiguity pays for it.
- **Engineering** — a clean state model with invariants that hold, debugged on purpose.
- **Ownership** — you can trace what you shipped, name what's fragile, and explain it to the operator.

## What the written baseline gives you, and what it doesn't

You get: the 20-space lot, who works there, what the app sees and misses, nine incidents from one day, and the owner's ask. That's enough to start thinking.

You **don't** get, unless you ask Dana: how often the app goes down and for how long; who approves money, from what amount, and what happens if they don't answer; what a mistake actually costs; how good the log and the app data really are; what they've already tried with AI; what can't change (staffing, hardware, vendor access, contacting customers). Strong FDEs get most of these in eight minutes.

## Tips

- Ask, don't pitch. Architecture before minute 13 is a negative signal.
- A preserved disagreement is a good outcome. A silent overwrite is not.
- Money moving is an authorization problem, not a model problem.
- Scale is small on purpose. Distributed-systems ambition is a negative signal.
