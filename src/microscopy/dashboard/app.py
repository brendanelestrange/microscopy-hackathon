"""Dashboard: start a dry run, watch it live, read the answer, compare with earlier runs.

    uv run streamlit run src/microscopy/dashboard/app.py

Reads only trace.jsonl files and frame PNGs (runs/**/ + the shipped example). The one exception: the Run
button starts `python -m microscopy.orchestrator` as a subprocess, always a dry run: it never passes the scored-run flags.
No API key needed for --source fake.
"""

from __future__ import annotations

import json
import os
import subprocess
import time
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

from microscopy import challenges, config
from microscopy.dashboard import data
from microscopy.dashboard.data import list_traces, load, state_at

st.set_page_config(page_title="SEM agent", layout="wide")
ss = st.session_state
LOG_DIR = config.RUNS_DIR / ".dashboard"  # stdout/stderr of runs started here (runs/ is git-ignored)

# Widget state can only be changed before the widget is drawn, so callbacks and fragments leave requests here.
for key in ("trace", "live", "view"):
    if f"next_{key}" in ss:
        ss[key] = ss.pop(f"next_{key}")
ss.setdefault("view", "Run")
ss.setdefault("live", False)
if "restored" not in ss:  # first run of this page: reopen what the dark-mode reload carried in the URL
    ss.restored = True
    ss.restore_trace = st.query_params.pop("trace", None)
    if st.query_params.get("view") in ("Run", "History"):
        ss.view = st.query_params.pop("view")


@st.cache_resource
def sandbox_slot() -> dict:
    """Shared by every browser tab of this dashboard: the sandbox run in progress, if any.

    Each person has ONE sandbox; starting a second run closes the first, so only one may run at a time.
    """
    return {"proc": None}


def sandbox_busy() -> bool:
    proc = sandbox_slot()["proc"]
    return proc is not None and proc.poll() is None


def job_running() -> bool:
    job = ss.get("job")
    return job is not None and job["proc"].poll() is None


def start_run(challenge: str, seed: int, source: str, mode: str) -> None:
    cmd = data.orchestrator_cmd(challenge, seed, source, mode)
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    out, err = LOG_DIR / f"{stamp}-{challenge}.out", LOG_DIR / f"{stamp}-{challenge}.err"
    before = set(config.RUNS_DIR.glob("*/trace.jsonl"))
    since = time.time()
    with out.open("w") as fo, err.open("w") as fe:
        # stdin closed: any y/N prompt reads EOF = "no", and the agent runs without asking the operator.
        proc = subprocess.Popen(cmd, cwd=config.ROOT, stdin=subprocess.DEVNULL, stdout=fo, stderr=fe,
                                env={**os.environ, "PYTHONUNBUFFERED": "1"})
    if source == "sandbox":
        sandbox_slot()["proc"] = proc
    ss.job = {"proc": proc, "cmd": cmd, "challenge": challenge, "seed": seed, "source": source, "mode": mode,
              "before": before, "since": since, "out": out, "err": err, "trace": None}


def tail(path: Path, n: int = 25) -> str:
    try:
        return "\n".join(path.read_text().splitlines()[-n:])
    except OSError:
        return ""


def poll_job() -> None:
    """Attach the new trace to the view once it appears; called every second while a run is going."""
    job = ss.get("job")
    if job is None or job["trace"] is not None:
        return
    found = data.find_new_trace(job["challenge"], job["before"], job["since"])
    if found:
        job["trace"] = found
        data.write_launch(found.parent, challenge=job["challenge"], seed=job["seed"], source=job["source"],
                          mode=job["mode"], started=job["since"])
        ss.next_trace, ss.next_live, ss.next_view = found, True, "Run"


