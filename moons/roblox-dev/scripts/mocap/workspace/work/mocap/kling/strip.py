"""A strip of video frames over the same frames rendered on the rigs, to compare a few moments (main session, Dec 2).
  python -P strip.py <video> <weapon dir> <out.jpg> <video frame> [<video frame> ...] [--rigs R15,R6,MANNY]
Each column is one video frame index; rows: the source (cropped round the figure is not attempted: whole frame),
then each rig's frames_<rig>/<index>.png. Everything is scaled to 320 px wide."""
import sys, os, subprocess, tempfile
from PIL import Image, ImageDraw

args = [a for a in sys.argv[1:]]
rigs = ["R15", "R6", "MANNY"]
if "--rigs" in args:
    i = args.index("--rigs")
    rigs = args[i + 1].split(",")
    del args[i:i + 2]
video, wdir, out = args[:3]
idx = [int(a) for a in args[3:]]
W = 320
tmp = tempfile.mkdtemp(dir=os.path.dirname(os.path.abspath(out)))
cols = []
for n in idx:
    p = os.path.join(tmp, f"src_{n:04d}.png")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", video, "-vf", f"select=eq(n\\,{n})", "-vframes", "1", p],
                   check=True)
    col = [Image.open(p).convert("RGB")]
    for r in rigs:
        q = os.path.join(wdir, f"frames_{r}", f"{n:04d}.png")
        col.append(Image.open(q).convert("RGB") if os.path.exists(q) else Image.new("RGB", (960, 540)))
    col = [c.resize((W, int(c.height * W / c.width))) for c in col]
    cols.append(col)
H = sum(c.height for c in cols[0])
sheet = Image.new("RGB", (W * len(cols), H), (20, 24, 30))
d = ImageDraw.Draw(sheet)
for j, col in enumerate(cols):
    y = 0
    for k, im in enumerate(col):
        sheet.paste(im, (j * W, y))
        d.text((j * W + 6, y + 4), f"{idx[j]} {(['video'] + rigs)[k]}", fill=(255, 255, 120))
        y += im.height
sheet.save(out, quality=88)
for f in os.listdir(tmp):
    os.remove(os.path.join(tmp, f))
os.rmdir(tmp)
print("STRIP", out, sheet.size)
