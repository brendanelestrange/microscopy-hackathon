"""Claude agent mode: Claude decides WHAT to do next; module code does the work and makes every number.

    from microscopy.orchestrator.agent import run_agent
    result = run_agent(inst, briefing)                       # dry run, real Claude (needs ANTHROPIC_API_KEY)
    result = run_agent(inst, briefing, llm=ScriptedLLM(...))  # offline

Design (docs/COMPETITION.md + README "Claude agent"):
- Manual tool loop on the Messages API (not the SDK tool runner): every call is traced and the
  submit goes through a human approval gate.
- Tools are the modules' public functions (align.autofocus, locate.find_candidates, measure.measure_feature,
  run_stage, ...). Owners improve the tools; the agent picks up the improvement automatically.
- Claude never invents the measured value: propose_submit(value=None) uses the last tool measurement,
  and an explicit value must be within 10 % of a tool measurement.
- Wall clock counts. Hard stops: config.SUBMIT_DEADLINE_S and config.LLM_MAX_TURNS. On a stop, a refusal
  or an API error the run falls back to the scripted measure stage, so we always have an answer.
- Everything ends in orchestrator.finalize (the only place that submits).
"""

from __future__ import annotations

import base64
import io
import json
import math
import time
from collections.abc import Callable
from pathlib import Path

from PIL import Image

from microscopy import align, challenges, config, locate, measure, trace
from microscopy.imaging import view8
from microscopy.instrument import Instrument
from microscopy.instrument.panel import parse_panel
from microscopy.orchestrator import Confirm, elapsed_s, fallback_result, finalize, valid_answer
from microscopy.orchestrator.llm import LLM
from microscopy.types import Briefing, Result

CASSETTE_DIR = Path(__file__).with_name("cassettes")
WRITE_BUDGET = 180
DEADLINE_MARGIN_S = 30.0
MIN_WRITES_LEFT = 10  # stop calling Claude below this: the submit itself is a write
WARN_TURNS_LEFT = 6  # tell Claude to propose when this few turns remain...
WARN_WRITES_LEFT = 45  # ...or this few actions (a scripted measure takes ~20-40)
# Worst-case actions per heavy tool, from the live scored traces of 2026-12-17 (max seen, rounded up).
TOOL_WRITES = {"refocus": 70, "run_stage/align": 30, "run_stage/locate": 20, "run_stage/measure": 20,
               "autofocus": 15, "align_column": 15, "measure_feature": 15}  # stop asking Claude this long before SUBMIT_DEADLINE_S
SETTABLE = {"focus", "stigX", "stigY", "mag", "srot", "rot", "tilt", "res", "dwell", "contrast", "brightness",
            "gtX", "gtY", "gsX", "gsY", "apX", "apY", "scX", "scY", "spot", "detector"}

SYSTEM = """You operate a scanning electron microscope (a simulator) to measure one feature of a specimen.
The task text says what to measure. The run is scored: score = 1000 * q * exp(-t / 500 s), where t is wall-clock
time since the start (your thinking counts), q drops from 1 to 0.5 as the relative error approaches the tolerance,
and a wrong answer scores 0. There is exactly one submission.

The microscope starts badly misaligned (gun, aperture, stigmation), defocused, tilted and rotated, with the stage
away from the target. Automatic alignment procedures are locked. The tools wrap tested code: use them, prefer the
coarse ones (run_stage, autofocus, align_column) and look at images only when a decision needs it.

Numbers come from tools, never from your own estimate of an image: measure with measure_feature or
run_stage("measure"), then call propose_submit. propose_submit ends the run, so call it once, as soon as you
are reasonably sure or when time is short. Keep your text to one short sentence per turn: it is shown live
to the team and judges as the reason for each action."""


def _schema(props: dict, required: list[str] | None = None) -> dict:
    return {"type": "object", "properties": props, "required": required or [], "additionalProperties": False}


