# Competition cheat sheet: Universal SEM Metrology

Server: https://virtual-sem-hackathon.bracara-photonics.com
- Guide: `/guide?competition=universal-sem-metrology`
- API reference: `/docs` (OpenAPI: `/v1/openapi.json`)
- Leaderboard: `/leaderboard?competition=universal-sem-metrology`
- Browser viewer: `/?remote`
- Python client: `pip install "semtwin[mcp,gym] @ git+https://github.com/daguiam/semtwin-hackathon"`
- Auth: header `X-API-Key`. Env vars the client reads: `SEMTWIN_URL`, `SEMTWIN_KEY`. One key per person, never shared.

## Scoring (default; each challenge can override, read `scoring` in `GET /v1/challenges/{id}`)

```
score = 1000 · q · exp(−t/t_ref) · exp(−charge/dose_ref) − 50·touch_alarms − 100·(attempt−1)
```
- q = answer quality, 0.5–1. Example challenge: t_ref = 300 s.
- t = **wall clock** by default (thinking time counts!). Some challenges use `timing: "simulated"`.
- Wrong submit = 0 for that attempt, +1 attempt, +1 action. Give up = 0, no restart.
- Team score = best operator per challenge, summed.
- Budgets per run: time, dose (C), writes (set/act/submit; `wait` is free), attempts.

## Challenge types

| Type | Submit | Accepted when |
|---|---|---|
| locate | `submit(x=, y=)` stage metres | within tolerance, target in view, ≥15 px, **sharp** |
| align | `submit()` no fields | astigmatism, aperture, stig-centre errors below limits + source aligned |
| measure | `submit(value=)` SI units | relative error within tolerance |

Server only says `correct` or a vague reason ("not at the target", "target not sharp", "column not aligned", "value out of tolerance").

## Sandbox vs scored

| | Sandbox | Scored run |
|---|---|---|
| Score | none | one run per operator per challenge (resumable) |
| Specimens | mems, cpu, insect, dielectric, tpp, pic, optics, resist; seed 1–999999 | fixed |
| Dust/debris | all present | challenge-set, default 0 |
| Auto functions | all available | **locked**: autoFocus, autoStig, autoContrast, autoBrightness, autoCB, autoLens, autoStigCentre, autoSource |
| Idle close | 900 s | — |

Start state is usually pumped + beam on, but some challenges start vented/beam off: check `vacuum` and `beam` readouts first.

## Limits

- 20 req/s per key, burst 40. 429 → honour `Retry-After`. 503 busy/capacity → wait `Retry-After`, retry.
- 2 open sessions per operator (1 sandbox max). `wait` ≤ 60 s.
- No sandbox reset endpoint: `DELETE /v1/sessions/{sid}` then `POST /v1/sessions`.

## Imaging geometry

- Image: uint16, shape (768, 1024) [row, col]. Centre pixel (u=512, v=384).
- `hfw = 0.127 / mag` (m), `pixel = hfw / 1024`. Readouts give `hfw` and `pixel` directly: prefer those.
- +stageX moves content right, +stageY moves content down. To centre pixel (u, v) at srot=0, no tilt:
  `ΔstageX = −(u − 512)·pixel`, `ΔstageY = −(v − 384)·pixel`.
- Stage range ±6e-4 m. Wait `frameTime + 0.05` after a change before trusting an image (`Session.acquire()` does this).

## Safety

- Readout `touchAlarm` = stage too close to lens: −50 each. Watch `stage.wd` vs `wdMin`.
- Control names vary: always read `GET /v1/sessions/{sid}/schema` at start. Stigmator control keys aren't documented: discover from schema.

## Controls found in the sandbox (from `scripts/smoke.py` → `runs/schema.json`)

Read `runs/schema.json` for units/min/max. Likely meanings (verify before relying on them):

| Group | Keys |
|---|---|
| Focus / stig | `focus` (m), `stigX`, `stigY`, `wobble`, `wobbleTV`, `wamp` |
| Align-challenge targets | aperture `apX`, `apY`; gun shift `gsX`, `gsY`; gun tilt `gtX`, `gtY`; `xover` |
| Beam / optics | `hv`, `spot`, `bias`, `bdOn` (beam deceleration?), `bsX`, `bsY` (beam shift) |
| Image | `mag`, `contrast`, `brightness`, `detector`, `dwell`, `res`, `srot`, `tvScan`, `tvres`, `reduced`, `rsize` |
| Stage | `stageX`, `stageY`, `wd`, `tilt`, `rot`, `fastMove` |
| Vacuum | `lowVac`, `pres` |
| Sandbox only | `specimen`, `seed`, `coat` |

Default sandbox state (mems, seed 7): mag 300, pixel 413 nm, focus 11.2 mm, wdMin 3 mm, frameTime 1.3 s.
