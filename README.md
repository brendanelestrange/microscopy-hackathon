# Microscopy hackathon: Universal SEM Metrology

Autonomous agent for a virtual SEM: **align → locate → measure**, with a confidence gate before every submit (wrong answer = −100 pts).

**Read first:** [`docs/COMPETITION.md`](docs/COMPETITION.md) (rules, scoring, API, image geometry on one page).

## Quick start (about 10 min)

1. Install [uv](https://docs.astral.sh/uv/): `curl -LsSf https://astral.sh/uv/install.sh | sh`
2. Clone this repo and `cd` into it
3. Install everything (Python 3.12 is fetched automatically): `uv sync`
4. Get **your own** API key. Keys are per person: never share or commit them.
   - Team: **boat-crew-2**. Run this with your own name (letters, digits, `-`, `_`):
     ```bash
     uv run python scripts/register.py --team boat-crew-2 --operator <your-name> --team-code cbI7Cg3--ZdegjVe
     ```
   - The team code lets anyone join our team: keep this repo **private**.
   - Operator names already taken: `brendan`. Pick a different one (a taken name gives `409 name_taken`).
   - This writes `SEMTWIN_URL` and `SEMTWIN_KEY` to `.env` (git-ignored).
   - Already have a key? `cp .env.example .env` and paste it in.
5. Check it works: `uv run python scripts/smoke.py` → ends with `OK: you're connected.`, saves `runs/smoke.png` and `runs/schema.json` (full control list).
6. Run tests: `uv run pytest`

> Only **1 sandbox per person**. `smoke.py` / `connect()` closes your old sandbox automatically, including one open in the browser viewer.

## Links

| What | URL |
|---|---|
| Competition guide | https://virtual-sem-hackathon.bracara-photonics.com/guide?competition=universal-sem-metrology |
| API docs | https://virtual-sem-hackathon.bracara-photonics.com/docs |
| Leaderboard | https://virtual-sem-hackathon.bracara-photonics.com/leaderboard?competition=universal-sem-metrology |
| Browser viewer | https://virtual-sem-hackathon.bracara-photonics.com/?remote |
| Python client source | https://github.com/daguiam/semtwin-hackathon |

## Modules (`src/microscopy/`)

| # | Package | Job | Owner |
|---|---------|-----|-------|
| 1 | `instrument/` | Wrapper: rate limit, retries, time/dose/action ledger, touch-alarm guard. **Working.** | |
| 2 | `align/` | Startup, custom autofocus/autostig, brightness/contrast | |
| 3 | `locate/` | Search strategy + detection model → stage (x, y) | |
| 4 | `measure/` | Edge detection, sub-pixel fit, px → SI → one value | |
| 5 | `orchestrator/` | Parse briefing, run solver, confidence-gate submit | |
| 6 | `harness/` | Benchmark speed / dose / accuracy over many sandbox seeds | |
| 7 | `dashboard/` | Live view + demo for judges | |

### Contracts (so we can work in parallel)

- Talk to the microscope **only** through `microscopy.instrument.Instrument` (never the raw `semtwin` session).
- Every solver has the same signature: `solve(inst, briefing) -> Result` (see `src/microscopy/types.py`).
- `Result.answer` is exactly what gets submitted: `{}` (align), `{"x", "y"}` metres (locate), `{"value"}` SI (measure).
- `Result.confidence` is 0–1. The orchestrator submits only above `SUBMIT_CONFIDENCE`.
- `align.ensure_imaging()` and `align.autofocus()` are shared: locate and measure call them too.

### Minimal usage

```python
from microscopy.instrument import connect

inst = connect(specimen="mems", seed=7)   # sandbox (closes your old one)
img, ro = inst.acquire()                  # uint16 (768, 1024), readouts dict
inst.set(focus=ro["focus"] + 1e-6)        # controls are SI units
print(inst.ledger.requests, inst.ledger.dose_est_C, inst.ledger.touch_alarms)
inst.s.close()
```

Specimens for the sandbox: `mems, cpu, insect, dielectric, tpp, pic, optics, resist`.

## Team rules

- **Do not start scored challenges casually.** One run per person per challenge, and wall-clock time counts from `start`. Practise in the sandbox.
- Work on a branch per module (`git switch -c align/autofocus`), open a PR to `main`, keep `uv run pytest` green.
- Put big outputs (images, logs) in `runs/`. It is git-ignored.
- Add a dependency with `uv add <pkg>` and commit `pyproject.toml` + `uv.lock` together.
