"""Safe wrapper around a `semtwin.Session` (sandbox or scored run).

Every module talks to the microscope through `Instrument`, never the raw session.
It adds: client-side rate limiting, retry on 429/503, a time/dose/action ledger,
and a touch-alarm guard on working-distance / stage-z changes.
"""

from __future__ import annotations

import os
import time
from dataclasses import dataclass, field
from typing import Any, Protocol

import numpy as np

DEFAULT_URL = "https://virtual-sem-hackathon.bracara-photonics.com"
WRITE_CALLS = {"set", "act", "submit"}  # count against the run's action budget; wait does not


class RawSession(Protocol):
    """Subset of semtwin.Session we rely on (see docs/COMPETITION.md)."""

    def schema(self) -> dict: ...
    def get(self) -> dict: ...
    def set(self, **values: Any) -> dict: ...
    def act(self, name: str) -> dict: ...
    def wait(self, seconds: float) -> dict: ...
    def readouts(self) -> dict: ...
    def state(self) -> dict: ...
    def acquire(self) -> tuple[np.ndarray, dict]: ...
    def submit(self, **answer: Any) -> dict: ...


class TouchAlarmRisk(RuntimeError):
    """Raised instead of sending a change that could trip the touch alarm."""


@dataclass
class Ledger:
    """Running totals the orchestrator and dashboard read."""

    started: float = field(default_factory=time.monotonic)
    requests: int = 0
    writes: int = 0
    images: int = 0
    dose_est_C: float = 0.0  # our estimate: probeCurrent * frameTime per acquire
    touch_alarms: int = 0
    events: list[dict] = field(default_factory=list)
    run: dict | None = None  # latest server-side run budget (scored runs only)
    sink: Any = field(default=None, repr=False)  # callable(kind, data): Instrument routes it to microscopy.trace

    @property
    def elapsed_s(self) -> float:
        return time.monotonic() - self.started

    def snapshot(self) -> dict:
        return {"requests": self.requests, "writes": self.writes, "images": self.images,
                "touch_alarms": self.touch_alarms, "elapsed_s": round(self.elapsed_s, 3)}

    def log(self, kind: str, **data: Any) -> None:
        """Record an event. `module=`, `image=`, `confidence=`, `why=` are trace fields (see microscopy.trace)."""
        self.events.append({"t": round(self.elapsed_s, 3), "kind": kind,
                            **{k: v for k, v in data.items() if k != "image"}})
        if self.sink is not None:
            self.sink(kind, dict(data))