# ---- sidebar: Run panel --------------------------------------------------------------------------------
ids = challenges.challenge_ids()
with st.sidebar:
    st.header("Run an experiment")
    challenge = st.selectbox("Challenge", ids, index=ids.index("um-lens-diameter"),
                             format_func=lambda c: f"{c} · {challenges.spec(c).feature}")
    seed = st.number_input("Seed", min_value=0, value=1, step=1)
    if seed % config.HOLDOUT_MODULUS == 0:
        st.caption(f"Seed {seed} is a holdout seed (seed % {config.HOLDOUT_MODULUS} == 0): "
                   "kept for final evaluation, don't tune on it.")
    source = st.radio("Source", data.SOURCES, horizontal=True,
                      help="fake: synthetic scene on this computer, no key. sandbox: your own sandbox "
                           "(needs SEMTWIN_KEY in .env). Neither is a scored run.")
    mode = st.radio("Mode", data.MODES, horizontal=True,
                    help="scripted: align → locate → measure. agent: Claude drives the tools "
                         "(needs ANTHROPIC_API_KEY).")
    busy_reason = data.run_blocked(source, job_running(), sandbox_busy())
    if st.button("Run", type="primary", use_container_width=True, disabled=busy_reason is not None,
                 help=busy_reason or "Dry run: the answer is never submitted."):
        start_run(challenge, int(seed), source, mode)
        st.rerun()
    if busy_reason:
        st.caption(f"Run is disabled: {busy_reason}.")
    st.caption("Always a dry run: this page cannot start a scored challenge.")

    @st.fragment(run_every=1.0 if job_running() else None)
    def job_status() -> None:
        job = ss.get("job")
        if job is None:
            return
        running = job["proc"].poll() is None
        poll_job()
        if "next_trace" in ss:
            st.rerun()  # switch the main view to the new trace
        label = f"{job['challenge']} · seed {job['seed']} · {job['source']} · {job['mode']}"
        if running:
            st.info(f"running… {time.time() - job['since']:.0f} s\n\n{label}")
            return
        if job.get("shown_done") is not True:
            job["shown_done"] = True
            if job["trace"] is not None:
                ss.next_live = False  # finished: hand the slider back for scrubbing
            st.rerun()  # re-enable Run
        code = job["proc"].returncode
        if code == 0 and job["trace"] is not None:
            st.success(f"done\n\n{label}")
        else:
            st.error(f"failed (exit code {code})\n\n{label}")
            st.code(tail(job["err"]) or tail(job["out"]) or "(no output)", language=None)

    job_status()

    st.divider()
    st.header("Watch")
    traces = list_traces()
    if (back := data.trace_from_key(ss.pop("restore_trace", None), traces)) is not None:
        ss.trace = back
    if traces and ss.get("trace") not in traces:
        ss.pop("trace", None)


def dark_mode_toggle(trace: Path | None, view: str) -> None:
    """Streamlit picks its theme when the page loads, so switching reloads the page (same trace and view)."""
    st.divider()
    is_dark = st.context.theme.type == "dark"
    busy = job_running()
    want = st.toggle("Dark mode", value=is_dark, disabled=busy,
                     help="Wait for your run to finish: switching reloads the page." if busy else
                          "Reloads the page in the other theme, on the same trace.")
    if want != is_dark:
        q = data.theme_query(want, data.trace_key(trace) if trace else None, view)
        st.html(f"<script>window.location.replace(window.location.pathname + {json.dumps(q)});</script>",
                unsafe_allow_javascript=True)


def label(p: Path) -> str:
    try:
        return str(p.parent.relative_to(config.RUNS_DIR))
    except ValueError:
        return f"example ({p.parent.name})"


view = st.segmented_control("View", ["Run", "History"], key="view",
                            label_visibility="collapsed") or "Run"
st.title("SEM metrology agent")

if not traces:
    st.info("No runs yet. Pick a challenge in the sidebar and press **Run**.")
    with st.sidebar:
        dark_mode_toggle(None, view)
    st.stop()

with st.sidebar:
    path = st.selectbox("Trace", traces, format_func=label, key="trace")
    live = st.toggle("Live (follow the file)", key="live")
    refresh_s = st.slider("Refresh every [s]", 0.5, 5.0, 1.0, disabled=not live)
    dark_mode_toggle(path, view)


