"""Key poses for the combos, the Roblox way (see combos.py's header for the axes and the order).

A pose: {part: (x, y, z) degrees against its parent part, "root": (x, y, z) body heights}. Parts left out stay at
rest. A combo: keys (frame at 60 fps, pose, ease into the next key), hits (impact frames: every part keys
exactly on them), lag (frames a part trails the others off the hits).
Eases: BEZIER, SNAP (exponential, fast then settling: strikes), HIT (overshoot and settle), SMOOTH, HOLD, SLOWIN.
"""


import json
from pathlib import Path

BREAKDOWN = Path(__file__).resolve().parents[3] / "art" / "motion" / "2026-11-29-combos" / "breakdown"
EASES = {"snap": "SNAP", "smooth": "SMOOTH", "hold": "HOLD"}


def from_gemini(name, fps=60):
    """Gemini's breakdown (breakdown.py's JSON, angles against the facing) as a combo for combos.py."""
    d = json.loads((BREAKDOWN / f"{name}.json").read_text(encoding="utf-8"))
    keys = sorted(d["keys"], key=lambda k: k["t"])
    t0 = keys[0]["t"]
    out = []
    for k in keys:
        def g(part, field):
            v = (k.get(part) or {}).get(field, 0)
            return float(v) if isinstance(v, (int, float)) else 0.0
        pose = {
            "frame": {
                "LowerTorso": (-g("pelvis", "tilt"), g("pelvis", "yaw"), 0),
                "UpperTorso": (-g("chest", "lean"), g("chest", "yaw"), g("chest", "side")),
                "Head": (-g("head", "down"), g("head", "yaw"), 0),
                "RightUpperArm": (g("armR", "forward"), 0, g("armR", "out")),
                "LeftUpperArm": (g("armL", "forward"), 0, -g("armL", "out")),
                "RightUpperLeg": (g("legR", "forward"), 0, g("legR", "out")),
                "LeftUpperLeg": (g("legL", "forward"), 0, -g("legL", "out")),
            },
            "rootrot": (-g("root", "flip"), g("root", "turn"), g("root", "roll")),
            "root": (0, -g("root", "drop"), 0),
            "RightLowerArm": (g("armR", "elbow"), 0, 0), "LeftLowerArm": (g("armL", "elbow"), 0, 0),
            "RightLowerLeg": (-g("legR", "knee"), 0, 0), "LeftLowerLeg": (-g("legL", "knee"), 0, 0),
        }
        pose["planted"] = []
        for side, leg in (("Right", "legR"), ("Left", "legL")):
            shin = g(leg, "forward") - g(leg, "knee")           # the shin's pitch against the facing
            planted = (k.get(leg) or {}).get("foot", "planted") == "planted"
            pose[side + "Foot"] = (-shin, 0, 0) if planted else (-shin * 0.5 + 10, 0, 0)
            if planted and g("root", "drop") >= 0:
                pose["planted"].append(side)
        out.append(dict(f=round((k["t"] - t0) * fps), pose=pose, ease=EASES.get(k.get("ease"), "SMOOTH"),
                        label=k.get("label", "")))
    # Gemini's ease says how a key is arrived at; a Blender key's easing runs from it to the next one
    arrive = [k["ease"] for k in out]
    for i, k in enumerate(out):
        k["ease"] = arrive[i + 1] if i + 1 < len(out) else "SMOOTH"
    frames = [k["f"] for k in out]
    hits = sorted({min(frames, key=lambda f: abs(f - round((h - t0) * fps))) for h in d.get("hits", [])})
    stretch = []      # Gemini's rubber stretches (stretch.py), in frames of this combo
    sfile = BREAKDOWN / f"{name}-stretch.json"
    if sfile.exists():
        for s in json.loads(sfile.read_text(encoding="utf-8")).get("stretches", []):
            fr = [round((float(s[k]) - t0) * fps) for k in ("start", "full", "back_start", "back")]
            if s.get("limb") in ("armL", "armR", "legL", "legR") and float(s.get("length", 0)) > 0 and fr[3] > fr[0]:
                stretch.append({"limb": s["limb"], "f": fr, "length": float(s["length"]), "shape": s.get("shape", "straight")})
    travel = []       # Gemini's measure of the ground travel (travel.py): (frame, forward, side) in body heights
    tfile = BREAKDOWN / f"{name}-travel.json"
    if tfile.exists():
        pts = sorted(json.loads(tfile.read_text(encoding="utf-8")).get("travel", []), key=lambda p: float(p["t"]))
        travel = [(round((float(p["t"]) - t0) * fps), float(p.get("forward", 0) or 0), float(p.get("side", 0) or 0))
                  for p in pts]
    return {"keys": out, "hits": hits, "stretch": stretch, "travel": travel,
            "lag": {"Head": 2, "LeftHand": 1, "RightHand": 1, "LeftUpperArm": 1, "RightUpperLeg": 1},
            "ref": {"start": d.get("cut_start", 0) + t0, "end": d.get("cut_start", 0) + keys[-1]["t"],
                    "travel": d.get("travel")}}


def _legs(pose, forward, out, knee, drop=None):
    """Both thighs wide and forward with bent knees, feet planted level (a squat)."""
    fr = dict(pose["frame"])
    fr["RightUpperLeg"], fr["LeftUpperLeg"] = (forward, 0, out), (forward, 0, -out)
    pose = dict(pose, frame=fr, RightLowerLeg=(-knee, 0, 0), LeftLowerLeg=(-knee, 0, 0),
                RightFoot=(knee - forward, 0, 0), LeftFoot=(knee - forward, 0, 0), planted=["Right", "Left"])
    if drop is not None:
        pose["root"] = (pose["root"][0], -drop, pose["root"][2])
    return pose


def _arm(pose, side, forward, out, elbow, chest_yaw=None):
    fr = dict(pose["frame"])
    fr[side + "UpperArm"] = (forward, 0, out if side == "Right" else -out)
    if chest_yaw is not None:
        x, _, z = fr.get("UpperTorso", (0, 0, 0))
        fr["UpperTorso"] = (x, chest_yaw, z)
    return dict(pose, frame=fr, **{side + "LowerArm": (elbow, 0, 0)})


def fix_gatling4(c, f_a=57, f_b=156, period=5, length=2.8):
    """Gemini's score (Nov 30): the flurry stood still. The reference throws alternating stretched punches, 10 to
    14 a second, from a wide deep squat, the chest turning with each: made here in code."""
    before = [k for k in c["keys"] if k["f"] < f_a]
    after = [k for k in c["keys"] if k["f"] > f_b]
    base = _legs((before[-1] if before else c["keys"][0])["pose"], 45, 60, 85, 0.3)
    fr = dict(base["frame"])
    fr["UpperTorso"] = (-30, 0, 0)
    fr["LowerTorso"] = (-15, 0, 0)
    base = dict(base, frame=fr)
    chamber = _arm(_arm(base, "Right", 30, 30, 100), "Left", 30, 30, 100)
    keys, hits, stretch, side, f = [dict(f=f_a, pose=chamber, ease="SNAP", label="flurry start")], [], [], "Right", f_a
    while f + period <= f_b:
        other = "Left" if side == "Right" else "Right"
        punch = _arm(_arm(chamber, side, 90, -6, 0, chest_yaw=15 if side == "Right" else -15), other, 25, 35, 110)
        keys.append(dict(f=f + 2, pose=punch, ease="SNAP", label=f"flurry {side.lower()} punch"))
        keys.append(dict(f=f + period, pose=chamber, ease="SNAP", label="flurry chamber"))
        hits.append(f + 2)
        stretch.append({"limb": "armR" if side == "Right" else "armL", "f": [f, f + 2, f + 3, f + period],
                        "length": length, "shape": "straight"})
        side, f = other, f + period
    c["keys"] = before + keys + after
    c["hits"] = sorted(set(h for h in c["hits"] if h < f_a or h > f_b) | set(hits))
    c["stretch"] = [s for s in c.get("stretch", []) if s["f"][3] < f_a or s["f"][0] > f_b] + stretch
    return c


def fix_pistol(c):
    """Gemini's score (Nov 30): the stretch was half the reference's length and 3 frames late; the stance too
    upright and narrow."""
    c["stretch"] = [dict(s, f=[x - 3 for x in s["f"]], length=s["length"] * 1.9) for s in c.get("stretch", [])]
    for k in c["keys"]:
        p = k["pose"]
        fr = dict(p["frame"])
        x, y, z = fr.get("UpperTorso", (0, 0, 0))
        fr["UpperTorso"] = (x - 10, y, z)
        for leg, sgn in (("RightUpperLeg", 1), ("LeftUpperLeg", -1)):
            lx, ly, lz = fr.get(leg, (0, 0, 0))
            fr[leg] = (lx, ly, lz + 10 * sgn)
        k["pose"] = dict(p, frame=fr)
    return c


FIXES = {"gatling4": fix_gatling4, "pistol": fix_pistol}  # hand polish on top of Gemini's keys


def _pose(roll=0, turn=0, lean=(0, 0), chest=(0, 0, 0), head=(0, 0), arms=((0, 0, 0), (0, 0, 0)),
          legs=((0, 0, 0), (0, 0, 0)), up=0.0, planted=(), grip=(), wall=(), pivot=(), feet_at=None):
    """A key pose posed by hand (Dec 1, the owner's method: Gemini only watches, Claude poses).
    arms/legs: ((right forward, right out, right elbow-or-knee bend), (left ...)) against the body's own frame;
    roll: whole body toward its left (+) or right (-); up: hips raised (body heights); lean: (pelvis tilt fwd, yaw);
    planted: feet held on the floor; grip: hands held on the obstacle they reach (combos.py, hand grip);
    wall: feet held flat against the obstacle face in front of them (a wall run's steps); pivot: planted feet that
    turn where they stand with the body (a turn on the spot); feet_at: {"Right": (fwd, side, up)}, a foot led through
    these places (the ankle, body heights, the move's own place) between keys in a row (combos.py)."""
    (rf, ro, rb), (lf, lo, lb) = arms
    (rlf, rlo, rk), (llf, llo, lk) = legs
    return {"rootrot": (0, turn, roll), "root": (0, up, 0), "planted": list(planted), "grip": list(grip),
            "wall": list(wall), "pivot": list(pivot), "feet_at": dict(feet_at or {}),
            "frame": {"LowerTorso": (-lean[0], lean[1], 0), "UpperTorso": (-chest[0], chest[1], chest[2]),
                      "Head": (-head[0], head[1], 0),
                      "RightUpperArm": (rf, 0, ro), "LeftUpperArm": (lf, 0, -lo),
                      "RightUpperLeg": (rlf, 0, rlo), "LeftUpperLeg": (llf, 0, -llo)},
            "RightLowerArm": (rb, 0, 0), "LeftLowerArm": (lb, 0, 0),
            "RightLowerLeg": (-rk, 0, 0), "LeftLowerLeg": (-lk, 0, 0),
            "RightFoot": (rk - rlf, 0, 0), "LeftFoot": (lk - llf, 0, 0)}


# The one-handed side vault, parkour video 6.25-7.50 s (Gemini's move 3), posed from its frames at 20 a second.
VAULT = {
    # Retimed Dec 1 to Gemini's timing check against the video (ours ran 6-12 frames early, the hand left the box
    # too soon, the take-off foot left the floor at 0.15 s instead of 0.30): the reference's beats, at 60 a second,
    # are the right foot down at 0.10, off at 0.30 as the right hand meets the box, the hand planted 0.40-0.60,
    # off by 0.70, top at 0.55-0.60, first foot down at 0.95, the other at 1.15, upright at 1.20.
    "keys": [
        dict(f=0, ease="BEZIER", label="run stride", pose=_pose(lean=(10, 0), chest=(8, 5, 0), head=(-5, -5),
             arms=((40, 8, 60), (-35, 8, 50)), legs=((-30, 4, 60), (40, 4, 30)), planted=["Left"])),
        dict(f=4, ease="BEZIER", label="over the left foot, the right leg swings through", pose=_pose(lean=(8, 0),
             chest=(4, 8, 0), arms=((55, 10, 40), (-10, 10, 45)), legs=((35, 4, 90), (5, 4, 20)), planted=["Left"])),
        dict(f=7, ease="BEZIER", label="last step: right foot down, brake and load, right hand reaches", pose=_pose(
             lean=(-5, 0), chest=(0, 10, 0), arms=((70, 10, 20), (-30, 15, 40)), legs=((40, 6, 35), (-25, 6, 50)),
             planted=["Right"])),
        # the load: split the step to the take-off in two, or the arms and the kicking leg swung 90 degrees in two
        # frames (Gemini's glitch check, Dec 1)
        dict(f=12, ease="BEZIER", label="load over the right foot, arms swinging through", pose=_pose(roll=-8,
             chest=(0, 5, 0), arms=((85, 15, 25), (60, 28, 30)), legs=((15, 6, 40), (10, 20, 55)), up=-0.02,
             planted=["Right"])),
        dict(f=18, ease="SNAP", label="take-off: right toe leaves as the right hand meets the box's edge", pose=_pose(
             roll=-20, arms=((118, 20, 30), (150, 40, 20)), legs=((-10, 5, 20), (30, 60, 70)), up=0.0,
             planted=["Right"])),
        dict(f=24, ease="BEZIER", label="right hand planted on the box", pose=_pose(roll=-55, chest=(5, 0, 0),
             arms=((50, 55, 0), (170, 20, 10)), legs=((-40, 15, 90), (70, 60, 30)), up=0.38, grip=["Right"])),
        dict(f=36, ease="BEZIER", label="top: flat over the hand, legs swing across", pose=_pose(roll=-85, turn=-20,
             lean=(10, 0), chest=(10, 0, 0), arms=((10, 85, 0), (70, -10, 100)), legs=((70, -10, 90), (80, 20, 80)),
             up=0.62, grip=["Right"])),
        dict(f=42, ease="SLOWIN", label="hand off, past the far edge, falling", pose=_pose(roll=-60, turn=-30,
             arms=((60, 25, 60), (40, 40, 60)), legs=((30, -20, 20), (50, 40, 40)), up=0.48)),
        dict(f=57, ease="HIT", label="landing on the right foot", pose=_pose(roll=-15, turn=-10, lean=(20, 0),
             chest=(15, 0, 5), arms=((60, 70, 15), (80, 80, 10)), legs=((45, 5, 60), (80, 40, 90)), planted=["Right"])),
        dict(f=63, ease="BEZIER", label="absorb on the right foot, the left knee swings through high", pose=_pose(
             roll=-5, lean=(30, 0), chest=(20, 0, 0), head=(-15, 0), arms=((60, 50, 20), (60, 50, 20)),
             legs=((70, 10, 100), (90, 25, 100)), planted=["Right"])),
        dict(f=69, ease="BEZIER", label="the left foot down: recovery stance", pose=_pose(lean=(12, 0),
             chest=(5, 0, 0), arms=((25, 25, 20), (25, 25, 20)), legs=((40, 10, 75), (25, 10, 50)),
             planted=["Right", "Left"])),
        dict(f=75, ease="BEZIER", label="upright", pose=_pose(lean=(12, 0), chest=(8, 0, 0),
             arms=((20, 15, 25), (20, 15, 25)), legs=((25, 8, 50), (20, 8, 40)), planted=["Right", "Left"])),
    ],
    "hits": [24, 57],
    # overlap (the audit: left and right keyed on the same frames): the trailing side follows a frame or two
    "lag": {"Head": 1, "LeftUpperArm": 1, "LeftLowerArm": 2, "LeftHand": 2, "LeftUpperLeg": 1, "LeftLowerLeg": 2,
            "RightHand": 1},
    # an even 0.042 a frame through the air (nothing pushes it there), slower over the loaded foot and the landing
    "travel": [(0, 0.0, 0), (4, 0.16, 0), (7, 0.28, 0), (12, 0.41, 0), (18, 0.56, 0), (24, 0.78, 0), (36, 1.26, 0), (42, 1.52, 0),
               (57, 2.15, 0), (63, 2.22, 0), (69, 2.27, 0), (75, 2.29, 0)],
    "glide": False,          # a planted foot holds still (no gliding, as an earlier take's lunges did)
    "steps": False,          # and peels off when the leg is straight: no shuffling steps
    "cam": (1.0, 0.3),       # the views a little higher: from behind, the box hid the landing (Gemini, Dec 1)
    # snaps and hits start at full speed (two thirds of a snap in its first frame): a teleport to the eye
    # (owner, Dec 1: "theres a teleport"), so these moves ease every key
    "ease_map": {"SNAP": "BEZIER", "HIT": "BEZIER", "SLOWIN": "BEZIER"},
    # forward, up, side, length, height, width (body heights): Gemini's 0.55 high, 0.85 long, 1.7 wide box
    "props": [(1.2, 0.275, 0.0, 0.8, 0.55, 1.7)],
    "ref": {"start": 6.25, "end": 7.50},
}


