// Deck: the agent hits a smeared frame, decides, and the refocus tool fixes it.
// Every number on the slides comes from capture.py / sweep.py runs on FakeInstrument
// (um-pic-grating-pitch, seed 1). Animations are added afterwards by animate.py.
const path = require("path");
const pptxgen = require("pptxgenjs");
const React = require("react");
const ReactDOMServer = require("react-dom/server");
const sharp = require("sharp");
const { GiMicroscope } = require("react-icons/gi");
const { FiFileText, FiMessageSquare, FiTool, FiRepeat, FiCrosshair, FiCheckCircle, FiShield } = require("react-icons/fi");

const A = process.argv[2]; // assets dir
const OUT = process.argv[3];
const SKILL = process.argv[4];
const { applyTheme } = require(path.join(SKILL, "scripts/apply_theme.js"));

const THEME = {
  name: "Beam Console",
  headFontFace: "Arial",
  bodyFontFace: "Calibri",
  colors: {
    dk1: "0B1220", lt1: "FFFFFF", dk2: "16233A", lt2: "CBD5E1",
    accent1: "22D3EE", accent2: "F59E0B", accent3: "F87171", accent4: "4ADE80",
    accent5: "64748B", accent6: "A78BFA", hlink: "22D3EE", folHlink: "A78BFA",
  },
};
const HEX = THEME.colors;
const MONO = "Courier New";

async function icon(Comp, color) {
  const svg = ReactDOMServer.renderToStaticMarkup(React.createElement(Comp, { color: "#" + color, size: 256 }));
  const buf = await sharp(Buffer.from(svg)).resize(256, 256).png().toBuffer();
  return "image/png;base64," + buf.toString("base64");
}

