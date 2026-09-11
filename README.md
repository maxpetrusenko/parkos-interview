# ParkOS interview — candidate setup

You've been invited to a live, 105-minute technical interview with Terminal AI. This project is the only thing you need to set up beforehand — your invite has a one-line setup command that downloads it. It contains a small Python scaffold, a test runner, and the `./interview` command that talks to our interview server during the call. **It contains nothing about the problem** — that unlocks on the day, on the clock.

Which track you're on is in your invite email:

- **Forward Deployed Engineer (FDE)** → read [`docs/FDE.md`](docs/FDE.md)
- **AI Engineer (AIE)** → read [`docs/AIE.md`](docs/AIE.md)

Both tracks use this same project. The difference is what you're asked to do in the first 15 minutes and what you're scored on.

## Set up the day before (10 minutes)

Requirements: Python 3.10+, git, your editor. Docker is optional.

```bash
curl -fsSL https://parkos.stationed.net/setup/<your token> | bash   # the exact line is in your invite
cd parkos-interview
./check            # must end with READY
```

The setup line installs `requirements-dev.txt` (just pytest + ruff), initialises git, and connects the folder to your interview.

`./check` verifies Python, pytest, the scaffold's self-tests, and your git identity. If anything is red, fix it before the call — the interview clock does not stop for setup.

Optional container (identical runtime to what we score against):

```bash
docker compose up -d && docker compose exec harness bash
```

## On the day (first 5 minutes, not scored)

Your interviewer sends you a personal link like `https://parkos.stationed.net/a/at_…`.

```bash
./interview start              # registers your machine; says "Stage 1 · Set up"
```

Open your link in a browser. It shows one screen per stage telling you what to do now; the reference tabs behind it hold the briefing on the parking lot you'll be working on.

## During the interview

| Command | What it does |
|---|---|
| `./interview status` | Server clock, current stage, and what's allowed right now. Fetches the problem when it unlocks. |
| `./interview test` | Runs the public checks for the current stage and posts results to your interviewer's screen. |
| `./interview replay <fixture>` | Prints every decision your code made plus the final ledger. |
| `./interview watch` | Run this when the AI stage begins — it commits a checkpoint every 5 minutes. |
| `./interview submit` | Freezes your work at the end of the build. |

You write code only in `candidate/`. Don't edit `scaffold/`, `harness/`, or `problem/`.

## Rules

- The whole session is on Zoom, screen shared and recorded.
- AI coding assistants (Copilot, Cursor chat, ChatGPT, autocomplete) are **off** until the interviewer says otherwise — that's a single 35-minute window in the middle.
- Your own editor, your own machine. Only the runtime is standardized.
- Hard-coding test data or expected outputs is an automatic fail.

Questions before the day? Reply to your invite email.