MOCAP = BREAKDOWN.parent / "flowhmr"
LEG_BH = 0.328   # an earlier test body's hip height in body heights (2.0 of 6.094 studs)


def _frame(x_axis, up):
    """A rotation whose X lies along x_axis and Y along up (orthogonalised), Z = X x Y: rest is identity."""
    from mathutils import Matrix
    x = x_axis.normalized()
    y = (up - x * up.dot(x)).normalized()
    return Matrix((x, y, x.cross(y))).transposed()


def from_flowhmr(name, fps=60):
    """FlowHMR's motion (SMPL-H joints, Y up, metres, 30 fps; copied by mocap.py into flowhmr/<name>.npz with
    flowhmr/<name>.json saying where the combo starts in the clip) as a combo: a key every 2 frames, each part
    aimed along its bones (elbow and knee bends give the twist), height and travel scaled by leg length, feet
    planted where FlowHMR says they touch. Hits and stretches stay Gemini's."""
    import math as m
    import numpy as np
    from mathutils import Matrix, Vector
    gem = from_gemini(name, fps)
    meta = json.loads((MOCAP / f"{name}.json").read_text(encoding="utf-8"))
    d = np.load(MOCAP / f"{name}.npz", allow_pickle=True)
    fin = int(d["mocap_framerate"])
    J = d["local_joints_positions"][:, :22].astype(float)
    P = d["pelvis_world"].astype(float)
    W = J.copy()
    W[:, :, 0] += (P[:, 0] - J[:, 0, 0])[:, None]
    W[:, :, 2] += (P[:, 2] - J[:, 0, 2])[:, None]
    i0 = max(0, int(round(meta["offset"] * fin)) - int(meta.get("first", 0)))
    n = min(len(W) - i0, int(round(meta["length"] * fin)) + 1)
    W, fc = W[i0:i0 + n], d["foot_contacts"][i0:i0 + n]
    # FlowHMR's world is the first frame's camera (looking along +Z, Y up); the game's camera looks down the
    # road behind him, so its forward is the combo's forward: turn +Z onto Roblox's forward, -Z (a half turn).
    # Not the hips: a fighting stance stands side-on (turning the hips forward put the punch 90 degrees off).
    W = W * np.array([-1.0, 1.0, -1.0])
    W -= np.array([W[0, 0, 0], 0, W[0, 0, 2]])
    floor = W[:, [7, 8, 10, 11], 1].min()
    both = (fc[:, :2].max(1) > 0.5) & (fc[:, 2:].max(1) > 0.5)
    leg = float(np.median(W[both, 0, 1]) if both.any() else np.percentile(W[:, 0, 1], 90)) - floor
    k = LEG_BH / leg                                       # metres to body heights, by leg length
    last_n = {"Left": Vector((1, 0, 0)), "Right": Vector((1, 0, 0)), "LeftL": Vector((1, 0, 0)), "RightL": Vector((1, 0, 0))}
    keys, travel = [], []
    for i in range(n):
        V = [Vector(p) for p in W[i]]
        rot = {"LowerTorso": _frame(V[2] - V[1], V[3] - V[0]), "UpperTorso": _frame(V[17] - V[16], V[12] - V[9])}
        rot["Head"] = _frame(rot["UpperTorso"].col[0], V[15] - V[12])
        for side, (sh, el, wr), (hp, kn, an, ft) in (("Left", (16, 18, 20), (1, 4, 7, 10)), ("Right", (17, 19, 21), (2, 5, 8, 11))):
            u, f = V[el] - V[sh], V[wr] - V[el]
            nrm = u.cross(f)
            nrm = nrm if nrm.length > 1e-3 * u.length * f.length else last_n[side]
            last_n[side] = nrm
            rot[side + "UpperArm"] = _frame(nrm, -u)
            rot[side + "LowerArm"] = rot[side + "Hand"] = _frame(nrm, -f)
            u, f = V[kn] - V[hp], V[an] - V[kn]
            nrm = -u.cross(f)
            nrm = nrm if nrm.length > 1e-3 * u.length * f.length else last_n[side + "L"]
            last_n[side + "L"] = nrm
            rot[side + "UpperLeg"] = _frame(nrm, -u)
            rot[side + "LowerLeg"] = _frame(nrm, -f)
            foot = (V[ft] - V[an]).normalized()            # rest foot (Roblox axes): forward and a little down
            f0 = Vector((0, -0.52, -0.85)).normalized()
            x = (nrm - foot * nrm.dot(foot)).normalized()
            rot[side + "Foot"] = (Matrix((x, foot, x.cross(foot))).transposed()
                                  @ Matrix((Vector((1, 0, 0)), f0, Vector((1, 0, 0)).cross(f0))))
        frame = {}
        for part, R in rot.items():
            e = R.to_euler("ZXY")                          # R = Ry @ Rx @ Rz, as combos.py's local()
            frame[part] = (m.degrees(e.x), m.degrees(e.y), m.degrees(e.z))
        planted = [s for s, cols in (("Left", fc[i, :2]), ("Right", fc[i, 2:])) if cols.max() > 0.5]
        pose = {"frame": frame, "root": (0, (W[i, 0, 1] - floor - leg) * k, 0), "planted": planted}
        f = round(i * fps / fin)
        keys.append(dict(f=f, pose=pose, ease="BEZIER", label="flowhmr"))
        travel.append((f, -W[i, 0, 2] * k, -W[i, 0, 0] * k))
    c = dict(gem, keys=keys, travel=travel, lag={})
    c["hits"] = sorted({min((kk["f"] for kk in keys), key=lambda g: abs(g - h)) for h in gem["hits"]})
    return c


def get(name):
    if name in COMBOS:
        return COMBOS[name]
    if name.endswith("-mocap"):                            # FlowHMR's motion, Gemini's hits and stretches
        base = name[: -len("-mocap")]
        combo = from_flowhmr(base)
        if base == "gatling4":                             # the flurry's stretches as in fix_gatling4
            combo["stretch"] = [s for s in combo["stretch"] if s["f"][3] < 57 or s["f"][0] > 156] + \
                [s for s in fix_gatling4(from_gemini(base))["stretch"] if 57 <= s["f"][0] <= 156]
        if base == "pistol":                               # its stretch, longer and earlier as in fix_pistol
            combo["stretch"] = fix_pistol(from_gemini(base))["stretch"]
        return combo
    combo = from_gemini(name)
    return FIXES[name](combo) if name in FIXES else combo


def mix(base, **over):
    p = dict(base)
    p.update(over)
    return p


STANCE = {
    "root": (0, -0.025, 0),
    "LowerTorso": (0, 15, 0), "UpperTorso": (-6, 10, 0), "Head": (0, -22, 0),
    "LeftUpperArm": (55, 0, -15), "LeftLowerArm": (85, 0, 0), "LeftHand": (0, 0, 0),
    "RightUpperArm": (30, 0, 20), "RightLowerArm": (110, 0, 0),
    "LeftUpperLeg": (22, -15, -6), "LeftLowerLeg": (-30, 0, 0), "LeftFoot": (8, 0, 0),
    "RightUpperLeg": (-12, -15, 8), "RightLowerLeg": (-20, 0, 0), "RightFoot": (12, 0, 0),
}

COMBOS = {
    # a test of the machinery: one right straight punch
    "test": {
        "keys": [
            dict(f=0, pose=STANCE, ease="SMOOTH"),
            dict(f=10, pose=mix(STANCE, UpperTorso=(-4, 30, 0), RightUpperArm=(10, 0, 30), RightLowerArm=(120, 0, 0)), ease="SNAP"),
            dict(f=14, pose=mix(STANCE, UpperTorso=(-10, -30, 0), Head=(0, 10, 0), RightUpperArm=(88, 20, 5), RightLowerArm=(5, 0, 0)), ease="HIT"),
            dict(f=24, pose=mix(STANCE, UpperTorso=(-10, -28, 0), Head=(0, 10, 0), RightUpperArm=(86, 20, 5), RightLowerArm=(10, 0, 0)), ease="SMOOTH"),
            dict(f=40, pose=STANCE, ease="BEZIER"),
        ],
        "hits": [14],
        "lag": {"Head": 2, "LeftHand": 1, "RightHand": 1},
    },
    "vault": VAULT,
}

# The two-footed precision jump between narrow beams, parkour video 27.85-28.90 s (Gemini's move 14).
COMBOS["beamjump"] = {
    # Retimed Dec 1 to Gemini's timing check (ours left beam 1 5 frames early with the arms already overhead, and
    # peaked and squatted early): the reference crouches lowest at 0.10, swings the arms past the hips at 0.20, to
    # shoulder height at 0.30 and overhead at 0.40, leaves the beam at 0.32 on its toes, peaks at 0.55, touches
    # beam 2 at 0.79 with nearly straight legs and is lowest in the landing squat at 1.00.
    "keys": [
        dict(f=0, ease="BEZIER", label="standing on beam 1", pose=_pose(lean=(5, 0),
             arms=((10, 8, 15), (10, 8, 15)), legs=((8, 4, 22), (8, 4, 22)), planted=["Right", "Left"])),
        dict(f=6, ease="BEZIER", label="squat, arms swung back", pose=_pose(lean=(25, 0), chest=(15, 0, 0), head=(-10, 0),
             arms=((-50, 10, 10), (-50, 10, 10)), legs=((62, 6, 92), (62, 6, 92)), planted=["Right", "Left"])),
        dict(f=12, ease="BEZIER", label="driving up, arms swinging past the hips", pose=_pose(lean=(18, 0),
             chest=(8, 0, 0), arms=((5, 10, 10), (5, 10, 10)), legs=((40, 6, 70), (40, 6, 70)),
             planted=["Right", "Left"])),
        dict(f=18, ease="SNAP", label="push-off on the toes, arms at shoulder height", pose=_pose(lean=(0, 0),
             arms=((90, 10, 5), (90, 10, 5)), legs=((-5, 3, 5), (-5, 3, 5)), up=0.04, planted=["Right", "Left"])),
        dict(f=24, ease="BEZIER", label="rising tall, arms overhead", pose=_pose(lean=(-3, 0),
             arms=((175, 8, 0), (175, 8, 0)), legs=((-10, 3, 10), (-10, 3, 10)), up=0.30)),
        dict(f=33, ease="BEZIER", label="top: knees tucked, arms forward", pose=_pose(lean=(15, 0), chest=(5, 0, 0),
             arms=((90, 10, 20), (90, 10, 20)), legs=((80, 8, 100), (80, 8, 100)), up=0.45)),
        dict(f=44, ease="BEZIER", label="legs reach down for beam 2", pose=_pose(lean=(8, 0),
             arms=((50, 25, 20), (50, 25, 20)), legs=((20, 6, 15), (20, 6, 15)), up=0.20)),
        dict(f=48, ease="HIT", label="touchdown on nearly straight legs", pose=_pose(lean=(10, 0), chest=(3, 0, 0),
             arms=((40, 45, 30), (40, 45, 30)), legs=((20, 8, 25), (20, 8, 25)), planted=["Right", "Left"])),
        dict(f=60, ease="BEZIER", label="deep landing squat, arms flared", pose=_pose(lean=(30, 0), chest=(15, 0, 0),
             head=(-10, 0), arms=((50, 60, 60), (50, 60, 60)), legs=((72, 8, 102), (72, 8, 102)),
             planted=["Right", "Left"])),
        dict(f=63, ease="BEZIER", label="holding the squat", pose=_pose(lean=(28, 0), chest=(12, 0, 0),
             arms=((45, 55, 55), (45, 55, 55)), legs=((68, 8, 98), (68, 8, 98)), planted=["Right", "Left"])),
    ],
    "hits": [18, 48],
    "lag": {"Head": 1, "LeftUpperArm": 1, "LeftLowerArm": 2, "LeftHand": 2, "LeftUpperLeg": 1, "LeftLowerLeg": 1,
            "RightHand": 1},
    "travel": [(0, 0.0, 0), (6, 0.0, 0), (12, 0.02, 0), (18, 0.08, 0), (24, 0.30, 0), (33, 0.72, 0), (44, 1.18, 0),
               (48, 1.36, 0), (60, 1.42, 0), (63, 1.42, 0)],
    "glide": False,
    "steps": False,
    "ease_map": {"SNAP": "BEZIER", "HIT": "BEZIER"},
    # two beams 0.3 deep, 2.1 wide, 1.4 apart, tops at the floor's height; the floor itself hidden
    "props": [(0.0, -0.125, 0.0, 0.3, 0.25, 2.1), (1.4, -0.125, 0.0, 0.3, 0.25, 2.1)],
    "no_floor": True,
    "ref": {"start": 27.85, "end": 28.90},
}

# The bar swing and release to a ledge, parkour video 18.55-20.90 s (Gemini's moves 9 and 10). A pendulum round the
# hands: each key's whole-body tilt is set, and the hips put on a circle of 0.62 body heights round the bar (1.6
# high, 0.21 forward): forward = 0.21 + 0.62 sin(swing), height = 1.6 - 0.62 cos(swing); the hand grip holds the
# hands on the bar and pulls the body to it where the circle falls short.
def _pend(swing):
    import math
    a = math.radians(swing)
    # Hanging, the body leans back 30 degrees under arms angled 30 forward, so the arms stand straight up from the
    # shoulders to the bar and the bar passes in front of the face: arms straight up along the body reach 1.59
    # studs, and the head stands 1.44 over the shoulders, so the head went into the bar at every swing (Dec 1).
    # The hips then hang 0.17 ahead of the bar and 0.60 below it (body heights), turned round the bar by the swing.
    f0, u0 = 0.17, -0.60
    return 0.21 + f0 * math.cos(a) - u0 * math.sin(a), 1.6 + f0 * math.sin(a) + u0 * math.cos(a) - 0.385


