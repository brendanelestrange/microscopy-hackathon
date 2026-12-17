"""Dashboard: learn how the agent works, start a dry run, watch it live, read the answer, test it on several samples.

    uv run streamlit run src/microscopy/dashboard/app.py

Written for experimenters, not programmers: plain words, units an experimenter reads (nm, µm), a scale bar on
every frame, and every number explained. Reads only trace.jsonl files and frame PNGs (runs/**/ + the shipped
example). The one exception: the Run buttons start `python -m microscopy.orchestrator` as a subprocess,
always a dry run: it never passes the scored-run flags. No API key needed for --source fake.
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
from PIL import Image, ImageDraw, ImageFont

from microscopy import challenges, config
from microscopy.dashboard import data
from microscopy.dashboard.data import list_traces, load, state_at

st.set_page_config(page_title="SEM agent", layout="wide")
ss = st.session_state
LOG_DIR = config.RUNS_DIR / ".dashboard"  # stdout/stderr of runs started here (runs/ is git-ignored)
VIEWS = ("Run", "History", "Learn")

# Widget state can only be changed before the widget is drawn, so callbacks and fragments leave requests here.
for key in ("trace", "live", "view"):
    if f"next_{key}" in ss:
        ss[key] = ss.pop(f"next_{key}")
ss.setdefault("view", "Run")
ss.setdefault("live", False)
ss.setdefault("queue", [])  # seeds still to run in a test on several samples
if "restored" not in ss:  # first run of this page: reopen what the dark-mode reload carried in the URL
    ss.restored = True
    ss.restore_trace = st.query_params.pop("trace", None)
    if st.query_params.get("view") in VIEWS:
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


def busy() -> bool:
    """A run of this tab is going, or a test on several samples still has runs to start."""
    return job_running() or bool(ss.queue)


def start_run(challenge: str, seed: int, source: str, mode: str, batch: str | None = None,
              of: tuple[int, int] | None = None) -> None:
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
              "before": before, "since": since, "out": out, "err": err, "trace": None, "batch": batch, "of": of}


def start_test(challenge: str, seed: int, source: str, mode: str) -> None:
    """Test on several samples: the same challenge on the next 4 non-holdout seeds, one run after another."""
    seeds = data.test_seeds(seed)
    batch = time.strftime("%Y%m%d-%H%M%S")
    ss.queue = [(challenge, s, source, mode, batch, (k + 2, len(seeds))) for k, s in enumerate(seeds[1:])]
    start_run(challenge, seeds[0], source, mode, batch, (1, len(seeds)))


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
                          mode=job["mode"], started=job["since"], batch=job["batch"])
        ss.next_trace, ss.next_live, ss.next_view = found, True, "Run"


# ---- sidebar: Run panel --------------------------------------------------------------------------------
ids = challenges.challenge_ids()
with st.sidebar:
    st.header("Run an experiment")
    challenge = st.selectbox("1 · What to measure", ids, index=ids.index("um-lens-diameter"),
                             format_func=lambda c: f"{challenges.spec(c).feature} ({c})",
                             help=data.GLOSSARY["Challenge"])
    seed = st.number_input("2 · Sample version (seed)", min_value=1, value=1, step=1, help=data.GLOSSARY["Seed"])
    if seed % config.HOLDOUT_MODULUS == 0:
        st.caption(f"Seed {seed} is a holdout seed: kept aside for the final evaluation. Fine to look at, "
                   "but don't tune the method on it.")
    source = st.radio("3 · Microscope", data.SOURCES, horizontal=True, help=data.GLOSSARY["Fake / sandbox"],
                      format_func={"fake": "simulated (fake)", "sandbox": "virtual SEM (sandbox)"}.get)
    mode = st.radio("4 · Who drives", data.MODES, horizontal=True, help=data.GLOSSARY["Scripted / agent"],
                    format_func={"scripted": "fixed script", "agent": "AI agent"}.get)
    busy_reason = data.run_blocked(source, busy(), sandbox_busy())
    a, b = st.columns(2)
    if a.button("Run", type="primary", use_container_width=True, disabled=busy_reason is not None,
                help=busy_reason or "One dry run on this seed. The answer is never submitted."):
        start_run(challenge, int(seed), source, mode)
        st.rerun()
    test_seeds = data.test_seeds(int(seed))
    if b.button("Test ×4", use_container_width=True, disabled=busy_reason is not None,
                help=busy_reason or f"Test on 4 samples: run on seeds {', '.join(map(str, test_seeds))} one "
                                    "after another, then see the results in History."):
        start_test(challenge, int(seed), source, mode)
        st.rerun()
    if busy_reason:
        st.caption(f"Disabled: {busy_reason}.")
    st.caption("Always a dry run: this page cannot start a scored challenge or submit an answer.")

    @st.fragment(run_every=1.0 if busy() else None)
    def job_status() -> None:
        job = ss.get("job")
        if job is None:
            return
        running = job["proc"].poll() is None
        poll_job()
        if "next_trace" in ss:
            st.rerun()  # switch the main view to the new trace
        step = f"test run {job['of'][0]} of {job['of'][1]} · " if job["of"] else ""
        label = f"{step}{job['challenge']} · seed {job['seed']} · {job['source']} · {job['mode']}"
        if running:
            st.info(f"running… {time.time() - job['since']:.0f} s\n\n{label}")
            return
        ok = job["proc"].returncode == 0 and job["trace"] is not None
        if job.get("shown_done") is not True:
            job["shown_done"] = True
            if job["trace"] is not None:
                ss.next_live = False  # finished: hand the slider back for scrubbing
            if ss.queue and ok:
                start_run(*ss.queue.pop(0))  # next seed of the test
            else:
                ss.queue = []  # a failed run ends the test
            st.rerun()  # re-enable Run, or follow the next test run
        if ok:
            st.success(f"done\n\n{label}" + ("\n\nTest finished: see **History**." if job["of"] and
                                             job["of"][0] == job["of"][1] else ""))
        else:
            st.error(f"failed (exit code {job['proc'].returncode})\n\n{label}")
            st.code(tail(job["err"]) or tail(job["out"]) or "(no output)", language=None)

    job_status()

    st.divider()
    st.header("Open a run")
    traces = list_traces()
    if (back := data.trace_from_key(ss.pop("restore_trace", None), traces)) is not None:
        ss.trace = back
    if traces and ss.get("trace") not in traces:
        ss.pop("trace", None)


def dark_mode_toggle(trace: Path | None, view: str) -> None:
    """Streamlit picks its theme when the page loads, so switching reloads the page (same trace and view)."""
    st.divider()
    is_dark = st.context.theme.type == "dark"
    want = st.toggle("Dark mode", value=is_dark, disabled=busy(),
                     help="Wait for your run to finish: switching reloads the page." if busy() else
                          "Reloads the page in the other theme, on the same run.")
    if want != is_dark:
        q = data.theme_query(want, data.trace_key(trace) if trace else None, view)
        st.html(f"<script>window.location.replace(window.location.pathname + {json.dumps(q)});</script>",
                unsafe_allow_javascript=True)


view = st.segmented_control("View", VIEWS, key="view", label_visibility="collapsed") or "Run"
st.title("SEM metrology agent")


# ---- Learn view ----------------------------------------------------------------------------------------
def how_it_works() -> None:
    st.markdown(
        "This page runs an autonomous agent on a **virtual scanning electron microscope (SEM)**. The agent has "
        "to measure one feature on a sample (a width, a spacing, a diameter ...) and report it in metres, "
        "starting from a badly misaligned microscope with the feature out of view.\n\n"
        "**Try it**\n"
        "1. In the sidebar, pick what to measure, keep *simulated* and *fixed script*, press **Run**.\n"
        "2. Watch the steps fill in: the image the microscope sees, what the agent is doing and why, and how "
        "sure it is.\n"
        "3. Read the answer at the top, compared with the tolerance it has to meet.\n"
        "4. Press **Test ×4** to run the same measurement on 4 sample versions and see how well it works "
        "across samples (**History** view).\n\n"
        "Nothing here can submit an answer to the competition: every run is a dry run.")
    st.subheader("The steps of every run")
    for key in ("align", "locate", "measure", "submit"):
        title, text = data.STAGE_INFO[key]
        st.markdown(f"**{title}** · {text}")


def glossary() -> None:
    for term, text in data.GLOSSARY.items():
        st.markdown(f"**{term}** · {text}")


if view == "Learn":
    how_it_works()
    st.subheader("Glossary")
    glossary()

if not traces:
    if view != "Learn":
        st.info("No runs yet. Pick what to measure in the sidebar and press **Run**. New here? Open **Learn**.")
    with st.sidebar:
        dark_mode_toggle(None, view)
    st.stop()

with st.sidebar:
    path = st.selectbox("Run to show", traces, format_func=data.trace_label, key="trace",
                        help="Newest first. Runs you start appear here automatically.")
    live = st.toggle("Live (follow the run as it happens)", key="live")
    refresh_s = st.slider("Refresh every [s]", 0.5, 5.0, 1.0, disabled=not live)
    dark_mode_toggle(path, view)


# ---- Run view ------------------------------------------------------------------------------------------
def briefing_card(challenge_id: str | None) -> None:
    with st.container(border=True):
        if challenge_id is None:
            st.markdown("**Task** · this run is not from a known challenge (an example or a benchmark case)")
            return
        sp = challenges.spec(challenge_id)
        a, b, c = st.columns([3, 1, 1])
        a.markdown(f"**Task: measure the {sp.feature}**  \n`{challenge_id}` · sample: {sp.specimen}"
                   + (f"  \n_{sp.hint}_" if sp.hint else ""))
        b.metric("quantity", sp.quantity + (" (no unit)" if sp.unit == "1" else ""))
        c.metric("tolerance", f"± {100 * sp.tolerance:g} %", help=data.GLOSSARY["Tolerance"])
        with st.expander("the full brief, as the competition gives it"):
            st.write(challenges.snapshot()[challenge_id].get("brief", ""))


def stage_bar(events: list[dict]) -> None:
    prog = data.stage_progress(events)
    parts = []
    for s in prog.stages:
        name = data.STAGE_INFO[s][0]
        if s == "submit" and "submit" in prog.done:
            name = "Answer (submitted)" if prog.submitted else "Answer ready (dry run: not sent)"
        if s in prog.done:
            parts.append(f":green[✓ {name}]")
        elif s == prog.current:
            parts.append(f":blue-background[**▶ {name}**]")
        else:
            parts.append(f":gray[{name}]")
    st.markdown("  →  ".join(parts))
    if prog.current and prog.current not in prog.done:
        st.caption(f"Now: {data.STAGE_INFO[prog.current][1]}")


def answer_and_clock(events: list[dict], challenge_id: str | None) -> None:
    sp = challenges.spec(challenge_id) if challenge_id else None
    value, conf = data.final_answer(events)
    err = data.rel_error(value, data.truth_of(events))
    c = st.columns([2, 1, 1, 2])
    c[0].metric("answer", data.format_value(value, sp.unit if sp else "m") if value is not None else "pending…",
                help="The measured value, converted from metres to the unit that reads best."
                     + (f" To count it must be within ±{100 * sp.tolerance:g} % of the true value." if sp else ""))
    c[1].metric("confidence", "–" if conf is None else f"{conf:.2f}", help=data.GLOSSARY["Confidence"])
    if conf is not None:
        c[1].caption(f"{data.confidence_words(conf)} (sure enough to stop at {config.SUBMIT_CONFIDENCE:g})")
    if err is None:
        c[2].metric("error vs truth", "–", help="Shown when the run records the true value (simulated runs "
                                               "only; not recorded yet).")
    else:
        ok = sp is not None and abs(err) <= sp.tolerance
        c[2].metric("error vs truth", f"{100 * err:+.2f} %", "within tolerance" if ok else "outside tolerance",
                    delta_color="normal" if ok else "inverse")
    t, limit = data.elapsed(events), config.SUBMIT_DEADLINE_S
    with c[3]:
        st.markdown(f"**time used** {t:.1f} s of {limit:.0f} s",
                    help="A real run must answer within this time; faster answers score more.")
        st.progress(min(t / limit, 1.0))


def confidence_chart(events: list[dict]) -> None:
    rows = data.timeline(events)
    if not rows:
        st.caption("How sure the agent is: no judgements yet")
        return
    df = pd.DataFrame(rows, columns=["t", "module", "confidence"])  # plain names: Vega reads "[" as a path
    df["step"] = df["module"].map(lambda m: data.STAGE_INFO[m][0])
    # A judgement holds until the module makes the next one: carry each module's last value to "now".
    now = float(events[-1].get("t", 0.0))
    held = df.groupby("module", as_index=False).last().assign(t=now)
    df = pd.concat([df, held], ignore_index=True)
    lines = alt.Chart(df).mark_line(point=alt.OverlayMarkDef(size=60), interpolate="step-after").encode(
        x=alt.X("t:Q", title="time since start [s]"),
        y=alt.Y("confidence:Q", title="confidence", scale=alt.Scale(domain=[0, 1])),
        color=alt.Color("step:N", title="step"), tooltip=["t", "step", "confidence"])
    rule = alt.Chart(pd.DataFrame({"stop": [config.SUBMIT_CONFIDENCE]})).mark_rule(
        strokeDash=[4, 4], color="#888888").encode(y="stop:Q")  # gray reads in light and dark mode
    st.altair_chart((lines + rule).properties(
        height=200, title="How sure the agent is, per step (dashed: sure enough to stop refining)"),
        use_container_width=True)


def label_font(size: int, text: str) -> tuple[ImageFont.ImageFont, str]:
    """A font that has µ: DejaVu Sans ships with matplotlib (a project dependency). Pillow's built-in font lacks
    it, so the fallback writes 'um'."""
    try:
        import matplotlib

        return ImageFont.truetype(str(Path(matplotlib.get_data_path()) / "fonts/ttf/DejaVuSans.ttf"), size), text
    except (ImportError, OSError):
        return ImageFont.load_default(size=size), text.replace("µ", "u")


def frame_with_scale_bar(png: Path, image_event: dict | None) -> tuple[Image.Image, str]:
    """The frame with a scale bar drawn on (the PNG on disk is not changed), and a caption in plain units."""
    img = Image.open(png).convert("RGB")
    p = (image_event or {}).get("params", {})
    fov = data.field_of_view(image_event)
    parts = []
    if fov:
        _, px, text = data.scale_bar(fov, img.width)
        d = ImageDraw.Draw(img)
        font, text = label_font(max(img.width // 32, 12), text)
        tw = d.textlength(text, font=font)
        h, pad = max(img.height // 80, 3), 6
        x0, y0 = pad + 4, img.height - pad - 4 - h
        top = y0 - font.size - 4
        d.rectangle([x0 - pad, top - pad, x0 + max(px, tw) + pad, y0 + h + pad], fill=(0, 0, 0))
        d.rectangle([x0, y0, x0 + px, y0 + h], fill=(255, 255, 255))
        d.text((x0, top), text, fill=(255, 255, 255), font=font)
        parts += [f"field of view {data.format_value(fov)} wide", f"magnification ×{p['mag']:,.0f}"]
    if isinstance(p.get("focus"), (int, float)):
        parts.append(f"focus (working distance) {data.format_value(p['focus'])}")
    return img, " · ".join(parts) or "frame"


def activity_feed(events: list[dict], n: int = 8) -> None:
    steps = data.activity(events)
    if not steps:
        st.caption("No steps yet.")
        return

    def line(s: dict) -> str:
        conf = "" if s["confidence"] is None else f" · confidence {s['confidence']:.2f}"
        return f"**{data.STAGE_INFO[s['module']][0]}** · {s['t']:.1f} s{conf}  \n{s['text']}"

    for s in steps[-n:]:
        st.markdown(line(s))
    if len(steps) > n:
        with st.expander(f"all {len(steps)} steps"):
            for s in steps:
                st.markdown(line(s))


def counters(s) -> None:
    led = s.ledger
    c = st.columns(5)
    c[0].metric("microscope commands", led.get("requests", 0), help="Requests sent to the microscope so far.")
    c[1].metric("settings changed (max 180)", led.get("writes", 0), help=data.GLOSSARY["Settings changed"])
    c[2].metric("images taken", led.get("images", 0))
    c[3].metric("electron dose [C]", f"{s.dose_C:.2e}", help=data.GLOSSARY["Electron dose"])
    c[4].metric("stage collisions", led.get("touch_alarms", 0), help=data.GLOSSARY["Stage collision"])


def technical_details(events: list[dict], s) -> None:
    with st.expander("Technical details (for developers)"):
        st.markdown("**Each module's last judgement**")
        for mod, m in s.modules.items():
            conf = m["confidence"]
            st.markdown(f"**{mod}** · `{m['action']}`  \n{m['why'] or '-'}")
            if conf is not None:
                st.progress(min(max(float(conf), 0.0), 1.0), text=f"confidence {conf:.2f}")
        st.markdown("**Microscope settings (cumulative, SI units)**")
        st.json(s.controls, expanded=False)
        st.markdown("**Raw trace events (newest first)**")
        st.dataframe([{k: e.get(k) for k in ("seq", "t", "module", "action", "confidence", "why")} | {
            "params": str(e.get("params"))[:120]} for e in s.recent], use_container_width=True, hide_index=True)
        st.caption(f"trace file: {path}")


def render(events: list[dict], scrub: bool) -> None:
    """scrub=True: replay with an event slider; False: follow the newest event."""
    challenge_id = data.challenge_of(path.parent.name)
    briefing_card(challenge_id)
    i = st.slider("replay: drag to step through the run", 0, len(events) - 1, len(events) - 1) \
        if scrub and len(events) > 1 else len(events) - 1
    shown = events[: i + 1]
    stage_bar(shown)
    answer_and_clock(shown, challenge_id)

    s = state_at(events, i, path.parent)
    if s.pending_approval:
        st.warning(f"Waiting for human approval: {s.pending_approval.get('why')}  {s.pending_approval.get('params')}")
    if s.alarms:
        st.error(f"{len(s.alarms)} problem(s) during the run, last: {s.alarms[-1]['action']} · "
                 f"{s.alarms[-1].get('why') or s.alarms[-1].get('params')}")

    left, right = st.columns([3, 2])
    with left:
        st.subheader("What the microscope sees")
        if s.image and s.image.exists():
            img, caption = frame_with_scale_bar(s.image, s.image_event)
            st.image(img, caption=caption, use_container_width=True)
        else:
            st.info("no image yet")
    with right:
        st.subheader("What the agent is doing")
        activity_feed(shown)
    confidence_chart(shown)
    counters(s)
    technical_details(events, s)


# ---- History view --------------------------------------------------------------------------------------
@st.cache_data(show_spinner=False)
def summary(p: Path, mtime: float, launch_mtime: float) -> dict:
    return data.run_summary(p)  # mtimes are only cache keys: a trace still being written is re-read


def mtime(p: Path) -> float:
    try:
        return p.stat().st_mtime
    except OSError:
        return 0.0


def sample_tests(rows: list[dict]) -> None:
    tests = data.batch_summary(rows)
    st.subheader("Tests on several samples")
    if not tests:
        st.caption("None yet. Press **Test ×4** in the sidebar to run one measurement on 4 sample versions.")
        return
    st.caption("Each seed is a different sample with a different true size, so the answers are expected to "
               "differ. What matters is each answer's error against its own sample's true value: **bias** = "
               "mean error, **±2σ** = spread of the errors, both in % of the true value.")
    tdf = pd.DataFrame([{
        "started": t["batch"], "challenge": t["challenge"], "runs": t["n"],
        "seeds": ", ".join(str(x) for x in t["seeds"]), "answers": ", ".join(t["answers"]),
        "bias %": t["bias_pct"], "±2σ %": t["two_sigma_pct"], "tolerance %": t["tolerance_pct"],
        "within tolerance": t["passed"], "verdict": t["verdict"]} for t in tests])
    st.dataframe(tdf, hide_index=True, use_container_width=True,
                 column_config={"bias %": st.column_config.NumberColumn(format="%+.2f"),
                                "±2σ %": st.column_config.NumberColumn(format="%.2f"),
                                "tolerance %": st.column_config.NumberColumn(format="± %g")})
    checked = [t for t in tests if t["errors_pct"]]
    if not checked:
        return
    pick = st.selectbox("Show errors of test", range(len(checked)),
                        format_func=lambda k: f"{checked[k]['batch']} · {checked[k]['challenge']}")
    t = checked[pick]
    tol = t["tolerance_pct"] or 0.0
    pts = pd.DataFrame({"seed": [str(x) for x in t["seeds"]], "error %": t["errors_pct"]})
    band = alt.Chart(pd.DataFrame({"lo": [-tol], "hi": [tol]})).mark_rect(opacity=0.15, color="#2ca02c").encode(
        y="lo:Q", y2="hi:Q")
    dots = alt.Chart(pts).mark_circle(size=120).encode(
        x=alt.X("seed:N", title="sample version (seed)"), y=alt.Y("error %:Q", title="error vs true value [%]"),
        tooltip=["seed", "error %"])
    st.altair_chart((band + dots).properties(height=260, title="Error per sample (green band: within tolerance)"),
                    use_container_width=True)


def history_view() -> None:
    rows = [summary(p, mtime(p), mtime(p.parent / data.LAUNCH_FILE)) for p in traces if data.is_run(p)]
    if not rows:
        st.info("No runs yet.")
        return
    sample_tests(rows)
    st.subheader("All runs")
    cols = ["challenge", "seed", "source", "mode", "answer", "confidence", "time_s", "error_pct", "pass",
            "status", "run"]
    df = pd.DataFrame(rows)[cols]
    df["seed"] = df["seed"].astype("Int64")  # blank, not "None", where unknown
    for c in ("confidence", "time_s", "error_pct"):
        df[c] = pd.to_numeric(df[c])
    df[["source", "mode"]] = df[["source", "mode"]].fillna("")
    df["pass"] = df["pass"].map({True: "pass", False: "fail"}).fillna("")  # blank = truth unknown, not a fail
    st.caption("Click a row to replay that run. Seed / microscope / driver are known for runs started from this "
               "page; error % needs the true value in the run (not recorded yet).")

    def open_selected() -> None:
        sel = ss["history_table"].selection.rows
        if sel:
            ss.next_trace, ss.next_live, ss.next_view = rows[sel[0]]["path"], False, "Run"

    st.dataframe(df, key="history_table", on_select=open_selected, selection_mode="single-row",
                 hide_index=True, use_container_width=True,
                 column_config={"confidence": st.column_config.NumberColumn(format="%.2f"),
                                "time_s": st.column_config.NumberColumn("time [s]", format="%.1f"),
                                "error_pct": st.column_config.NumberColumn("error %", format="%+.2f")})


if view == "Learn":
    pass  # drawn above, before the run list was needed
elif view == "History":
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