# ---- Run view ------------------------------------------------------------------------------------------
def briefing_card(challenge_id: str | None) -> None:
    with st.container(border=True):
        if challenge_id is None:
            st.markdown("**Briefing** · this trace is not from a known challenge")
            return
        sp = challenges.spec(challenge_id)
        a, b, c = st.columns([3, 1, 1])
        a.markdown(f"**{challenge_id}**  \nMeasure: {sp.feature}" + (f"  \n_{sp.hint}_" if sp.hint else ""))
        b.metric("quantity", sp.quantity + (" (no unit)" if sp.unit == "1" else ""))
        c.metric("tolerance", f"± {100 * sp.tolerance:g} %")
        with st.expander("full brief"):
            st.write(challenges.snapshot()[challenge_id].get("brief", ""))


def stage_bar(events: list[dict]) -> None:
    prog = data.stage_progress(events)
    parts = []
    for s in prog.stages:
        name = s
        if s == "submit" and "submit" in prog.done:
            name = "submitted" if prog.submitted else "submit (dry run: not sent)"
        if s in prog.done:
            parts.append(f":green[✓ {name}]")
        elif s == prog.current:
            parts.append(f":blue-background[**▶ {name}**]")
        else:
            parts.append(f":gray[{name}]")
    st.markdown("  →  ".join(parts))


def answer_and_clock(events: list[dict], challenge_id: str | None) -> None:
    sp = challenges.spec(challenge_id) if challenge_id else None
    value, conf = data.final_answer(events)
    truth = data.truth_of(events)
    err = data.rel_error(value, truth)
    c = st.columns([2, 1, 1, 2])
    c[0].metric("answer", data.format_value(value, sp.unit if sp else "m") if value is not None else "pending…")
    c[1].metric("confidence", "–" if conf is None else f"{conf:.2f}")
    if err is None:
        c[2].metric("error vs truth", "–", help="Shown when the trace records the ground truth (fake runs).")
    else:
        ok = sp is not None and abs(err) <= sp.tolerance
        c[2].metric("error vs truth", f"{100 * err:+.2f} %", "pass" if ok else "fail",
                    delta_color="normal" if ok else "inverse")
    t, limit = data.elapsed(events), config.SUBMIT_DEADLINE_S
    with c[3]:
        st.markdown(f"**clock** {t:.1f} s of {limit:.0f} s submit deadline")
        st.progress(min(t / limit, 1.0))


def confidence_chart(events: list[dict]) -> None:
    rows = data.timeline(events)
    if not rows:
        st.caption("confidence timeline: no judgements yet")
        return
    df = pd.DataFrame(rows, columns=["t", "module", "confidence"])  # plain names: Vega reads "[" as a path
    # A judgement holds until the module makes the next one: carry each module's last value to "now".
    now = float(events[-1].get("t", 0.0))
    held = df.groupby("module", as_index=False).last().assign(t=now)
    df = pd.concat([df, held], ignore_index=True)
    lines = alt.Chart(df).mark_line(point=alt.OverlayMarkDef(size=60), interpolate="step-after").encode(
        x=alt.X("t:Q", title="time since start [s]"),
        y=alt.Y("confidence:Q", title="confidence", scale=alt.Scale(domain=[0, 1])),
        color=alt.Color("module:N", title="module"), tooltip=["t", "module", "confidence"])
    rule = alt.Chart(pd.DataFrame({"stop": [config.SUBMIT_CONFIDENCE]})).mark_rule(
        strokeDash=[4, 4], color="#888888").encode(y="stop:Q")  # gray reads in light and dark mode
    st.altair_chart((lines + rule).properties(height=220, title="confidence vs time (dashed: stop refining)"),
                    use_container_width=True)


