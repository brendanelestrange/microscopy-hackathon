# Deck: the agent makes a tuning decision

`../agent-tuning-decision.pptx` (9 slides, auto-playing entrance animations on slides 2 to 5, animated GIF on slide 4,
dashboard screenshots on slides 7 to 9).

Story: on the offline fake microscope (`um-pic-grating-pitch`, seed 1) the 15 um measuring view is left defocused
and astigmatic; `measure_feature` returns `good=false` (comb fit failed); the agent's choice is `refocus`; the tool
sweeps focus, then stigY, and returns focus 11.181 mm / stigY +0.086 in 27 actions; two `measure_feature` readings
then agree (667.551 / 667.549 nm) and are accepted; the truth is 667.62 nm (0.01 % error, tolerance 1 %).

All tool calls and numbers are real outputs of `orchestrator.agent.Tools` on `FakeInstrument`; nothing was
submitted. The language model was not in the loop: slide 3 shows the tool result Claude reads and the refocus tool's
own description, not a Claude reply.

Style follows `src/microscopy/dashboard/DESIGN.md` (built from the anti-slop, impeccable and taste-skill rules):
neutral light theme, one accent `#2f6fc0`, one type family (Calibri; Courier New only for literal tool output), no
stat tiles, eyebrows, numbered sections or cards around groups, no invented text, and motion only where it tells the
story (slides 2 to 5 build step by step; slides 1 and 6 and the transitions are static).

Rebuild (OUT is any scratch folder):

    uv run python capture.py um-pic-grating-pitch 1 OUT 0.5 25e-6   # before/after frames + log.json
    mkdir OUT/sweep && uv run python sweep.py OUT/sweep              # every frame refocus scans + sweep.json
    python make_gif.py OUT                                           # OUT/assets/refocus.gif (copy before/after.png there too)
    node build.js OUT/assets OUT/raw.pptx <pptx-skill-dir>           # needs pptxgenjs, react-icons, react-dom, sharp
    python animate.py OUT/raw.pptx agent-tuning-decision.pptx         # adds the PowerPoint animations

`build.js` uses `scripts/apply_theme.js` from the Claude pptx skill to write the theme colours.

Dashboard screenshots (slides 7 to 9): start the dashboard on port 8599
(`uv run streamlit run src/microscopy/dashboard/app.py --server.headless true --server.port 8599`), then
`node dashboard_batch.js OUT` presses "Test on 4 samples" for um-pic-grating-pitch (seeds 1 to 4, fake, fixed script)
and `node dashboard_shots.js OUT <run dir of seed 1>` saves `run-top.png`, `run-steps.png` and `history.png`; copy
them into the assets folder as `dash-run-top.png`, `dash-run-steps.png` and `dash-history.png`. The 4 answers were
checked by hand against the fake microscope's true values (all within 0.02 %); the dashboard cannot show that yet
because the trace does not record the truth.