def _swing_key(f, swing, label, ease="BEZIER", grip=("Right", "Left"), arms=((150, 0, 20), (150, 0, 20)),
               head=(0, 0), **kw):
    # (the 20-degree elbow bend sets which way the arms bend when the IK must bend them: posed straight, the elbows
    # flared out sideways at random, Gemini's "T-pose" on the bar, Dec 1)
    fwd, up = _pend(swing)
    return dict(f=f, ease=ease, label=label, fwd=fwd,
                pose=_pose(up=up, grip=list(grip), arms=arms, head=head, **kw) | {"rootrot": (swing + 30, 0, 0)})


COMBOS["barswing"] = {
    # Retimed Dec 1 to Gemini's timing check (ours swung and let go 12-24 frames early, skipped the tuck and the
    # back-swing, never put its hands on the ledge and pressed its chest into the ledge's face): the reference
    # grabs the bar at 0.05, tucks at 0.20, whips its legs back at 0.30, is lowest at 0.40, swings up through
    # 0.50-0.60, lets go at 0.80, peaks at 1.00, puts its left hand on the ledge's lip at 1.20 and its right at 1.30
    # with its right foot on the face, hangs lowest at 1.40, presses up from 1.50, clears the top with its hips at
    # 1.70, steps on with the right foot at 1.80 and the left at 1.90, lifts its hands at 2.00 and rises from 2.10.
    # The ledge's face is 1.91 ahead: hanging, the hips stay 0.3 off it so the knees and the braced foot fit.
    "keys": [
        _swing_key(0, -20, "flying in, reaching for the bar", grip=(), arms=((145, 4, 15), (145, 4, 15)),
                   legs=((-20, 5, 20), (-35, 10, 40))),
        _swing_key(5, -25, "catch", ease="HIT", legs=((-25, 5, 15), (-40, 10, 30))),
        _swing_key(12, -18, "knees tucked up", legs=((90, 6, 100), (85, 6, 95))),
        _swing_key(18, -10, "legs whip back behind the bar, body arched", lean=(-15, 0),
                   legs=((-30, 5, 10), (-28, 5, 14))),
        _swing_key(24, 0, "bottom of the swing", legs=((10, 3, 5), (8, 3, 8))),
        # keys every 6 frames on the arc: between keys the hips move on a straight line, inside the circle, and
        # the arms had to bend (Dec 1)
        _swing_key(30, 22, "kicking up", legs=((55, 5, 55), (54, 5, 58))),
        _swing_key(36, 45, "forward upswing, knees tucked", legs=((100, 6, 110), (100, 6, 110))),
        _swing_key(42, 53, "opening out", legs=((80, 5, 70), (60, 5, 55))),
        _swing_key(48, 60, "let go, body tilted back", ease="SNAP", arms=((155, 4, 20), (155, 4, 20)),
                   legs=((60, 5, 30), (20, 5, 0))),
        # the flight comes down evenly from the release to the catch: dropped from a high top in the last 6 frames,
        # the body fell 0.78 studs a frame into the catch (Gemini read it as a teleport, Dec 1)
        dict(f=60, ease="BEZIER", label="flying forward, upright, arms up", fwd=1.20, pose=_pose(up=0.60,
             arms=((175, 10, 0), (175, 10, 0)), legs=((60, 5, 70), (-5, 4, 5)))),
        dict(f=66, ease="SLOWIN", label="falling to the ledge, left hand reaching", fwd=1.45, pose=_pose(up=0.25,
             lean=(5, 0), arms=((140, 30, 15), (115, 15, 15)), legs=((45, 6, 60), (10, 4, 20)))),
        # the left hand reaches forward to the lip, not overhead: from overhead the hold pulled it down 1.5 studs in
        # the frames before the catch (1.2 studs a frame, Dec 1)
        dict(f=72, ease="HIT", label="left hand hooks the lip", fwd=1.58, pose=_pose(up=-0.25, lean=(10, 0),
             arms=((130, 30, 20), (110, 12, 20)), legs=((40, 6, 60), (10, 4, 20)), grip=["Left"])),
        dict(f=78, ease="BEZIER", label="right hand on the lip, right foot to the face", fwd=1.60, pose=_pose(
             up=-0.28, lean=(8, 0), arms=((162, 10, 10), (162, 10, 10)), legs=((60, 6, 50), (10, 4, 20)),
             grip=["Left", "Right"])),
        # a shallow hang, arms bent: from a deep one the push-up covered 2.6 studs in 6 frames, too fast for a body
        # (Gemini saw it as a teleport, Dec 1)
        dict(f=84, ease="BEZIER", label="lowest hang, elbows bent, right foot braced", fwd=1.61, pose=_pose(up=-0.35,
             lean=(5, 0), arms=((165, 8, 5), (165, 8, 5)), legs=((70, 6, 40), (12, 4, 25)), grip=["Left", "Right"])),
        # Dec 1, the teleport fix: each climb key's hips placed from the pose's own measured pieces (climb_probe):
        # hands on their holds, hanging legs in front of the face (1.91 ahead), anything over the edge above the
        # top (1.0 high after LIFT); the knees tuck high before they pass over the edge
        dict(f=90, ease="BEZIER", label="pulling up, elbows bending", fwd=1.75, pose=_pose(up=-0.22, lean=(10, 0),
             chest=(5, 0, 0), arms=((140, 25, 50), (140, 25, 50)), legs=((35, 6, 40), (15, 4, 35)),
             grip=["Left", "Right"])),
        # blocky forearms can't come up through the lip: the body presses up over the hooked hands till the
        # shoulders are above the lip and the forearms point down from above the top, then the hands move over
        dict(f=96, ease="BEZIER", label="pressed up over the hooked hands, shoulders above the lip", fwd=1.756,
             pose=_pose(up=0.0, lean=(5, 0), chest=(5, 0, 0), arms=((0, 10, 5), (0, 10, 5)),
                        legs=((10, 6, 30), (5, 6, 20)), grip=["Left", "Right"])),
        dict(f=99, ease="BEZIER", label="hands lift over the lip onto the top", fwd=1.766, pose=_pose(up=0.154,
             lean=(20, 0), chest=(30, 0, 0), arms=((30, 15, 30), (30, 15, 30)), legs=((15, 6, 35), (5, 6, 25)))),
        # the frog press: hands on the top, torso nearly flat over them, hips just over the top, legs hanging in
        # front of the face
        dict(f=102, ease="BEZIER", label="press up on straight arms, torso flat over the hands", fwd=1.713, pose=_pose(
             up=0.329, lean=(60, 0), chest=(85, 0, 0), head=(-25, 0), arms=((15, 12, 5), (15, 12, 5)),
             legs=((10, 6, 30), (5, 6, 20)), grip=["Left", "Right"])),
        dict(f=103, ease="BEZIER", label="right knee folds before it comes forward", fwd=1.733, pose=_pose(
             up=0.34, lean=(61, 0), chest=(85, 0, 0), head=(-25, 0), arms=((15, 13, 6), (15, 13, 6)),
             legs=((30, 10, 115), (3, 6, 25)), grip=["Left", "Right"])),
        dict(f=105, ease="BEZIER", label="hips up, right knee tucked high", fwd=1.79, pose=_pose(up=0.356,
             lean=(62, 0), chest=(85, 0, 0), head=(-25, 0), arms=((10, 14, 8), (10, 14, 8)),
             legs=((75, 15, 130), (0, 6, 30)), grip=["Left", "Right"])),
        dict(f=108, ease="BEZIER", label="right foot reaches onto the top", fwd=1.838, pose=_pose(up=0.39,
             lean=(65, 0), chest=(85, 0, 0), head=(-25, 0), arms=((5, 15, 10), (5, 15, 10)),
             legs=((80, 15, 60), (-20, 6, 60)), grip=["Left", "Right"], planted=["Right"])),
        dict(f=111, ease="BEZIER", label="right leg pushes the hips up, left knee tucked high", fwd=1.905, pose=_pose(up=0.36,
             lean=(62, 0), chest=(85, 0, 0), head=(-22, 0), arms=((0, 25, 15), (0, 25, 15)),
             legs=((70, 15, 70), (60, 15, 140)), grip=["Left", "Right"], planted=["Right"])),
        dict(f=114, ease="BEZIER", label="left foot on: frog crouch, hands still down", fwd=1.986, pose=_pose(
             up=0.315, lean=(60, 0), chest=(70, 0, 0), head=(-20, 0), arms=((-10, 30, 20), (-10, 30, 20)),
             legs=((110, 15, 140), (110, 15, 140)), grip=["Left", "Right"], planted=["Right", "Left"])),
        dict(f=120, ease="BEZIER", label="hands lift, deep squat", fwd=2.02, pose=_pose(up=0.435, lean=(35, 0),
             chest=(40, 0, 0), arms=((50, 25, 30), (50, 25, 30)), legs=((75, 10, 105), (75, 10, 105)),
             planted=["Right", "Left"])),
        dict(f=126, ease="BEZIER", label="rising", fwd=2.03, pose=_pose(up=0.47, lean=(20, 0), chest=(10, 0, 0),
             arms=((30, 15, 25), (30, 15, 25)), legs=((45, 8, 70), (45, 8, 70)), planted=["Right", "Left"])),
        dict(f=138, ease="BEZIER", label="nearly up, knees still soft", fwd=2.03, pose=_pose(up=0.49, lean=(8, 0),
             arms=((10, 8, 15), (10, 8, 15)), legs=((18, 5, 35), (18, 5, 35)), planted=["Right", "Left"])),
        dict(f=141, ease="BEZIER", label="settled on the ledge", fwd=2.03, pose=_pose(up=0.50, lean=(5, 0),
             arms=((6, 6, 12), (6, 6, 12)), legs=((12, 4, 28), (12, 4, 28)), planted=["Right", "Left"])),
    ],
    "hits": [5, 48, 72, 102],
    # no lag on the legs: in the climb a shin two frames late pointed down through the top (Dec 1)
    "lag": {"Head": 1, "LeftUpperArm": 1, "LeftLowerArm": 2},
    "glide": False,
    "steps": False,
    "ease_map": {"SNAP": "BEZIER", "HIT": "BEZIER", "SLOWIN": "BEZIER"},   # the hands slow as they grab the lip
    "cam": (1.6, 0.65),      # the bar is 2.1 high: the views take in the whole swing (Gemini saw no bar on Dec 1)
    # the bar (0.06 thick, 1.4 long, 1.6 high) and the ledge (a slab 0.55 thick and deep, 2.1 wide, top 0.5 high,
    # front 1.91 ahead); everything is lifted by LIFT below so the hang and the drop clear the floor
    "props": [(0.21, 1.6, 0.0, 0.06, 0.06, 1.4), (2.185, 0.225, 0.0, 0.55, 0.55, 2.1)],
    "no_floor": True,
    "ref": {"start": 18.55, "end": 20.90},
}
LIFT = 0.7   # body heights: the bar at 2.3 and the ledge's top at 1.2 (at 0.5 the hanging feet touched the hidden floor)
for _k in COMBOS["barswing"]["keys"]:
    _x, _y, _z = _k["pose"]["root"]
    _k["pose"]["root"] = (_x, _y + LIFT, _z)
COMBOS["barswing"]["props"] = [(p[0], p[1] + LIFT) + tuple(p[2:]) for p in COMBOS["barswing"]["props"]]
COMBOS["barswing"]["travel"] = [(_k["f"], _k.pop("fwd"), 0) for _k in COMBOS["barswing"]["keys"]]
# combos.py starts every move's travel at 0: move the travel and the bar and ledge back together by where the first
# key stands, or the body runs 0.17 body heights behind its bar (Dec 1)
_f0 = COMBOS["barswing"]["travel"][0][1]
COMBOS["barswing"]["travel"] = [(_f, _x - _f0, _s) for _f, _x, _s in COMBOS["barswing"]["travel"]]
COMBOS["barswing"]["props"] = [(_p[0] - _f0,) + tuple(_p[1:]) for _p in COMBOS["barswing"]["props"]]


# Move 1: the wall-run climb up a high ledge, parkour video 1.90-4.40 s (Gemini's beats; posed from its frames at 10
# a second). The wall is 1.7 body heights, its face 1.0 ahead. Run, left foot onto the wall at 0.8, push up, both
# hands hook the top edge with the right foot braced on the wall, pull up and press, then the climb of the bar swing
# (moved onto this wall: up + 1.2, forward - 0.91), the left foot stepping up first here.
def _w(f, label, fwd, ease="BEZIER", **kw):
    return dict(f=f, ease=ease, label=label, fwd=fwd, pose=_pose(**kw))


