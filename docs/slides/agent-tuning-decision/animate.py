"""Add native PowerPoint entrance animations (fade, auto-play) to the deck build.js wrote.

Shapes are found by the objectName build.js gave them (<p:cNvPr name=...>). Each slide's sequence starts by itself
when the slide opens; each step is (start in ms after the slide opens, [shape names]), fading in over FADE_MS.
"""

import re
import shutil
import sys
import tempfile
import zipfile
from pathlib import Path

FADE_MS = 500

STEPS: dict[int, list[tuple[int, list[str]]]] = {
    # Slides 1 and 6 have no motion (DESIGN.md: no decorative motion); these builds carry the story.
    2: [
        (300, ["l-node-0"]),
        (900, ["l-arrow-0", "l-node-1"]),
        (1500, ["l-arrow-1", "l-node-2"]),
        (2100, ["l-arrow-2", "l-node-3"]),
        (2700, ["l-ret-1", "l-ret-2", "l-ret-3", "l-ret-label"]),
        (3700, ["l-rules-h", "l-rule-0", "l-rule-1", "l-rule-2"]),
    ],
    3: [
        (300, ["d-frame", "d-frame-cap"]),
        (1100, ["d-code", "d-call"]),
        (1900, ["d-result"]),
        (3000, ["d-ask"] + [f"d-opt-{i}" for i in range(4)] + [f"d-opt-t-{i}" for i in range(4)]),
        (4500, ["d-no-0", "d-no-t-0"]),
        (5300, ["d-no-1", "d-no-t-1"]),
        (6100, ["d-no-2", "d-no-t-2"]),
        (7000, ["d-pick", "d-pick-t"]),
        (7800, ["d-rule"]),
    ],
    4: [
        (300, ["r-gif", "r-gif-cap"]),
        (1200, ["r1"]),
        (2300, ["r2", "r-chart"]),
        (3800, ["r3"]),
        (4600, ["r-ret", "r-ret-t"]),
    ],
    5: [
        (300, ["x-before", "x-before-cap"]),
        (1200, ["x-after", "x-after-cap"]),
        (2200, ["x-reads"]),
        (3400, ["x-ans-l", "x-ans", "x-truth", "x-note"]),
    ],
}


def effect(ids, spid: str, first: bool) -> str:
    a, b, c = next(ids), next(ids), next(ids)
    node = "afterEffect" if first else "withEffect"
    return (
        f'<p:par><p:cTn id="{a}" presetID="10" presetClass="entr" presetSubtype="0" fill="hold" nodeType="{node}">'
        '<p:stCondLst><p:cond delay="0"/></p:stCondLst><p:childTnLst>'
        f'<p:set><p:cBhvr><p:cTn id="{b}" dur="1" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst></p:cTn>'
        f'<p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl><p:attrNameLst><p:attrName>style.visibility</p:attrName>'
        '</p:attrNameLst></p:cBhvr><p:to><p:strVal val="visible"/></p:to></p:set>'
        f'<p:animEffect transition="in" filter="fade"><p:cBhvr><p:cTn id="{c}" dur="{FADE_MS}"/>'
        f'<p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl></p:cBhvr></p:animEffect>'
        "</p:childTnLst></p:cTn></p:par>"
    )


def timing(steps: list[tuple[int, list[str]]], names: dict[str, str]) -> str:
    ids = iter(range(4, 10_000))
    groups = []
    for start, shapes in steps:
        missing = [n for n in shapes if n not in names]
        if missing:
            raise SystemExit(f"shapes not found: {missing}")
        inner = "".join(effect(ids, names[n], k == 0) for k, n in enumerate(shapes))
        groups.append(
            f'<p:par><p:cTn id="{next(ids)}" fill="hold"><p:stCondLst><p:cond delay="{start}"/></p:stCondLst>'
            f"<p:childTnLst>{inner}</p:childTnLst></p:cTn></p:par>"
        )
    return (
        '<p:timing><p:tnLst><p:par><p:cTn id="1" dur="indefinite" restart="never" nodeType="tmRoot"><p:childTnLst>'
        '<p:seq concurrent="1" nextAc="seek"><p:cTn id="2" dur="indefinite" nodeType="mainSeq"><p:childTnLst>'
        '<p:par><p:cTn id="3" fill="hold"><p:stCondLst><p:cond delay="indefinite"/>'
        '<p:cond evt="onBegin" delay="0"><p:tn val="2"/></p:cond></p:stCondLst><p:childTnLst>'
        + "".join(groups)
        + "</p:childTnLst></p:cTn></p:par></p:childTnLst></p:cTn>"
        '<p:prevCondLst><p:cond evt="onPrev" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:prevCondLst>'
        '<p:nextCondLst><p:cond evt="onNext" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:nextCondLst>'
        "</p:seq></p:childTnLst></p:cTn></p:par></p:tnLst></p:timing>"
    )


def main(src: str, dst: str) -> None:
    tmp = Path(tempfile.mkdtemp())
    with zipfile.ZipFile(src) as z:
        z.extractall(tmp)
    for n, steps in STEPS.items():
        p = tmp / f"ppt/slides/slide{n}.xml"
        xml = p.read_text(encoding="utf-8")
        names = {m.group(2): m.group(1) for m in re.finditer(r'<p:cNvPr id="(\d+)" name="([^"]+)"', xml)}
        if "<p:timing>" in xml:
            raise SystemExit(f"slide{n} already has timing")
        add = timing(steps, names)
        xml = (
            xml.replace("</p:clrMapOvr>", "</p:clrMapOvr>" + add, 1)
            if "</p:clrMapOvr>" in xml
            else xml.replace("</p:sld>", add + "</p:sld>")
        )
        p.write_text(xml, encoding="utf-8")
    Path(dst).unlink(missing_ok=True)
    with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as z:
        ct = tmp / "[Content_Types].xml"
        z.write(ct, "[Content_Types].xml")
        for f in sorted(tmp.rglob("*")):
            if f.is_file() and f != ct:
                z.write(f, f.relative_to(tmp).as_posix())
    shutil.rmtree(tmp)
    print("animated", dst)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
