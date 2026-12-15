"""Dashboard: replay a recorded trace or follow a live one.

    uv run streamlit run src/microscopy/dashboard/app.py

Reads only trace.jsonl files (runs/**/trace.jsonl + the shipped example). No API key needed.
"""

from __future__ import annotations

from pathlib import Path

import streamlit as st

from microscopy import config
from microscopy.dashboard.data import list_traces, load, state_at

st.set_page_config(page_title="SEM agent", layout="wide")
st.title("SEM metrology agent")

traces = list_traces()
if not traces:
    st.warning("No traces yet. Run: uv run python -m microscopy.orchestrator --challenge um-asic-pad --source fake")
    st.stop()


def label(p: Path) -> str:
    try:
        return str(p.parent.relative_to(config.RUNS_DIR))
    except ValueError:
        return f"example ({p.parent.name})"


path = st.sidebar.selectbox("Trace", traces, format_func=label)
live = st.sidebar.toggle("Live (follow the file)", value=False)
refresh_s = st.sidebar.slider("Refresh every [s]", 0.5, 5.0, 1.0, disabled=not live)


def render(events: list[dict], i: int) -> None:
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
        if s.answer:
            st.success(f"current answer: {s.answer}")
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


if live:
    @st.fragment(run_every=refresh_s)
    def follow() -> None:
        events = load(path)
        if events:
            render(events, len(events) - 1)

    follow()
else:
    events = load(path)
    if not events:
        st.info("empty trace")
        st.stop()
    i = st.slider("event", 0, len(events) - 1, len(events) - 1)
    render(events, i)