COMBOS["wallclimb"] = {
    "keys": [
        _w(0, "run stride", 0.0, lean=(10, 0), chest=(8, 5, 0), head=(-5, -5),
           arms=((40, 8, 60), (-35, 8, 50)), legs=((-30, 4, 60), (40, 4, 30)), planted=["Left"]),
        _w(3, "right leg swinging through, knee up", 0.12, lean=(9, 0), chest=(6, 0, 0),
           arms=((5, 8, 45), (10, 8, 40)), legs=((15, 5, 95), (-20, 4, 20)), planted=["Left"]),
        _w(6, "last step: right foot down 0.6 from the wall, left knee driving up", 0.24, lean=(8, 0),
           chest=(4, 0, 0), arms=((60, 10, 30), (-30, 10, 40)), legs=((25, 6, 30), (60, 8, 90)), planted=["Right"]),
        _w(18, "airborne: right knee tucked, left leg down", 0.50, up=0.35, lean=(5, 0),
           arms=((30, 20, 20), (70, 10, 90)), legs=((85, 10, 100), (-5, 5, 10))),
        _w(30, "left foot on the wall, hands rising", 0.74, up=0.56, lean=(5, 0), chest=(5, 0, 0),
           arms=((110, 15, 60), (120, 15, 60)), legs=((20, 6, 90), (75, 6, 80)), wall=["Left"]),
        _w(36, "driving up off the left foot", 0.72, up=0.66, lean=(4, 0), chest=(3, 0, 0),
           arms=((145, 12, 35), (150, 12, 35)), legs=((18, 6, 75), (60, 6, 50)), wall=["Left"]),
        _w(42, "pushed off, hands reaching high", 0.70, up=0.80, lean=(3, 0),
           arms=((170, 10, 10), (175, 10, 10)), legs=((15, 6, 60), (40, 6, 20))),
        _w(54, "both hands hook the top edge, right foot braced high", 0.70, up=0.85, lean=(5, 0),
           arms=((165, 8, 5), (165, 8, 5)), legs=((70, 6, 40), (12, 4, 25)), grip=["Left", "Right"], wall=["Right"]),
        _w(66, "hanging, arms long", 0.70, up=0.80, lean=(5, 0),
           arms=((165, 8, 5), (165, 8, 5)), legs=((70, 6, 40), (12, 4, 25)), grip=["Left", "Right"], wall=["Right"]),
        _w(78, "the pull-up begins", 0.76, up=0.88, lean=(8, 0), chest=(3, 0, 0),
           arms=((150, 18, 35), (150, 18, 35)), legs=((62, 6, 45), (14, 4, 30)), grip=["Left", "Right"], wall=["Right"]),
        _w(84, "pulling up, right foot pushing the wall", 0.84, up=0.98, lean=(10, 0), chest=(5, 0, 0),
           arms=((140, 25, 50), (140, 25, 50)), legs=((35, 6, 40), (15, 4, 35)), grip=["Left", "Right"], wall=["Right"]),
        _w(96, "pressed up over the hooked hands", 0.846, up=1.20, lean=(5, 0), chest=(5, 0, 0),
           arms=((0, 10, 5), (0, 10, 5)), legs=((10, 6, 30), (5, 6, 20)), grip=["Left", "Right"]),
        _w(99, "hands over the lip onto the top", 0.856, up=1.354, lean=(20, 0), chest=(30, 0, 0),
           arms=((30, 15, 30), (30, 15, 30)), legs=((15, 6, 35), (5, 6, 25))),
        _w(102, "press: torso flat over the hands", 0.803, up=1.529, lean=(60, 0), chest=(85, 0, 0), head=(-25, 0),
           arms=((15, 12, 5), (15, 12, 5)), legs=((10, 6, 30), (5, 6, 20)), grip=["Left", "Right"]),
        _w(106, "left knee folds", 0.823, up=1.54, lean=(61, 0), chest=(85, 0, 0), head=(-25, 0),
           arms=((15, 13, 6), (15, 13, 6)), legs=((3, 6, 25), (30, 10, 115)), grip=["Left", "Right"]),
        _w(112, "torso over the top, left knee tucked high", 0.88, up=1.556, lean=(62, 0), chest=(85, 0, 0),
           head=(-25, 0), arms=((10, 14, 8), (10, 14, 8)), legs=((0, 6, 30), (75, 15, 130)), grip=["Left", "Right"]),
        _w(120, "left foot onto the top", 0.928, up=1.59, lean=(65, 0), chest=(85, 0, 0), head=(-25, 0),
           arms=((5, 15, 10), (5, 15, 10)), legs=((-20, 6, 60), (80, 15, 60)), grip=["Left", "Right"],
           planted=["Left"]),
        _w(126, "left leg pushes up, right knee tucked", 0.995, up=1.56, lean=(62, 0), chest=(85, 0, 0),
           head=(-22, 0), arms=((0, 25, 15), (0, 25, 15)), legs=((60, 15, 140), (70, 15, 70)),
           grip=["Left", "Right"], planted=["Left"]),
        _w(132, "both feet on: frog crouch, hands still down", 1.076, up=1.515, lean=(60, 0), chest=(70, 0, 0),
           head=(-20, 0), arms=((-10, 30, 20), (-10, 30, 20)), legs=((110, 15, 140), (110, 15, 140)),
           grip=["Left", "Right"], planted=["Right", "Left"]),
        _w(138, "hands lift, deep squat", 1.11, up=1.635, lean=(35, 0), chest=(40, 0, 0),
           arms=((50, 25, 30), (50, 25, 30)), legs=((75, 10, 105), (75, 10, 105)), planted=["Right", "Left"]),
        _w(144, "rising", 1.12, up=1.67, lean=(20, 0), chest=(10, 0, 0),
           arms=((30, 15, 25), (30, 15, 25)), legs=((45, 8, 70), (45, 8, 70)), planted=["Right", "Left"]),
        _w(150, "standing on the top", 1.12, up=1.70, lean=(5, 0),
           arms=((6, 6, 12), (6, 6, 12)), legs=((12, 4, 28), (12, 4, 28)), planted=["Right", "Left"]),
    ],
    "hits": [6, 30, 54, 102, 132],
    "lag": {"Head": 1, "LeftUpperArm": 1, "LeftLowerArm": 2},
    "glide": False,
    "steps": False,
    "ease_map": {"SNAP": "BEZIER", "HIT": "BEZIER", "SLOWIN": "BEZIER"},
    "cam": (1.4, 0.45),
    # the wall: face 1.0 ahead, 10 long, 1.7 high, 2.0 wide (body heights)
    "props": [(6.0, 0.85, 0.0, 10.0, 1.7, 2.0)],
    "ref": {"start": 1.90, "end": 4.40},
}
COMBOS["wallclimb"]["travel"] = [(_k["f"], _k.pop("fwd"), 0) for _k in COMBOS["wallclimb"]["keys"]]


# Move 2: the dive forward roll along a long low block, parkour video 5.00-6.10 s (Gemini's beats; posed from its
# frames at 20 a second). The block is 0.55 high, 1.7 long, 0.55 wide, its near end 1.5 ahead. Run, dive, both hands
# on the top 0.45 past its edge, roll over the shoulders along it, sit up at the far end, step down and run on. The
# whole body turns a full circle forward: each key sets its pitch, never more than 55 degrees from the last.
def _r(f, label, fwd, pitch, ease="BEZIER", **kw):
    return dict(f=f, ease=ease, label=label, fwd=fwd, pose=_pose(**kw) | {"rootrot": (pitch, 0, 0)})


COMBOS["diveroll"] = {
    "keys": [
        _r(0, "run stride", 0.0, 0, lean=(10, 0), chest=(8, 5, 0), head=(-5, -5),
           arms=((40, 8, 60), (-35, 8, 50)), legs=((-30, 4, 60), (40, 4, 30)), planted=["Left"]),
        _r(4, "right leg swinging through, knee up", 0.155, 0, lean=(10, 0), chest=(8, 0, 0),
           arms=((5, 8, 45), (10, 8, 40)), legs=((15, 5, 95), (-20, 4, 20)), planted=["Left"]),
        _r(6, "run stride", 0.23, 0, lean=(10, 0), chest=(8, -5, 0), head=(-5, 5),
           arms=((-30, 8, 50), (40, 8, 60)), legs=((40, 4, 30), (-30, 4, 60)), planted=["Right"]),
        # the swinging foot passes under the body with the knee lifted (low, it skimmed the floor into its step)
        _r(9, "left leg swinging through, knee up", 0.345, 0, lean=(14, 0), chest=(9, 0, 0),
           arms=((10, 8, 40), (5, 8, 40)), legs=((-20, 4, 20), (15, 5, 95)), planted=["Right"]),
        _r(12, "last step: left foot down a body height before the block, arms in", 0.46, 0, lean=(20, 0),
           chest=(10, 0, 0), arms=((20, 10, 30), (20, 10, 30)), legs=((-20, 5, 40), (35, 5, 25)), planted=["Left"]),
        _r(18, "push off the left foot, diving forward", 0.75, -30, lean=(10, 0),
           arms=((100, 15, 15), (100, 15, 15)), legs=((-10, 5, 80), (-25, 5, 15)), planted=["Left"]),
        _r(27, "both hands on the top, body flat, head tucking", 1.62, -85, up=0.50, head=(-40, 0),
           arms=((90, 12, 20), (90, 12, 20)), legs=((-15, 5, 30), (10, 5, 60)), grip=["Left", "Right"]),
        _r(33, "upside down over the hands, shoulders onto the top", 2.0, -160, up=0.60, chest=(20, 0, 0),
           head=(-60, 0), arms=((120, 25, 70), (120, 25, 70)), legs=((10, 5, 40), (25, 5, 50)), grip=["Left", "Right"]),
        _r(39, "rolling on the upper back, knees tucking", 2.35, -215, up=0.45, chest=(25, 0, 0), head=(-50, 0),
           arms=((60, 60, 60), (60, 60, 60)), legs=((80, 5, 110), (90, 5, 110))),
        _r(45, "onto the lower back, legs coming over", 2.70, -265, up=0.30, chest=(30, 0, 0), head=(-30, 0),
           arms=((30, 80, 30), (30, 80, 30)), legs=((100, 5, 120), (95, 5, 110))),
        _r(51, "sitting up at the far end, arms wide", 3.10, -315, up=0.25, chest=(35, 0, 0),
           arms=((40, 70, 30), (40, 70, 30)), legs=((70, 5, 60), (60, 15, 90))),
        _r(57, "feet down past the end, crouched", 3.55, -352, up=-0.05, lean=(25, 0), chest=(15, 0, 0),
           arms=((40, 30, 40), (30, 30, 40)), legs=((60, 8, 90), (50, 8, 80)), planted=["Right", "Left"]),
        _r(62, "up and running: right foot under, left swinging through", 3.74, -357, lean=(12, 0), chest=(8, 0, 0),
           arms=((40, 8, 60), (-30, 8, 50)), legs=((5, 4, 25), (35, 4, 70)), planted=["Right"]),
        _r(66, "running on: left foot down ahead", 3.88, -360, lean=(10, 0), chest=(8, 0, 0),
           arms=((-25, 8, 55), (35, 8, 55)), legs=((-25, 4, 50), (30, 4, 25)), planted=["Left"]),
    ],
    "hits": [12, 27, 57],
    "lag": {"Head": 1, "LeftUpperArm": 1, "LeftLowerArm": 2},
    "glide": False,
    "steps": False,
    "ease_map": {"SNAP": "BEZIER", "HIT": "BEZIER", "SLOWIN": "BEZIER"},
    "cam": (1.1, 0.1),
    # the block: near end 1.5 ahead, 1.7 long, 0.55 high, 0.55 wide (body heights)
    "props": [(2.35, 0.275, 0.0, 1.7, 0.55, 0.55)],
    "ref": {"start": 5.00, "end": 6.10},
}
COMBOS["diveroll"]["travel"] = [(_k["f"], _k.pop("fwd"), 0) for _k in COMBOS["diveroll"]["keys"]]


# Move 4: the low one-handed side vault over a thin low wall, parkour video 7.55-8.45 s (Gemini's beats). The wall is
# 0.3 deep, 0.55 high, 1.7 wide, its near face 0.7 ahead. Move 3's vault kept low and quick: the hips skim 0.1-0.2
# over the top, the right hand planted, the left leg sweeping out over it.
COMBOS["lowvault"] = {
    "keys": [
        _w(0, "run stride", 0.0, lean=(10, 0), chest=(8, 5, 0), head=(-5, -5),
           arms=((40, 8, 60), (-35, 8, 50)), legs=((-30, 4, 60), (40, 4, 30)), planted=["Left"]),
        _w(3, "right leg swinging through, knee up", 0.12, lean=(12, 0), chest=(8, 0, 0),
           arms=((5, 8, 45), (10, 8, 40)), legs=((15, 5, 95), (-20, 4, 20)), planted=["Left"]),
        _w(6, "lunge: right foot down 0.35 before the wall, torso low", 0.26, lean=(25, 0), chest=(15, 0, 0),
           arms=((80, 10, 20), (-30, 15, 40)), legs=((40, 6, 35), (-35, 6, 40)), planted=["Right"]),
        _w(11, "loading over the right foot, right arm reaching for the top", 0.42, roll=-10, lean=(20, 0),
           chest=(10, 0, 0), arms=((95, 15, 30), (20, 25, 30)), legs=((15, 6, 40), (-10, 20, 50)), up=-0.03,
           planted=["Right"]),
        _w(15, "take-off: right hand on the top, left leg kicking up-left", 0.55, roll=-30, chest=(5, 0, 0),
           arms=((60, 45, 10), (130, 40, 20)), legs=((-15, 8, 25), (35, 60, 60)), up=0.10, grip=["Right"],
           planted=["Right"]),
        _w(21, "rising over the hand", 0.75, roll=-60, arms=((25, 70, 0), (150, 25, 15)),
           legs=((-30, 12, 100), (60, 70, 30)), up=0.36, grip=["Right"]),
        _w(27, "low sweep: flat over the hand, left leg out over the top", 0.95, roll=-82, turn=-15, lean=(8, 0),
           chest=(8, 0, 0), arms=((10, 85, 0), (70, -10, 100)), legs=((60, -10, 100), (80, 25, 20)), up=0.45,
           grip=["Right"]),
        _w(33, "hand off, past the far side, dropping", 1.22, roll=-55, turn=-25,
           arms=((60, 25, 60), (60, 40, 50)), legs=((35, -15, 40), (60, 40, 40)), up=0.30),
        _w(39, "low crouch on the right foot, leaning left", 1.50, roll=-15, turn=-10, lean=(25, 0), chest=(15, 0, 5),
           arms=((60, 60, 20), (70, 70, 15)), legs=((50, 5, 70), (80, 35, 90)), planted=["Right"]),
        _w(45, "left foot down, rising", 1.72, roll=-5, lean=(18, 0), chest=(10, 0, 0),
           arms=((35, 30, 25), (40, 30, 25)), legs=((35, 8, 60), (25, 8, 50)), planted=["Right", "Left"]),
        _w(50, "sprinting: right foot under, left lifting behind", 1.92, lean=(12, 0), chest=(8, 0, 0),
           arms=((-25, 8, 55), (40, 8, 60)), legs=((5, 4, 25), (-30, 4, 70)), planted=["Right"]),
        _w(54, "running on, left knee coming through", 2.08, lean=(10, 0), chest=(8, 0, 0),
           arms=((-10, 8, 50), (25, 8, 55)), legs=((-15, 4, 20), (25, 4, 90))),
    ],
    "hits": [6, 15, 39],
    "lag": {"Head": 1, "LeftUpperArm": 1, "LeftLowerArm": 2, "LeftHand": 2},
    "glide": False,
    "steps": False,
    "ease_map": {"SNAP": "BEZIER", "HIT": "BEZIER", "SLOWIN": "BEZIER"},
    "cam": (1.0, 0.2),
    # the thin wall: near face 0.7 ahead, 0.3 deep, 0.55 high, 1.7 wide (body heights)
    "props": [(0.85, 0.275, 0.0, 0.3, 0.55, 1.7)],
    "ref": {"start": 7.55, "end": 8.45},
}
COMBOS["lowvault"]["travel"] = [(_k["f"], _k.pop("fwd"), 0) for _k in COMBOS["lowvault"]["keys"]]


# Move 5: the corner wall-kick climb and one-handed vault over a tall wall, parkour video 8.70-11.20 s (Gemini's
# beats; posed from its frames at 10 a second). The front wall is 1.5 high and 0.65 deep, its face 0.8 ahead; a side
# wall runs along the left; beyond the front wall, a platform 0.55 below its top. The left foot kicks off the side
# wall, both hands hook the top edge, pull up and press (the wall climb's), then move 3's one-hand vault on top and a
# drop onto the platform. R6 stands on the right here (the side wall is on the left).
def _c(f, label, fwd, side=0.0, ease="BEZIER", **kw):
    return dict(f=f, ease=ease, label=label, fwd=fwd, side=side, pose=_pose(**kw))


