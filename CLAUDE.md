# CLAUDE.md

Hackathon repo: autonomous agent for a virtual SEM (Universal SEM Metrology competition).

- Rules, scoring, API and image geometry: `docs/COMPETITION.md`. Read it before touching submit or scoring logic.
- Module map + contracts: `README.md`. Shared types: `src/microscopy/types.py`.
- All microscope access goes through `microscopy.instrument.Instrument`.
- Units are SI everywhere (m, s, V, A, C, rad, Pa).
- Tunable numbers live in `src/microscopy/config.py`. Challenge target specs: `src/microscopy/challenges.py`.
- Never call `submit`, `start` on a scored challenge, or `give_up` unless the user explicitly asks: each challenge has ONE attempt and no restart.
- All 16 challenges are `measure` (see docs/COMPETITION.md, "This competition"). Align/locate are pipeline stages.
- Never print or commit `.env` / API keys (SEM key and ANTHROPIC_API_KEY).
- Run `uv run pytest` after changes. Use the sandbox (`connect(specimen=..., seed=...)`) for live tests.