(async () => {
  const pres = new pptxgen();
  pres.layout = "LAYOUT_WIDE"; // 13.333 x 7.5
  pres.title = "Watching the agent make a tuning call";
  pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
  const C = pres.SchemeColor;
  const BG = { color: C.text1 };
  const FOOT = "Offline replay on the fake microscope · um-pic-grating-pitch, seed 1";

  pres.defineSlideMaster({
    title: "Title",
    background: BG,
    objects: [
      { placeholder: { options: { name: "title", type: "title", x: 0.7, y: 2.0, w: 7.0, h: 2.0, fontSize: 44, bold: true,
          color: C.background1, valign: "bottom", align: "left", margin: 0 }, text: "" } },
      { placeholder: { options: { name: "body", type: "body", x: 0.7, y: 4.25, w: 7.0, h: 1.2, fontSize: 20,
          color: C.background2, valign: "top", margin: 0 }, text: "" } },
    ],
  });
  pres.defineSlideMaster({
    title: "Content",
    background: BG,
    objects: [
      { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.35, w: 12.13, h: 0.85, fontSize: 32, bold: true,
          color: C.background1, valign: "middle", align: "left", margin: 0 }, text: "" } },
      { text: { text: FOOT, options: { x: 0.6, y: 7.0, w: 9.0, h: 0.3, fontSize: 10, color: C.accent5, margin: 0 } } },
    ],
    slideNumber: { x: 12.23, y: 7.0, w: 0.5, h: 0.3, fontSize: 10, color: "64748B", align: "right" },
  });

  const card = (s, name, x, y, w, h, fill = C.text2, extra = {}) =>
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { objectName: name, x, y, w, h, rectRadius: 0.08, fill: { color: fill },
      line: { color: fill, width: 0 }, ...extra });

  // ---------------- 1. Title ----------------
  pres.addSection({ title: "Intro" });
  let s = pres.addSlide({ masterName: "Title", sectionTitle: "Intro" });
  s.addText("Watching the agent make a tuning call", { placeholder: "title" });
  s.addText("A smeared frame, one decision, and the tool that fixes it", { placeholder: "body" });
  s.addImage({ path: `${A}/before.png`, x: 8.3, y: 1.35, w: 4.4, h: 3.3, objectName: "title-before", altText: "SEM frame of the grating, smeared: teeth not resolved" });
  s.addImage({ path: `${A}/after.png`, x: 8.3, y: 1.35, w: 4.4, h: 3.3, objectName: "title-after", altText: "SEM frame of the grating after refocus: sharp vertical teeth" });
  s.addText("Frame rejected → refocus → frame accepted", { x: 8.3, y: 4.75, w: 4.4, h: 0.35, fontSize: 12,
    color: C.background2, margin: 0, isTextBox: true, objectName: "title-caption" });
  s.addText(FOOT, { x: 0.7, y: 6.7, w: 9, h: 0.3, fontSize: 12, color: C.accent5, margin: 0, isTextBox: true });
  s.addNotes("Everything in this deck is a real run of the agent's tool layer on the offline fake microscope "
    + "(um-pic-grating-pitch, seed 1), so the true pitch is known exactly. The tool calls and results are what the code "
    + "returned. Claude's one-line reason on slide 3 is illustrative: no recorded Claude transcript of this decision exists yet.");

  // ---------------- 2. The loop ----------------
  pres.addSection({ title: "How it decides" });
  s = pres.addSlide({ masterName: "Content", sectionTitle: "How it decides" });
  s.addText("Claude decides; tested tools do the tuning", { placeholder: "title" });
  const loop = [
    { t: "Microscope", d: "Scans a frame at the current focus, stigmator and view", ic: GiMicroscope, col: HEX.accent1 },
    { t: "Tool result", d: "Numbers plus flags: good, reject_reason, accepted", ic: FiFileText, col: HEX.accent1 },
    { t: "Claude", d: "Reads the result and picks the next tool, one short reason", ic: FiMessageSquare, col: HEX.accent2 },
    { t: "Tool layer", d: "Runs the module's tested code: refocus, measure_feature …", ic: FiTool, col: HEX.accent1 },
  ];
  const bx = 0.6, bw = 2.65, gap = 0.51, by = 1.65, bh = 2.55;
  for (let i = 0; i < loop.length; i++) {
    const x = bx + i * (bw + gap);
    card(s, `loop-card-${i}`, x, by, bw, bh, C.text2);
    s.addImage({ data: await icon(loop[i].ic, loop[i].col), x: x + 0.3, y: by + 0.3, w: 0.6, h: 0.6, objectName: `loop-icon-${i}`, altText: "icon" });
    s.addText(loop[i].t, { x: x + 0.3, y: by + 1.05, w: bw - 0.6, h: 0.45, fontSize: 20, bold: true, color: C.background1,
      margin: 0, isTextBox: true, objectName: `loop-title-${i}` });
    s.addText(loop[i].d, { x: x + 0.3, y: by + 1.5, w: bw - 0.6, h: 0.9, fontSize: 14, color: C.background2, margin: 0,
      valign: "top", isTextBox: true, objectName: `loop-desc-${i}` });
    if (i < loop.length - 1) {
      s.addShape(pres.shapes.RIGHT_ARROW, { x: x + bw + 0.08, y: by + bh / 2 - 0.17, w: gap - 0.16, h: 0.34,
        fill: { color: C.accent5 }, line: { color: C.accent5, width: 0 }, objectName: `loop-arrow-${i}` });
    }
  }
  // return path: tool layer -> microscope
  s.addShape(pres.shapes.LINE, { x: bx + 3 * (bw + gap) + bw / 2, y: by + bh, w: 0, h: 0.4, line: { color: HEX.accent5, width: 2 },
    objectName: "loop-ret-1" });
  s.addShape(pres.shapes.LINE, { x: bx + bw / 2, y: by + bh + 0.4, w: 3 * (bw + gap), h: 0, line: { color: HEX.accent5, width: 2 },
    objectName: "loop-ret-2" });
  s.addShape(pres.shapes.LINE, { x: bx + bw / 2, y: by + bh, w: 0, h: 0.4, line: { color: HEX.accent5, width: 2, beginArrowType: "triangle" },
    objectName: "loop-ret-3" });
  s.addText("sets controls, scans again", { x: 4.9, y: by + bh + 0.47, w: 3.5, h: 0.3, fontSize: 12, color: C.accent5,
    align: "center", margin: 0, isTextBox: true, objectName: "loop-ret-label" });
  const rules = [
    ["Numbers come from tools", "Claude never estimates a value from an image"],
    ["Only accepted values submit", "A scripted measure, or two good readings that agree"],
    ["Heavy tools can be refused", "If they could pass the action budget or the deadline"],
  ];
  for (let i = 0; i < rules.length; i++) {
    const x = 0.6 + i * 4.11;
    s.addImage({ data: await icon(FiShield, HEX.accent4), x, y: 5.75, w: 0.4, h: 0.4, objectName: `rule-icon-${i}`, altText: "icon" });
    s.addText([{ text: rules[i][0], options: { bold: true, color: C.background1, breakLine: true } },
      { text: rules[i][1], options: { color: C.background2 } }],
      { x: x + 0.55, y: 5.68, w: 3.4, h: 0.95, fontSize: 14, margin: 0, valign: "top", isTextBox: true, objectName: `rule-text-${i}` });
  }
  s.addNotes("The loop: the microscope scans, a tool returns numbers and quality flags, Claude reads them and picks the next "
    + "tool, and the tool layer runs the module's tested code. Claude never produces the measured number itself. "
    + "The three rules underneath are enforced in orchestrator/agent.py, not left to the model.");

  // ---------------- 3. Decision point ----------------
  pres.addSection({ title: "The decision" });
  s = pres.addSlide({ masterName: "Content", sectionTitle: "The decision" });
  s.addText("Decision point: the measurement frame is rejected", { placeholder: "title" });
  s.addImage({ path: `${A}/before.png`, x: 0.6, y: 1.5, w: 5.6, h: 4.2, objectName: "d-frame", altText: "Rejected SEM frame at the 15 um view: smeared, no teeth visible" });
  s.addText("Frame at the 15 µm measuring view", { x: 0.6, y: 5.82, w: 5.6, h: 0.35, fontSize: 12,
    color: C.background2, margin: 0, isTextBox: true, objectName: "d-frame-cap" });
  s.addText("focus 11.203 mm · stigY +0.90", { x: 0.6, y: 6.17, w: 5.6, h: 0.35, fontSize: 12,
    color: C.accent5, margin: 0, isTextBox: true, fontFace: MONO, objectName: "d-frame-cap2" });

  const RX = 6.6, RW = 6.13;
  card(s, "d-console", RX, 1.5, RW, 1.6, "060B14", { line: { color: HEX.dk2, width: 1 } });
  s.addText("> measure_feature()", { x: RX + 0.25, y: 1.62, w: RW - 0.5, h: 0.35, fontFace: MONO, fontSize: 15, bold: true,
    color: C.accent1, margin: 0, isTextBox: true, objectName: "d-call" });
  s.addText([
    { text: "good: false", options: { color: C.accent3, bold: true, breakLine: true } },
    { text: "reject_reason: comb fit failed", options: { color: C.background1, breakLine: true } },
    { text: "note: rejected: cannot be submitted.", options: { color: C.background2 } },
  ], { x: RX + 0.25, y: 2.02, w: RW - 0.5, h: 1.1, fontFace: MONO, fontSize: 14, margin: 0, valign: "top", isTextBox: true,
    objectName: "d-result" });

  s.addText("DECISION · what should the agent do next?", { x: RX, y: 3.42, w: RW, h: 0.35, fontSize: 14, bold: true,
    color: C.accent2, charSpacing: 1, margin: 0, isTextBox: true, objectName: "d-ask" });
  const opts = [
    { t: "measure_feature again", why: "✕  same blur, same reject" },
    { t: "raise dwell", why: "✕  noise is not the problem" },
    { t: "refocus", why: null },
    { t: "propose_submit", why: "✕  refused: no accepted value" },
  ];
  const ow = (RW - 0.2) / 2, oh = 0.62;
  opts.forEach((o, i) => {
    const x = RX + (i % 2) * (ow + 0.2), y = 3.88 + Math.floor(i / 2) * (oh + 0.15);
    card(s, `d-opt-${i}`, x, y, ow, oh, C.text2);
    s.addText(o.t, { x: x + 0.2, y, w: ow - 0.4, h: oh, fontFace: MONO, fontSize: 14, color: C.background1, margin: 0,
      valign: "middle", isTextBox: true, objectName: `d-opt-t-${i}` });
    if (o.why) {
      s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w: ow, h: oh, rectRadius: 0.08, fill: { color: "0E1626" },
        line: { color: HEX.dk2, width: 1 }, objectName: `d-dim-${i}` });
      s.addText([{ text: o.t, options: { fontFace: MONO, fontSize: 12, color: C.accent5, strike: "sngStrike", breakLine: true } },
        { text: o.why, options: { fontSize: 12, color: C.accent3 } }],
        { x: x + 0.2, y, w: ow - 0.3, h: oh, margin: 0, valign: "middle", isTextBox: true, objectName: `d-why-${i}` });
    } else {
      s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w: ow, h: oh, rectRadius: 0.08, fill: { color: C.accent2 },
        line: { color: C.accent2, width: 0 }, objectName: "d-pick" });
      s.addText("refocus  ✓", { x: x + 0.2, y, w: ow - 0.4, h: oh, fontFace: MONO, fontSize: 15, bold: true, color: C.text1,
        margin: 0, valign: "middle", isTextBox: true, objectName: "d-pick-t" });
    }
  });
  card(s, "d-claude", RX, 5.48, RW, 1.27, C.text2);
  s.addImage({ data: await icon(FiMessageSquare, HEX.accent2), x: RX + 0.25, y: 5.62, w: 0.36, h: 0.36, objectName: "d-claude-ic", altText: "icon" });
  s.addText([
    { text: "“The frame is smeared and the fit failed: refocus before measuring again.”", options: { color: C.background1, italic: true, breakLine: true } },
    { text: "matches the tool's own rule: use refocus when measure_feature reports good=false", options: { color: C.background2, fontSize: 12 } },
  ], { x: RX + 0.75, y: 5.58, w: RW - 1.0, h: 1.07, fontSize: 15, margin: 0, valign: "top", isTextBox: true, objectName: "d-claude-t" });
  s.addNotes("Setup: after align and locate we zoomed to the 15 µm measuring view and offset stigY by +0.5 and focus by +25 µm, the residual astigmatism and defocus live runs saw after zooming in. measure_feature returns good=false "
    + "(comb fit failed), so the value cannot be submitted. Why the other options are wrong: measuring again scans the same "
    + "smeared frame, and three rejects in a row switch measure_feature off; dwell and detector change noise, not blur; "
    + "propose_submit is refused because there is no accepted value yet. The refocus tool description says to use it when "
    + "a frame looks smeared or measure_feature reports good=false. Claude's quoted sentence is illustrative.");

  // ---------------- 4. The refocus tool ----------------
  pres.addSection({ title: "The tool" });
  s = pres.addSlide({ masterName: "Content", sectionTitle: "The tool" });
  s.addText("The refocus tool does the tuning, one write at a time", { placeholder: "title" });
  s.addImage({ path: `${A}/refocus.gif`, x: 0.6, y: 1.45, w: 5.2, h: 4.55, objectName: "r-gif", altText: "Animation of the 26 frames the refocus tool scanned: focus sweep, stigmator sweep, final sharp frame" });
  s.addText("The rejected frame and the 26 frames refocus scanned (loops in slide show)", { x: 0.6, y: 6.1, w: 5.2, h: 0.5,
    fontSize: 12, color: C.background2, margin: 0, valign: "top", isTextBox: true, objectName: "r-gif-cap" });
  const step = async (n, y, head, sub, tag) => {
    s.addShape(pres.shapes.OVAL, { x: 6.3, y: y + 0.02, w: 0.46, h: 0.46, fill: { color: C.accent1 }, line: { color: C.accent1, width: 0 },
      objectName: `${tag}-num` });
    s.addText(String(n), { x: 6.3, y: y + 0.02, w: 0.46, h: 0.46, fontSize: 16, bold: true, color: C.text1, align: "center",
      valign: "middle", margin: 0, isTextBox: true, objectName: `${tag}-num-t` });
    s.addText([{ text: head, options: { bold: true, color: C.background1, breakLine: true } },
      { text: sub, options: { color: C.background2, fontSize: 14 } }],
      { x: 6.95, y, w: 5.78, h: 0.8, fontSize: 16, margin: 0, valign: "top", isTextBox: true, objectName: `${tag}-text` });
  };
  await step(1, 1.45, "Coarse focus · 9 frames over ±160 µm at a 30 µm view",
    "Sharpness stays flat (0.019–0.021): astigmatism smears every focus", "r1");
  await step(2, 2.4, "stigY sweep · 7 points from −0.9 to +0.9",
    "Sharpness peaks near stigY 0 (0.43), so the stigmator was the real fault", "r2");
  s.addChart(pres.charts.LINE, [{ name: "Sharpness", labels: ["−0.9", "−0.6", "−0.3", "0.0", "+0.3", "+0.6", "+0.9"],
    values: [0.020, 0.024, 0.120, 0.433, 0.293, 0.047, 0.021] }], {
    x: 6.95, y: 3.2, w: 5.78, h: 1.9, objectName: "r-chart",
    chartColors: [HEX.accent2], lineSize: 3, lineDataSymbol: "circle", lineDataSymbolSize: 8,
    showLegend: false, showTitle: false,
    catAxisLabelColor: "94A3B8", valAxisLabelColor: "94A3B8", catAxisLabelFontSize: 11, valAxisLabelFontSize: 11,
    catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt",
    valAxisMinVal: 0, valAxisMaxVal: 0.5, valAxisMajorUnit: 0.25, valAxisLabelFormatCode: "0.00",
    valGridLine: { color: "1E293B", size: 1 }, catGridLine: { style: "none" },
    catAxisLineShow: false, valAxisLineShow: false,
    showCatAxisTitle: true, catAxisTitle: "stigY", catAxisTitleColor: "94A3B8", catAxisTitleFontSize: 11, catAxisTitleFontFace: "+mn-lt",
  });
  await step(3, 5.2, "Fine stig and focus, then back to the 15 µm view",
    "27 actions (30 budgeted); was focus 11.203 mm, stigY +0.90", "r3");
  card(s, "r-ret", 6.3, 6.1, 6.43, 0.6, "060B14", { line: { color: HEX.dk2, width: 1 } });
  s.addText([{ text: "→ ", options: { color: C.accent1 } },
    { text: "focus 11.181 mm · stigY +0.086", options: { color: C.background1 } }],
    { x: 6.5, y: 6.1, w: 6.1, h: 0.6, fontFace: MONO, fontSize: 14, margin: 0, valign: "middle", isTextBox: true, objectName: "r-ret-t" });
  s.addNotes("measure/refocus.py. A focus sweep alone cannot find focus here: with the stigmator off, every frame is smeared "
    + "in one direction and the sharpness score is flat. The stigY sweep finds one clear peak; the tool then refines stigY "
    + "by 0.1 either side with a parabola fit, refocuses, and checks focus at the measuring view. 27 writes in this run; "
    + "the agent budgets 30 and refuses refocus if that could pass the action budget or the deadline.");

  // ---------------- 5. Result ----------------
  pres.addSection({ title: "The result" });
  s = pres.addSlide({ masterName: "Content", sectionTitle: "The result" });
  s.addText("Back at the measuring view, two readings agree", { placeholder: "title" });
  s.addImage({ path: `${A}/before.png`, x: 0.6, y: 1.5, w: 3.9, h: 2.93, objectName: "x-before", altText: "Before refocus: smeared frame" });
  s.addImage({ path: `${A}/after.png`, x: 4.7, y: 1.5, w: 3.9, h: 2.93, objectName: "x-after", altText: "After refocus: sharp grating teeth" });
  s.addText("Before: rejected (comb fit failed)", { x: 0.6, y: 4.5, w: 3.9, h: 0.35, fontSize: 12, color: C.background2,
    margin: 0, isTextBox: true, objectName: "x-before-cap" });
  s.addText("After refocus: 45 tooth edges fitted", { x: 4.7, y: 4.5, w: 3.9, h: 0.35, fontSize: 12, color: C.background2,
    margin: 0, isTextBox: true, objectName: "x-after-cap" });
  const reading = (i, x, val, extra, ok) => {
    card(s, `x-read-${i}`, x, 5.05, 3.9, 1.35, C.text2);
    s.addText([{ text: `measure_feature #${i}`, options: { fontFace: MONO, color: C.accent1, fontSize: 13, breakLine: true } },
      { text: val, options: { bold: true, color: C.background1, fontSize: 22, breakLine: true } },
      { text: extra, options: { color: ok ? C.accent4 : C.background2, fontSize: 13 } }],
      { x: x + 0.25, y: 5.15, w: 3.4, h: 1.15, margin: 0, valign: "top", isTextBox: true, objectName: `x-read-t-${i}` });
  };
  reading(1, 0.6, "667.551 nm", "good = true · one reading is not enough", false);
  reading(2, 4.7, "667.549 nm", "good = true · agrees within 1 % → accepted", true);
  card(s, "x-stat", 9.0, 1.5, 3.73, 4.9, C.text2);
  s.addText("propose_submit", { x: 9.3, y: 1.75, w: 3.2, h: 0.35, fontFace: MONO, fontSize: 14, color: C.accent1, margin: 0,
    isTextBox: true, objectName: "x-prop" });
  s.addText("667.55 nm", { x: 9.3, y: 2.15, w: 3.2, h: 0.6, fontSize: 30, bold: true, color: C.background1, margin: 0,
    isTextBox: true, objectName: "x-prop-v" });
  s.addText("0.01 %", { x: 9.3, y: 3.0, w: 3.2, h: 1.1, fontSize: 60, bold: true, color: C.accent4, margin: 0,
    isTextBox: true, objectName: "x-err" });
  s.addText([{ text: "error against the true pitch, 667.62 nm", options: { breakLine: true } },
    { text: "tolerance for this challenge: 1 %", options: {} }],
    { x: 9.3, y: 4.15, w: 3.2, h: 0.8, fontSize: 14, color: C.background2, margin: 0, valign: "top", isTextBox: true, objectName: "x-err-l" });
  s.addText("The submitted number is the accepted value itself, never Claude's copy of it.", { x: 9.3, y: 5.45, w: 3.2, h: 0.8,
    fontSize: 12, color: C.accent5, margin: 0, valign: "top", isTextBox: true, objectName: "x-note" });
  s.addNotes("After refocus the same view resolves the grating. measure_feature returns good=true twice without any control "
    + "changing in between, the readings agree within the 1 % tolerance, so the value becomes accepted and propose_submit "
    + "can use it. The truth is known because this is the fake microscope: 667.62 nm. This replay is a dry run: nothing "
    + "was submitted to the competition server.");

  // ---------------- 6. Guardrails ----------------
  pres.addSection({ title: "Guardrails" });
  s = pres.addSlide({ masterName: "Content", sectionTitle: "Guardrails" });
  s.addText("The limits on each decision come from our live runs", { placeholder: "title" });
  const g = [
    ["1", "refocus per run", "6 live runs asked for a second refocus; none got a right answer after it", FiCrosshair],
    ["30", "actions budgeted for refocus", "The old version took 55–63 per call; two calls plus align used all 180", FiTool],
    ["3", "rejected readings in a row", "…and measure_feature switches off: no live run recovered after that", FiRepeat],
    ["2", "agreeing good readings", "…or a scripted measure value, before anything can be submitted", FiCheckCircle],
  ];
  for (let i = 0; i < g.length; i++) {
    const x = 0.6 + (i % 2) * 6.17, y = 1.55 + Math.floor(i / 2) * 2.65, w = 5.96, h = 2.4;
    card(s, `g-card-${i}`, x, y, w, h, C.text2);
    s.addImage({ data: await icon(g[i][3], HEX.accent1), x: x + 0.35, y: y + 0.4, w: 0.5, h: 0.5, objectName: `g-ic-${i}`, altText: "icon" });
    s.addText([{ text: g[i][0], options: { fontSize: 54, color: C.accent2 } },
      { text: "  " + g[i][1], options: { fontSize: 18, color: C.background1 } }],
      { x: x + 1.1, y: y + 0.2, w: w - 1.4, h: 1.0, bold: true, margin: 0, valign: "middle", isTextBox: true, objectName: `g-num-${i}` });
    s.addText(g[i][2], { x: x + 0.35, y: y + 1.35, w: w - 0.7, h: 0.85, fontSize: 14, color: C.background2, margin: 0,
      valign: "top", isTextBox: true, objectName: `g-desc-${i}` });
  }
  s.addNotes("These limits live in orchestrator/agent.py (MAX_REFOCUS, MAX_REJECTED_IN_A_ROW, the accepted-value rule) "
    + "and config.TOOL_WRITES; each one is commented with the live trace that motivated it (2026-12-17 scored runs).");

  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  console.log("wrote", OUT);
})();