def render(events: list[dict], scrub: bool) -> None:
    """scrub=True: replay with an event slider; False: follow the newest event."""
    challenge_id = data.challenge_of(path.parent.name)
    briefing_card(challenge_id)
    i = st.slider("replay: event", 0, len(events) - 1, len(events) - 1) if scrub and len(events) > 1 \
        else len(events) - 1
    shown = events[: i + 1]
    stage_bar(shown)
    answer_and_clock(shown, challenge_id)
    confidence_chart(shown)

    s = state_at(events, i, path.parent)
    led = s.ledger
    c = st.columns(6)
    c[0].metric("time [s]", f"{led.get('elapsed_s', s.t):.1f}")
    c[1].metric("requests", led.get("requests", 0))
    c[2].metric("writes (budget 180)", led.get("writes", 0))
    c[3].metric("images", led.get("images", 0))
    c[4].metric("dose [C]", f"{s.dose_C:.2e}")
    c[5].metric("touch alarms (-50 each)", led.get("touch_alarms", 0))
    if s.pending_approval:
        st.warning(f"Waiting for human approval: {s.pending_approval.get('why')}  {s.pending_approval.get('params')}")
    if s.alarms:
        st.error(f"{len(s.alarms)} alarm/error events, last: {s.alarms[-1]['action']} {s.alarms[-1].get('params')}")

    left, right = st.columns([3, 2])
    with left:
        if s.image and s.image.exists():
            ev = s.image_event or {}
            p = ev.get("params", {})
            st.image(str(s.image), caption=f"seq {ev.get('seq')}  mag {p.get('mag')}  focus {p.get('focus')}",
                     use_container_width=True)
        else:
            st.info("no frame yet")
    with right:
        st.subheader("Modules: why + confidence")
        for mod, m in s.modules.items():
            conf = m["confidence"]
            st.markdown(f"**{mod}** · `{m['action']}`  \n{m['why'] or '-'}")
            if conf is not None:
                st.progress(min(max(float(conf), 0.0), 1.0), text=f"confidence {conf:.2f}")
        st.subheader("Controls set")
        st.json(s.controls, expanded=False)
    st.subheader("Events (newest first)")
    st.dataframe([{k: e.get(k) for k in ("seq", "t", "module", "action", "confidence", "why")} | {
        "params": str(e.get("params"))[:120]} for e in s.recent], use_container_width=True, hide_index=True)


# ---- History view --------------------------------------------------------------------------------------
@st.cache_data(show_spinner=False)
def summary(p: Path, mtime: float, launch_mtime: float) -> dict:
    return data.run_summary(p)  # mtimes are only cache keys: a trace still being written is re-read


def mtime(p: Path) -> float:
    try:
        return p.stat().st_mtime
    except OSError:
        return 0.0


def history_view() -> None:
    rows = [summary(p, mtime(p), mtime(p.parent / data.LAUNCH_FILE)) for p in traces if data.is_run(p)]
    if not rows:
        st.info("No runs in runs/ yet.")
        return
    cols = ["challenge", "seed", "source", "mode", "answer", "confidence", "time_s", "error_pct", "pass",
            "status", "run"]
    df = pd.DataFrame(rows)[cols]
    df["seed"] = df["seed"].astype("Int64")  # blank, not "None", where unknown
    for c in ("confidence", "time_s", "error_pct"):
        df[c] = pd.to_numeric(df[c])
    df[["source", "mode"]] = df[["source", "mode"]].fillna("")
    df["pass"] = df["pass"].map({True: "pass", False: "fail"}).fillna("")  # blank = truth unknown, not a fail
    st.caption("Click a row to open its replay. Seed / source / mode are known for runs started from this "
               "page; error % needs the ground truth in the trace (fake runs).")

    def open_selected() -> None:
        sel = ss["history_table"].selection.rows
        if sel:
            ss.next_trace, ss.next_live, ss.next_view = rows[sel[0]]["path"], False, "Run"

    st.dataframe(df, key="history_table", on_select=open_selected, selection_mode="single-row",
                 hide_index=True, use_container_width=True,
                 column_config={"confidence": st.column_config.NumberColumn(format="%.2f"),
                                "time_s": st.column_config.NumberColumn("time [s]", format="%.1f"),
                                "error_pct": st.column_config.NumberColumn("error %", format="%+.2f")})


if view == "History":
    history_view()
elif live:
    @st.fragment(run_every=refresh_s)
    def follow() -> None:
        events = load(path)
        if events:
            render(events, scrub=False)
        else:
            st.info("waiting for the first event…")

    follow()
else:
    events = load(path)
    if not events:
        st.info("empty trace")
        st.stop()
    render(events, scrub=True)
