// Deck: the agent hits a rejected frame, decides, and the refocus tool fixes it.
// Every number on the slides comes from capture.py / sweep.py runs on FakeInstrument
// (um-pic-grating-pitch, seed 1). Animations are added afterwards by animate.py.
// Style follows src/microscopy/dashboard/DESIGN.md: neutral interface, one accent (#2f6fc0), one type family,
// no stat tiles, no eyebrows, no numbered sections, no cards around groups, no invented text, no decorative motion.
const path = require("path");
const pptxgen = require("pptxgenjs");

const A = process.argv[2]; // assets dir
const OUT = process.argv[3];
const SKILL = process.argv[4];
const { applyTheme } = require(path.join(SKILL, "scripts/apply_theme.js"));

const THEME = {
  name: "Lab Neutral",
  headFontFace: "Calibri",
  bodyFontFace: "Calibri",
  colors: {
    dk1: "1F1F1F", lt1: "FFFFFF", dk2: "5F5F5F", lt2: "F2F2F2",
    accent1: "2F6FC0", // the one accent (dashboard: .streamlit/config.toml)
    accent2: "B42318", // status: rejected (always with the word)
    accent3: "2E7D4F", // status: accepted (always with the word)
    accent4: "6B6B6B", accent5: "B8620B", accent6: "B0406E", hlink: "2F6FC0", folHlink: "5F5F5F",
  },
};
const HEX = THEME.colors;
const MONO = "Courier New"; // literal tool calls and their output only

