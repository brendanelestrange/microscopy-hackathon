"""Run the pipeline from the command line.

Sandbox dry run (safe, default). Recreates the challenge start state in YOUR sandbox:
    uv run python -m microscopy.orchestrator --challenge um-mems-width --seed 1

Offline (no API, no key):
    uv run python -m microscopy.orchestrator --challenge um-mems-width --seed 1 --source fake

SCORED run (starts the clock, one submission, no restart). Needs BOTH flags and two prompts:
    uv run python -m microscopy.orchestrator --challenge um-mems-width --live --i-mean-it
"""

from __future__ import annotations

import argparse
import sys
import time

from microscopy import challenges, config, trace
from microscopy.orchestrator import run
from microscopy.types import Briefing, Result


def _ask(prompt: str) -> bool:
    try:
        return input(prompt).strip().lower() in ("y", "yes")
    except EOFError:
        return False


def confirm_submit(briefing: Briefing, result: Result) -> bool:
    print(f"\nAbout to SUBMIT to scored challenge {briefing.id}: {result.answer}")
    print(f"  confidence={result.confidence:.2f}  why={result.why}")
    return _ask("Submit? This is the ONLY attempt. [y/N] ")


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="python -m microscopy.orchestrator")
    p.add_argument("--challenge", required=True, choices=challenges.challenge_ids())
    p.add_argument("--seed", type=int, default=1, help="sandbox / fake seed")
    p.add_argument("--source", choices=("sandbox", "fake"), default="sandbox")
    p.add_argument("--no-challenge-start", action="store_true", help="sandbox: skip start controls + misalign")
    p.add_argument("--live", action="store_true", help="SCORED run: starts the challenge clock")
    p.add_argument("--i-mean-it", action="store_true", help="required together with --live")
    a = p.parse_args(argv)

    if a.live != a.i_mean_it:
        p.error("--live and --i-mean-it must be given together")

    spec = challenges.spec(a.challenge)
    run_dir = config.RUNS_DIR / f"{time.strftime('%Y%m%d-%H%M%S')}-{a.challenge}{'-LIVE' if a.live else ''}"
    with trace.run(run_dir):
        inst, result = _run(a, spec)
    print(f"trace: {run_dir / 'trace.jsonl'}  (dashboard: uv run streamlit run src/microscopy/dashboard/app.py)")
    _report(inst, result)
    return 0


def _run(a, spec):
    if a.live:
        print(f"LIVE: this STARTS scored challenge {a.challenge}. Wall clock counts from now; one submission.")
        if not _ask("Start the scored run? [y/N] "):
            raise SystemExit("aborted, nothing started")
        from microscopy.instrument import connect
        from microscopy.instrument.client import client

        briefing = Briefing.from_challenge(client().challenge(a.challenge))
        inst = connect(challenge=a.challenge)
        result = run(inst, briefing, dry_run=False, confirm=confirm_submit)
    else:
        briefing = challenges.briefing(a.challenge)
        if a.source == "fake":
            from microscopy.instrument.fake import FakeInstrument

            inst = FakeInstrument.for_challenge(a.challenge, seed=a.seed)
        else:
            from microscopy.instrument import connect

            inst = connect(specimen=spec.specimen, seed=a.seed)
        try:
            if not a.no_challenge_start and a.source == "sandbox":  # fake starts in the challenge state
                challenges.apply_challenge_start(inst, a.challenge)
            result = run(inst, briefing, dry_run=True)
        finally:
            inst.s.close()
    return inst, result


def _report(inst, result) -> None:
    print("\nstages:")
    for name, st in result.debug.get("stages", {}).items():
        print(f"  {name:8s} conf={st['confidence']:.2f} answer={st['answer']}  why={st['why']}")
    led = inst.ledger
    print(f"ledger: {led.elapsed_s:.1f}s requests={led.requests} writes={led.writes} images={led.images} "
          f"dose={led.dose_est_C:.2e}C alarms={led.touch_alarms}")


if __name__ == "__main__":
    sys.exit(main())
