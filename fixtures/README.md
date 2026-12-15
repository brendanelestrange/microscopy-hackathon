# Fixtures

Recorded sandbox sessions for offline work. Format: `src/microscopy/instrument/fixtures.py` docstring.

| Where | What | In git? |
|---|---|---|
| `fixtures/<specimen>/<seed>/` | full recordings, ~60 MB per seed (46 frames + 2 stitched layers) | no: GitHub release `fixtures` |
| `fixtures/mini/<specimen>/1/` | layers binned 4x, no frames (tests + CI) | yes |

```bash
uv run python scripts/fetch_fixtures.py                    # download the team's recordings (needs `gh auth login`)
uv run python scripts/record.py --specimens asic --seeds 2 # record more (uses YOUR sandbox, ~2 min per seed)
uv run python scripts/pack_fixtures.py --upload            # share: zip + upload to the release, rebuild mini/
uv run python scripts/label.py fixtures/asic/2 um-asic-pad # click the target: writes labels.json (locate truth)
```

Seeds with `seed % 5 == 0` are holdout seeds: record them, but don't tune on them.

```python
from microscopy.instrument.fake import FakeInstrument
inst = FakeInstrument.from_fixture("fixtures/asic/1")   # recorded tiles, recorded truth, exact frame replay
inst = FakeInstrument.for_challenge("um-asic-pad", seed=3)  # synthetic scene, exact locate/measure truth
```