(async () => {
  const pres = new pptxgen();
  pres.layout = "LAYOUT_WIDE"; // 13.333 x 7.5
  pres.title = "Watching the agent make a tuning call";
  pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
  const C = pres.SchemeColor;
  const FOOT = "Offline runs on the fake microscope, um-pic-grating-pitch. Nothing was submitted.";
  const FOOT1 = "Offline replay on the fake microscope, um-pic-grating-pitch, seed 1. Nothing was submitted.";

  pres.defineSlideMaster({
    title: "Title",
    background: { color: C.background1 },
    objects: [
      { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 1.7, w: 5.9, h: 2.0, fontSize: 44, bold: true,
          color: C.text1, valign: "bottom", align: "left", margin: 0 }, text: "" } },
      { placeholder: { options: { name: "body", type: "body", x: 0.6, y: 3.95, w: 6.3, h: 1.0, fontSize: 20,
          color: C.text2, valign: "top", align: "left", margin: 0 }, text: "" } },
    ],
  });
  pres.defineSlideMaster({
    title: "Content",
    background: { color: C.background1 },
    objects: [
      { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.4, w: 12.13, h: 0.8, fontSize: 36, bold: true,
          color: C.text1, valign: "middle", align: "left", margin: 0 }, text: "" } },
      { text: { text: FOOT, options: { x: 0.6, y: 7.0, w: 10.0, h: 0.3, fontSize: 10, color: C.text2, margin: 0 } } },
    ],
    slideNumber: { x: 12.23, y: 7.0, w: 0.5, h: 0.3, fontSize: 10, color: HEX.dk2, align: "right" },
  });

  const txt = (s, text, o) => s.addText(text, { margin: 0, isTextBox: true, valign: "top", ...o });
  const codeBlock = (s, name, x, y, w, h) =>
    s.addShape(pres.shapes.RECTANGLE, { objectName: name, x, y, w, h, fill: { color: C.background2 }, line: { color: HEX.lt2, width: 0 } });

  // ---------------- 1. Title ----------------
  pres.addSection({ title: "Intro" });
  let s = pres.addSlide({ masterName: "Title", sectionTitle: "Intro" });
  s.addText("Watching the agent make a tuning call", { placeholder: "title" });
  s.addText("A rejected frame, one decision, and the tool that fixes it", { placeholder: "body" });
  s.addImage({ path: `${A}/before.png`, x: 7.45, y: 2.0, w: 2.55, h: 1.91, objectName: "t-before",
    altText: "SEM frame of the grating, smeared: teeth not resolved" });
  s.addImage({ path: `${A}/after.png`, x: 10.18, y: 2.0, w: 2.55, h: 1.91, objectName: "t-after",
    altText: "SEM frame of the grating after refocus: sharp vertical teeth" });
  txt(s, "Before: 15 µm field, focus 11.203 mm", { x: 7.45, y: 4.01, w: 2.55, h: 0.5, fontSize: 12, color: C.text2 });
  txt(s, "After refocus: focus 11.181 mm", { x: 10.18, y: 4.01, w: 2.55, h: 0.5, fontSize: 12, color: C.text2 });
  txt(s, FOOT1, { x: 0.6, y: 6.7, w: 10, h: 0.3, fontSize: 12, color: C.text2 });
  s.addNotes("Every tool call and number in this deck is real output of the agent's tool layer (orchestrator/agent.py, "
    + "class Tools) on the offline fake microscope, so the true pitch is known exactly. The language model was not in "
    + "the loop for this replay: the deck shows the tool results Claude sees and the tool rule that points to refocus.");

  // ---------------- 2. The loop ----------------
  pres.addSection({ title: "How it decides" });
  s = pres.addSlide({ masterName: "Content", sectionTitle: "How it decides" });
  s.addText("Claude picks the next step; the tools do the work", { placeholder: "title" });
  const loop = [
    ["Microscope", "Scans a frame at the current focus, stigmator and field of view."],
    ["Tool result", "Numbers and flags: good, reject_reason, accepted."],
    ["Claude", "Reads the result and picks the next tool, with a one-line reason."],
    ["Tool layer", "Runs the module's tested code, for example refocus or measure_feature."],
  ];
  const nx = 0.6, nw = 2.6, ng = 0.57, ny = 1.75;
  loop.forEach(([t, d], i) => {
    const x = nx + i * (nw + ng);
    txt(s, [{ text: t, options: { bold: true, fontSize: 20, color: i === 2 ? C.accent1 : C.text1, breakLine: true } },
      { text: d, options: { fontSize: 15, color: C.text2 } }],
      { x, y: ny, w: nw, h: 1.5, paraSpaceAfter: 4, objectName: `l-node-${i}` });
    if (i < loop.length - 1) {
      s.addShape(pres.shapes.LINE, { x: x + nw + 0.1, y: ny + 0.2, w: ng - 0.2, h: 0,
        line: { color: HEX.dk2, width: 1.5, endArrowType: "triangle" }, objectName: `l-arrow-${i}` });
    }
  });
  const ry = ny + 1.75;
  s.addShape(pres.shapes.LINE, { x: nx + 3 * (nw + ng) + 0.3, y: ny + 1.55, w: 0, h: ry - ny - 1.55,
    line: { color: HEX.dk2, width: 1.5 }, objectName: "l-ret-1" });
  s.addShape(pres.shapes.LINE, { x: nx + 0.3, y: ry, w: 3 * (nw + ng), h: 0, line: { color: HEX.dk2, width: 1.5 },
    objectName: "l-ret-2" });
  s.addShape(pres.shapes.LINE, { x: nx + 0.3, y: ny + 1.55, w: 0, h: ry - ny - 1.55,
    line: { color: HEX.dk2, width: 1.5, beginArrowType: "triangle" }, objectName: "l-ret-3" });
  txt(s, "sets controls, scans again", { x: 4.9, y: ry + 0.08, w: 3.5, h: 0.3, fontSize: 12, color: C.text2, align: "center",
    objectName: "l-ret-label" });
  txt(s, "Three rules hold every decision", { x: 0.6, y: 4.6, w: 12.13, h: 0.4, fontSize: 20, bold: true, color: C.text1,
    objectName: "l-rules-h" });
  const rules = [
    ["Numbers come from tools.", "Claude never estimates a value from an image."],
    ["Only accepted values can be submitted.", "A scripted measure, or two good readings that agree."],
    ["Heavy tools can be refused.", "When they could pass the action budget or the deadline."],
  ];
  rules.forEach(([a, b], i) => {
    txt(s, [{ text: a, options: { bold: true, color: C.text1, breakLine: true } }, { text: b, options: { color: C.text2 } }],
      { x: 0.6 + i * 4.11, y: 5.1, w: 3.8, h: 1.0, fontSize: 15, objectName: `l-rule-${i}` });
  });
  s.addNotes("The microscope scans, a tool returns numbers and quality flags, Claude reads them and picks the next tool, "
    + "and the tool layer runs the module's tested code. Claude never produces the measured number itself. The three "
    + "rules are enforced in orchestrator/agent.py, not left to the model.");

  // ---------------- 3. Decision point ----------------
  pres.addSection({ title: "The decision" });
  s = pres.addSlide({ masterName: "Content", sectionTitle: "The decision" });
  s.addText("The measurement frame is rejected", { placeholder: "title" });
  s.addImage({ path: `${A}/before.png`, x: 0.6, y: 1.5, w: 5.6, h: 4.2, objectName: "d-frame",
    altText: "Rejected SEM frame at the 15 µm field of view: smeared, no teeth visible" });
  txt(s, "15 µm field of view, focus 11.203 mm, stigY +0.90. The grating teeth are not resolved.",
    { x: 0.6, y: 5.82, w: 5.6, h: 0.6, fontSize: 12, color: C.text2, objectName: "d-frame-cap" });

  const RX = 6.75, RW = 5.98;
  codeBlock(s, "d-code", RX, 1.5, RW, 1.45);
  txt(s, "measure_feature()", { x: RX + 0.25, y: 1.62, w: RW - 0.5, h: 0.35, fontFace: MONO, fontSize: 15, bold: true,
    color: C.text1, objectName: "d-call" });
  txt(s, [
    { text: "good: false", options: { color: C.accent2, bold: true, breakLine: true } },
    { text: "reject_reason: comb fit failed", options: { color: C.text1, breakLine: true } },
    { text: "note: rejected: cannot be submitted.", options: { color: C.text2 } },
  ], { x: RX + 0.25, y: 2.0, w: RW - 0.5, h: 0.9, fontFace: MONO, fontSize: 14, objectName: "d-result" });

  txt(s, "What should the agent do next?", { x: RX, y: 3.15, w: RW, h: 0.4, fontSize: 20, bold: true, color: C.text1,
    objectName: "d-ask" });
  const opts = [
    ["measure_feature again", "Same blur, same rejection."],
    ["raise dwell", "Lowers noise; the problem is blur."],
    ["propose_submit", "Refused: there is no accepted value yet."],
    ["refocus", null],
  ];
  const oh = 0.48, og = 0.06;
  opts.forEach(([name, why], i) => {
    const y = 3.65 + i * (oh + og);
    s.addShape(pres.shapes.RECTANGLE, { x: RX, y, w: RW, h: oh, fill: { color: C.background2 }, line: { color: HEX.lt2, width: 0 },
      objectName: `d-opt-${i}` });
    txt(s, name, { x: RX + 0.2, y, w: RW - 0.4, h: oh, fontFace: MONO, fontSize: 14, color: C.text1, valign: "middle",
      objectName: `d-opt-t-${i}` });
    if (why) {
      s.addShape(pres.shapes.RECTANGLE, { x: RX, y, w: RW, h: oh, fill: { color: C.background1 }, line: { color: HEX.lt2, width: 1 },
        objectName: `d-no-${i}` });
      txt(s, [{ text: name, options: { fontFace: MONO, strike: "sngStrike", color: C.text2 } },
        { text: "   " + why, options: { color: C.text2 } }],
        { x: RX + 0.2, y, w: RW - 0.3, h: oh, fontSize: 13, valign: "middle", objectName: `d-no-t-${i}` });
    } else {
      s.addShape(pres.shapes.RECTANGLE, { x: RX, y, w: RW, h: oh, fill: { color: C.accent1 }, line: { color: HEX.accent1, width: 0 },
        objectName: "d-pick" });
      txt(s, [{ text: "refocus", options: { fontFace: MONO, bold: true } }, { text: "   chosen", options: {} }],
        { x: RX + 0.2, y, w: RW - 0.4, h: oh, fontSize: 14, color: C.background1, valign: "middle", objectName: "d-pick-t" });
    }
  });
  txt(s, [
    { text: "The rule that points there, from the refocus tool's own description:", options: { color: C.text2, breakLine: true } },
    { text: "\"Use when a frame under 30 µm looks smeared or measure_feature reports good=false.\"", options: { color: C.text1 } },
  ], { x: RX, y: 5.9, w: RW, h: 0.9, fontSize: 14, objectName: "d-rule" });
  s.addNotes("Setup: after align and locate we zoomed to the 15 µm measuring view and offset stigY by +0.5 and focus by "
    + "+25 µm, the residual astigmatism and defocus live runs saw after zooming in. measure_feature returns good=false "
    + "(comb fit failed), so the value cannot be submitted. Measuring again scans the same smeared frame, and three "
    + "rejections in a row switch measure_feature off. Dwell changes noise, not blur. propose_submit is refused because "
    + "nothing is accepted yet. The quoted rule is the refocus tool description Claude reads (orchestrator/agent.py, TOOLS).");

  // ---------------- 4. The refocus tool ----------------
  pres.addSection({ title: "The tool" });
  s = pres.addSlide({ masterName: "Content", sectionTitle: "The tool" });
  s.addText("The refocus tool finds the stigmator fault", { placeholder: "title" });
  s.addImage({ path: `${A}/refocus.gif`, x: 0.6, y: 1.5, w: 5.2, h: 4.55, objectName: "r-gif",
    altText: "Animation of the 26 frames the refocus tool scanned: focus sweep, stigmator sweep, final sharp frame" });
  txt(s, "The rejected frame and the 26 frames refocus scanned. It loops in slide show.",
    { x: 0.6, y: 6.15, w: 5.2, h: 0.5, fontSize: 12, color: C.text2, objectName: "r-gif-cap" });
  const step = (tag, y, head, sub) => txt(s, [{ text: head, options: { bold: true, color: C.text1, fontSize: 17, breakLine: true } },
    { text: sub, options: { color: C.text2, fontSize: 14 } }], { x: 6.3, y, w: 6.43, h: 0.8, objectName: tag });
  step("r1", 1.5, "Focus sweep: 9 frames over ±160 µm at a 30 µm field",
    "Sharpness stays flat at 0.019 to 0.021: astigmatism smears every focus.");
  step("r2", 2.45, "Stigmator sweep: 7 points of stigY from −0.9 to +0.9",
    "Sharpness peaks at 0.43 near stigY 0, so the stigmator was the fault.");
  s.addChart(pres.charts.LINE, [{ name: "Sharpness", labels: ["−0.9", "−0.6", "−0.3", "0.0", "+0.3", "+0.6", "+0.9"],
    values: [0.020, 0.024, 0.120, 0.433, 0.293, 0.047, 0.021] }], {
    x: 6.3, y: 3.25, w: 6.43, h: 1.85, objectName: "r-chart",
    chartColors: [HEX.accent1], lineSize: 2, lineDataSymbol: "circle", lineDataSymbolSize: 7,
    showLegend: false, showTitle: false,
    catAxisLabelColor: HEX.dk2, valAxisLabelColor: HEX.dk2, catAxisLabelFontSize: 11, valAxisLabelFontSize: 11,
    catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt",
    valAxisMinVal: 0, valAxisMaxVal: 0.5, valAxisMajorUnit: 0.25, valAxisLabelFormatCode: "0.00",
    valGridLine: { color: "E5E5E5", size: 1 }, catGridLine: { style: "none" },
    catAxisLineShow: false, valAxisLineShow: false,
    showCatAxisTitle: true, catAxisTitle: "stigY", catAxisTitleColor: HEX.dk2, catAxisTitleFontSize: 11, catAxisTitleFontFace: "+mn-lt",
    showValAxisTitle: true, valAxisTitle: "sharpness", valAxisTitleColor: HEX.dk2, valAxisTitleFontSize: 11, valAxisTitleFontFace: "+mn-lt",
  });
  step("r3", 5.25, "Fine stigmator and focus, then back to the 15 µm field",
    "27 actions of the 30 the agent allows for refocus.");
  codeBlock(s, "r-ret", 6.3, 6.1, 6.43, 0.6);
  txt(s, "focus 11.203 → 11.181 mm   stigY +0.90 → +0.086", { x: 6.5, y: 6.1, w: 6.1, h: 0.6, fontFace: MONO, fontSize: 14,
    color: C.text1, valign: "middle", objectName: "r-ret-t" });
  s.addNotes("measure/refocus.py. A focus sweep alone cannot find focus here: with the stigmator off, every frame is smeared "
    + "in one direction and the sharpness score is flat. The stigY sweep finds one clear peak; the tool then refines stigY "
    + "0.1 either side with a parabola fit, refocuses, and checks focus at the measuring view. 27 writes in this run; the "
    + "agent budgets 30 and refuses refocus if that could pass the action budget or the deadline.");

  // ---------------- 5. Result ----------------
  pres.addSection({ title: "The result" });
  s = pres.addSlide({ masterName: "Content", sectionTitle: "The result" });
  s.addText("Two readings agree, so the value can be submitted", { placeholder: "title" });
  s.addImage({ path: `${A}/before.png`, x: 0.6, y: 1.5, w: 3.9, h: 2.93, objectName: "x-before", altText: "Before refocus: smeared frame" });
  s.addImage({ path: `${A}/after.png`, x: 4.7, y: 1.5, w: 3.9, h: 2.93, objectName: "x-after", altText: "After refocus: sharp grating teeth" });
  txt(s, "Before: rejected, comb fit failed", { x: 0.6, y: 4.53, w: 3.9, h: 0.35, fontSize: 12, color: C.text2, objectName: "x-before-cap" });
  txt(s, "After refocus: 45 tooth edges fitted", { x: 4.7, y: 4.53, w: 3.9, h: 0.35, fontSize: 12, color: C.text2, objectName: "x-after-cap" });
  txt(s, [
    { text: "measure_feature read 667.551 nm, then 667.549 nm at the same view with no control changed. Both readings "
      + "are good and agree within the 1 % tolerance, so the value is ", options: { color: C.text1 } },
    { text: "accepted", options: { color: C.accent3, bold: true } },
    { text: ".", options: { color: C.text1 } },
  ], { x: 0.6, y: 5.1, w: 8.0, h: 1.1, fontSize: 16, objectName: "x-reads" });
  txt(s, "Proposed pitch", { x: 9.1, y: 1.5, w: 3.63, h: 0.4, fontSize: 16, color: C.text2, objectName: "x-ans-l" });
  txt(s, "667.55 nm", { x: 9.1, y: 1.9, w: 3.63, h: 0.9, fontSize: 48, bold: true, color: C.text1, objectName: "x-ans" });
  txt(s, "The true pitch on the fake microscope is 667.62 nm, so the error is 0.01 %. The challenge allows 1 %.",
    { x: 9.1, y: 3.0, w: 3.63, h: 1.3, fontSize: 16, color: C.text1, objectName: "x-truth" });
  txt(s, "The submitted number is the accepted value itself, not Claude's copy of it.",
    { x: 9.1, y: 5.1, w: 3.63, h: 0.9, fontSize: 14, color: C.text2, objectName: "x-note" });
  s.addNotes("After refocus the same view resolves the grating. measure_feature returns good=true twice without any control "
    + "changing in between, the readings agree within the 1 % tolerance, so the value is accepted and propose_submit can "
    + "use it. The truth is known because this is the fake microscope. This replay is a dry run: nothing was submitted.");

  // ---------------- 6. Guardrails ----------------
  pres.addSection({ title: "Guardrails" });
  s = pres.addSlide({ masterName: "Content", sectionTitle: "Guardrails" });
  s.addText("Each limit on a decision comes from a live run", { placeholder: "title" });
  const head = (t) => ({ text: t, options: { bold: true, color: C.text1, fontSize: 16, border: [{ type: "none" }, { type: "none" },
    { pt: 1.5, color: HEX.dk1 }, { type: "none" }] } });
  const cell = (t, bold = false) => ({ text: t, options: { color: bold ? C.text1 : C.text2, bold, fontSize: 15,
    border: [{ type: "none" }, { type: "none" }, { pt: 0.75, color: "D9D9D9" }, { type: "none" }] } });
  s.addTable([
    [head("Limit"), head("What the live runs showed")],
    [cell("refocus runs once per run", true), cell("6 runs asked for a second refocus; none got a right answer after it.")],
    [cell("refocus gets at most 30 actions", true), cell("The old version took 55 to 63 per call; two calls plus align used all 180 actions.")],
    [cell("measure_feature turns off after 3 rejections in a row", true), cell("No run got a right value after 3 rejected readings in a row.")],
    [cell("A value needs 2 agreeing good readings, or a scripted measure", true), cell("In one run Claude submitted the mean of readings that disagreed.")],
  ], { x: 0.6, y: 1.6, w: 12.13, colW: [5.2, 6.93], rowH: 0.75, valign: "middle", margin: [0.08, 0.15, 0.08, 0], objectName: "g-table" });
  s.addNotes("These limits live in orchestrator/agent.py (MAX_REFOCUS, MAX_REJECTED_IN_A_ROW, the accepted-value rule in "
    + "propose_submit) and config.TOOL_WRITES. Each is commented in the code with the live trace that motivated it "
    + "(2026-12-17 scored runs; the averaged-readings case was um-lens-pillar-diameter).");

  // ---------------- 7-9. Dashboard screenshots ----------------
  // Screenshots of src/microscopy/dashboard/app.py (1440 x 900 px window, 2x): one "Test on 4 samples" batch of
  // um-pic-grating-pitch, seeds 1-4, fake microscope, fixed script, started from the dashboard's own sidebar.
  pres.addSection({ title: "The dashboard" });
  const DASH_NOTE = "Dashboard: uv run streamlit run src/microscopy/dashboard/app.py. The runs shown are one "
    + "'Test on 4 samples' batch started from its sidebar: um-pic-grating-pitch, seeds 1 to 4, fake microscope, fixed "
    + "script (not the AI agent), all dry runs.";
  const shot = (title, file, alt, paras, notes) => {
    const d = pres.addSlide({ masterName: "Content", sectionTitle: "The dashboard" });
    d.addText(title, { placeholder: "title" });
    d.addImage({ path: `${A}/${file}`, x: 0.6, y: 1.45, w: 8.64, h: 5.4, altText: alt, objectName: `shot-${file}` });
    d.addShape(pres.shapes.RECTANGLE, { x: 0.6, y: 1.45, w: 8.64, h: 5.4, fill: { type: "none" },
      line: { color: "D9D9D9", width: 0.75 }, objectName: `shot-frame-${file}` });
    txt(d, paras.map((t, i) => ({ text: t, options: { breakLine: i < paras.length - 1, paraSpaceAfter: 10 } })),
      { x: 9.6, y: 1.45, w: 3.13, h: 5.4, fontSize: 15, color: C.text1, objectName: `shot-text-${file}` });
    d.addNotes(DASH_NOTE + " " + notes);
  };
  shot("The dashboard shows each run in plain words", "dash-run-top.png",
    "Dashboard Run view: sidebar to start a dry run, the challenge brief, the stage bar and the answer 667.6\u00A0nm",
    ["The sidebar picks what to measure, the sample (seed), the microscope and who drives, then starts a dry run.",
      "The page cannot start a scored challenge or submit an answer.",
      "Here: um-pic-grating-pitch, seed 1, fixed script. The answer is 667.6\u00A0nm."],
    "The Run view opens with the challenge in plain words and the tolerance, then the stage bar and the one large "
    + "number on the page, the answer.");
  shot("Every step says what it did, with its confidence", "dash-run-steps.png",
    "Dashboard Run view: the 15 µm micrograph of the grating with a 2 µm scale bar, and the list of steps",
    ["The micrograph has a scale bar from the logged magnification. The caption gives the field of view, "
      + "magnification and focus.",
      "Steps so far lists each module's message once, with the time and confidence."],
    "The scale bar and caption are computed from the trace (data.field_of_view, data.scale_bar).");
  shot("History compares the same measurement across samples", "dash-history.png",
    "Dashboard History view: a 4-sample test of um-pic-grating-pitch and the table of all runs",
    ["Test on 4 samples ran seeds 1 to 4. Each seed is a different sample, so the answers differ: 667.6, 559.9, "
      + "648.3 and 684.4\u00A0nm.",
      "The error columns stay empty until the trace records the true value.",
      "Checked by hand against the fake microscope: all four are within 0.02\u00A0%, against a 1\u00A0% tolerance."],
    "Errors against the fake microscope's true values, computed outside the dashboard: seed 1 +0.002\u00A0%, seed 2 "
    + "-0.004\u00A0%, seed 3 -0.016\u00A0%, seed 4 under 0.001\u00A0%. The orchestrator does not write the truth into the trace yet, which "
    + "is why the dashboard says the answers cannot be checked.");

  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  console.log("wrote", OUT);
})();
