import json
import sys
from pathlib import Path

from PIL import Image

from microscopy import challenges
from microscopy.imaging import view8
from microscopy.instrument.fake import FakeInstrument
from microscopy.measure import FOV_M
from microscopy.orchestrator.agent import Tools

cid = sys.argv[1]
seed = int(sys.argv[2])
out = sys.argv[3]
inst = FakeInstrument.for_challenge(cid, seed=seed)
br = challenges.briefing(cid)
T = Tools(inst, br, None)
truth = inst.s.scene.targets[cid]["value"]  # fake microscope: exact ground truth
log = {
    "truthv": truth,
    "cid": cid,
    "seed": seed,
    "brief": br.brief,
}
for s in ("align", "locate"):
    log[s] = json.loads(T.call("run_stage", {"name": s}))
hfw = FOV_M[cid]
T.call("set_controls", {"values": {"mag": 0.127 / hfw}})
# residual astigmatism / defocus at the measuring view (what the live runs saw after zooming in)
c = inst.controls()
T.call(
    "set_controls",
    {"values": {"stigY": float(c["stigY"]) + float(sys.argv[4]), "focus": float(c["focus"]) + float(sys.argv[5])}},
)
log["state0"] = json.loads(T.call("get_state", {}))
img, ro = inst.acquire()
Image.fromarray(view8(img)).save(f"{out}/before.png")
log["m1"] = json.loads(T.call("measure_feature", {}))
log["refocus"] = json.loads(T.call("refocus", {}))
img, ro = inst.acquire()
Image.fromarray(view8(img)).save(f"{out}/after.png")
log["m2"] = json.loads(T.call("measure_feature", {}))
log["m3"] = json.loads(T.call("measure_feature", {}))
try:
    log["propose"] = T.call(
        "propose_submit", {"value": None, "confidence": 0.9, "why": "two agreeing good readings after refocus"}
    )
    log["proposal"] = T.proposal
except ValueError as e:  # propose_submit refuses when no value is accepted
    log["propose_err"] = str(e)
log["ledger"] = {"writes": inst.ledger.writes}
Path(f"{out}/log.json").write_text(json.dumps(log, indent=1, default=str))
print(json.dumps({k: log[k] for k in ("m1", "refocus", "m2", "m3")}, default=str)[:3000])
print(log.get("proposal"), log.get("propose_err"), "TRUTH", log["truthv"])