TOOLS: list[dict] = [
    {"name": "get_state", "description": "Readouts that matter now: mag, pixel size, focus, stage, tilt, scan "
     "rotation, vacuum/beam, alignment meters (gun_pct target 100, wobble_px target 0, stig_shift_px target 0), "
     "time used and writes left.", "input_schema": _schema({})},
    {"name": "acquire_view", "description": "Scan one frame and return it as an image (downscaled) plus its "
     "mag and pixel size. Costs time; use when you need to see.", "input_schema": _schema({})},
    {"name": "set_controls", "description": "Set instrument controls in SI units (m, rad). Allowed keys: "
     + ", ".join(sorted(SETTABLE)) + ". Each call costs one write (budget 180).",
     "input_schema": _schema({"values": {"type": "object", "description": "control -> value"}}, ["values"])},
    {"name": "move_to", "description": "Move the stage to x, y in metres (range +/- 6e-4).",
     "input_schema": _schema({"x": {"type": "number"}, "y": {"type": "number"}}, ["x", "y"])},
    {"name": "ensure_imaging", "description": "Pump the chamber and switch the beam on if needed.",
     "input_schema": _schema({})},
    {"name": "align_column", "description": "Align gun, aperture and stigmator centre; returns the meters.",
     "input_schema": _schema({})},
    {"name": "autofocus", "description": "Focus sweep at the current view; returns the sharpness score.",
     "input_schema": _schema({})},
    {"name": "refocus", "description": "Focus and remove astigmatism for the current view: a wide stigY sweep at a "
     "30 um view (read as two line foci), then focus and a fine stig check here. Use when a frame under 30 um "
     "looks smeared or measure_feature reports good=false. About 60 frames. Returns focus, stigX, stigY.",
     "input_schema": _schema({})},
    {"name": "find_candidates", "description": "Scan a frame and return up to k likely target positions "
     "(pixel and the stage x, y that would centre each, with a score). Needs scan rotation 0.",
     "input_schema": _schema({"k": {"type": "integer", "minimum": 1, "maximum": 10}}, ["k"])},
    {"name": "run_stage", "description": "Run a whole scripted stage: 'align' (column + focus), 'locate' "
     "(search the stage and centre the target), 'measure' (zoom and measure). Returns answer, confidence, why.",
     "input_schema": _schema({"name": {"type": "string", "enum": ["align", "locate", "measure"]}}, ["name"])},
    {"name": "measure_feature", "description": "Scan a frame at the current view and measure the task's quantity "
     "in it with the challenge's own method (pad, lens, pillars, grating duty, M1-M4 tracks) or generic edges "
     "otherwise. Returns value (SI or ratio), number of samples, their relative spread, and details.why / "
     "details.good. Quick re-check after run_stage('measure'): same view, one frame.", "input_schema": _schema({})},
    {"name": "ask_human", "description": "Ask the operator a short question (costs wall-clock time). Use rarely.",
     "input_schema": _schema({"question": {"type": "string"}}, ["question"])},
    {"name": "propose_submit", "description": "Final answer. value: null to use the last tool measurement, or a "
     "number within 10 % of one. confidence: 0-1, your probability the value is within tolerance. Ends the run.",
     "input_schema": _schema({"value": {"type": ["number", "null"]}, "confidence": {"type": "number"},
                              "why": {"type": "string"}}, ["value", "confidence", "why"])},
]


def _png_b64(img) -> str:
    buf = io.BytesIO()
    Image.fromarray(view8(img, config.LLM_IMAGE_MAX_PX)).save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode()