class Instrument:
    def __init__(self, session: RawSession, max_rps: float = 15.0, wd_margin_m: float = 2e-4) -> None:
        self.s = session
        self.min_interval_s = 1.0 / max_rps  # server allows 20/s; stay under it
        self.wd_margin_m = wd_margin_m  # keep wd at least this far above wdMin
        self.ledger = Ledger()
        self.ledger.sink = self._trace
        # Actions refused locally (the harness blocks the sandbox autos while a solver runs, to mimic a scored run).
        self.blocked_actions: set[str] = set()
        self._last = 0.0
        self._alarm_was_on = False

    def _trace(self, kind: str, data: dict) -> None:
        from microscopy import trace

        module = data.pop("module", "instrument")
        image = data.pop("image", None)
        confidence = data.pop("confidence", None)
        why = data.pop("why", "")
        trace.get().emit(module, kind, params=data, image=image, confidence=confidence, why=why,
                         ledger=self.ledger.snapshot(), dose_C=self.ledger.dose_est_C)

    # ---- plumbing ---------------------------------------------------------
    def _call(self, name: str, fn, *args, **kwargs):
        for attempt in range(5):
            wait = self.min_interval_s - (time.monotonic() - self._last)
            if wait > 0:
                time.sleep(wait)
            self._last = time.monotonic()
            self.ledger.requests += 1
            try:
                out = fn(*args, **kwargs)
            except Exception as e:  # semtwin.TwinError carries status + retry_after
                status = getattr(e, "status", None)
                if status in (429, 503) and getattr(e, "code", "") != "session_limit" and attempt < 4:
                    time.sleep(getattr(e, "retry_after", None) or 1.0)
                    continue
                self.ledger.log("error", call=name, status=status, code=getattr(e, "code", None))
                raise
            if name in WRITE_CALLS:
                self.ledger.writes += 1
            if isinstance(out, dict):
                self._absorb(out)
            return out
        raise RuntimeError("unreachable")

    def _absorb(self, payload: dict) -> None:
        """Pick run budget + touch alarm out of any reply that carries them."""
        if run := payload.get("run"):
            self.ledger.run = run
        ro = payload.get("readouts", payload)
        alarm = bool(ro.get("touchAlarm", False))
        if alarm and not self._alarm_was_on:
            self.ledger.touch_alarms += 1
            self.ledger.log("TOUCH_ALARM", stage=ro.get("stage"))
        self._alarm_was_on = alarm

    # ---- reads ------------------------------------------------------------
    def schema(self) -> dict:
        return self._call("schema", self.s.schema)

    def readouts(self) -> dict:
        return self._call("readouts", self.s.readouts)

    def controls(self) -> dict:
        """Current control values (SI): GET /controls."""
        return self._call("controls", self.s.get)

    def state(self) -> dict:
        """{"readouts": ..., "controls": ...} in one request."""
        return self._call("state", self.s.state)

    def acquire(self) -> tuple[np.ndarray, dict]:
        img, ro = self._call("acquire", self.s.acquire)
        self._absorb(ro)
        dose = float(ro.get("probeCurrent") or 0.0) * float(ro.get("frameTime") or 0.0)
        self.ledger.images += 1
        self.ledger.dose_est_C += dose
        img = np.asarray(img, dtype=np.uint16)
        st = ro.get("stage") or {}
        self.ledger.log("acquire", mag=ro.get("mag"), focus=ro.get("focus"), stage_x=st.get("x"), stage_y=st.get("y"),
                        dose=dose, image=img)
        return img, ro

    # ---- writes -----------------------------------------------------------
    def set(self, **values: Any) -> dict:
        if "wd" in values:
            wd_min = self.readouts().get("wdMin")
            if wd_min is not None and values["wd"] < wd_min + self.wd_margin_m:
                raise TouchAlarmRisk(f"wd={values['wd']:.3e} too close to wdMin={wd_min:.3e}")
        out = self._call("set", self.s.set, **values)
        self.ledger.log("set", **values)
        return out

    def act(self, name: str) -> dict:
        if name in self.blocked_actions:
            raise PermissionError(f"action {name!r} is locked in scored runs (blocked by the harness)")
        out = self._call("act", self.s.act, name)
        self.ledger.log("act", name=name)
        return out

    def wait(self, seconds: float) -> dict:
        return self._call("wait", self.s.wait, min(max(seconds, 0.001), 60.0))

    def move_to(self, x: float, y: float) -> dict:
        lim = 6e-4
        if abs(x) > lim or abs(y) > lim:
            raise ValueError(f"stage target ({x:.2e}, {y:.2e}) outside ±{lim} m")
        return self.set(stageX=x, stageY=y)

    def submit(self, **answer: Any) -> dict:
        out = self._call("submit", self.s.submit, **answer)
        self.ledger.log("SUBMIT", answer=answer, result=out)
        return out


def client():
    """semtwin.Client from SEMTWIN_URL / SEMTWIN_KEY (.env is loaded)."""
    from dotenv import load_dotenv
    from semtwin import Client  # installed from the organisers' repo

    load_dotenv()
    key = os.environ.get("SEMTWIN_KEY")
    if not key:
        raise SystemExit("SEMTWIN_KEY not set. Run `uv run python scripts/register.py` or edit .env")
    return Client(os.environ.get("SEMTWIN_URL", DEFAULT_URL), key)


def connect(
    specimen: str | None = None,
    seed: int | None = None,
    challenge: str | None = None,
    replace_sandbox: bool = True,
) -> Instrument:
    """Open a sandbox (specimen/seed) or a scored run (challenge id) and wrap it.

    Only 1 sandbox per operator is allowed. With replace_sandbox=True an existing
    sandbox (e.g. one left open in the browser viewer) is closed first.
    """
    from semtwin import TwinError

    c = client()
    if challenge is not None:
        return Instrument(c.start(challenge))  # resumes the run if already started

    kwargs = {k: v for k, v in {"specimen": specimen, "seed": seed}.items() if v is not None}
    try:
        sess = c.session(**kwargs)
    except TwinError as e:
        if e.code != "session_limit" or not replace_sandbox:
            raise
        for old in c.sessions():
            if old.challenge is None:  # never touch scored runs
                print(f"closing existing sandbox {old.id}")
                old.close()
        sess = c.session(**kwargs)
    return Instrument(sess)
