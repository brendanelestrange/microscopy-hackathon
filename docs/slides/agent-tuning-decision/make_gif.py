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
        return "measuring view: frame rejected"
    if i <= 9:
        return "1  coarse focus sweep"
    if i <= 16:
        return "2  stigY sweep"
    if i <= 23:
        return "3  refocus + fine stig"
    return "4  back at measuring view"


frames, durs = [], []
for f in d["frames"]:
    im = Image.open(f"{D}/sweep/f{f['i']:02d}.png").convert("RGB")
    W, H = im.size
    out = Image.new("RGB", (W, H + 64), (11, 18, 32))
    out.paste(im, (0, 0))
    dr = ImageDraw.Draw(out)
    dr.text((12, H + 6), phase(f["i"]), font=bold, fill=(245, 158, 11) if f["i"] in (13, 25) else (34, 211, 238))
    fov = 0.127 / f["mag"] * 1e6
    dr.text(
        (12, H + 36),
        f"focus {f['focus'] * 1e3:.3f} mm  stigY {f['stigY']:+.2f}  {fov:.0f} um",
        font=mono,
        fill=(226, 232, 240),
    )
    dr.text((W - 70, H + 36), f"{f['i'] + 1:02d}/{len(d['frames'])}", font=mono, fill=(100, 116, 139))
    frames.append(out)
    durs.append(1600 if f["i"] in (0, 26) else (900 if f["i"] in (13, 25) else 380))
# first frame of the GIF (what a static render shows) = the best-focus frame at the measuring view
frames = frames[25:26] + frames
durs = [1800] + durs
frames = [f.quantize(colors=48, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE) for f in frames]
frames[0].save(f"{D}/assets/refocus.gif", save_all=True, append_images=frames[1:], duration=durs, loop=0, optimize=True)
print(frames[0].size, len(frames))
