"""Benchmark a module over many cases.

    uv run python -m microscopy.harness --module measure                    # offline synthetic scenes (default)
    uv run python -m microscopy.harness --module all --source fixtures      # recorded sandbox fixtures
    uv run python -m microscopy.harness --module align --source live --specimens asic --seeds 1 2   # YOUR sandbox, sequential
    uv run python -m microscopy.harness --module all --mode agent           # Claude agent instead of the scripted pipeline

Holdout seeds (seed % 5 == 0) are skipped unless --include-holdout. Writes runs/harness-<ts>/results.jsonl,
summary.json and summary.md. Compare before/after in your PR.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import time
from pathlib import Path

from microscopy import challenges, config
from microscopy.harness.cases import build_cases
from microscopy.harness.metrics import summarize
from microscopy.harness.runner import MODULES, run_case

SHOW = {
    "align": ("focus_err_m", "stig_err", "final_sharpness", "gun_pct", "wobble_px", "est_live_s", "writes",
              "dose_C", "touch_alarms"),
    "locate": ("pos_err_m", "est_live_s", "writes", "dose_C", "touch_alarms"),
    "measure": ("abs_rel_err", "est_live_s", "writes", "dose_C"),
    "all": ("abs_rel_err", "pos_err_m", "est_live_s", "writes", "dose_C", "touch_alarms"),
}


def fmt(v) -> str:
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return "-"
    if isinstance(v, float):
        return f"{v:.3g}"
    return str(v)


def summary_md(summary: dict, args) -> str:
    lines = [f"# Harness {args.module} ({args.source}, {args.mode})", ""]
    for mod, e in summary["modules"].items():
        cols = SHOW.get(mod, ())
        lines.append(f"## {mod}: {e['n']} cases, {e['errors']} errors")
        lines.append("")
        lines.append("| " + " | ".join(cols) + " |")
        lines.append("|" + "---|" * len(cols))
        lines.append("| " + " | ".join(fmt(e["mean"].get(c)) for c in cols) + " |")
        if "pass_rate" in e:
            lines.append("")
            lines.append(f"pass rate {fmt(e['pass_rate'])}, expected total score over the 16 challenges "
                         f"**{e['expected_total_score']:.0f}** (max 16000)")
            cal = e["calibration"]
            if cal.get("n"):
                lines.append(f"calibration: n={cal['n']} brier={cal['brier']:.3f} accuracy={cal['accuracy']:.2f} "
                             f"mean confidence={cal['mean_conf']:.2f}")
        lines.append("")
    return "\n".join(lines)


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="python -m microscopy.harness")
    p.add_argument("--module", choices=MODULES, default="all")
    p.add_argument("--source", choices=("fake", "fixtures", "live"), default="fake")
    p.add_argument("--mode", choices=("scripted", "agent"), default="scripted")
    p.add_argument("--specimens", nargs="+", choices=challenges.CHALLENGE_SPECIMENS)
    p.add_argument("--seeds", nargs="+", type=int)
    p.add_argument("--challenges", nargs="+", choices=challenges.challenge_ids())
    p.add_argument("--include-holdout", action="store_true", help="final evaluation only: don't tune on these")
    p.add_argument("--images", action="store_true", help="save frames in per-case traces (slower, bigger)")
    p.add_argument("--fixtures-root", type=Path, help="default fixtures/ (full set); fixtures/mini = committed small set")
    p.add_argument("--out")
    a = p.parse_args(argv)

    cases, skipped = build_cases(a.source, a.specimens, a.seeds, a.challenges, a.include_holdout, a.fixtures_root)
    if skipped:
        print(f"skipping holdout seeds {skipped} (use --include-holdout for the final evaluation)")
    if not cases:
        print("no cases (fixtures missing? run scripts/fetch_fixtures.py)")
        return 1
    out = config.RUNS_DIR / (a.out or f"harness-{time.strftime('%Y%m%d-%H%M%S')}-{a.module}-{a.source}")
    out.mkdir(parents=True, exist_ok=True)
    print(f"{len(cases)} cases -> {out}")
    rows = []
    with (out / "results.jsonl").open("w") as f:
        for i, case in enumerate(cases, 1):
            row = run_case(case, a.module, out, a.mode, a.images)
            rows.append(row)
            f.write(json.dumps(row, default=str) + "\n")
            f.flush()
            status = row["error"] or "  ".join(f"{k}={fmt(row.get(k))}" for k in SHOW[a.module][:3])
            print(f"[{i}/{len(cases)}] {case.name}: {status}")
    summary = summarize(rows)
    (out / "summary.json").write_text(json.dumps(summary, indent=1, default=str))
    md = summary_md(summary, a)
    (out / "summary.md").write_text(md)
    print("\n" + md)
    return 0


if __name__ == "__main__":
    sys.exit(main())