COMBOS["cornerkick"] = {
    "keys": [
        _c(0, "run stride", 0.0, lean=(10, 0), chest=(8, 5, 0), head=(-5, -5),
           arms=((40, 8, 60), (-35, 8, 50)), legs=((-30, 4, 60), (40, 4, 30)), planted=["Left"]),
        _c(6, "right leg swinging through, knee up", 0.20, lean=(10, 0), chest=(8, 0, 0),
           arms=((5, 8, 45), (10, 8, 40)), legs=((15, 5, 95), (-20, 4, 20)), planted=["Left"]),
        _c(12, "right foot down half a body height from the front wall", 0.36, lean=(8, 0), chest=(4, 0, 0),
           arms=((60, 10, 30), (-30, 10, 40)), legs=((25, 6, 35), (-20, 6, 60)), planted=["Right"]),
        # the left arm reaches up along the side wall, not out into it (at 25 out and the body rolled 15 toward
        # the wall, the hand was a stud inside it, and the body was pushed off the wall its foot steps on)
        _c(18, "take-off: left knee driving up-left at the side wall", 0.45, side=0.03, lean=(10, 0),
           arms=((70, 15, 40), (60, 5, 30)), legs=((-15, 5, 20), (70, 35, 80)), planted=["Right"]),
        _c(24, "left foot on the side wall, left hand reaching up", 0.50, side=0.10, roll=8, up=0.45,
           arms=((100, 30, 60), (155, -8, 25)), legs=((40, 10, 90), (70, 55, 95)), wall=["Left"]),
        _c(30, "driving up off the side wall", 0.50, side=0.08, roll=4, up=0.62,
           arms=((140, 25, 40), (165, -5, 15)), legs=((60, 10, 100), (35, 50, 15))),
        _c(39, "both hands hook the top edge, right foot on the front wall", 0.50, side=0.02, up=0.66, lean=(5, 0),
           arms=((165, 8, 5), (165, 8, 5)), legs=((70, 6, 40), (20, 20, 40)), grip=["Left", "Right"], wall=["Right"]),
        _c(48, "hanging", 0.50, up=0.60, lean=(5, 0), arms=((165, 8, 5), (165, 8, 5)),
           legs=((70, 6, 40), (20, 15, 40)), grip=["Left", "Right"], wall=["Right"]),
        _c(54, "pulling up", 0.64, up=0.78, lean=(10, 0), chest=(5, 0, 0), arms=((140, 25, 50), (140, 25, 50)),
           legs=((35, 6, 40), (15, 4, 35)), grip=["Left", "Right"], wall=["Right"]),
        _c(63, "pressed up over the hooked hands", 0.646, up=1.0, lean=(5, 0), chest=(5, 0, 0),
           arms=((0, 10, 5), (0, 10, 5)), legs=((10, 6, 30), (5, 6, 20)), grip=["Left", "Right"]),
        _c(66, "hands over the lip onto the top", 0.656, up=1.154, lean=(20, 0), chest=(30, 0, 0),
           arms=((30, 15, 30), (30, 15, 30)), legs=((15, 6, 35), (5, 6, 25))),
        _c(69, "press: torso flat over the hands", 0.603, up=1.329, lean=(60, 0), chest=(85, 0, 0), head=(-25, 0),
           arms=((15, 12, 5), (15, 12, 5)), legs=((10, 6, 30), (5, 6, 20)), grip=["Left", "Right"]),
        _c(78, "hips lifting, torso diving forward", 0.75, up=1.42, roll=-10, lean=(60, 0), chest=(70, 0, 0),
           head=(-20, 0), arms=((15, 15, 5), (25, 15, 10)), legs=((20, 10, 60), (35, 15, 70)), grip=["Left", "Right"]),
        _c(81, "left hand lifting off", 0.82, up=1.46, roll=-28, lean=(45, 0), chest=(45, 0, 0),
           arms=((25, 30, 20), (40, 25, 15)), legs=((0, 12, 75), (55, 40, 55)), grip=["Right"]),
        _c(84, "weight onto the right hand, left knee over the top", 0.90, up=1.50, roll=-45, lean=(30, 0),
           chest=(20, 0, 0), arms=((40, 50, 20), (75, 35, 15)), legs=((-20, 15, 90), (70, 60, 40)), grip=["Right"]),
        _c(90, "one-hand vault: flat over the right hand, legs across", 1.10, up=1.565, roll=-85, turn=-20,
           lean=(10, 0), chest=(10, 0, 0), arms=((10, 85, 20), (70, -10, 100)), legs=((70, -10, 90), (80, 20, 80)),
           grip=["Right"]),
        _c(96, "legs over, hands dragging on the top", 1.45, up=1.35, roll=-50, turn=-25,
           arms=((60, 25, 60), (40, 40, 60)), legs=((30, -20, 20), (50, 40, 40))),
        _c(108, "dropping down the far side", 1.62, up=0.95, roll=-15, lean=(10, 0),
           arms=((80, 40, 20), (80, 40, 20)), legs=((30, 8, 40), (35, 8, 45))),
        _c(120, "feet onto the platform", 1.85, lean=(25, 0), chest=(15, 0, 0),
           arms=((60, 60, 20), (60, 60, 20)), legs=((50, 8, 80), (50, 8, 80)), planted=["Right", "Left"]),
        _c(132, "landing crouch", 1.93, lean=(28, 0), chest=(18, 0, 0), head=(-10, 0),
           arms=((50, 40, 30), (50, 40, 30)), legs=((62, 8, 92), (62, 8, 92)), planted=["Right", "Left"]),
        _c(150, "standing on the platform", 1.99, lean=(5, 0), arms=((10, 20, 15), (10, 20, 15)),
           legs=((8, 3, 12), (10, 3, 14)), planted=["Right", "Left"]),
    ],
    "hits": [12, 39, 69, 90, 120],
    "lag": {"Head": 1, "LeftUpperArm": 1, "LeftLowerArm": 2},
    "glide": False,
    "steps": False,
    "ease_map": {"SNAP": "BEZIER", "HIT": "BEZIER", "SLOWIN": "BEZIER"},
    "cam": (1.4, 0.45),
    "r6_side": -1,
    # the front wall (face 0.8 ahead, 0.65 deep, 1.5 high), the side wall on the left (along the path, not widened),
    # the platform beyond the front wall (its top 0.95 high)
    "props": [(1.125, 0.75, 0.0, 0.65, 1.5, 1.6), (0.15, 0.75, 0.66, 1.3, 1.5, 0.3, "side"),
              (2.475, 0.475, 0.0, 2.05, 0.95, 1.6)],
    "ref": {"start": 8.70, "end": 11.20},
}
COMBOS["cornerkick"]["travel"] = [(_k["f"], _k.pop("fwd"), _k.pop("side")) for _k in COMBOS["cornerkick"]["keys"]]


# The wall run along a wall on the left and the leap to a bar across a pillar's face, parkour video 11.90-14.30 s
# (Gemini's move 6), posed from its frames at 10 a second. The runner starts on a walkway beside the wall (its top
# LIFT6 high: the hang below the bar must clear the hidden floor), runs five steps along the wall's face leaning out
# from it, kicks off it, drops onto the bar across the pillar's face and hangs, knees bent, feet on the face.
# Heights: "up" is the hips' rise over a body standing on the floor (0.385 body heights high), so standing on the
# walkway is up LIFT6; the run peaks 0.35 over that, the bar is at the run's hip height, the hips hang 0.62 under
# the bar with straight arms (at 0.85 the hands fell 2 studs short, the pull lifted the body, and its head was pushed
# up through the bar, which bent the arms double), the body leaning back so its head stays behind the bar.
LIFT6 = 0.8
BAR6 = LIFT6 + 0.385 + 0.30        # the bar's height: the hips' height on the wall
COMBOS["wallrun"] = {
    "keys": [
        _c(0, "run stride beside the wall", 0.0, side=-0.06, lean=(10, 0), chest=(8, 5, 0), head=(-5, -5),
           arms=((-35, 8, 50), (40, 8, 60)), legs=((40, 4, 30), (-30, 4, 60)), planted=["Right"]),
        _c(6, "left foot down at the walkway's end, right knee driving", 0.12, side=-0.06, lean=(8, 0), chest=(5, 0, 0),
           arms=((50, 10, 40), (-30, 10, 40)), legs=((35, 4, 90), (10, 4, 20)), planted=["Left"]),
        _c(12, "loading over the left foot", 0.24, side=-0.05, lean=(6, 0), up=-0.02, arms=((70, 0, 40), (-20, 3, 40)),
           legs=((55, 0, 100), (15, 6, 40)), planted=["Left"]),
        _c(18, "take-off: left leg straight, right knee high, right arm across to the wall", 0.33, side=-0.04,
           roll=-5, lean=(8, 0), arms=((115, -25, 40), (-30, 3, 30)), legs=((80, -5, 110), (-28, 8, 5)),
           planted=["Left"]),
        _c(24, "flying at the wall", 0.48, side=-0.02, roll=-22, up=LIFT6 + 0.12,
           arms=((70, 30, 40), (110, 8, 30)), legs=((60, -15, 100), (20, 15, 60))),
        _c(30, "first step on the wall: left foot, leaning out", 0.60, side=-0.02, roll=-35, up=LIFT6 + 0.15,
           arms=((30, 55, 30), (130, 50, 20)), legs=((-10, -10, 40), (40, 20, 80)), wall=["Left"]),
        _c(38, "passing: right knee driving forward", 0.82, side=-0.02, roll=-37, up=LIFT6 + 0.22,
           arms=((25, 60, 30), (140, 50, 20)), legs=((60, -20, 90), (-20, 5, 50))),
        _c(46, "second step: right foot on the wall", 1.04, side=-0.02, roll=-38, up=LIFT6 + 0.27,
           arms=((25, 60, 30), (145, 48, 20)), legs=((45, -40, 70), (-25, 5, 40)), wall=["Right"]),
        _c(54, "passing: left knee driving forward", 1.26, side=-0.02, roll=-38, up=LIFT6 + 0.31,
           arms=((25, 60, 30), (150, 48, 20)), legs=((-15, -20, 50), (60, 5, 90))),
        _c(61, "third step: left foot on the wall", 1.45, side=-0.02, roll=-38, up=LIFT6 + 0.34,
           arms=((25, 60, 30), (150, 48, 20)), legs=((-20, -15, 40), (35, 25, 70)), wall=["Left"]),
        _c(69, "top of the run: feet gathering", 1.66, side=-0.02, roll=-38, up=LIFT6 + 0.35,
           arms=((30, 55, 30), (150, 48, 20)), legs=((30, -25, 70), (20, 8, 60))),
        _c(77, "fourth step: right foot, left hand leaving the wall", 1.87, side=-0.02, roll=-40, up=LIFT6 + 0.33,
           arms=((60, 35, 30), (120, 45, 30)), legs=((40, -40, 65), (-15, 5, 30)), wall=["Right"]),
        _c(85, "both legs pushing back off the wall, tilting out", 2.07, side=-0.02, roll=-42, up=LIFT6 + 0.31,
           arms=((80, 20, 25), (60, 40, 40)), legs=((0, -20, 40), (10, 8, 50))),
        _c(92, "kick-off: last push of the left foot, right arm at the bar", 2.27, side=0.0, roll=-40,
           turn=-8, up=LIFT6 + 0.29, arms=((95, 10, 10), (-40, 10, 30)), legs=((70, -10, 100), (-30, 15, 10)),
           wall=["Left"]),
        _c(102, "top of the leap: arms wide at the bar, legs tucked", 2.62, side=-0.08, roll=-15, turn=-5,
           up=LIFT6 + 0.26, arms=((100, 35, 20), (100, 35, 20)), legs=((70, 10, 110), (60, 25, 100))),
        # the catch: the hands just over the bar (a hand caught higher was nearer the pillar's face), the legs
        # swinging out to the right, not into the face
        _c(114, "catch: both hands on the bar, legs swinging up-right", 2.9, side=-0.2, roll=-5,
           up=BAR6 - 0.385 - 0.5, lean=(-8, 0), arms=((160, 18, 40), (160, 18, 40)),
           legs=((40, 45, 90), (30, 30, 80)), grip=["Right", "Left"]),
        _c(126, "swing settling under the bar", 2.9, side=-0.22, up=BAR6 - 0.385 - 0.6, lean=(-8, 0),
           arms=((165, 12, 20), (165, 12, 20)), legs=((50, 12, 85), (45, 10, 80)), grip=["Right", "Left"]),
        # hanging, the knees bent forward against the pillar's face and the shins hanging down behind (the video's
        # dead hang): the correction pass stands the body off the face till the knees touch it
        _c(138, "dead hang, knees bent against the pillar's face", 2.9, side=-0.23, up=BAR6 - 0.385 - 0.62,
           lean=(-8, 0), arms=((165, 10, 20), (165, 10, 20)), legs=((70, 8, 95), (62, 8, 90)),
           grip=["Right", "Left"]),
        _c(144, "holding", 2.9, side=-0.23, up=BAR6 - 0.385 - 0.62, lean=(-8, 0),
           arms=((165, 10, 20), (165, 10, 20)), legs=((70, 8, 95), (62, 8, 90)), grip=["Right", "Left"]),
    ],
    "hits": [30, 46, 61, 77, 92, 114],
    "lag": {"Head": 1, "LeftUpperArm": 1, "LeftLowerArm": 2},
    "glide": False,
    "steps": False,
    "ease_map": {"SNAP": "BEZIER", "HIT": "BEZIER", "SLOWIN": "BEZIER"},
    "cam": (1.4, 0.45),
    "r6_side": -1,
    "no_floor": True,
    # the wall on the left (its face 0.42 out, 3.6 high), the walkway (top LIFT6, ending 0.45 ahead), the pillar
    # standing out from the wall (its face 3.2 ahead, 0.8 deep, 1.3 wide, its top 0.7 over the bar) and the bar along
    # its face (0.07 thick, 0.095 off it: 0.03 off, a blocky hand round the bar reached into the face behind it)
    "props": [(1.5, 1.8, 0.57, 6.0, 3.6, 0.3, "side"),
              (-0.525, LIFT6 / 2, -0.165, 1.95, LIFT6, 1.17),
              (3.6, (BAR6 + 0.7) / 2, -0.23, 0.8, BAR6 + 0.7, 1.3),
              (3.07, BAR6, -0.23, 0.07, 0.07, 1.3)],
    "ref": {"start": 11.90, "end": 14.30},
}
COMBOS["wallrun"]["travel"] = [(_k["f"], _k.pop("fwd"), _k.pop("side")) for _k in COMBOS["wallrun"]["keys"]]

