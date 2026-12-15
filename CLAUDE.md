# CLAUDE.md

Hackathon repo: autonomous agent for a virtual SEM (Universal SEM Metrology competition).

- Rules, scoring, API and image geometry: `docs/COMPETITION.md`. Read it before touching submit or scoring logic.
- Module map + contracts: `README.md`. Shared types: `src/microscopy/types.py`.
- All microscope access goes through `microscopy.instrument.Instrument`.
- Units are SI everywhere (m, s, V, A, C, rad, Pa).
- Never call `submit`, `start` on a scored challenge, or `give_up` unless the user explicitly asks: wrong answers cost 100 pts and runs can't be redone.
- Never print or commit `.env` / API keys.
- Run `uv run pytest` after changes. Use the sandbox (`connect(specimen=..., seed=...)`) for live tests.
