"""combos.py for a take from RGB MoCap, without touching combos.py or poses.py (both were being changed by the
parkour session the same evening, Dec 1): adds the take as a combo and one pass to the keyer, then runs it.

    blender -b --factory-startup <plain-rigs.blend> -P tools/motion/combos/rgbmocap_keys.py -- <name> <out dir> [--render]

The take is bvh_in.py's npz (art/motion/2026-12-01-rgbmocap/<name>/<name>.npz, with <name>.take.json saying which video
and seconds it came from). The added pass: a foot that swings between two holds clears the floor by an arc
("swing_lift" studs at most, and no more than 0.3 of the step), solved by the keyer's own leg IK. R15's foot block
is half as long as its leg (a person's foot is a third), so the take's toe-down swing puts the block's front corner
on the floor: the R15 foot dragged through every step of the first take (Dec 1).
"""
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import poses  # noqa: E402

TAKES = HERE.parents[2] / "art" / "motion" / "2026-12-01-rgbmocap"
PLAIN_LEG_BH = 2.0 / 5.2   # the plain R15's hips over the floor in body heights (plain-rigs.blend)


def from_rgbmocap(name, fps=60):
    """The take as a combo for the plain rigs: a key on every frame of the take, each R15 part holding its SMPL bone's
    whole rotation, height and travel scaled by the hips' standing height, the feet planted where the take says. No
    hits, lags or stretches: the timing and overlap are the capture's (keyframe-coach's realistic style, the owner's
    choice, Dec 1). glide/steps False: a planted foot holds still for its whole contact."""
    import numpy as np
    from mathutils import Matrix
    d = np.load(TAKES / name / f"{name}.npz")
    meta = json.loads((TAKES / name / f"{name}.take.json").read_text(encoding="utf-8"))
    fin, parts = float(d["fps"]), [str(p) for p in d["parts"]]
    R, J, C, stand = d["R"], d["J"], d["contacts"], float(d["leg"])
    # the take's units to body heights, by the hips' height (a pair's second take: the first's, so the gap holds)
    k = PLAIN_LEG_BH / (float(d["scale_leg"]) if "scale_leg" in d.files else stand)
    keys, travel = [], []
    for i in range(len(R)):
        frame = {}
        for j, part in enumerate(parts):
            e = Matrix(R[i, j].tolist()).to_euler("ZXY")   # R = Ry @ Rx @ Rz, as combos.py's local()
            frame[part] = (math.degrees(e.x), math.degrees(e.y), math.degrees(e.z))
        planted = [s for s, c in (("Left", C[i, 0]), ("Right", C[i, 1])) if c]
        f = round(i * fps / fin)
        keys.append(dict(f=f, pose={"frame": frame, "root": (0, (J[i, 0, 1] - stand) * k, 0), "planted": planted},
                         ease="BEZIER", label="rgbmocap"))
        travel.append((f, -J[i, 0, 2] * k, -J[i, 0, 0] * k))   # forward (-Z) and to the left (-X)
    return {"keys": keys, "hits": [], "stretch": [], "travel": travel, "lag": {}, "glide": False, "steps": False,
            "swing_lift": 0.2, "cam": (0.7, 0.0),
            "ref": {"start": meta["start"], "end": meta["end"], "video": meta["video"]}}


SWING = '''
# rgbmocap_keys.py: a foot between two plants clears the floor by an arc. The frames easing onto and off a plant
# become one full-weight move in position, from the plant to the posed foot lifted clear (an ease that turns the
# leg's bones part way leaves R15's long foot block scraping its toe corner as the heel lifts).
LIFT = COMBO.get("swing_lift", 0)
_lifted = _eased = 0
for side in ("Left", "Right") if LIFT else ():
    limb = (side, "Leg")
    held = HOLDS.setdefault(limb, {})
    full = {h for h, v in held.items() if v[2] >= 0.999}
    g = start
    while g <= end:
        if g in full:
            g += 1
            continue
        a = g
        while g <= end and g not in full:
            g += 1
        b = g - 1                                       # a swing: no plant from a to b
        if b - a < 2:
            continue
        scene.frame_set(a)
        p0 = held[a - 1][0] if a - 1 in full else rig.pose.bones[side + "Foot"].head.copy()
        scene.frame_set(b)
        p1 = held[b + 1][0] if b + 1 in full else rig.pose.bones[side + "Foot"].head.copy()
        top = min(LIFT, 0.3 * Vector((p1.x - p0.x, p1.y - p0.y, 0)).length)
        for h in range(a, b + 1):
            scene.frame_set(h)
            fb = rig.pose.bones[side + "Foot"]
            fk, fk_turn = fb.head.copy(), fb.matrix.to_3x3().copy()
            (_, c, axes, half), = boxes_of(side + "Foot")
            low = lowest(c, axes, half) - floor_at(c)
            need = max(0.0, top * math.sin(math.pi * (h - a + 1) / (b - a + 2)) - low)
            lifted = fk + Vector((0, 0, need))
            cur = held.get(h)
            if cur is not None:                         # easing onto or off a plant
                s = 1 - cur[2]
                turn = (cur[1].to_quaternion().slerp(fk_turn.to_quaternion(), s).to_matrix()
                        if cur[1] is not None else fk_turn)
                held[h] = (cur[0].lerp(lifted, s), turn, 1.0, cur[3])
                _eased += 1
            elif need > 0.005:
                hold(limb, h, lifted, fk_turn, 1.0)
                _lifted += 1
print("SWING", _lifted, "foot frames lifted off the floor,", _eased, "eases made moves in position")
'''
ANCHOR = "# feet on a wall (a wall run's steps)"

# A planted foot this close over the floor is put on it (combos.py: 0.16 studs). A capture's running feet hover 5 to
# 10 cm (0.1 to 0.2 studs) up through a step, so a take's plants snap from up to 0.35 studs; a foot planted higher
# (on a ledge) keeps its height.
SNAP_LINE = "if low < 0.16:                                 # the held foot's sole on its floor: never in it, never above"
SNAP_NEW = "if low < COMBO.get(\"snap\", 0.16):             # the held foot's sole on its floor: never in it, never above"

name = sys.argv[sys.argv.index("--") + 1]
if (TAKES / name / f"{name}.npz").exists():
    _get = poses.get
    poses.get = lambda n: dict(from_rgbmocap(n), snap=0.35) if n == name else _get(n)
src = (HERE / "combos.py").read_text(encoding="utf-8")
if ANCHOR not in src:
    raise SystemExit(f"rgbmocap_keys.py: combos.py no longer has the line '{ANCHOR}': put the swing pass back by hand")
if SNAP_LINE not in src:
    raise SystemExit("rgbmocap_keys.py: combos.py's foot snap line changed: update SNAP_LINE")
src = src.replace(ANCHOR, SWING + ANCHOR, 1).replace(SNAP_LINE, SNAP_NEW, 1)
exec(compile(src, str(HERE / "combos.py"), "exec"), {"__name__": "__main__", "__file__": str(HERE / "combos.py")})