# From the bar up onto the pillar, parkour video 14.95-17.25 s (Gemini's move 7), posed from its frames at 10 a
# second: hanging from the bar where move 6 left it, a pull, a jump up off the bar to the pillar's top edge (0.7
# over it), a pull with the right foot pushing on the bar, a press, the left knee onto the top, a crouch, standing.
# Same bar and pillar as move 6, in this move's own place (the body starts at 0, under the bar).
TOP7 = BAR6 + 0.7
COMBOS["barclimb"] = {
    # The bar stands 0.095 off the pillar's face (a blocky hand round it needs the room): the body rises in front of
    # it (hips no further than 0.03 ahead, the legs straight till they are past it), and the right foot stands on it.
    "keys": [
        _c(0, "hanging from the bar, knees against the face", 0.0, up=BAR6 - 0.385 - 0.62, lean=(-8, 0),
           arms=((165, 10, 20), (165, 10, 20)), legs=((70, 8, 95), (62, 8, 90)), grip=["Right", "Left"]),
        _c(4, "still", 0.0, up=BAR6 - 0.385 - 0.62, lean=(-8, 0),
           arms=((165, 10, 20), (165, 10, 20)), legs=((70, 8, 95), (62, 8, 90)), grip=["Right", "Left"]),
        # pulled up, the bar is at the shoulders: the arms posed as a pull's are, elbows down and out, hands up in
        # front at the bar (posed over the head, the eased-off hands crossed the shoulder on their way)
        _c(15, "pulling hard, legs straightening off the face", -0.02, up=BAR6 - 0.385 - 0.32, lean=(0, 0),
           arms=((45, 40, 125), (45, 40, 125)), legs=((10, 5, 20), (5, 5, 10)), grip=["Right", "Left"]),
        # (the hands let go from here, posed close by the bar: held on it till 21, they eased off along a straight
        # line from the bar to over the head, past the shoulder, and the arms whipped round 90 degrees a frame)
        _c(21, "chest at the bar, letting go", -0.02, up=BAR6 - 0.385 - 0.14, lean=(0, 0),
           arms=((35, 35, 110), (35, 35, 110)), legs=((0, 5, 10), (-5, 5, 8))),
        _c(30, "jump: stretched up, both hands at the top edge", 0.0, up=BAR6 - 0.385 + 0.12,
           arms=((165, 8, 12), (165, 8, 12)), legs=((-3, 3, 6), (-6, 3, 6))),
        _c(36, "top of the jump", 0.02, up=BAR6 - 0.385 + 0.16, lean=(8, 0),
           arms=((160, 10, 15), (160, 10, 15)), legs=((-3, 4, 8), (-6, 3, 8))),
        _c(41, "catch on the top edge, leaning in, legs past the bar", 0.03, up=TOP7 - 0.385 - 0.6, lean=(15, 0),
           arms=((150, 10, 20), (150, 10, 20)), legs=((-5, 5, 10), (-8, 5, 10)), grip=["Right", "Left"]),
        _c(51, "hanging, right knee coming up out to the side, clear of the bar", 0.03, up=TOP7 - 0.385 - 0.58,
           lean=(15, 0), arms=((150, 10, 20), (150, 10, 20)), legs=((40, 40, 110), (-8, 5, 10)),
           grip=["Right", "Left"]),
        _c(57, "right foot onto the bar", 0.03, up=TOP7 - 0.385 - 0.54, lean=(15, 0),
           arms=((148, 15, 35), (148, 15, 35)), legs=((110, 20, 125), (-10, 5, 12)),
           grip=["Right", "Left"], planted=["Right"]),
        _c(63, "pulling up, right foot pushing on the bar", 0.05, up=TOP7 - 0.385 - 0.44, lean=(15, 0),
           chest=(10, 0, 0), arms=((140, 25, 80), (140, 25, 80)), legs=((95, 10, 105), (-15, 5, 15)),
           grip=["Right", "Left"], planted=["Right"]),
        _c(75, "chest at the edge, right leg straightening", 0.08, up=TOP7 - 0.385 - 0.29, lean=(20, 0),
           chest=(20, 0, 0), arms=((110, 35, 110), (110, 35, 110)), legs=((45, 5, 45), (-20, 5, 20)),
           grip=["Right", "Left"], planted=["Right"]),
        _c(81, "hands over the edge onto the top", 0.12, up=TOP7 - 0.385 - 0.16, lean=(25, 0), chest=(30, 0, 0),
           arms=((60, 30, 60), (60, 30, 60)), legs=((10, 5, 20), (-10, 5, 25))),
        _c(87, "pressed out: palms on the top, hips at the edge, legs down the face", 0.18,
           up=TOP7 - 0.385 - 0.06, lean=(30, 0), chest=(30, 0, 0), arms=((30, 15, 15), (30, 15, 15)),
           legs=((-15, 4, 10), (-18, 4, 10)), grip=["Right", "Left"]),
        # the hips stay over the edge, in front of the face, while the feet come up behind the hands (the video's
        # feet tuck partly under the body): further on, the hands held on the top fell behind the shoulders. Each
        # knee comes up out to its side, as the video's left one does: swung up in front, it cut through the edge
        _c(93, "left knee coming up out to the left", 0.2, up=TOP7 - 0.385 + 0.08, lean=(45, 0), chest=(40, 0, 0),
           head=(-15, 0), arms=((35, 15, 20), (35, 15, 20)), legs=((-18, 4, 10), (45, 50, 115)),
           grip=["Right", "Left"]),
        # (the hips well over the top while the feet come up, the feet held only once both are on it: held from
        # the edge, the left leg ran out of reach and snapped bent again when the crouch came down; and the hands
        # let go as the feet come up: held on the top, they wanted the body 1.7 studs lower than the feet allowed)
        _c(99, "left foot up over the edge, hands lifting", 0.22, up=TOP7 - 0.385 + 0.28, lean=(60, 0),
           chest=(50, 0, 0), head=(-20, 0), arms=((45, 20, 25), (45, 20, 25)), legs=((-20, 4, 15), (95, 35, 120))),
        _c(105, "right knee coming up out to the right", 0.28, up=TOP7 - 0.385 + 0.3, lean=(58, 0),
           chest=(45, 0, 0), head=(-15, 0), arms=((50, 25, 35), (50, 25, 35)), legs=((75, 40, 120), (85, 25, 110))),
        # (a crouch's shins no more than 25 degrees off upright: a blocky shin tilted 45 dipped its corner half a
        # stud into the top)
        _c(111, "both feet on the top, crouched over the hands", 0.34, up=TOP7 - 0.385 + 0.2,
           lean=(55, 0), chest=(40, 0, 0), head=(-15, 0), arms=((50, 28, 40), (50, 28, 40)),
           legs=((80, 10, 102), (82, 10, 104)), planted=["Right", "Left"]),
        _c(123, "landing crouch, hands lifting", 0.37, up=TOP7 - 0.385 + 0.25, lean=(35, 0), chest=(25, 0, 0),
           arms=((40, 30, 40), (40, 30, 40)), legs=((65, 10, 85), (65, 10, 85)), planted=["Right", "Left"]),
        _c(135, "standing on the pillar, turning a little left", 0.4, turn=8, up=TOP7, lean=(5, 0),
           arms=((10, 15, 15), (10, 15, 15)), legs=((8, 3, 12), (10, 3, 14)), planted=["Right", "Left"]),
        _c(138, "standing", 0.4, turn=8, up=TOP7, lean=(5, 0),
           arms=((10, 15, 15), (10, 15, 15)), legs=((8, 3, 12), (10, 3, 14)), planted=["Right", "Left"]),
    ],
    "hits": [30, 41, 87, 111],
    # no lag on the left arm: its late keys landed just after a hold's last eased frame, and the hand popped
    # 0.4 studs as it let go of the top
    "lag": {"Head": 1},
    "glide": False,
    "steps": False,
    "ease_map": {"SNAP": "BEZIER", "HIT": "BEZIER", "SLOWIN": "BEZIER"},
    "cam": (1.6, 1.0),
    "r6_side": -1,
    "no_floor": True,
    # the wall on the left (its face 0.65 out), the pillar (its face 0.3 ahead, 0.8 deep, 1.3 wide, its top TOP7)
    # and the bar along its face (0.17 ahead, BAR6 high)
    "props": [(0.5, 2.0, 0.8, 5.0, 4.0, 0.3, "side"),
              (0.7, TOP7 / 2, 0.0, 0.8, TOP7, 1.3),
              (0.17, BAR6, 0.0, 0.07, 0.07, 1.3)],
    "ref": {"start": 14.95, "end": 17.25},
}
COMBOS["barclimb"]["travel"] = [(_k["f"], _k.pop("fwd"), _k.pop("side")) for _k in COMBOS["barclimb"]["keys"]]

# Up the wall to the bar, parkour video 17.25-18.65 s (Gemini's move 8), posed from its frames at 10 a second: from
# standing on the pillar where move 7 left it, a step toward the wall on the left, four steps up and along its face
# (right, left, right, left), turned toward it, then a kick off it, turning back, to a bar sticking out of the wall
# 1.45 over the pillar's top (move 9, the bar swing, starts from this catch).
BAR8 = TOP7 + 1.45
COMBOS["wallbar"] = {
    "keys": [
        _c(0, "standing on the pillar", 0.0, up=TOP7, lean=(5, 0), arms=((10, 15, 15), (10, 15, 15)),
           legs=((8, 3, 12), (10, 3, 14)), planted=["Right", "Left"]),
        _c(9, "left foot forward-left, turning to the wall", 0.15, side=0.08, turn=15, up=TOP7, lean=(10, 0),
           arms=((40, 10, 40), (-25, 5, 40)), legs=((-25, 5, 30), (20, 10, 25)), planted=["Left"]),
        _c(15, "loading over the left foot", 0.3, side=0.12, turn=25, up=TOP7 - 0.05, lean=(12, 0),
           arms=((60, 5, 40), (-20, 15, 40)), legs=((-10, 5, 45), (40, 10, 70)), planted=["Left"]),
        # (the left arm swings inside, along the wall: out toward it, the hand went 0.66 studs into the wall and
        # the body was pushed off the face its feet run on)
        _c(21, "take-off: left leg straight, right knee driving at the wall", 0.45, side=0.15, turn=30,
           up=TOP7, lean=(10, 0), arms=((90, -10, 40), (-30, 3, 30)), legs=((95, -10, 110), (-35, 5, 3))),
        # leaning out from the wall from the first step: the arms clear it and the feet reach it (upright, as the
        # video's first step is, a blocky shoulder stands 2 studs out and the hand ran into the wall)
        _c(27, "flying at the wall", 0.7, side=0.2, turn=32, roll=-12, up=TOP7 + 0.15,
           arms=((70, 10, 40), (40, 0, 40)), legs=((80, -20, 90), (-10, 5, 30))),
        _c(33, "first step on the wall: right foot, leaning out a little", 0.95, side=0.3, turn=30, roll=-22,
           up=TOP7 + 0.25, arms=((60, 10, 40), (-20, 0, 40)), legs=((50, -45, 70), (60, 10, 90)), wall=["Right"]),
        _c(39, "passing: left knee driving", 1.15, side=0.28, turn=30, roll=-20, up=TOP7 + 0.3,
           arms=((30, 15, 40), (60, 0, 40)), legs=((-10, -10, 30), (70, 20, 100))),
        _c(45, "second step: left foot, leaning out, left hand up by the wall", 1.35, side=0.28, turn=28,
           roll=-20, up=TOP7 + 0.35, arms=((20, 30, 40), (150, 15, 20)), legs=((60, -10, 90), (45, 30, 70)),
           wall=["Left"]),
        _c(51, "passing: right knee driving", 1.55, side=0.28, turn=26, roll=-20, up=TOP7 + 0.39,
           arms=((50, 20, 30), (155, 35, 20)), legs=((65, -20, 95), (-10, 10, 30))),
        _c(57, "third step: right foot, left hand high on the wall, right arm at the bar", 1.75, side=0.3,
           turn=22, roll=-20, up=TOP7 + 0.42, arms=((110, 10, 15), (160, 40, 15)), legs=((45, -42, 65), (40, 10, 120)),
           wall=["Right"]),
        _c(63, "gathering", 1.9, side=0.27, turn=15, roll=-18, up=TOP7 + 0.44,
           arms=((125, 8, 12), (140, 30, 20)), legs=((-10, -10, 30), (55, 20, 90))),
        _c(69, "kick-off: last push of the left foot, turning to the bar", 2.05, side=0.2, turn=8, roll=-15,
           up=TOP7 + 0.45, arms=((140, 5, 10), (120, 20, 20)), legs=((60, -10, 80), (-25, 35, 10)), wall=["Left"]),
        _c(75, "flying at the bar, both arms reaching", 2.15, side=0.1, up=TOP7 + 0.48,
           arms=((160, 10, 15), (160, 10, 15)), legs=((20, -5, 50), (-15, 15, 40))),
        _c(81, "catch: hands on the bar, legs trailing back and left", 2.2, side=0.0, up=BAR8 - 0.385 - 0.62,
           lean=(-5, 0), arms=((165, 10, 20), (165, 10, 20)), legs=((-15, 5, 20), (-30, 30, 30)),
           grip=["Right", "Left"]),
        _c(84, "swinging on", 2.22, side=0.0, up=BAR8 - 0.385 - 0.63, lean=(-3, 0),
           arms=((165, 10, 20), (165, 10, 20)), legs=((-10, 5, 15), (-25, 25, 25)), grip=["Right", "Left"]),
    ],
    "hits": [33, 45, 57, 69, 81],
    "lag": {"Head": 1},
    "glide": False,
    "steps": False,
    "ease_map": {"SNAP": "BEZIER", "HIT": "BEZIER", "SLOWIN": "BEZIER"},
    "cam": (1.6, 1.9),
    "r6_side": -1,
    "no_floor": True,
    # the pillar (its top TOP7, from 0.1 behind the start to 0.7 ahead), the wall on the left (its face 0.65 out)
    # and the bar sticking out of it (2.35 ahead, BAR8 high, 1.4 long, 0.06 thick)
    "props": [(0.3, TOP7 / 2, 0.0, 0.8, TOP7, 1.3),
              (1.5, 2.75, 0.8, 5.0, 5.5, 0.3, "side"),
              (2.35, BAR8, -0.05, 0.06, 0.06, 1.4)],
    "ref": {"start": 17.25, "end": 18.65},
}
COMBOS["wallbar"]["travel"] = [(_k["f"], _k.pop("fwd"), _k.pop("side")) for _k in COMBOS["wallbar"]["keys"]]