class Tools:
    """Executes tool calls against the instrument. Every result is JSON text, or text + image blocks."""

    def __init__(self, inst: Instrument, briefing: Briefing, ask: Callable[[str], str] | None):
        self.inst, self.briefing, self.ask = inst, briefing, ask
        self.spec = challenges.spec_for(briefing)
        self.measurements: list[float] = []  # accepted only: solver answers and measure_feature good=true
        self.rejected: list[float] = []  # finite but flagged good=false: never submitted
        self.proposal: dict | None = None

    def call(self, name: str, args: dict) -> list[dict] | str:
        fn = getattr(self, f"t_{name}", None)
        if fn is None or not isinstance(args, dict):
            raise ValueError(f"unknown tool or bad input: {name}")
        key = f"{name}/{args.get('name')}" if name == "run_stage" else name
        need = TOOL_WRITES.get(key, 0)
        left = WRITE_BUDGET - self.inst.ledger.writes
        if need and left - need < MIN_WRITES_LEFT:  # live um-lens-period: refocus ran past the 180-action budget
            raise ValueError(f"{key} needs up to {need} actions but only {left} are left: call propose_submit now")
        return fn(**args)

    def t_get_state(self) -> str:
        ro = self.inst.readouts()
        st = ro.get("stage") or {}
        ctl = self.inst.controls()
        return json.dumps({
            "mag": ro.get("mag"), "pixel_m": ro.get("pixel"), "focus_m": ro.get("focus"), "stage": st,
            "srot": ctl.get("srot"), "res": ctl.get("res"), "vacuum": ro.get("vacuum"), "beam": ro.get("beam"),
            "meters": parse_panel(ro), "time_used_s": round(elapsed_s(self.inst), 1),
            "writes_left": WRITE_BUDGET - self.inst.ledger.writes, "touch_alarms": self.inst.ledger.touch_alarms,
        }, default=str)

    def t_acquire_view(self) -> list[dict]:
        img, ro = self.inst.acquire()
        meta = {"mag": ro.get("mag"), "pixel_m": ro.get("pixel"), "note": "image is downscaled; 1024x768 original"}
        return [{"type": "text", "text": json.dumps(meta)},
                {"type": "image", "source": {"type": "base64", "media_type": "image/png", "data": _png_b64(img)}}]

    def t_set_controls(self, values: dict) -> str:
        bad = sorted(set(values) - SETTABLE)
        if bad:
            raise ValueError(f"not allowed: {bad}")
        return json.dumps(self.inst.set(**values), default=str)

    def t_move_to(self, x: float, y: float) -> str:
        return json.dumps(self.inst.move_to(float(x), float(y)), default=str)

    def t_ensure_imaging(self) -> str:
        align.ensure_imaging(self.inst)
        return "ok"

    def t_align_column(self) -> str:
        return json.dumps(align.align_column(self.inst))

    def t_autofocus(self) -> str:
        return json.dumps({"sharpness": align.autofocus(self.inst)})

    def t_refocus(self) -> str:
        measure.refocus(self.inst)
        c = self.inst.controls()
        return json.dumps({k: c.get(k) for k in ("focus", "stigX", "stigY", "mag")}, default=str)

    def t_find_candidates(self, k: int = 5) -> str:
        img, ro = self.inst.acquire()
        return json.dumps([c.to_dict() for c in locate.find_candidates(img, ro, self.spec, k=int(k))])

    def t_run_stage(self, name: str) -> str:
        res = {"align": align, "locate": locate, "measure": measure}[name].solve(self.inst, self.briefing)
        if name == "measure" and math.isfinite(res.answer.get("value", math.nan)):
            self.measurements.append(float(res.answer["value"]))
        return json.dumps({"answer": res.answer, "confidence": res.confidence, "why": res.why}, default=str)

    def t_measure_feature(self) -> str:
        img, ro = self.inst.acquire()
        m = measure.measure_feature(img, ro, self.spec)
        if math.isfinite(m.value):
            # good=false values on live frames were streak widths (~4e-7 m on three challenges): never accept them
            (self.measurements if (m.details or {}).get("good") else self.rejected).append(m.value)
        out = m.to_dict()
        if math.isfinite(m.value) and not (m.details or {}).get("good"):
            out["accepted"] = False
            out["note"] = "good=false: rejected, cannot be submitted. Fix the view or use run_stage('measure')."
        return json.dumps(out, default=str)

    def t_ask_human(self, question: str) -> str:
        trace.emit("agent", "approval_request", params={"question": question}, why=question)
        t0 = time.monotonic()
        reply = self.ask(question) if self.ask else "No operator is available; decide yourself."
        trace.emit("human", "approval", params={"reply": reply, "wait_s": round(time.monotonic() - t0, 2)})
        return reply

    def t_propose_submit(self, value: float | None, confidence: float, why: str) -> str:
        if not self.measurements:
            raise ValueError("no accepted measurement yet (good=false values are rejected): call run_stage('measure') "
                             "or measure_feature on a clean view first")
        last = self.measurements[-1]
        if value is None:
            value = last
        elif not any(abs(value - m) <= 0.1 * abs(m) for m in self.measurements):
            raise ValueError(f"value {value} is not within 10 % of any accepted measurement {self.measurements}")
        self.proposal = {"value": float(value), "confidence": float(min(max(confidence, 0.0), 1.0)), "why": why}
        return "proposal recorded; the run ends now"


