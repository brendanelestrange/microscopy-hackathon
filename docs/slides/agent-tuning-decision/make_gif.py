import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

D = sys.argv[1]
d = json.loads(Path(f"{D}/sweep/sweep.json").read_text())
mono = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf", 17)
bold = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 19)


def phase(i):
    if i == 0:
        return "Rejected frame at the measuring view"
    if i <= 9:
        return "Focus sweep"
    if i <= 16:
        return "Stigmator sweep"
    if i <= 23:
        return "Refocus and fine stigmator"
    return "Back at the measuring view"


frames, durs = [], []
for f in d["frames"]:
    im = Image.open(f"{D}/sweep/f{f['i']:02d}.png").convert("RGB")
    W, H = im.size
    out = Image.new("RGB", (W, H + 64), (31, 31, 31))
    out.paste(im, (0, 0))
    dr = ImageDraw.Draw(out)
    dr.text((12, H + 6), phase(f["i"]), font=bold, fill=(255, 255, 255))
    fov = 0.127 / f["mag"] * 1e6
    dr.text(
        (12, H + 36),
        f"focus {f['focus'] * 1e3:.3f} mm  stigY {f['stigY']:+.2f}  {fov:.0f} µm",
        font=mono,
        fill=(200, 200, 200),
    )
    dr.text((W - 70, H + 36), f"{f['i'] + 1:02d}/{len(d['frames'])}", font=mono, fill=(150, 150, 150))
    frames.append(out)
    durs.append(1600 if f["i"] in (0, 26) else (900 if f["i"] in (13, 25) else 380))
# first frame of the GIF (what a static render shows) = the best-focus frame at the measuring view
frames = frames[25:26] + frames
durs = [1800] + durs
frames = [f.quantize(colors=48, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE) for f in frames]
frames[0].save(f"{D}/assets/refocus.gif", save_all=True, append_images=frames[1:], duration=durs, loop=0, optimize=True)
print(frames[0].size, len(frames))
