"""How far the blade goes into its own body, frame by frame, on a saved weapon take (R15, R6 and Manny).
Run on the take's "... - with <weapon>.blend" (main session, Dec 2; owner: "make sure he isnt stabbing himself").
It tests the same points weapon_apply's clearance pass turns the weapon by (the blade's line from 0.3 of its reach to
its end, here 24 points), against the same body: R15 and R6 parts as their own boxes moved by their bones (no pad),
Manny as capsules between joints. The left forearm and hand (Manny: left upper arm) are skipped while the left hand is
on the weapon, as in the pass. Reports, per figure: frames inside, the deepest (in % of the body's height), the worst
frames. Changes nothing.
  blender -b <take.blend> -P stab_check.py -- [--grip-at x,y,z] [--json out.json]
"""
import bpy, sys, json
import numpy as np
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
_g = [float(v) for v in argv[argv.index("--grip-at") + 1].split(",")] if "--grip-at" in argv else [0.0, 0.0, 0.0]
GRIP_AT = Vector((-_g[0], _g[2], _g[1]))
FWD = Vector((0, -1, 0))
s = bpy.context.scene
vl = bpy.context.view_layer
O = bpy.data.objects


def deform(arm, bone):
    pb = arm.pose.bones[bone]
    return arm.matrix_world @ pb.matrix @ pb.bone.matrix_local.inverted() @ arm.matrix_world.inverted()


def wmat(arm, bone):
    return arm.matrix_world @ arm.pose.bones[bone].matrix


def boxes(prefix, arm, skip):
    out = []
    for o in O:
        if o.type != "MESH" or not o.name.startswith(prefix) or "Weapon" in o.name or o.name in skip:
            continue
        bone = next((g.name for g in o.vertex_groups if g.name in arm.pose.bones), o.name[len(prefix):])
        if bone not in arm.pose.bones:
            continue
        pts = [o.matrix_world @ v.co for v in o.data.vertices]
        out.append((bone, Vector([min(p[i] for p in pts) for i in range(3)]),
                    Vector([max(p[i] for p in pts) for i in range(3)])))
    return out


def box_depth(arm, parts, pts):
    worst, part = -1e9, None
    for bone, lo, hi in parts:
        Dinv = deform(arm, bone).inverted()
        for p in pts:
            q = Dinv @ p
            d = min(q.x - lo.x, hi.x - q.x, q.y - lo.y, hi.y - q.y, q.z - lo.z, hi.z - q.z)  # >0 inside
            if d > worst:
                worst, part = d, bone
    return worst, part


CAPS = [("pelvis", "spine_03", .15), ("spine_03", "neck_01", .16), ("neck_01", "head", .07), ("head", "head", .12),
        ("thigh_l", "calf_l", .09), ("calf_l", "foot_l", .065), ("thigh_r", "calf_r", .09), ("calf_r", "foot_r", .065),
        ("upperarm_l", "lowerarm_l", .06), ("upperarm_r", "lowerarm_r", .06)]


def cap_depth(man, pts, skip_left):
    worst, part = -1e9, None
    for a, b, r in CAPS:
        if skip_left and a == "upperarm_l":
            continue
        A, B = wmat(man, a).translation, wmat(man, b).translation
        AB = B - A
        L2 = max(AB.length_squared, 1e-9)
        for p in pts:
            t = max(0.0, min(1.0, (p - A).dot(AB) / L2))
            d = r - (p - (A + AB * t)).length
            if d > worst:
                worst, part = d, a
    return worst, part


def blade(w, reach):
    g = w.matrix_world @ GRIP_AT
    d = (w.matrix_world.to_3x3() @ FWD).normalized()
    return g, d, [g + d * (reach * k) for k in np.linspace(0.3, 1.0, 24)]


def reach_of(w):
    s.frame_set(s.frame_start)
    g = w.matrix_world @ GRIP_AT
    d = (w.matrix_world.to_3x3() @ FWD).normalized()
    return max(((w.matrix_world @ v.co) - g).dot(d) for v in w.data.vertices)


