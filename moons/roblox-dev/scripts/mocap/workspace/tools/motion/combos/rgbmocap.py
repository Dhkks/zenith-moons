"""A take from RGB MoCap onto the plain R15 and R6 (the owner's test of github.com/toyxyz/toyxyz_RGBMocap, Dec 1):
read its BVH, key both rigs, check them, run keyframe-coach's audit, render, and lay the render beside the video.

    python tools/motion/combos/rgbmocap.py <name> <take.bvh> <video> <start s> <end s> [--contacts <json>] [--no-render]

<video> from <start> to <end> is the stretch of the source the take covers (for the side-by-side only).
Writes art/motion/2026-12-01-rgbmocap/<name>/: <name>.npz (bvh_in.py), <name>.take.json (where it came from),
<name>.blend, the keyer's <name>.json for keyframes.luau (both rigs, every frame) and <name>-triptych.mp4 (the video |
ours from behind | ours from the front, R15 and R6); the rendered frames are deleted once the triptych is made (an
11 s take's are 420 MB, and art/ syncs to OneDrive). RGB MoCap itself: tools/motion/RGBMOCAP.md.
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT = ROOT / "art" / "motion" / "2026-12-01-rgbmocap"
RIGS = ROOT / "art" / "motion" / "2026-12-01-parkour" / "plain-rigs.blend"
import os as _os
BLENDER = (_os.environ.get("BLENDER") or shutil.which("blender")
           or "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe")
AUDIT = (Path.home() / ".claude" / "skills" / "keyframe-coach" / "scripts" / "audit.py").as_posix()
LABEL = "drawtext=fontfile=arialbd.ttf:fontsize=26:fontcolor=white:box=1:boxcolor=black@0.6:x=10:y=10:text="
SAY = ("BVHIN", "SWING", "KEYS", "TRAVEL", "FOOTLOCK", "SMOOTH", "KEYED", "BODY", "CLIP", "JUMP", "Traceback", "Error", "error:")


def blender(*args):
    r = subprocess.run([BLENDER, "-b", "--factory-startup", *args], capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    return (r.stdout + r.stderr).splitlines()


def say(lines):
    print("\n".join(l for l in lines if l.startswith(SAY) or "Error" in l))


def option(flag, count=1):
    """The values after --flag, taken out of sys.argv (None when absent)."""
    if flag not in sys.argv:
        return None
    i = sys.argv.index(flag)
    vals = sys.argv[i + 1:i + 1 + count]
    del sys.argv[i:i + 1 + count]
    return vals


contacts = option("--contacts")
rng = option("--range", 2)        # a pair: the take's frames a to b-1 (both takes cut to the frames they share)
align = option("--align")         # a pair's second take: the first's npz (one turn, floor and scale for both)
args = [a for a in sys.argv[1:] if not a.startswith("--")]
name, bvh, video, start, end = args[0], args[1], args[2], float(args[3]), float(args[4])
render = "--no-render" not in sys.argv
d = OUT / name
d.mkdir(parents=True, exist_ok=True)
(d / f"{name}.take.json").write_text(json.dumps({"video": video, "start": start, "end": end, "bvh": bvh,
                                                 "range": rng and [int(v) for v in rng], "align": align and align[0]}),
                                     encoding="utf-8")
say(blender("-P", str(HERE / "bvh_in.py"), "--", bvh, str(d / f"{name}.npz"),
            *(["--contacts", contacts[0]] if contacts else []), *(["--range", *rng] if rng else []),
            *(["--align", align[0]] if align else [])))
say(blender(str(RIGS), "-P", str(HERE / "rgbmocap_keys.py"), "--", name, str(d), *(["--render"] if render else [])))
blend = str(d / f"{name}.blend")
say(blender(blend, "-P", str(HERE / "clip_check.py")))
print("\n".join(l for l in blender(blend, "-P", str(HERE / "jump_check.py")) if l.startswith("JUMP") and "sharp frame" not in l))
for l in blender(blend, "--python-expr", f"exec(open('{AUDIT}').read()); audit('R15', engine='roblox', loop=False, "
                                          f"feet=['LeftFoot','RightFoot'])"):
    if l.strip() and not l.startswith("Blender") and "Read blend" not in l:
        print("  " + l)
if render:
    frames = sorted((d / "frames" / name).glob("CamRef_*.png"))
    first = int(frames[0].stem.split("_")[1])
    out = d / f"{name}-triptych.mp4"
    graph = (f"[0:v]fps=60,scale=-2:480,{LABEL}VIDEO[a];[1:v]scale=480:480,{LABEL}OURS behind[b];"
             f"[2:v]scale=480:480,{LABEL}OURS R15 and R6[c];[a][b][c]hstack=inputs=3[v]")
    f = (d / "frames" / name).as_posix()
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{start:.3f}", "-t", f"{len(frames) / 60:.3f}",
                    "-i", video, "-framerate", "60", "-start_number", str(first), "-i", f"{f}/CamRef_%04d.png",
                    "-framerate", "60", "-start_number", str(first), "-i", f"{f}/CamGame_%04d.png",
                    "-filter_complex", graph, "-map", "[v]", "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                    "-crf", "20", str(out)], check=True, cwd="C:/Windows/Fonts")
    print(out, f"{len(frames) / 60:.2f} s")
    shutil.rmtree(d / "frames")