# The jump down onto a bar, parkour video 21.15-22.65 s (Gemini's move 11), posed from its frames at 10 a second:
# from standing at a ledge's front edge (where the bar swing climbed onto it), a jump up and out over the gap, the
# drop onto a bar sticking out of the wall on the left, 1.3 ahead and 1.0 lower, both feet landing on it in a deep
# squat, balancing, and standing up on it.
LEDGE11 = 1.5                       # the ledge's top (body heights): the drop below it clears the hidden floor
BAR11 = LEDGE11 - 1.0 - 0.035       # the bar's middle: its top 1.0 under the ledge's
COMBOS["bardrop"] = {
    "keys": [
        _c(0, "standing at the ledge's front edge", 0.0, up=LEDGE11, lean=(5, 0),
           arms=((-15, 10, 15), (-15, 10, 15)), legs=((8, 3, 12), (12, 3, 14)), planted=["Right", "Left"]),
        _c(4, "dip: knees bent, arms back", 0.02, up=LEDGE11 - 0.12, lean=(25, 0), chest=(10, 0, 0),
           arms=((-40, 10, 20), (-40, 10, 20)), legs=((40, 5, 70), (42, 5, 70)), planted=["Right", "Left"]),
        _c(10, "push: legs straightening, arms swinging up", 0.08, up=LEDGE11 + 0.02, lean=(15, 0),
           arms=((90, 10, 20), (90, 10, 20)), legs=((10, 4, 18), (12, 4, 20)), planted=["Right", "Left"]),
        _c(16, "off: stretched up, arms high", 0.35, up=LEDGE11 + 0.25, lean=(5, 0),
           arms=((170, 5, 10), (170, 5, 10)), legs=((0, 3, 5), (-5, 3, 5))),
        _c(27, "top of the arc over the gap, knees tucked", 0.75, up=LEDGE11 + 0.33, lean=(10, 0),
           arms=((130, 15, 20), (130, 15, 20)), legs=((85, 5, 110), (85, 5, 110))),
        _c(39, "dropping onto the bar's middle, feet just over it", 1.24, up=BAR11 + 0.035 + 0.0, lean=(10, 0),
           arms=((60, 50, 20), (60, 50, 20)), legs=((55, 5, 75), (55, 5, 75))),
        _c(45, "both feet on the bar, sinking", 1.3, up=BAR11, lean=(20, 0), chest=(10, 0, 0),
           arms=((40, 70, 20), (40, 70, 20)), legs=((75, 5, 110), (75, 5, 110)), planted=["Right", "Left"]),
        _c(57, "deep balance squat, arms out", 1.3, up=BAR11 - 0.15, lean=(30, 0), chest=(15, 0, 0),
           arms=((30, 75, 15), (30, 75, 15)), legs=((85, 6, 125), (85, 6, 125)), planted=["Right", "Left"]),
        _c(75, "standing up on the bar", 1.3, up=BAR11 + 0.035, lean=(5, 0),
           arms=((20, 40, 15), (20, 40, 15)), legs=((15, 4, 20), (15, 4, 20)), planted=["Right", "Left"]),
        _c(87, "standing on the bar, glancing left", 1.3, up=BAR11 + 0.035, lean=(3, 0), head=(0, 25),
           arms=((10, 30, 15), (10, 30, 15)), legs=((8, 2, 10), (8, 2, 10)), planted=["Right", "Left"]),
        _c(90, "standing", 1.3, up=BAR11 + 0.035, lean=(3, 0), head=(0, 25),
           arms=((10, 30, 15), (10, 30, 15)), legs=((8, 2, 10), (8, 2, 10)), planted=["Right", "Left"]),
    ],
    "hits": [16, 45],
    "lag": {"Head": 1, "LeftUpperArm": 1, "LeftLowerArm": 2},
    "glide": False,
    "steps": False,
    "ease_map": {"SNAP": "BEZIER", "HIT": "BEZIER", "SLOWIN": "BEZIER"},
    "cam": (1.4, 1.0),
    "r6_side": -1,
    "views": "side",            # from behind, the ledge it jumps off hid everything under the chest (Gemini)
    "no_floor": True,
    # the ledge (0.55 deep, its front edge 0.2 ahead, 2.1 wide to the wall), the wall on the left (its face 0.8
    # out) and the bar sticking out of it (1.3 ahead, 1.6 long, 0.07 thick)
    "props": [(-0.075, LEDGE11 / 2, -0.25, 0.55, LEDGE11, 2.1),
              (1.0, 1.75, 0.95, 4.0, 3.5, 0.3, "side"),
              (1.3, BAR11, 0.0, 0.07, 0.07, 1.6)],
    "ref": {"start": 21.15, "end": 22.65},
}
COMBOS["bardrop"]["travel"] = [(_k["f"], _k.pop("fwd"), _k.pop("side")) for _k in COMBOS["bardrop"]["keys"]]

# Turning round on the bar and lowering into a hang, parkour video 22.75-25.65 s (Gemini's move 12), posed from its
# frames at 10 a second: from standing on the bar where move 11 left it, a crouch and a quick hop round to face
# back (the feet stand side by side across a thin bar: turned on the spot they would cross), a deep squat, both
# hands onto the bar by the feet, the hips back behind the bar, the right foot off, the left leg swung off out to
# the left, the body lowered under the bar on bent arms, the knees tucked, and the arms straightened to a dead hang.
BAR12 = 1.3                          # the bar's middle (the hang's feet clear the hidden floor)
COMBOS["barturn"] = {
    # R15's arms can't reach a bar by its feet from a squat on it (blocky legs fold no lower than 1.2 studs, the
    # hands fell 2.25 studs short and pulled the body into the bar): the hands take the bar as the hips go back and
    # down behind it, 0.1 s after the video's. Under the bar the body hangs leaning back, hips behind the bar, as
    # the bar swing's does: upright, the head went into the bar.
    "keys": [
        _c(0, "standing on the bar, glancing left", 0.0, up=BAR12 + 0.035, lean=(3, 0), head=(0, 25),
           arms=((10, 30, 15), (10, 30, 15)), legs=((8, 2, 10), (8, 2, 10)), planted=["Right", "Left"]),
        _c(6, "crouching to turn", 0.0, up=BAR12 + 0.035 - 0.08, turn=10, lean=(20, 0), head=(0, 25),
           arms=((25, 45, 25), (25, 45, 25)), legs=((40, 4, 60), (40, 4, 60)), planted=["Right", "Left"]),
        _c(11, "hop round, half way", 0.0, up=BAR12 + 0.035 + 0.04, turn=95, lean=(12, 0),
           arms=((35, 55, 25), (35, 55, 25)), legs=((25, 4, 40), (25, 4, 40))),
        _c(16, "landing facing back, knees bending", 0.0, up=BAR12 + 0.035 - 0.08, turn=180, lean=(25, 0),
           arms=((30, 55, 25), (30, 55, 25)), legs=((45, 4, 70), (45, 4, 70)), planted=["Right", "Left"]),
        _c(24, "deep squat, hands reaching down", 0.0, up=BAR12 + 0.035 - 0.2, turn=180,
           lean=(45, 0), chest=(30, 0, 0), head=(-15, 0), arms=((25, 30, 15), (25, 30, 15)),
           legs=((80, 8, 115), (80, 8, 115)), planted=["Right", "Left"],
           feet_at={"Right": (-0.04, 0.11, BAR12 + 0.09), "Left": (-0.04, -0.11, BAR12 + 0.09)}),
        # R15's arms can't hold a bar its feet stand on (from the squat the hands fell 2 studs short, and with one
        # foot still on it the pose was barely reachable and the body dropped a stud in a frame): both feet slide
        # back off the bar, led round its edge (the ankles' places, body heights, facing back: behind is fwd
        # growing), the body drops behind it and the hands catch it
        _c(28, "feet sliding back off the bar, hands reaching down", 0.08, up=1.5 - 0.385, turn=180,
           lean=(35, 0), chest=(25, 0, 0), head=(-10, 0), arms=((35, 25, 15), (35, 25, 15)),
           legs=((60, 8, 100), (60, 8, 100)),
           feet_at={"Right": (0.05, 0.11, BAR12 + 0.14), "Left": (0.05, -0.11, BAR12 + 0.14)}),
        _c(32, "feet behind the bar", 0.2, up=1.45 - 0.385, turn=180, lean=(25, 0), chest=(15, 0, 0),
           arms=((40, 25, 20), (40, 25, 20)), legs=((20, 6, 100), (20, 6, 100)),
           feet_at={"Right": (0.3, 0.11, BAR12 + 0.12), "Left": (0.3, -0.11, BAR12 + 0.12)}),
        _c(36, "dropping behind the bar, hands catching it", 0.22, up=BAR12 - 0.05 - 0.385, turn=180,
           lean=(15, 0), chest=(8, 0, 0), arms=((50, 25, 25), (50, 25, 25)), legs=((5, 5, 30), (5, 5, 30)),
           feet_at={"Right": (0.32, 0.11, BAR12 - 0.3), "Left": (0.32, -0.11, BAR12 - 0.3)},
           grip=["Right", "Left"]),
        _c(42, "hanging behind the bar", 0.25, up=BAR12 - 0.18 - 0.385, turn=180, lean=(12, 0),
           chest=(6, 0, 0), arms=((65, 25, 30), (65, 25, 30)), legs=((0, 5, 15), (0, 5, 15)),
           grip=["Right", "Left"]),
        _c(51, "lowering on bent arms", 0.26, up=BAR12 - 0.26 - 0.385, turn=180, lean=(8, 0),
           arms=((80, 28, 60), (80, 28, 60)), legs=((0, 5, 10), (5, 8, 12)), grip=["Right", "Left"]),
        _c(63, "chest down to the bar", 0.26, up=BAR12 - 0.385 - 0.34,
           turn=180, lean=(5, 0), arms=((90, 30, 100), (90, 30, 100)), legs=((0, 5, 10), (10, 10, 15)),
           grip=["Right", "Left"]),
        _c(75, "lowering", 0.26, up=BAR12 - 0.385 - 0.4, turn=180, lean=(0, 0),
           arms=((95, 30, 105), (95, 30, 105)), legs=((0, 5, 10), (15, 15, 15)), grip=["Right", "Left"]),
        _c(87, "left leg coming down", 0.25, up=BAR12 - 0.385 - 0.45, turn=180, lean=(-3, 0), chest=(-3, 0, 0),
           arms=((105, 28, 100), (105, 28, 100)), legs=((0, 5, 10), (20, 45, 15)), grip=["Right", "Left"]),
        # under the bar the hang is the bar swing's: the hips just ahead of the bar (facing back: fwd below 0),
        # the body leaning back 30 under arms angled forward, the head behind the bar
        _c(99, "both legs below the bar", 0.2, up=BAR12 - 0.385 - 0.5, turn=180, lean=(-5, 0), chest=(-5, 0, 0),
           arms=((115, 25, 85), (115, 25, 85)), legs=((0, 5, 10), (0, 12, 10)), grip=["Right", "Left"]),
        _c(111, "shoulders under the bar", 0.1, up=BAR12 - 0.385 - 0.55, turn=180, lean=(-10, 0), chest=(-10, 0, 0),
           arms=((130, 22, 65), (130, 22, 65)), legs=((20, 5, 30), (20, 5, 30)), grip=["Right", "Left"]),
        _c(123, "knees tucking forward under the bar", 0.0, up=BAR12 - 0.385 - 0.58, turn=180, lean=(-18, 0), chest=(-18, 0, 0),
           arms=((140, 18, 45), (140, 18, 45)), legs=((70, 5, 90), (70, 5, 90)), grip=["Right", "Left"]),
        _c(135, "knees tucked", -0.08, up=BAR12 - 0.385 - 0.6, turn=180, lean=(-24, 0), chest=(-24, 0, 0),
           arms=((145, 14, 30), (145, 14, 30)), legs=((75, 5, 95), (75, 5, 95)), grip=["Right", "Left"]),
        _c(147, "arms straight, legs lowering", -0.14, up=BAR12 - 0.385 - 0.6, turn=180, lean=(-28, 0), chest=(-28, 0, 0),
           arms=((150, 10, 22), (150, 10, 22)), legs=((30, 4, 40), (30, 4, 40)), grip=["Right", "Left"]),
        _c(159, "dead hang", -0.17, up=BAR12 - 0.385 - 0.6, turn=180, lean=(-30, 0), chest=(-30, 0, 0),
           arms=((150, 10, 20), (150, 10, 20)), legs=((10, 3, 8), (10, 3, 8)), grip=["Right", "Left"]),
        _c(174, "dead hang, still", -0.17, up=BAR12 - 0.385 - 0.6, turn=180, lean=(-30, 0), chest=(-30, 0, 0),
           arms=((150, 10, 20), (150, 10, 20)), legs=((10, 3, 8), (10, 3, 8)), grip=["Right", "Left"]),
    ],
    "hits": [16, 36],
    "lag": {"Head": 1},
    "glide": False,
    "steps": False,
    "ease_map": {"SNAP": "BEZIER", "HIT": "BEZIER", "SLOWIN": "BEZIER"},
    "cam": (1.4, 0.8),
    "r6_side": -1,
    "views": "side",            # from behind, the ledge it came from hid nearly all of it (Gemini)
    "no_floor": True,
    # the bar under the feet (sticking out of the wall on the left, its face 0.8 out), the wall, and the ledge the
    # jump came from (its front edge 1.1 behind, its top 1.0 over the bar's)
    "props": [(0.0, BAR12, 0.0, 0.07, 0.07, 1.6),
              (0.0, 1.75, 0.95, 4.0, 3.5, 0.3, "side"),
              (-1.375, (BAR12 + 0.035 + 1.0) / 2, -0.25, 0.55, BAR12 + 0.035 + 1.0, 2.1)],
    "ref": {"start": 22.75, "end": 25.65},
}
COMBOS["barturn"]["travel"] = [(_k["f"], _k.pop("fwd"), _k.pop("side")) for _k in COMBOS["barturn"]["keys"]]