def height(prefix):
    zs = [(o.matrix_world @ v.co).z for o in O if o.type == "MESH" and o.name.startswith(prefix)
          and "Weapon" not in o.name for v in o.data.vertices]
    return max(zs) - min(zs)


def seg_dist(p, a, b):
    ab = b - a
    t = max(0.0, min(1.0, (p - a).dot(ab) / max(ab.length_squared, 1e-9)))
    return (p - (a + ab * t)).length


def rest_centre(name):
    o = O[name]
    pts = [o.matrix_world @ v.co for v in o.data.vertices]
    return (Vector([min(p[i] for p in pts) for i in range(3)]) + Vector([max(p[i] for p in pts) for i in range(3)])) / 2


# each figure's left fist, where weapon_apply puts it on the weapon
figs = []
if "R15" in O and "R15_Weapon" in O:
    R15 = O["R15"]
    allp = boxes("R15_", R15, {"R15_RightHand", "R15_RightLowerArm"})
    c15 = rest_centre("R15_LeftHand")
    figs.append(("R15", R15, O["R15_Weapon"], lambda A=R15, c=c15: deform(A, "LeftHand") @ c, height("R15_"),
                 allp, [x for x in allp if x[0] not in ("LeftHand", "LeftLowerArm")]))
if "R6" in O and "R6_Weapon" in O:
    R6 = O["R6"]
    allp = boxes("R6_", R6, {"R6_BlockRightArm"})
    c6 = rest_centre("R6_BlockLeftArm") + Vector((0, 0, -0.75))
    figs.append(("R6", R6, O["R6_Weapon"], lambda A=R6, c=c6: deform(A, "Left Arm") @ c, height("R6_"),
                 allp, [x for x in allp if x[0] != "Left Arm"]))
if "Manny" in O and "Manny_Weapon" in O:
    M = O["Manny"]
    figs.append(("Manny", M, O["Manny_Weapon"], lambda A=M: 0.35 * wmat(A, "hand_l").translation
                 + 0.65 * wmat(A, "middle_01_l").translation, height("Manny_"), None, None))

out = {}
for name, arm, w, left, H, parts, parts_two in figs:
    reach = reach_of(w)
    rows, hidden = [], 0
    for f in range(s.frame_start, s.frame_end + 1):
        s.frame_set(f)
        if w.matrix_world.to_3x3().determinant() < 1e-6:  # put away (a reload's hand-off: a copy rides the other hand)
            hidden += 1
            continue
        g, d, pts = blade(w, reach)
        # the other fist on the weapon: on a hilt near the grip, on a rifle's handguard up to 0.7 of the way out
        two = seg_dist(left(), g - d * 0.25 * reach, g + d * 0.7 * reach) < 0.12 * H
        if parts is None:
            dep, part = cap_depth(arm, pts, two)
        else:
            dep, part = box_depth(arm, parts_two if two else parts, pts)
        rows.append((f, dep / H * 100.0, part))
    inside = [r for r in rows if r[1] > 0]
    worst = sorted(inside, key=lambda r: -r[1])[:6]
    near = [r for r in rows if r[1] > -1.0]  # within 1% of the body's height of touching
    runs = []
    for r in inside:
        if runs and r[0] - runs[-1][1] <= 1:
            runs[-1][1] = r[0]
        else:
            runs.append([r[0], r[0]])
    out[name] = dict(frames=len(rows), put_away=hidden, inside=len(inside),
                     deepest_pct=round(max([r[1] for r in rows]), 2), within_1pct=len(near),
                     worst=[[r[0], round(r[1], 2), r[2]] for r in worst], inside_runs=runs)
    print(f"STAB {name}: {len(inside)} of {len(rows)} frames inside ({hidden} put away), deepest "
          f"{out[name]['deepest_pct']}% of the body's height, {len(near)} within 1%; worst {out[name]['worst']}; "
          f"runs {runs[:8]}", flush=True)
if "--json" in argv:
    json.dump(out, open(argv[argv.index("--json") + 1], "w"), indent=1)
