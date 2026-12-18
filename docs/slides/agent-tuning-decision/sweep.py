import json
import sys

from PIL import Image

from microscopy import challenges
from microscopy.imaging import sharpness, view8
from microscopy.instrument.fake import FakeInstrument
from microscopy.measure import FOV_M
from microscopy.orchestrator.agent import Tools

cid, out = "um-pic-grating-pitch", sys.argv[1]
inst = FakeInstrument.for_challenge(cid, seed=1)
T = Tools(inst, challenges.briefing(cid), None)
for s in ("align", "locate"):
    T.call("run_stage", {"name": s})
T.call("set_controls", {"values": {"mag": 0.127 / FOV_M[cid]}})
c = inst.controls()
T.call("set_controls", {"values": {"stigY": float(c["stigY"]) + 0.5, "focus": float(c["focus"]) + 25e-6}})
w0 = inst.ledger.writes
frames = []
orig = inst.acquire


def rec(*a, **k):
    img, ro = orig(*a, **k)
    c = inst.controls()
    i = len(frames)
    Image.fromarray(view8(img)).resize((512, 384)).save(f"{out}/f{i:02d}.png")
    frames.append({"i": i, "focus": c["focus"], "stigY": c["stigY"], "mag": c["mag"], "sharp": float(sharpness(img))})
    return img, ro


inst.acquire = rec
T.call("measure_feature", {})
nm = len(frames)
wm = inst.ledger.writes
T.call("refocus", {})
w1 = inst.ledger.writes
print(
    json.dumps(
        {
            "refocus_writes": w1 - wm,
            "measure_writes": wm - w0,
            "total_writes": w1,
            "measure_frames": nm,
            "frames": frames,
        },
        indent=0,
    )
)