# The drop from the bar onto a beam, parkour video 25.75-27.85 s (Gemini's move 13), posed from its frames at 10 a
# second: from the dead hang where move 12 left it (here facing forward), the hands let go, a fall of nearly two
# body heights with the arms flung wide and the knees tucking, the right foot catching the beam's top with its knee
# high and the left leg hanging in front of its face, the hands steadying on the top, a push up on the right foot,
# the left foot stepping up, standing on the beam.
BAR13 = 3.0                         # the bar's middle
BT13 = BAR13 - 2.45                 # the beam's top, 2.45 under the bar
COMBOS["beamdrop"] = {
    "keys": [
        _c(0, "dead hang", 0.17, up=BAR13 - 0.385 - 0.6, lean=(-30, 0), chest=(-30, 0, 0),
           arms=((150, 10, 20), (150, 10, 20)), legs=((10, 3, 8), (10, 3, 8)), grip=["Right", "Left"]),
        _c(4, "right knee bending behind", 0.17, up=BAR13 - 0.385 - 0.6, lean=(-28, 0), chest=(-28, 0, 0),
           arms=((150, 10, 20), (150, 10, 20)), legs=((-10, 4, 40), (5, 3, 5)), grip=["Right", "Left"]),
        _c(9, "let go, arms still up", 0.16, up=BAR13 - 0.385 - 0.62, lean=(-20, 0), chest=(-20, 0, 0),
           arms=((160, 10, 20), (160, 10, 20)), legs=((-10, 4, 40), (5, 3, 5))),
        _c(21, "falling, arms down to the shoulders", 0.12, up=BAR13 - 0.385 - 0.85, lean=(-5, 0),
           chest=(-5, 0, 0), arms=((90, 40, 20), (90, 40, 20)), legs=((-10, 5, 50), (5, 3, 5))),
        _c(33, "arms flung wide, right knee coming up", 0.06, up=BAR13 - 0.385 - 1.2,
           arms=((100, 80, 15), (100, 80, 15)), legs=((50, 5, 80), (5, 3, 10))),
        _c(45, "knees tucking", 0.0, up=BAR13 - 0.385 - 1.65, arms=((110, 70, 20), (110, 70, 20)),
           legs=((70, 5, 100), (60, 5, 90))),
        _c(57, "at the beam: right knee up to its top, left leg down its face", -0.03, up=BT13 + 0.3 - 0.385,
           lean=(10, 0), chest=(5, 0, 0), arms=((100, 60, 20), (100, 60, 20)),
           legs=((100, 5, 115), (10, 5, 20))),
        _c(66, "right foot on the beam's top, knee high, left leg hanging", -0.05, up=BT13 + 0.02 - 0.385,
           lean=(30, 0), chest=(25, 0, 0), arms=((60, 20, 20), (60, 20, 20)),
           legs=((105, 5, 120), (5, 5, 15)), planted=["Right"]),
        # (the hands touch the top to steady, as the video's do, not held on it: held, they wanted the body lower
        # than the legs on the beam allowed, and the correction rounds swung it 5 studs back and forth)
        _c(75, "hands steadying on the top", -0.04, up=BT13 + 0.04 - 0.385, lean=(35, 0), chest=(30, 0, 0),
           head=(-10, 0), arms=((50, 15, 20), (40, 20, 20)), legs=((105, 5, 118), (5, 5, 15)),
           planted=["Right"]),
        _c(87, "steady", -0.02, up=BT13 + 0.07 - 0.385, lean=(35, 0), chest=(30, 0, 0), head=(-10, 0),
           arms=((50, 15, 20), (40, 20, 20)), legs=((100, 5, 112), (10, 5, 20)),
           planted=["Right"]),
        _c(97, "pushing up on the right foot, hands lifting, left leg swinging up", 0.05, up=BT13 + 0.2 - 0.385,
           lean=(30, 0), chest=(20, 0, 0), arms=((50, 30, 25), (50, 30, 25)), legs=((70, 5, 80), (60, 10, 90)),
           planted=["Right"]),
        _c(108, "left foot onto the beam", 0.12, up=BT13 + 0.3 - 0.385, lean=(15, 0), chest=(10, 0, 0),
           arms=((35, 40, 20), (35, 40, 20)), legs=((30, 5, 45), (40, 5, 60)), planted=["Right", "Left"]),
        _c(120, "standing on the beam, arms a little out", 0.18, up=BT13, lean=(5, 0),
           arms=((15, 40, 15), (15, 40, 15)), legs=((10, 3, 15), (10, 3, 15)), planted=["Right", "Left"]),
        _c(126, "standing", 0.18, up=BT13, lean=(5, 0),
           arms=((15, 40, 15), (15, 40, 15)), legs=((10, 3, 15), (10, 3, 15)), planted=["Right", "Left"]),
    ],
    "hits": [9, 66],
    "lag": {"Head": 1},
    "glide": False,
    "steps": False,
    "ease_map": {"SNAP": "BEZIER", "HIT": "BEZIER", "SLOWIN": "BEZIER"},
    "cam": (1.5, 1.2),
    "no_floor": True,
    # the bar (BAR13 high, over the start), the beam below (its near face 0.05 ahead, 0.3 deep and tall, 2.1 long
    # out of the wall on the right, its top BT13) and that wall (its face 1.05 out)
    "props": [(0.0, BAR13, 0.0, 0.07, 0.07, 1.6),
              (0.2, BT13 - 0.15, 0.0, 0.3, 0.3, 2.1),
              (0.5, 1.75, -1.2, 3.0, 3.5, 0.3, "side")],
    "ref": {"start": 25.75, "end": 27.85},
}
COMBOS["beamdrop"]["travel"] = [(_k["f"], _k.pop("fwd"), _k.pop("side")) for _k in COMBOS["beamdrop"]["keys"]]
# combos.py starts every move's travel at 0: the bar, beam and wall move back with it by where the first key stands
_f0 = COMBOS["beamdrop"]["travel"][0][1]
COMBOS["beamdrop"]["travel"] = [(_f, _x - _f0, _s) for _f, _x, _s in COMBOS["beamdrop"]["travel"]]
COMBOS["beamdrop"]["props"] = [(_p[0] - _f0,) + tuple(_p[1:]) for _p in COMBOS["beamdrop"]["props"]]

# The stride jumps across the beams, parkour video 28.75-32.45 s (Gemini's move 15), posed from its frames at 10 a
# second: from a squat on the first beam, six one-foot jumps of 1.4 body heights, each 0.6 s (take-off 0.2 s after
# the landing, top of the arc 0.2 s later, landing 0.2 s after that), alternating feet, arms wide over each gap.
BT15 = 0.8                          # the beams' tops
_S15 = 1.4                          # beam to beam
def _stride15(k):
    """Keys of the k-th stride (0-5): take-off from beam k, top over the gap, landing on beam k+1 (the take-off foot
    alternates: right first)."""
    t0 = 15 + 36 * k                       # take-off
    off, on = ("Right", "Left") if k % 2 == 0 else ("Left", "Right")
    lead = (lambda a, b: (a, b)) if off == "Right" else (lambda a, b: (b, a))   # (off leg, on leg) as (right, left)
    x = _S15 * k
    return [
        _c(t0, f"take-off {k + 1}: {off.lower()} leg pushing, {on.lower()} knee driving", x + 0.2, lean=(12, 0),
           up=BT15 - 0.02, arms=((35, 45, 30), (35, 45, 30)), legs=lead((-35, 4, 5), (70, 4, 90)), planted=[off]),
        _c(t0 + 12, f"over gap {k + 1}: split, arms wide", x + 0.7, up=BT15 + 0.35, lean=(8, 0),
           arms=((30, 75, 20), (30, 75, 20)), legs=lead((-40, 4, 20), (55, 4, 25))),
        _c(t0 + 24, f"landing on beam {k + 3}: {on.lower()} foot down, the other trailing", x + _S15 - 0.23,
           up=BT15, lean=(10, 0), arms=((15, 25, 30), (15, 25, 30)), legs=lead((-30, 5, 60), (35, 4, 25)),
           planted=[on]),
    ]
COMBOS["beamstrides"] = {
    "keys": [
        _c(0, "deep squat on the first beam", 0.0, up=BT15 - 0.15, lean=(30, 0), chest=(15, 0, 0),
           arms=((30, 30, 30), (30, 30, 30)), legs=((70, 8, 100), (70, 8, 100)), planted=["Right", "Left"]),
        _c(3, "squat", 0.0, up=BT15 - 0.15, lean=(30, 0), chest=(15, 0, 0),
           arms=((30, 30, 30), (30, 30, 30)), legs=((70, 8, 100), (70, 8, 100)), planted=["Right", "Left"]),
        _c(9, "rising onto the right foot, left knee coming up", 0.1, up=BT15 - 0.05, lean=(18, 0),
           arms=((20, 40, 30), (20, 40, 30)), legs=((10, 4, 25), (45, 4, 70)), planted=["Right"]),
    ] + [key for k in range(6) for key in _stride15(k)] + [
        _c(225, "on the last beam", _S15 * 6 - 0.15, up=BT15, lean=(8, 0), arms=((15, 25, 30), (15, 25, 30)),
           legs=((25, 4, 25), (-25, 5, 55)), planted=["Right"]),
    ],
    "hits": [],
    "lag": {"Head": 1, "LeftUpperArm": 1, "LeftLowerArm": 2},
    "glide": False,
    "steps": False,
    "ease_map": {"SNAP": "BEZIER", "HIT": "BEZIER", "SLOWIN": "BEZIER"},
    "cam": (1.2, 0.6),
    "no_floor": True,
    # seven beams, 0.3 deep and tall, 2.1 wide, 1.4 apart, their tops BT15
    "props": [(_S15 * i, BT15 - 0.15, 0.0, 0.3, 0.3, 2.1) for i in range(7)],
    "ref": {"start": 28.75, "end": 32.5},
}
COMBOS["beamstrides"]["travel"] = [(_k["f"], _k.pop("fwd"), _k.pop("side")) for _k in COMBOS["beamstrides"]["keys"]]

# The jump to the end wall and the climb onto it, parkour video 32.35-34.85 s (Gemini's move 16), posed from its
# frames at 10 a second, its climb built on move 7's (each knee up out to its side, the hands letting go as the feet
# come up): from the right foot on the last beam, a jump over a 1.0 gap to the wall's top edge 0.95 higher, the right
# hand first, both hanging with the knees tucked over a rail on the face, a pull with the left foot on the rail, a
# press, the feet up onto the top, a crouch, standing.
BT16 = 0.8                          # the last beam's top
TOP16 = BT16 + 0.95                 # the end wall's top
COMBOS["endclimb"] = {
    "keys": [
        _c(0, "right foot on the last beam, left leg bent behind", -0.15, up=BT16, lean=(8, 0),
           arms=((15, 25, 30), (15, 25, 30)), legs=((25, 4, 25), (-25, 5, 55)), planted=["Right"]),
        _c(3, "dip", -0.1, up=BT16 - 0.04, lean=(12, 0), arms=((0, 25, 40), (0, 25, 40)),
           legs=((20, 4, 35), (-20, 5, 60)), planted=["Right"]),
        _c(9, "take-off: right leg pushing, left knee up, arms reaching", 0.1, up=BT16 + 0.03, lean=(10, 0),
           arms=((110, 20, 60), (100, 20, 60)), legs=((-30, 4, 5), (80, 4, 100)), planted=["Right"]),
        _c(15, "rising at the wall, arms up", 0.45, up=BT16 + 0.3, lean=(5, 0),
           arms=((160, 15, 30), (150, 15, 30)), legs=((-20, 4, 20), (80, 5, 100))),
        _c(27, "right hand on the top edge, knees tucked over the rail", 0.85, up=TOP16 - 0.385 - 0.6,
           lean=(-5, 0), arms=((165, 10, 20), (160, 10, 20)), legs=((75, 5, 100), (75, 5, 100)), grip=["Right"]),
        _c(33, "left hand on it too", 0.85, up=TOP16 - 0.385 - 0.6, lean=(-5, 0),
           arms=((165, 10, 20), (165, 10, 20)), legs=((75, 5, 100), (75, 5, 100)), grip=["Right", "Left"]),
        _c(51, "hanging, knees tucked over the rail", 0.85, up=TOP16 - 0.385 - 0.62, lean=(-5, 0),
           arms=((165, 10, 20), (165, 10, 20)), legs=((72, 5, 98), (72, 5, 98)), grip=["Right", "Left"]),
        _c(63, "pulling up, left foot on the rail, right knee high", 0.88, up=TOP16 - 0.385 - 0.45, lean=(10, 0),
           chest=(10, 0, 0), arms=((140, 25, 80), (140, 25, 80)), legs=((95, 10, 115), (110, 15, 120)),
           grip=["Right", "Left"], planted=["Left"]),
        _c(75, "chest at the edge, left leg straightening", 0.92, up=TOP16 - 0.385 - 0.29, lean=(20, 0),
           chest=(20, 0, 0), arms=((110, 35, 110), (110, 35, 110)), legs=((60, 10, 90), (45, 10, 45)),
           grip=["Right", "Left"], planted=["Left"]),
        _c(81, "hands over the edge onto the top", 0.95, up=TOP16 - 0.385 - 0.16, lean=(25, 0), chest=(30, 0, 0),
           arms=((60, 30, 60), (60, 30, 60)), legs=((10, 5, 20), (-10, 5, 25))),
        _c(87, "pressed out: palms on the top, hips at the edge, legs down the face", 0.97,
           up=TOP16 - 0.385 - 0.06, lean=(30, 0), chest=(30, 0, 0), arms=((30, 15, 15), (30, 15, 15)),
           legs=((-15, 4, 10), (-18, 4, 10)), grip=["Right", "Left"]),
        _c(93, "left knee coming up out to the left", 0.99, up=TOP16 - 0.385 + 0.08, lean=(45, 0),
           chest=(40, 0, 0), head=(-15, 0), arms=((35, 15, 20), (35, 15, 20)), legs=((-18, 4, 10), (45, 50, 115)),
           grip=["Right", "Left"]),
        _c(99, "left foot up over the edge, hands lifting", 1.01, up=TOP16 - 0.385 + 0.28, lean=(60, 0),
           chest=(50, 0, 0), head=(-20, 0), arms=((45, 20, 25), (45, 20, 25)), legs=((-20, 4, 15), (95, 35, 120))),
        _c(111, "right knee coming up out to the right", 1.07, up=TOP16 - 0.385 + 0.3, lean=(58, 0),
           chest=(45, 0, 0), head=(-15, 0), arms=((50, 25, 35), (50, 25, 35)), legs=((75, 40, 120), (85, 25, 110))),
        _c(123, "both feet on the top, crouched", 1.13, up=TOP16 - 0.385 + 0.2, lean=(55, 0), chest=(40, 0, 0),
           head=(-15, 0), arms=((50, 28, 40), (50, 28, 40)), legs=((80, 10, 102), (82, 10, 104)),
           planted=["Right", "Left"]),
        _c(135, "rising, hands off", 1.16, up=TOP16 - 0.385 + 0.25, lean=(35, 0), chest=(25, 0, 0),
           arms=((40, 30, 40), (40, 30, 40)), legs=((65, 10, 85), (65, 10, 85)), planted=["Right", "Left"]),
        _c(147, "standing on the top", 1.19, up=TOP16, lean=(5, 0), arms=((10, 15, 15), (10, 15, 15)),
           legs=((8, 3, 12), (10, 3, 14)), planted=["Right", "Left"]),
        _c(150, "standing", 1.19, up=TOP16, lean=(5, 0), arms=((10, 15, 15), (10, 15, 15)),
           legs=((8, 3, 12), (10, 3, 14)), planted=["Right", "Left"]),
    ],
    "hits": [27, 87, 123],
    "lag": {"Head": 1},
    "glide": False,
    "steps": False,
    "ease_map": {"SNAP": "BEZIER", "HIT": "BEZIER", "SLOWIN": "BEZIER"},
    "cam": (1.4, 0.8),
    "r6_side": -1,              # R6 on its own course from behind: from the front the end wall hid the climb (Gemini)
    "no_floor": True,
    # the last beam (under the start), the end wall (its face 1.15 ahead, its top TOP16, 1.85 deep) and the rail on
    # its face (0.65 under the top, 0.035 off it)
    "props": [(0.0, BT16 - 0.15, 0.0, 0.3, 0.3, 2.1),
              (2.075, TOP16 / 2, 0.0, 1.85, TOP16, 2.4),
              (1.08, TOP16 - 0.65, 0.0, 0.07, 0.07, 2.4)],
    "ref": {"start": 32.35, "end": 34.85},
}
COMBOS["endclimb"]["travel"] = [(_k["f"], _k.pop("fwd"), _k.pop("side")) for _k in COMBOS["endclimb"]["keys"]]
_f0 = COMBOS["endclimb"]["travel"][0][1]
COMBOS["endclimb"]["travel"] = [(_f, _x - _f0, _s) for _f, _x, _s in COMBOS["endclimb"]["travel"]]
COMBOS["endclimb"]["props"] = [(_p[0] - _f0,) + tuple(_p[1:]) for _p in COMBOS["endclimb"]["props"]]