def _text(content: list[dict]) -> str:
    return " ".join(b.get("text", "") for b in content if b.get("type") == "text").strip()


def run_agent(inst: Instrument, briefing: Briefing, dry_run: bool = True, confirm: Confirm | None = None,
              llm: LLM | None = None, ask: Callable[[str], str] | None = None,
              approve: Callable[[dict], bool] | None = None) -> Result:
    """Claude-driven run. `approve(proposal)` is the human gate on the proposal (default: accept).

    Live submission still needs dry_run=False AND confirm() (same as the scripted pipeline).
    """
    if llm is None:
        from microscopy.orchestrator.llm import AnthropicLLM

        llm = AnthropicLLM()
    spec = challenges.spec_for(briefing)
    tools = Tools(inst, briefing, ask)
    system = [{"type": "text", "text": SYSTEM, "cache_control": {"type": "ephemeral"}}]
    task = (f"Challenge {briefing.id}. Task: {briefing.brief}\n\nParsed target: quantity={spec.quantity}, "
            f"feature={spec.feature}, unit={spec.unit}, tolerance={spec.tolerance:.1%}. {spec.hint}")
    messages: list[dict] = [{"role": "user", "content": task}]
    stop_reason = "max_turns"
    tokens = {"input": 0, "output": 0, "cache_read": 0}
    warned = False
    for turn in range(config.LLM_MAX_TURNS):
        if elapsed_s(inst) > config.SUBMIT_DEADLINE_S - DEADLINE_MARGIN_S:
            stop_reason = "deadline"
            break
        writes_left = WRITE_BUDGET - inst.ledger.writes
        if writes_left < MIN_WRITES_LEFT:  # live run um-pic-grating-pitch lost its submit to the 180-action budget
            stop_reason = "write_budget"
            break
        turns_left = config.LLM_MAX_TURNS - turn
        if not warned and (turns_left <= WARN_TURNS_LEFT or writes_left <= WARN_WRITES_LEFT) and messages[-1]["role"] == "user":
            note = (f"Budget nearly spent: {turns_left} turns and {writes_left} actions left. Stop exploring. Call "
                    f"propose_submit now with your best accepted measurement {tools.measurements[-3:]}, or run_stage('measure') once if there is none.")
            if isinstance(messages[-1]["content"], list):
                messages[-1]["content"].append({"type": "text", "text": note})
            else:
                messages[-1]["content"] += "\n\n" + note
            trace.emit("agent", "budget_warning", params={"turns_left": turns_left, "writes_left": writes_left}, why=note)
            warned = True
        try:
            resp = llm.create(system=system, tools=TOOLS, messages=messages)
        except Exception as e:  # noqa: BLE001 - API down must not lose the run: fall back
            trace.emit("agent", "llm_error", params={"error": f"{type(e).__name__}: {e}"}, why="LLM call failed")
            stop_reason = "llm_error"
            break
        usage = resp.get("usage", {})
        tokens["input"] += usage.get("input_tokens", 0)
        tokens["output"] += usage.get("output_tokens", 0)
        tokens["cache_read"] += usage.get("cache_read_input_tokens", 0)
        content = resp.get("content", [])
        trace.emit("agent", "llm_call", params={"turn": turn, "stop_reason": resp.get("stop_reason"),
                                                "latency_s": resp.get("_latency_s"), "usage": usage},
                   why=_text(content)[:300])
        if resp.get("stop_reason") == "refusal":
            stop_reason = "refusal"
            break
        messages.append({"role": "assistant", "content": content})  # full content, thinking blocks unchanged
        uses = [b for b in content if b.get("type") == "tool_use"]
        if not uses:
            if tools.proposal is None and turn < config.LLM_MAX_TURNS - 1:
                messages.append({"role": "user", "content": "Call propose_submit now (value null = last measurement)."})
                continue
            stop_reason = "end_turn"
            break
        results = []
        for b in uses:
            t0 = time.monotonic()
            try:
                out = tools.call(b["name"], b.get("input") or {})
                err = False
            except Exception as e:  # noqa: BLE001 - errors go back to Claude as is_error results
                out, err = f"Error: {type(e).__name__}: {e}", True
            trace.emit("agent", "tool_call", params={"tool": b["name"], "input": b.get("input"), "error": err,
                                                     "tool_s": round(time.monotonic() - t0, 3)},
                       why=out[:200] if isinstance(out, str) else "image")
            results.append({"type": "tool_result", "tool_use_id": b["id"], "content": out, "is_error": err})
        messages.append({"role": "user", "content": results})  # all results in ONE user message
        if tools.proposal is not None:
            stop_reason = "proposed"
            break

    if tools.proposal is None and tools.measurements:  # fallback 1: Claude's last tool measurement, no extra time
        why = f"agent stopped ({stop_reason}) without a proposal: last tool measurement"
        trace.emit("agent", "fallback", why=why)
        final = Result({"value": tools.measurements[-1]}, 0.0, why, debug={"fallback": True})
    elif tools.proposal is None:  # fallback 2: always end with an answer
        why = f"agent stopped ({stop_reason}) without a proposal: scripted measure fallback"
        trace.emit("agent", "fallback", why=why)
        if WRITE_BUDGET - inst.ledger.writes < MIN_WRITES_LEFT:  # no room for the solver: keep the submit
            res = Result({}, 0.0, "no actions left for the scripted measure")
        else:
            try:
                res = measure.solve(inst, briefing)
            except Exception as e:  # noqa: BLE001 - a broken stage must not lose the run
                res = Result({}, 0.0, f"measure raised {type(e).__name__}: {e}")
        if not valid_answer(briefing.kind, res.answer):
            res = fallback_result(briefing, res)
        final = Result(res.answer, 0.0, f"{why}; {res.why}", debug={"fallback": True})
    else:
        p = tools.proposal
        trace.emit("agent", "approval_request", params={"answer": {"value": p["value"]}}, confidence=p["confidence"],
                   why=p["why"])
        t0 = time.monotonic()
        ok = approve(p) if approve else True
        trace.emit("human", "approval", params={"approved": ok, "wait_s": round(time.monotonic() - t0, 2)})
        if not ok:  # rejected: keep the measurement but record that a human vetoed the agent's reasoning
            p = {**p, "why": f"human rejected agent proposal; kept value. {p['why']}", "confidence": 0.0}
        final = Result({"value": p["value"]}, p["confidence"], p["why"], debug={"fallback": False})
    final.debug.update(agent_stop=stop_reason, tokens=tokens, turns=len([m for m in messages if m["role"] == "assistant"]))
    trace.emit("agent", "result", params={"answer": final.answer, "stop": stop_reason, "tokens": tokens},
               confidence=final.confidence, why=final.why)
    return finalize(inst, briefing, final, dry_run, confirm)
