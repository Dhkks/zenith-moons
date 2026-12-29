"""Key one combo from poses.py on the plain R15 rig (plain-rigs.blend), derive R6 from it, bake both for Roblox,
and render previews.

    blender -b --factory-startup art/motion/2026-12-01-parkour/plain-rigs.blend -P tools/motion/combos/combos.py -- <combo> <out dir> [--render]

Writes <out dir>/<combo>.blend (R15 keyed at the key poses, Bezier and snap easings; R6 keyed every frame from
it), <combo>.json (every frame of both rigs for Roblox, see bake()), and with --render the frames of two views
(game: three-quarter front, side) under <out dir>/frames/<combo>/.

Poses are written the Roblox way: each joint is the rotation of its part against its parent part, in degrees,
on Roblox's axes (X right, Y up, Z back; the body faces -Z), applied roll Z first, then pitch X, then yaw Y,
all about the parent's axes. At rest every part lines up with HumanoidRootPart, as on Roblox's R15 and R6.
So an arm: x +90 points it forward, z +90 (right arm) or -90 (left) out to the side, then y turns it about
the vertical. Torso and head: x + leans back, z + leans to the body's left, y + turns to the body's left.
A knee bends with x negative, an elbow with x positive. "root" moves LowerTorso, in body heights.
"""
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Quaternion, Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import obb  # noqa: E402
import poses  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:]
NAME, OUTDIR = argv[0], Path(argv[1])
RENDER = "--render" in argv
DEBUG = "--debug" in argv
COMBO = poses.get(NAME)
print("KEYS", len(COMBO["keys"]), "hits", COMBO.get("hits"))
# the previews show R6 standing beside R15: each obstacle is widened toward it, so R6 meets the same bar, box or
# ledge (sized for R15, they ended short of R6, whose hands then hung past the bar's end, Gemini, Dec 1)
# A move with a wall on the left ("r6_side": -1) shows R6 on R15's right instead, or it would stand inside the wall.
# A wall along the path (a prop's 7th item "side") is not widened.
# There R6 stands two offsets off, so its own copy of the side wall fits between the two bodies.
if COMBO.get("r6_side", 1) < 0 and "R6" in bpy.data.objects:
    _r6 = bpy.data.objects["R6"]
    _dx = 3 * Vector(_r6.get("offset", (0, 0, 0))).x
    _r6.location.x -= _dx
    # its meshes too: they aren't parented to it, and an armature moved away from its meshes turns them round a
    # pivot that far off (R6's arm swung 17 studs in a frame, Dec 1)
    for _o in bpy.data.objects:
        if _o.type == "MESH" and any(m.type == "ARMATURE" and m.object == _r6 for m in _o.modifiers):
            _o.location.x -= _dx
R6_SHIFT = (Vector(bpy.data.objects["R6"].get("offset", (0, 0, 0))) + bpy.data.objects["R6"].location
            if "R6" in bpy.data.objects else Vector())
# With a wall beside the path, R6 runs its own copy of the whole course instead (a widened block ran through R6's
# copy of the wall, Dec 1): the copies are for the views only, not Props, as the checks set R6 in R15's place.
COPY6 = COMBO.get("r6_side", 1) < 0 and bool(R6_SHIFT.x)
for i, (pf, pu, ps, pl, ph, pw, *kind) in enumerate(COMBO.get("props", [])):   # obstacles, in body heights
    widen = 0.0 if "side" in kind or COPY6 else R6_SHIFT.x
    bpy.ops.mesh.primitive_cube_add(size=1, location=(ps * 5.2 + widen / 2, -pf * 5.2, pu * 5.2))
    bpy.context.object.scale = (pw * 5.2 + abs(widen), pl * 5.2, ph * 5.2)
    bpy.context.object.name = f"Prop{i}"
    bpy.context.object["kind"] = "side" if "side" in kind else ""
    _mat = None
    if "side" in kind:                     # a wall beside the path, darker, so it reads against the one ahead
        _mat = bpy.data.materials.get("SideWall") or bpy.data.materials.new("SideWall")
        _mat.diffuse_color = (0.33, 0.35, 0.40, 1)
        bpy.context.object.data.materials.append(_mat)
    if COPY6:
        bpy.ops.mesh.primitive_cube_add(size=1, location=(ps * 5.2 + R6_SHIFT.x, -pf * 5.2, pu * 5.2))
        bpy.context.object.scale = (pw * 5.2, pl * 5.2, ph * 5.2)
        bpy.context.object.name = f"R6_prop{i}"
        if _mat:
            bpy.context.object.data.materials.append(_mat)
OUTDIR.mkdir(parents=True, exist_ok=True)

M = Matrix(((-1, 0, 0), (0, 0, 1), (0, 1, 0)))  # Roblox axes to Blender's for this body (its own inverse)
PARENT = {
    "LowerTorso": None, "UpperTorso": "LowerTorso", "Head": "UpperTorso",
    "LeftUpperArm": "UpperTorso", "LeftLowerArm": "LeftUpperArm", "LeftHand": "LeftLowerArm",
    "RightUpperArm": "UpperTorso", "RightLowerArm": "RightUpperArm", "RightHand": "RightLowerArm",
    "LeftUpperLeg": "LowerTorso", "LeftLowerLeg": "LeftUpperLeg", "LeftFoot": "LeftLowerLeg",
    "RightUpperLeg": "LowerTorso", "RightLowerLeg": "RightUpperLeg", "RightFoot": "RightLowerLeg",
}
ORDER = list(PARENT)
EASE = {  # how the move from a key to the next one goes
    "BEZIER": ("BEZIER", "AUTO"), "SNAP": ("EXPO", "EASE_OUT"), "SMOOTH": ("SINE", "EASE_IN_OUT"),
    "HIT": ("BACK", "EASE_OUT"), "HOLD": ("BEZIER", "AUTO"), "SLOWIN": ("QUAD", "EASE_IN"),  # a hold: two equal keys
}


def local(e):
    x, y, z = e
    return (Matrix.Rotation(math.radians(y), 3, "Y") @ Matrix.Rotation(math.radians(x), 3, "X")
            @ Matrix.Rotation(math.radians(z), 3, "Z"))


def world(pose):
    """Each part's rotation against HumanoidRootPart. pose["frame"] gives parts against the body's own frame
    (the facing, turned by pose["rootrot"] for spins and flips) instead of against their parent part."""
    rr = local(pose.get("rootrot", (0, 0, 0)))
    frame = pose.get("frame", {})
    w = {}
    for p in ORDER:
        if p in frame:
            w[p] = rr @ local(frame[p])
        else:
            r = local(pose.get(p, (0, 0, 0)))
            w[p] = w[PARENT[p]] @ r if PARENT[p] else rr @ r
    return w


scene = bpy.context.scene
rig = bpy.data.objects["R15"]
rest = {b.name: b.matrix_local.copy() for b in rig.data.bones}
BODY = [o for o in scene.objects if o.type == "MESH"
        and any(m.type == "ARMATURE" and m.object == rig for m in o.modifiers)]
H = max((o.matrix_world @ Vector(c)).z for o in BODY for c in o.bound_box)   # body height in Blender units
print("BODY", len(BODY), "pieces,", round(H, 3), "tall")


def bone_mats(pose):
    """Armature-space matrix of every R15 bone for a pose."""
    w, mats = world(pose), {"HumanoidRootPart": rest["HumanoidRootPart"]}
    for p in ORDER:
        g = M @ w[p] @ M
        if PARENT[p] is None:
            head = rest[p].translation + M @ Vector(pose.get("root", (0, 0, 0))) * H
        else:
            pp = PARENT[p]
            head = mats[pp].translation + (M @ w[pp] @ M) @ (rest[p].translation - rest[pp].translation)
        m = (g @ rest[p].to_3x3()).to_4x4()
        m.translation = head
        mats[p] = m
    return mats


def basis(name, parent, mats, rest_of):
    if parent is None:
        return rest_of[name].inverted() @ mats[name]
    return (mats[parent] @ rest_of[parent].inverted() @ rest_of[name]).inverted() @ mats[name]


def channelbag(obj):
    from bpy_extras.anim_utils import action_get_channelbag_for_slot
    return action_get_channelbag_for_slot(obj.animation_data.action, obj.animation_data.action_slot)


# ---- key R15 at the key poses ----
rig.animation_data_create()
lag = COMBO.get("lag", {})
hits = set(COMBO.get("hits", []))
ease_at = {}                      # (bone, frame) -> ease name
last = {}
FOOT_BOX = {}                     # side -> the foot piece's box corners, in its bone's rest frame
for _s in ("Left", "Right"):
    _o = next(o for o in BODY if o.vertex_groups and o.vertex_groups[0].name == _s + "Foot")
    _inv = rest[_s + "Foot"].inverted()
    # the box along the world's axes at rest, where the piece is a box (fitted along the foot bone, which points
    # down to the toe, it was padded 0.445 studs below the sole, Dec 1), then carried into the bone's rest frame
    _ws = [_o.matrix_world @ v.co for v in _o.data.vertices]
    _lo, _hi = [min(v[i] for v in _ws) for i in range(3)], [max(v[i] for v in _ws) for i in range(3)]
    FOOT_BOX[_s] = [_inv @ Vector((x, y, z)) for x in (_lo[0], _hi[0]) for y in (_lo[1], _hi[1]) for z in (_lo[2], _hi[2])]


def sole(mats, s):
    """How far a foot's sole is above the floor (negative: through it): the lowest corner of the foot piece's own
    box, as obb.py and the checks see it (the ankle and toe bones' estimate left feet up to 0.2 studs off the
    floor, Dec 1)."""
    return min((mats[s + "Foot"] @ c).z for c in FOOT_BOX[s])


def raw_travel(f):
    pts = COMBO.get("travel", [])
    if not pts:
        return 0.0, 0.0
    if f <= pts[0][0] or f >= pts[-1][0]:
        return tuple(pts[0 if f <= pts[0][0] else -1][1:])
    i = max(j for j in range(len(pts)) if pts[j][0] <= f)
    (fa, a1, a2), (fb, b1, b2) = pts[i], pts[i + 1]
    u = (f - fa) / max(1, fb - fa)
    return a1 + (b1 - a1) * u, a2 + (b2 - a2) * u


def floor_under(mats, s, f):
    """The floor's height under a foot at a key: a block's top where the foot stands over one (a ledge climbed
    onto), else the floor's 0."""
    fwd, side = raw_travel(f)
    ft = mats[s + "Foot"]
    p = (ft.translation + ft @ Vector((0, rig.data.bones[s + "Foot"].length, 0, 1)).to_3d()) / 2
    p = p + Vector((side * H, -fwd * H, 0))
    # a foot within 0.3 studs of a block's edge stands on it (Dec 1: a foot 0.1 short of the ledge stood the whole
    # body on the ground five studs down)
    # not a top far over the foot: the bar hanging 2.4 body heights over the beam a foot came down onto was "the
    # floor", and the whole body was thrown up onto the bar (the drop onto the beam, Dec 1). A key's own height
    # often isn't set (the lock finds it), so a walkway 0.8 over the posed foot still counts: 1.5 body heights
    tops = [o.location.z + o.scale.z / 2 for o in scene.objects if o.name.startswith("Prop")
            and abs(p.x - o.location.x) < o.scale.x / 2 + 0.3 and abs(p.y - o.location.y) < o.scale.y / 2 + 0.3
            and o.location.z + o.scale.z / 2 < p.z + 1.5 * H]
    return max([t for t in tops if t > 0.05 * H], default=0.0)


for k in COMBO["keys"]:
    pose = k["pose"]
    mats = bone_mats(pose)
    if pose.get("planted"):          # ground lock: the lowest planted foot rests on the floor (or a block's top)
        low = min(sole(mats, s) - floor_under(mats, s, k["f"]) for s in pose["planted"])
        r = list(pose.get("root", (0, 0, 0)))
        r[1] -= low / H
        pose = dict(pose, root=tuple(r))
        mats = bone_mats(pose)
    else:                            # in the air: never through the floor
        low = min(sole(mats, s) for s in ("Left", "Right"))
        if low < 0:
            r = list(pose.get("root", (0, 0, 0)))
            r[1] -= low / H
            pose = dict(pose, root=tuple(r))
            mats = bone_mats(pose)
    for p in ORDER:
        f = k["f"] + (0 if k["f"] in hits else lag.get(p, 0))
        b = basis(p, "HumanoidRootPart" if PARENT[p] is None else PARENT[p], mats, rest)
        loc, rot, _ = b.decompose()
        if p in last and last[p].dot(rot) < 0:
            rot.negate()
        last[p] = rot.copy()
        pb = rig.pose.bones[p]
        pb.rotation_quaternion = rot
        pb.keyframe_insert("rotation_quaternion", frame=f)
        if PARENT[p] is None:
            pb.location = loc
            pb.keyframe_insert("location", frame=f)
        ease_at[(p, f)] = COMBO.get("ease_map", {}).get(k.get("ease", "BEZIER"), k.get("ease", "BEZIER"))
for fc in channelbag(rig).fcurves:
    bone = fc.data_path.split('"')[1]
    for kp in fc.keyframe_points:
        interp, easing = EASE[ease_at.get((bone, round(kp.co.x)), "BEZIER")]
        kp.interpolation = interp
        kp.easing = easing
        kp.handle_left_type = kp.handle_right_type = "AUTO_CLAMPED"
    fc.update()
start, end = COMBO["keys"][0]["f"], COMBO["keys"][-1]["f"] + max([0] + list(lag.values()))
scene.frame_start, scene.frame_end = start, end

# ---- rubber stretch: the fist (hand) or the shin flies out along the forearm or thigh, then snaps back ----
# R15 keys the Hand's or LowerLeg's location along its rest axis as the parent carries it (Roblox: the joint moved
# along the segment above it); R6 moves the whole limb along itself. A skin tube fills the gap in previews.
STRETCH_BONE = {"armR": "RightHand", "armL": "LeftHand", "legR": "RightLowerLeg", "legL": "LeftLowerLeg"}
STRETCH6 = {"armR": "Right Arm", "armL": "Left Arm", "legR": "Right Leg", "legL": "Left Leg"}


def stretch_at(f):
    """Each limb's stretch at frame f, in body heights."""
    out = {}
    for s in COMBO.get("stretch", []):
        f0, f1, f2, f3 = s["f"]
        if f <= f0 or f >= f3:
            v = 0.0
        elif f < f1:
            u = (f - f0) / max(1, f1 - f0)
            v = 1 - (1 - u) ** 3                     # shoots out fast, settles at full length
        elif f <= f2:
            v = 1.0
        else:
            u = (f - f2) / max(1, f3 - f2)
            v = 1 - u * u * (3 - 2 * u)              # snaps back
        out[s["limb"]] = max(out.get(s["limb"], 0.0), v * s["length"])
    return out


stretch_frames = sorted({f for s in COMBO.get("stretch", []) for f in range(s["f"][0] - 1, s["f"][3] + 2)})
for f in stretch_frames:
    st = stretch_at(f)
    for limb, bone in STRETCH_BONE.items():
        if any(s["limb"] == limb for s in COMBO.get("stretch", [])):
            pb = rig.pose.bones[bone]
            pb.location = (0, st.get(limb, 0.0) * H, 0)
            pb.keyframe_insert("location", frame=f)
print("STRETCH", len(COMBO.get("stretch", [])), "stretches over", len(stretch_frames), "frames")

lt = rig.pose.bones["LowerTorso"]


# ---- movement: the ground travel on HumanoidRootPart (the whole body), smoothed, every frame ----
def travel_curve():
    pts = COMBO.get("travel", [])
    if not pts:
        return {}
    raw = {}
    for f in range(start, end + 1):
        if f <= pts[0][0]:
            raw[f] = pts[0][1:]
        elif f >= pts[-1][0]:
            raw[f] = pts[-1][1:]
        else:
            i = max(j for j in range(len(pts)) if pts[j][0] <= f)
            (fa, a1, a2), (fb, b1, b2) = pts[i], pts[min(i + 1, len(pts) - 1)]
            u = (f - fa) / max(1, fb - fa)
            raw[f] = (a1 + (b1 - a1) * u, a2 + (b2 - a2) * u)
    out = {}
    for f in raw:                       # a 7-frame average: Gemini's measures are estimates
        win = [raw[g] for g in range(f - 3, f + 4) if g in raw]
        out[f] = (sum(w[0] for w in win) / len(win) - raw[start][0], sum(w[1] for w in win) / len(win) - raw[start][1])
    return out


TRAVEL = travel_curve()
hrp = rig.pose.bones["HumanoidRootPart"]
hrp_inv = rest["HumanoidRootPart"].to_3x3().inverted()
follow = bpy.data.objects.new("Follow", None)
CAM = COMBO.get("cam", (1.0, 0.0))        # (scale, raise in body heights): the views take in a tall move
follow.scale = (CAM[0],) * 3
scene.collection.objects.link(follow)
if COPY6 and all(bpy.data.objects.get(n) for n in ("CamGame", "CamGameAim", "CamRef", "CamRefAim")):
    # A wall on the left: the view from behind looks from behind the right shoulder (from the left it stood inside
    # a long wall), and the second view is the same for R6 on its own copy of the course (seen together, from the
    # front the wall ahead hid both bodies, and from behind R6's copy of the side wall hid R6; Dec 1)
    _r, _ra = bpy.data.objects["CamRef"], bpy.data.objects["CamRefAim"]
    _r.location.x, _ra.location.x = -abs(_r.location.x), -abs(_ra.location.x)
    if COMBO.get("views") == "side":     # a move seen from the side (from behind, a ledge hid it): R6's the same
        _r, _ra = bpy.data.objects["CamSide"], bpy.data.objects["CamSideAim"]
    bpy.data.objects["CamGame"].location = _r.location + Vector((R6_SHIFT.x / CAM[0], 0, 0))
    bpy.data.objects["CamGameAim"].location = _ra.location + Vector((R6_SHIFT.x / CAM[0], 0, 0))
for name in ("CamGame", "CamSide", "CamRef", "CamGameAim", "CamSideAim", "CamRefAim"):
    o = bpy.data.objects.get(name)
    if o:
        o.parent = follow
for f, (fwd, side) in TRAVEL.items():
    move = M @ Vector((-side, 0, -fwd)) * H            # Roblox: forward is -Z, its left is -X
    hrp.location = hrp_inv @ move
    hrp.keyframe_insert("location", frame=f)
    follow.location = move + Vector((0, 0, CAM[1] * H))
    follow.keyframe_insert("location", frame=f)
print("TRAVEL", f"{TRAVEL[end][0]:.2f} forward, {TRAVEL[end][1]:.2f} to the left (body heights)" if TRAVEL else "none")

# a checkered floor so the travel shows, long enough for it
floor = bpy.data.objects.get("Floor")
if floor and TRAVEL:
    img = bpy.data.images.new("FloorChecker", 64, 64)
    import numpy as np
    yy, xx = np.mgrid[0:64, 0:64]
    c = np.where(((xx // 32) + (yy // 32)) % 2 == 0, 0.50, 0.38)
    img.pixels = np.dstack([c, c, c, np.ones_like(c)]).ravel().tolist()
    mat = bpy.data.materials.new("FloorChecker")
    mat.use_nodes = True
    tex = mat.node_tree.nodes.new("ShaderNodeTexImage")
    tex.image = img
    tex.interpolation = "Closest"
    mat.node_tree.links.new(tex.outputs["Color"], mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"])
    floor.data.materials.clear()
    floor.data.materials.append(mat)
    floor.scale = (2.5, 2.5, 1)
    floor.location = (floor.location.x, -25.0, 0)
    for loop in floor.data.uv_layers.active.data:
        loop.uv = loop.uv * 50                      # 150 studs of floor, a 3-stud checker
if floor and COMBO.get("no_floor"):                 # moves over a gap stand on their own props
    floor.hide_render = True

def ik_limb(chain, root_parent, target, foot_rot, f, pole_dir=None, weight=1.0, posed=None):
    """Two-bone IK: the third bone's head onto target, holding its world rotation; the bend keeps its side, or
    goes toward pole_dir when given. With weight below 1, each bone turns only that far from its posed rotation
    (posed: bone -> quaternion), so a limb eases onto or off a hold. Returns how far the target is out of reach."""
    upper, lower, end = chain
    ul, ll, ft = (rig.pose.bones[n] for n in chain)
    hip, knee0, ankle0 = ul.head.copy(), ll.head.copy(), ft.head.copy()
    l1 = (rest[lower].translation - rest[upper].translation).length
    l2 = (rest[end].translation - rest[lower].translation).length
    v = target - hip
    d = min(max(v.length, abs(l1 - l2) + 1e-4), l1 + l2 - 1e-4)
    u = v.normalized()
    pole = (knee0 - hip) - u * (knee0 - hip).dot(u)
    if pole_dir is not None and (pole_dir - u * pole_dir.dot(u)).length > 0.05:
        pole = pole_dir - u * pole_dir.dot(u)
    if pole.length < 1e-6:
        fwd = Vector((0, -1, 0))
        pole = fwd - u * fwd.dot(u)
    pole.normalize()
    a = (l1 * l1 - l2 * l2 + d * d) / (2 * d)
    knee = hip + u * a + pole * math.sqrt(max(0.0, l1 * l1 - a * a))
    ankle = hip + u * d
    r1 = (knee0 - hip).normalized().rotation_difference((knee - hip).normalized()).to_matrix()
    m_ul = (r1 @ ul.matrix.to_3x3()).to_4x4()
    m_ul.translation = hip
    # the lower bone hinges on the upper one: straight on from it, as at rest, then bent toward the end. Turned from
    # the lower bone as posed, a bend in another plane than the posed one took the short way through nearly half a
    # turn, and the forearm spun round its own length in a frame (R6's arm, which copies that turn, jumped a stud in
    # the corner kick's hang, Dec 1)
    straight = m_ul.to_3x3() @ rest[upper].to_3x3().inverted()
    seg = straight @ (rest[end].translation - rest[lower].translation)
    r2 = seg.normalized().rotation_difference((ankle - knee).normalized()).to_matrix()
    m_ll = (r2 @ straight @ rest[lower].to_3x3()).to_4x4()
    m_ll.translation = knee
    if foot_rot is None:           # the end turns with the bone above it, as posed (a hand closed round a bar)
        foot_rot = (m_ll @ rest[lower].inverted() @ rest[end]).to_3x3() @ posed[end].to_matrix()
    m_ft = foot_rot.to_4x4()
    m_ft.translation = ankle
    mats = {root_parent: rig.pose.bones[root_parent].matrix.copy(), upper: m_ul, lower: m_ll, end: m_ft}
    for name, parent in ((upper, root_parent), (lower, upper), (end, lower)):
        _, q, _ = basis(name, parent, mats, rest).decompose()
        if weight < 0.999 and posed is not None:
            p0 = posed[name]
            if q.dot(p0) < 0:
                q.negate()
            q = p0.slerp(q, weight)
        pb = rig.pose.bones[name]
        if q.dot(pb.rotation_quaternion) < 0:
            q.negate()
        pb.rotation_quaternion = q
        pb.keyframe_insert("rotation_quaternion", frame=f)
    return max(0.0, v.length - (l1 + l2))


# ---- obstacles (owner, Dec 1: "its going through the block, so make sure things like that dont happen") ----
PROPS = [o for o in scene.objects if o.name.startswith("Prop")]


def box(p):
    return [p.location[i] - p.scale[i] / 2 for i in range(3)], [p.location[i] + p.scale[i] / 2 for i in range(3)]


def is_bar(p):            # thin two ways: a hand closes round it, so a gripping hand may be inside it
    return sorted(p.scale)[1] < 0.1 * H


def piece(o):             # R15_RightHand and R6_RightHand are both "RightHand"
    return o.name.split("_", 1)[1] if "_" in o.name else o.name


def lowest(c, axes, half):
    return c.z - sum(half[i] * abs(axes[i].z) for i in range(3))


def smooth01(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


# ---- held limbs: planted feet and gripping hands, two-bone IK, eased onto and off their holds ----
# The owner, Dec 1: "when climbing the beam theres a teleport, make sure to check those jumps and fix them".
# A hand that reached its hold in one frame, a foot that sprang back where its hold ended, and a body moved on its
# own frames by the floor, an obstacle or a grip were all teleports. So every limb eases onto and off a hold over
# EASE_N frames, and the body's corrections are gathered per frame and spread smoothly (below).
EASE_N = 6
FRAMES = range(start, end + 1)
LAST_KEY = COMBO["keys"][-1]["f"]
HOLDS = {}            # (side, "Leg" or "Arm") -> {frame: (target, turn, weight, prop or None)}
POSED = {}            # frame -> {bone: posed rotation}, before any IK
LIMB_BONES = [s + n for s in ("Left", "Right") for n in ("UpperLeg", "LowerLeg", "Foot", "UpperArm", "LowerArm", "Hand")]
LIMB_CHAINS = {"Leg": (("UpperLeg", "LowerLeg", "Foot"), "LowerTorso"), "Arm": (("UpperArm", "LowerArm", "Hand"), "UpperTorso")}
POSED_REL = {}        # (side, kind, frame) -> (the end bone's matrix, the middle joint) against the limb's root bone
for f in FRAMES:
    scene.frame_set(f)
    POSED[f] = {b: rig.pose.bones[b].rotation_quaternion.copy() for b in LIMB_BONES}
    for _s in ("Left", "Right"):
        for _k, ((_u, _m, _e), _par) in LIMB_CHAINS.items():
            _pinv = rig.pose.bones[_par].matrix.inverted()
            POSED_REL[(_s, _k, f)] = (_pinv @ rig.pose.bones[_s + _e].matrix, _pinv @ rig.pose.bones[_s + _m].head)


def hold(limb, f, target, turn, weight, prop=None):
    if start <= f <= end and weight > 0.001:
        cur = HOLDS.setdefault(limb, {}).get(f)
        if cur is None or weight > cur[2]:
            HOLDS[limb][f] = (target.copy(), turn.copy() if turn is not None else None, weight, prop)


def ease_ends(limb, a, b, target_a, turn_a, target_b, turn_b, prop=None, n_in=EASE_N, ranges=()):
    """Ease onto the hold before a and off it after b. Where the same limb has another hold close by, the two
    eases share the gap without overlapping (the posed limb between them): overlapping, the limb jumped from one
    hold to the other in a frame (the hands over the lip, Dec 1)."""
    before = [rb for ra, rb in ranges if rb < a]
    after = [ra for ra, rb in ranges if ra > b]
    n_in = min(n_in, (a - max(before) - 1) // 2) if before else n_in
    n_out = min(EASE_N, (min(after) - b - 1) // 2) if after else EASE_N
    for k in range(1, n_in + 1):                       # settling onto the hold
        hold(limb, a - k, target_a, turn_a, smooth01(1 - k / (n_in + 1)), prop)
    if b < end:
        for k in range(1, n_out + 1):                  # leaving it
            hold(limb, b + k, target_b, turn_b, smooth01(1 - k / (n_out + 1)), prop)


def boxes_of(name, objs=None, rig_=None, shift=Vector()):
    return [bx for bx in obb.piece_boxes(rig_ or rig, objs or BODY, shift) if bx[0] == name]


def planted_ranges(side, field="planted"):
    """The frames over which consecutive keys list this side in pose[field] ("planted" feet, "grip" hands)."""
    ranges, cur = [], None
    for k in COMBO["keys"]:
        on = side in k["pose"].get(field, ())
        if on and cur is None:
            cur = [k["f"], k["f"]]
        elif on:
            cur[1] = k["f"]
        elif cur is not None:
            ranges.append(cur)
            cur = None
    if cur is not None:
        ranges.append(cur)
    # a foot planted at one key alone (a run's stride) holds for a short stance round it, or it slid with the run;
    # a foot on a wall at one key alone, a short kick off it that ends as the leg straightens (the corner kick)
    ranges = [r if r[1] - r[0] >= 2 or field not in ("planted", "wall")
              else [max(start, r[0] - 2), min(end, r[0] + (3 if field == "planted" else 2))] for r in ranges]
    ranges = [r for r in ranges if r[1] - r[0] >= 2]
    return [(a, end if b == LAST_KEY else b) for a, b in ranges]      # the last stance holds to the clip's end


def floor_at(p):
    """The floor's height under a point: a block's top where it stands over one (not one far over it), else 0."""
    tops = [o.location.z + o.scale.z / 2 for o in PROPS
            if abs(p.x - o.location.x) < o.scale.x / 2 + 0.3 and abs(p.y - o.location.y) < o.scale.y / 2 + 0.3
            and o.location.z + o.scale.z / 2 < p.z + 0.3 * H]
    return max([t for t in tops if t > 0.05 * H], default=0.0)


# feet: held where they were planted; a step or a glide where the pose asks for one
steps, STEP = 0, 6
for side in ("Left", "Right") if TRAVEL else ():
    limb = (side, "Leg")
    reach = ((rest[side + "LowerLeg"].translation - rest[side + "UpperLeg"].translation).length
             + (rest[side + "Foot"].translation - rest[side + "LowerLeg"].translation).length)
    for a, b in planted_ranges(side):
        scene.frame_set(a)
        fb = rig.pose.bones[side + "Foot"]
        target, foot_rot = fb.head.copy(), fb.matrix.to_3x3().copy()
        (_, c, axes, half), = boxes_of(side + "Foot")
        low = lowest(c, axes, half) - floor_at(c)
        if low < 0.16:                                 # the held foot's sole on its floor: never in it, never above
            target.z += 0.01 - low
        first = (target, foot_rot)
        hold(limb, a, target, foot_rot, 1.0)
        # a foot pivoting (a key lists it in "pivot"): held where it stands, turning with the body as posed (the
        # turn round on the bar; held flat, the legs would twist half a turn)
        piv = any(side in k["pose"].get("pivot", ()) for k in COMBO["keys"] if a <= k["f"] <= b)
        f = a + 1
        while f <= b:
            scene.frame_set(f)
            if piv:
                foot_rot = rig.pose.bones[side + "Foot"].matrix.to_3x3().copy()
            (f0, s0), (f1, s1) = TRAVEL.get(f - 1, (0, 0)), TRAVEL.get(f, (0, 0))
            if COMBO.get("glide", True) and math.hypot(f1 - f0, s1 - s0) * H > 0.05 * H / 6.1:
                # a fast lunge glides on its planted feet, as the game's own do: the hold starts again after it
                target = rig.pose.bones[side + "Foot"].head.copy()
                foot_rot = rig.pose.bones[side + "Foot"].matrix.to_3x3().copy()
                f += 1
                continue
            hip = rig.pose.bones[side + "UpperLeg"].head.copy()
            flat = Vector((hip.x - target.x, hip.y - target.y, 0)).length
            if COMBO.get("steps", True) and ((hip - target).length > 0.96 * reach or flat > 0.7 * reach):
                # the body has gone too far for this foot: a quick lifted step to where the pose puts it
                # ("steps": False: the foot holds till the leg is straight, then peels off toward its hold)
                g = min(b, f + STEP)
                scene.frame_set(g)
                new = rig.pose.bones[side + "Foot"].head.copy()
                new.z = target.z
                new_rot = rig.pose.bones[side + "Foot"].matrix.to_3x3().copy()
                q0, q1 = foot_rot.to_quaternion(), new_rot.to_quaternion()
                for i, h in enumerate(range(f, g + 1)):
                    u = (i + 1) / (g - f + 1)
                    s = u * u * (3 - 2 * u)
                    lift = Vector((0, 0, math.sin(math.pi * u) * 0.12 * H / 6.1))
                    hold(limb, h, target.lerp(new, s) + lift, q0.slerp(q1, s).to_matrix(), 1.0)
                print(f"FOOTLOCK {side} foot steps {(new - target).length:.2f} studs, frames {f}-{g}")
                target, foot_rot = new, new_rot
                steps += 1
                f = g + 1
                continue
            hold(limb, f, target, foot_rot, 1.0)
            f += 1
        ease_ends(limb, a, b, *first, target, foot_rot, n_in=5,
                  ranges=planted_ranges(side) + planted_ranges(side, "wall"))
# feet on a wall (a wall run's steps): keys list "wall": ["Left"]; the foot holds still flat against the face of the
# obstacle in front of it, where the pose puts it when the step starts
for side in ("Left", "Right"):
    limb = (side, "Leg")
    for a, b in planted_ranges(side, "wall"):
        fb = rig.pose.bones[side + "Foot"]
        # where the first key on the wall puts it (a one-key kick holds from 2 frames before its key, where the foot
        # was still low, and the body rose 1.3 studs past its reach, Dec 1)
        scene.frame_set(min((k["f"] for k in COMBO["keys"] if a <= k["f"] <= b and side in k["pose"].get("wall", ())),
                            default=a))
        (_, c, axes, half), = boxes_of(side + "Foot")

        def gap(p):
            lo, hi = box(p)
            return Vector([max(lo[i] - c[i], 0, c[i] - hi[i]) for i in range(3)]).length
        p = min(PROPS, key=gap)
        lo, hi = box(p)
        g = c.copy()
        # the face the foot is in front of: the horizontal axis on which it lies outside the obstacle, the nearest;
        # a foot posed inside it goes out through the nearest face (it went to the far end of the wall, 16 studs,
        # the wall run, Dec 1)
        ax = min((i for i in (0, 1) if not lo[i] <= c[i] <= hi[i]),
                 key=lambda i: min(abs(c[i] - lo[i]), abs(c[i] - hi[i])),
                 default=min((0, 1), key=lambda i: min(abs(c[i] - lo[i]), abs(c[i] - hi[i]))))
        ext = sum(half[j] * abs(axes[j][ax]) for j in range(3))
        g[ax] = hi[ax] + ext + 0.02 if c[ax] > (lo[ax] + hi[ax]) / 2 else lo[ax] - ext - 0.02
        target, turn = g - (c - fb.head), fb.matrix.to_3x3().copy()
        for f in range(a, b + 1):
            hold(limb, f, target, turn, 1.0, p)
        ease_ends(limb, a, b, target, turn, target, turn, prop=p, n_in=5,
                  ranges=planted_ranges(side) + planted_ranges(side, "wall"))
        print(f"WALL {side} foot on {p.name} frames {a}-{b}, moved {(g - c).length:.2f} studs onto its face")
# feet led along a path: keys list "feet_at": {"Right": (fwd, side, up)}, the ankle's place in body heights in the
# move's own place (as props are). Between such keys in a row the foot goes on the line between them, turned as
# posed, eased on and off at the ends. Stepping off a thin bar, a foot left to the pose went through the bar, and
# the correction pushed the body up one frame and down the next (the bar turn, Dec 1)
for side in ("Left", "Right"):
    limb = (side, "Leg")
    run = []
    for k in COMBO["keys"] + [None]:
        at = k["pose"].get("feet_at", {}).get(side) if k else None
        if at is not None:
            run.append((k["f"], Vector((at[1] * H, -at[0] * H, at[2] * H))))
            continue
        if len(run) >= 2:
            for (fa, pa), (fb, pb) in zip(run, run[1:]):
                for f in range(fa, fb + 1):
                    u = smooth01((f - fa) / max(1, fb - fa))
                    scene.frame_set(f)
                    hold(limb, f, pa.lerp(pb, u), rig.pose.bones[side + "Foot"].matrix.to_3x3().copy(), 1.0)
            a_, b_ = run[0][0], run[-1][0]
            scene.frame_set(a_)
            t_a = rig.pose.bones[side + "Foot"].matrix.to_3x3().copy()
            scene.frame_set(b_)
            t_b = rig.pose.bones[side + "Foot"].matrix.to_3x3().copy()
            ease_ends(limb, a_, b_, run[0][1], t_a, run[-1][1], t_b, n_in=5,
                      ranges=planted_ranges(side) + planted_ranges(side, "wall"))
            print(f"FEETAT {side} foot led frames {a_}-{b_} through {len(run)} points")
        run = []
print("FOOTLOCK", sum(len(v) for k, v in HOLDS.items() if k[1] == "Leg"), "leg frames held,", steps, "steps")

# hands: keys list "grip": ["Right"] like "planted"; over those keys the hand holds still on what it reaches. On a
# bar (a box thin two ways) it closes round the bar's axis; on a block it rests on the top, a little inside the
# edges; hanging below a lip it hooks the edge from in front of the face (a hand on the top would bring the
# forearm up through the lip). The hold is set by the pose where the grip starts.
GRIPS = [(s, a, b) for s in ("Left", "Right") for a, b in planted_ranges(s, "grip")]
BAR_OFF = {}
HAND_REST = {}        # side -> (wrist to the hand's centre, half the hand's thickness), the hand flat as at rest
for _s in ("Left", "Right"):
    _o = next(o for o in BODY if o.vertex_groups and o.vertex_groups[0].name == _s + "Hand")
    _ws = [_o.matrix_world @ v.co for v in _o.data.vertices]
    _lo, _hi = [min(v[i] for v in _ws) for i in range(3)], [max(v[i] for v in _ws) for i in range(3)]
    HAND_REST[_s] = (Vector([(_lo[i] + _hi[i]) / 2 for i in range(3)]) - rest[_s + "Hand"].translation,
                     (_hi[2] - _lo[2]) / 2)
for side, a, b in GRIPS:
    hb = rig.pose.bones[side + "Hand"]
    scene.frame_set(a)
    (_, c, axes, half), = boxes_of(side + "Hand")

    def gap(p):
        lo, hi = box(p)
        return Vector([max(lo[i] - c[i], 0, c[i] - hi[i]) for i in range(3)]).length
    p = min([q for q in PROPS if q.get("kind") != "side"] or PROPS, key=gap)   # hands hold what's ahead, not a side wall
    # a bar within reach wins over the block it is fixed to: a hand caught just over a bar on a pillar's face was
    # nearer the face, and gripped the pillar's top 3 studs up (the wall run's catch, Dec 1)
    p = min([q for q in PROPS if is_bar(q) and gap(q) < 0.3 * H] or [p], key=gap)
    lo, hi = box(p)
    m = 0.05 * H
    if is_bar(p):
        ax = max(range(3), key=lambda i: p.scale[i])
        g = Vector(p.location)
        g[ax] = min(max(c[ax], lo[ax] + m), hi[ax] - m)
    else:
        sh = rig.pose.bones[side + "UpperArm"].head
        g = Vector((0, 0, hi[2] + (c.z - lowest(c, axes, half)) + 0.03))     # resting on the top
        hang = False
        for i in (0, 1):
            ext = sum(half[j] * abs(axes[j][i]) for j in range(3))             # the hand's half size this way
            if sh.z < hi[2] and not lo[i] <= sh[i] <= hi[i]:
                g[i] = hi[i] + ext + 0.03 if sh[i] > hi[i] else lo[i] - ext - 0.03
                g.z = hi[2]
                hang = True
            else:
                g[i] = min(max(c[i], lo[i] + m), hi[i] - m)
    target, turn = g - (c - hb.head), hb.matrix.to_3x3().copy()
    if not is_bar(p) and not hang:
        # resting on a top, the hand lies flat, palm down, as at rest: held at the pose's tilt it stood on its edge,
        # 0.87 studs tall, and read as hovering over the box (Gemini, Dec 1)
        off, half_t = HAND_REST[side]
        g.z = hi[2] + half_t + 0.03
        target, turn = g - off, rest[side + "Hand"].to_3x3().copy()
    if is_bar(p):                  # round a bar the hand turns with the forearm as the body swings (held still, the
        target, turn = g, None     # wrist bent 85 degrees over the swing); the wrist stays BAR_OFF short of the axis
        BAR_OFF[side] = (c - hb.head).length
    for f in range(a, b + 1):
        hold((side, "Arm"), f, target, turn, 1.0, p)
    ease_ends((side, "Arm"), a, b, target, turn, target, turn, p,
              ranges=[(ra, rb) for s2, ra, rb in GRIPS if s2 == side])
    print(f"GRIP {side} hand on {p.name} frames {a}-{b}, moved {(g - c).length:.2f} studs onto it")
# a hand closing round a bar may be inside it, from the frames it eases on to those it eases off: clip_check reads it
GRIP_SPANS = [(s, a - EASE_N, b + EASE_N) for s, a, b in GRIPS]
scene["grips"] = json.dumps(GRIP_SPANS)


def round_bar(f, name, p):
    """A gripping hand (and its wrist) round a bar is the grip, not a clip."""
    return is_bar(p) and any(a <= f <= b and name in (s + "Hand", s + "LowerArm") for s, a, b in GRIP_SPANS)


SHORT_FEET = {}
LAST_POLE = {}        # (side, kind) -> (frame, the elbow's side used), for the next frame's turn


def solve_holds():
    """IK every held limb on every frame it is held. Returns {frame: pulls}: for a hand on its hold at full weight
    that can't reach it, the move that would bring the body to it."""
    pulls = {}
    SHORT_FEET.clear()
    LAST_POLE.clear()
    by_frame = {}
    for limb, frames in HOLDS.items():
        for f, h in frames.items():
            by_frame.setdefault(f, []).append((limb, h))
    for f in sorted(by_frame):
        scene.frame_set(f)
        for (side, kind), (target, turn, w, prop) in by_frame[f]:
            names, parent = LIMB_CHAINS[kind]
            bones = tuple(side + n for n in names)
            pm = rig.pose.bones[parent].matrix
            rel_end, rel_mid = POSED_REL[(side, kind, f)]
            posed_end, posed_mid = pm @ rel_end, pm @ rel_mid
            root = rig.pose.bones[bones[0]].head
            bar = kind == "Arm" and prop is not None and is_bar(prop)
            if bar:                        # the wrist short of the bar's axis along the arm
                target = target - (target - root).normalized() * BAR_OFF[side]
            pole = (posed_mid - root).normalized()             # the bend as posed
            if kind == "Leg":
                # knees bend toward the body's front: a leg posed nearly straight left the bend undefined, and the
                # knee flipped (a 0.65-stud pop in a run, Dec 1)
                lt_turn = rig.pose.bones["LowerTorso"].matrix.to_3x3() @ rest["LowerTorso"].to_3x3().inverted()
                pole = (pole + 0.7 * (lt_turn @ Vector((0, -1, 0)))).normalized()
            if kind == "Arm" and prop is not None and not bar:   # on a block the elbow bends up and away from it
                lo, hi = box(prop)
                away = Vector((root.x - min(max(root.x, lo[0]), hi[0]), root.y - min(max(root.y, lo[1]), hi[1]), 0))
                want = Vector((0, 0, 1)) + 2 * away
                # pressing down on the top, the shoulder over the block, "up and away" lies along the arm and says
                # nothing: the elbow flipped from front to back in a frame (the corner kick's one-hand vault, Dec 1).
                # There it points back the way the move came (+Y), as a press's elbows do, faded in as up-and-away
                # stops saying anything (the body's own back turned over in the dive roll, and the elbow with it)
                u_arm = (target - root).normalized()
                said = (want - u_arm * want.dot(u_arm)).length
                want = want + Vector((0, 1, 0)) * max(0.0, 1.0 - said / 0.5)
                # turned from the posed bend toward it round the arm's own line, never blended through nothing
                # (opposite bends averaged to no direction, and the elbow jumped, Dec 1). Nearly opposite, the turn
                # goes the way that stays nearest last frame's elbow: the short way flipped sides from one frame to
                # the next as a hand let go of the bar climb's edge
                pp, wp = pole - u_arm * pole.dot(u_arm), want - u_arm * want.dot(u_arm)
                if pp.length > 1e-4 and wp.length > 1e-4:
                    pp.normalize()
                    wp.normalize()
                    ang = math.atan2(pp.cross(wp).dot(u_arm), pp.dot(wp))
                    last = LAST_POLE.get((side, kind))
                    if last and last[0] == f - 1 and abs(ang) > math.radians(120):
                        alt = ang - math.copysign(2 * math.pi, ang)
                        ang = max((ang, alt), key=lambda a: (Quaternion(u_arm, a * w) @ pp).dot(last[1]))
                    pole = Quaternion(u_arm, ang * w) @ pp
                else:
                    pole = Quaternion().slerp(pole.rotation_difference(want.normalized()), w) @ pole
                LAST_POLE[(side, kind)] = (f, pole.copy())
            if w < 0.999:
                # easing onto or off a hold: the end moves along a line from where the pose puts it to the hold, the
                # arm or leg solved whole each frame (blending joint angles swung the arm the other way first, Dec 1)
                target = posed_end.translation.lerp(target, w)
                if turn is not None:
                    turn = posed_end.to_3x3().normalized().to_quaternion().slerp(turn.to_quaternion(), w).to_matrix()
            out = ik_limb(bones, parent, target, turn, f, pole, 1.0, POSED[f])
            if kind == "Leg" and w > 0.999 and out > 0.02:
                SHORT_FEET.setdefault(side, {})[f] = out
                if prop is not None:
                    # a foot held on a wall pulls the body to it as a hand does: the wall run's right-foot steps
                    # stopped 0.1-0.5 studs off the wall, and the foot hung in the air (Gemini, Dec 1)
                    hp = rig.pose.bones[bones[0]].head
                    pulls.setdefault(f, []).append((target - hp).normalized() * out)
            if kind == "Arm" and w > 0.999 and out > 0.005:
                sh = rig.pose.bones[bones[0]].head
                pulls.setdefault(f, []).append((target - sh).normalized() * out)
    return pulls


def pinned(f):
    """The pieces held on their holds at full weight this frame: IK keeps them there whatever the body does, so
    they are left out when the body's move is worked out (a hand held on a ledge seemed to sink into it with the
    body, and the body was pushed out against it, Dec 1). The strict pass and clip_check.py still check them."""
    out = set()
    for (side, kind), frames in HOLDS.items():
        h = frames.get(f)
        if h and h[2] > 0.999:
            out |= {side + "Foot"} if kind == "Leg" else {side + "Hand", side + "LowerArm", side + "UpperArm"}
    return out


def push_out(f, boxes, extra=Vector(), skip=(), bar_ok=True):
    """The move that takes these body boxes out of the floor and every obstacle (deepest first). bar_ok: a gripping
    hand may close round a bar (R15); R6's rigid hand can't, so its forearm through a bar is a clip."""
    boxes = [bx for bx in boxes if bx[0] not in skip]
    total = extra.copy()
    low = min(lowest(c + total, axes, half) for _, c, axes, half in boxes)
    if low < 0:
        total.z -= low
    for _ in range(8):
        worst = None
        for name, c, axes, half in boxes:
            for p in PROPS:
                if bar_ok and round_bar(f, name, p):
                    continue
                r = obb.sat((c + total, axes, half), obb.prop_box(p))
                if r and (worst is None or r[0] > worst[0]):
                    worst = (r[0], r[1])
        if worst is None:
            break
        total += worst[1] * (worst[0] + 0.01)
    return total - extra


def envelope(raw, n=EASE_N):
    """Spread each frame's correction smoothly over n frames either side, never below what any frame needs:
    each axis, the largest push up among the frames round it (faded by distance) and the largest push down. Six
    frames: spread over twelve, a push at the vault's plant lifted the take-off foot off the floor 8 frames early."""
    out = {}
    for f in raw:
        v = Vector((0, 0, 0))
        for i in range(3):
            near = [raw[g][i] * smooth01(1 - abs(f - g) / (n + 1)) for g in range(f - n, f + n + 1) if g in raw]
            v[i] = max(near + [0.0]) + min(near + [0.0])
        out[f] = v
    return out


def quat_continuity(rig_):
    """Every bone's rotation keys in one hemisphere: IK keys beside posed ones could otherwise swing a hand
    the long way round (the audit's quaternion flip)."""
    for pb in rig_.pose.bones:
        fcs = sorted([fc for fc in channelbag(rig_).fcurves if fc.data_path == f'pose.bones["{pb.name}"].rotation_quaternion'],
                     key=lambda fc: fc.array_index)
        if len(fcs) != 4 or len({len(fc.keyframe_points) for fc in fcs}) != 1:
            continue
        prev = None
        for i in range(len(fcs[0].keyframe_points)):
            q = [fc.keyframe_points[i].co.y for fc in fcs]
            if prev is not None and sum(x * y for x, y in zip(prev, q)) < 0:
                for fc in fcs:
                    kp = fc.keyframe_points[i]
                    kp.co.y, kp.handle_left.y, kp.handle_right.y = -kp.co.y, -kp.handle_left.y, -kp.handle_right.y
                q = [-x for x in q]
            prev = q
        for fc in fcs:
            fc.update()


# ---- the body's corrections, smooth: held limbs, the floor, obstacles and holds out of reach take turns ----
LT_INV = rest["LowerTorso"].to_3x3().inverted()
lt_base = {}
for f in FRAMES:
    scene.frame_set(f)
    lt_base[f] = lt.location.copy()
raw = {f: Vector((0, 0, 0)) for f in FRAMES}
corr = {f: Vector((0, 0, 0)) for f in FRAMES}
for rnd in range(12):
    for f in FRAMES:
        lt.location = lt_base[f] + LT_INV @ corr[f]
        lt.keyframe_insert("location", frame=f)
    pulls = solve_holds()
    quat_continuity(rig)
    if rnd >= 6:              # the last rounds only push, so they settle: a hold out of reach stays a little short
        pulls = {}
    need, worst, parts = {}, (0.0, None), {}
    for f in FRAMES:
        scene.frame_set(f)
        pull = sum(pulls.get(f, []), Vector((0, 0, 0)))
        boxes = obb.piece_boxes(rig, BODY)
        push = push_out(f, boxes, pull, pinned(f))
        need[f] = pull + push
        parts[f] = (pull, push)
        if DEBUG and rnd in (0, 5) and need[f].length > 0.05:
            hits = []
            for name, c, axes, half in boxes:
                for pr in PROPS:
                    r = obb.sat((c + pull, axes, half), obb.prop_box(pr))
                    if r and not round_bar(f, name, pr) and name not in pinned(f):
                        hits.append(f"{name} {r[0]:.2f} {obb.way_name(r[1])}")
            hip = rig.pose.bones["LowerTorso"].head
            print(f"DBG r{rnd} f{f} need {tuple(round(x, 2) for x in need[f])} pull {tuple(round(x, 2) for x in pull)}; in: {'; '.join(hits)}"
                  + (f"; floor {min(lowest(c, a2, h2) for n2, c, a2, h2 in boxes if n2 not in pinned(f)):.2f}" if boxes else ""))
        if need[f].length > worst[0]:
            worst = (need[f].length, f)
    print("SMOOTH round %d: largest need %.2f studs at frame %s, %d frames need a move" %
          (rnd, worst[0], worst[1], sum(1 for v in need.values() if v.length > 0.01))
          + (" (pull %s, push %s)" % tuple(tuple(round(x, 2) for x in v) for v in parts[worst[1]]) if worst[1] is not None else ""))
    if worst[0] < 0.01:
        break
    for f in FRAMES:
        raw[f] = raw[f] + need[f]
    corr = envelope(raw)
# what is left after the rounds, spread over the frames round it as the rounds spread theirs (moved one frame at a
# time, the body popped up to 0.35 studs and back, the bar climb's step-up, Dec 1), the holds solved again on it
left = {}
for f in FRAMES:
    scene.frame_set(f)
    v = push_out(f, obb.piece_boxes(rig, BODY))
    left[f] = v if v.length > 0.005 else Vector((0, 0, 0))
if any(v.length > 0 for v in left.values()):
    spread = envelope(left)
    for f in FRAMES:
        if spread[f].length > 1e-6:
            scene.frame_set(f)
            lt.location = lt.location + LT_INV @ spread[f]
            lt.keyframe_insert("location", frame=f)
    solve_holds()
    quat_continuity(rig)
    print("SMOOTH what was left, spread: largest %.2f studs" % max(v.length for v in spread.values()))
# a strict last word for whatever is still left, so nothing ends in the floor or an obstacle
strict = 0
for f in FRAMES:
    scene.frame_set(f)
    v = push_out(f, obb.piece_boxes(rig, BODY))
    if v.length > 0.005:
        lt.location = lt.location + LT_INV @ v
        lt.keyframe_insert("location", frame=f)
        strict += 1
        print(f"SMOOTH strict f{f}: {tuple(round(x, 2) for x in v)}")
for side, fs in SHORT_FEET.items():
    print(f"FOOTLOCK {side} foot can't reach its hold on {len(fs)} frames, {min(fs)}-{max(fs)}, by up to {max(fs.values()):.2f} studs")
    if DEBUG:
        print("DBG short", side, {f: round(v, 2) for f, v in sorted(fs.items())})
print("SMOOTH strict pass moved the body on", strict, "frames; largest smooth correction %.2f studs"
      % max(v.length for v in corr.values()))


# ---- every frame of R15, then R6 from it ----
def r15_frame(f):
    scene.frame_set(f)
    rot, heads, tails = {}, {}, {}
    for p in ORDER:
        pb = rig.pose.bones[p]
        g = pb.matrix.to_3x3() @ rest[p].to_3x3().inverted()
        rot[p] = (M @ g @ M).to_quaternion()
        heads[p] = M @ pb.head
        tails[p] = M @ pb.tail
    root = heads["LowerTorso"] - M @ rest["LowerTorso"].translation
    return rot, heads, tails, root


def swing(frm, to):
    return frm.rotation_difference(to)


rig6 = bpy.data.objects["R6"]
rest6 = {b.name: b.matrix_local.copy() for b in rig6.data.bones}
PARENT6 = {"Torso": "HumanoidRootPart", "Head": "Torso", "Left Arm": "Torso", "Right Arm": "Torso",
           "Left Leg": "Torso", "Right Leg": "Torso"}
down = Vector((0, -1, 0))
R6OFF = Vector(rig6.get("offset", (0.7, 0, 0)))   # R6's bones stand this far off R15's, in its armature's space
R6_WORLD = R6OFF + rig6.location                    # and its body this far in the world (r6_side moves the object)
center_rest = M @ (rest6["Torso"].translation - R6OFF)   # torso centre, in R15's place, Roblox axes
LEG6 = {s: (M @ (rest6[s + " Leg"].translation - R6OFF),
            M @ ((rest6[s + " Leg"] @ Vector((0, rig6.data.bones[s + " Leg"].length, 0, 1))).to_3d() - R6OFF))
        for s in ("Left", "Right")}
SH6 = {s: M @ (rest6[s + " Arm"].translation - R6OFF) for s in ("Left", "Right")}   # R6's shoulders, R15's place
ARM15 = (rest["RightHand"].translation - rest["RightUpperArm"].translation).length + rig.data.bones["RightHand"].length
LEG15 = (rest["RightFoot"].translation - rest["RightUpperLeg"].translation).length


def r6_from(rot, heads, tails, root, f):
    """R6 from R15: the torso halfway between R15's two, each rigid limb from R6's own shoulder or hip toward R15's
    hand or foot (so R6's hands and feet reach R15's holds), turned from R15's forearm or shin, which never points
    more than half the elbow's bend away (turned from the upper arm, a folded arm flipped R6's arm round, Dec 1)."""
    torso = rot["LowerTorso"].slerp(rot["UpperTorso"], 0.5)
    out = {"Torso": torso, "Head": rot["Head"]}
    lt_rest = M @ rest["LowerTorso"].translation
    center = lt_rest + root + rot["LowerTorso"] @ (center_rest - lt_rest)
    for s in ("Left", "Right"):
        sh = center + torso @ (SH6[s] - center_rest)
        hip = center + torso @ (LEG6[s][0] - center_rest)
        arm_dir = (tails[s + "Hand"] - sh).normalized()
        leg_dir = (heads[s + "Foot"] - hip).normalized()
        # Aimed from R6's own shoulder or hip at R15's hand or foot only while that hand or foot is held (eased on
        # and off with the hold), so R6's hands and feet reach the same holds; free, the limb lies along R15's own
        # line from its shoulder or hip. Aimed always, the line from R6's shoulder turned wildly whenever R15's hand
        # passed near it, and R6's whole rigid arm flew round (1.85 studs a frame in the bar climb's throw, Dec 1)
        for dname, seg, kind in (("arm", s + "UpperArm", "Arm"), ("leg", s + "UpperLeg", "Leg")):
            end = tails[s + "Hand"] if dname == "arm" else heads[s + "Foot"]
            chord = end - heads[seg]
            h = HOLDS.get((s, kind), {}).get(f)
            w = h[2] if h else 0.0          # the hold's own ease (eased twice, the switch came in two frames)
            d = arm_dir if dname == "arm" else leg_dir
            if w < 1.0 and chord.length > 1e-6 and chord.normalized().dot(d) > -0.99:
                d = chord.normalized().lerp(d, w).normalized()
            if dname == "arm":
                arm_dir = d
            else:
                leg_dir = d
        la, ll = rot[s + "LowerArm"], rot[s + "LowerLeg"]
        out[s + " Arm"] = swing(la @ down, arm_dir) @ la
        out[s + " Leg"] = swing(ll @ down, leg_dir) @ ll
    # R6's legs can't bend: the smooth pass below lifts it where its rigid legs would reach through the floor
    # (it was lifted frame by frame, and stood down whenever R15's foot touched: a jump each time, Dec 1)
    return out, center - center_rest


def tube(name, radius):
    """A skin-coloured rubber tube for a stretch, hidden (scale 0) when the limb is whole."""
    mesh = bpy.data.meshes.new(name)
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=16, radius1=radius, radius2=radius, depth=1.0)
    bm.to_mesh(mesh)
    bm.free()
    o = bpy.data.objects.new(name, mesh)
    mat = bpy.data.materials.get("Rubber skin") or bpy.data.materials.new("Rubber skin")
    mat.diffuse_color = (0.95, 0.74, 0.58, 1)
    mesh.materials.append(mat)
    o.rotation_mode = "QUATERNION"
    scene.collection.objects.link(o)
    return o


def place(o, p0, p1, f):
    gap = p1 - p0
    if gap.length > 0.02 * H:
        o.location = (p0 + p1) / 2
        o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(gap.normalized())
        o.scale = (1, 1, gap.length)
    else:
        o.scale = (0, 0, 0)
    for prop in ("location", "rotation_quaternion", "scale"):
        o.keyframe_insert(prop, frame=f)


LIMBS = [l for l in ("armR", "armL", "legR", "legL") if any(s["limb"] == l for s in COMBO.get("stretch", []))]
TUBE_GAP15 = {"armR": ("RightLowerArm", "RightHand"), "armL": ("LeftLowerArm", "LeftHand"),
              "legR": ("RightUpperLeg", "RightLowerLeg"), "legL": ("LeftUpperLeg", "LeftLowerLeg")}
tubes15 = {l: tube(f"R15_rubber_{l}", 0.32 * H / 6.1 if l.startswith("arm") else 0.38 * H / 6.1) for l in LIMBS}
tubes6 = {l: tube(f"R6_rubber_{l}", 0.32 * H / 6.1 if l.startswith("arm") else 0.38 * H / 6.1) for l in LIMBS}

rig6.animation_data_create()
frames15, frames6, last6, torso_loc6 = [], [], {}, {}
for f in range(start, end + 1):
    rot, heads, tails, root = r15_frame(f)
    st = stretch_at(f)
    fwd, side = TRAVEL.get(f, (0.0, 0.0))
    trav = [-side, 0.0, -fwd]                    # Roblox axes, body heights
    frames15.append({"rot": rot, "root": root, "travel": trav,
                     "stretch": [st.get(l, 0.0) for l in ("armR", "armL", "legR", "legL")]})
    for l in LIMBS:                     # R15: the tube spans the opened joint (wrist or knee)
        a, b = TUBE_GAP15[l]
        place(tubes15[l], rig.pose.bones[a].tail.copy(), rig.pose.bones[b].head.copy(), f)
    r6, off = r6_from(rot, heads, tails, root, f)
    frames6.append({"rot": r6, "root": off, "travel": trav,
                    "stretch": [st.get(l, 0.0) for l in ("armR", "armL", "legR", "legL")]})
# R6's rigid limbs, smoothed over 5 frames: aimed at R15's hands and feet, they sweep a wide arc whenever R15 folds an
# elbow or knee close in (a rigid leg's foot moved 1.2 studs in a frame in the climb, Dec 1)
# R6's rigid limbs turn round their own length no faster than TWIST6 a frame. They copy that turn from R15's forearm
# or shin, which an IK solve can spin round in a frame without a mark on R15 (its pieces sit centred on their bones),
# but R6's limb hangs half a stud off its bone, and the spin moved a whole R6 leg a stud (the dive roll, Dec 1)
# And a rigid limb swings no faster than SWING6 a frame: following R15's line from hip to foot, a running leg's
# swing under the hip sent R6's whole rigid leg round 1.5 studs a frame at its foot (the run-ups, Dec 1)
TWIST6 = math.radians(8)
SWING6 = math.radians(25)
for p6 in ("Left Arm", "Right Arm", "Left Leg", "Right Leg"):
    prev = None
    for fr in frames6:
        q = fr["rot"][p6]
        if prev is not None:
            a6, b6 = prev @ down, q @ down
            sw = swing(a6, b6)
            if a6.angle(b6) > SWING6:
                sw = Quaternion().slerp(sw, SWING6 / a6.angle(b6))
            carried = sw @ prev                                 # last frame's limb, swung the short way toward this one
            q_on = swing(q @ down, carried @ down) @ q          # this frame's turn, laid on the line actually reached
            diff = carried.rotation_difference(q_on)            # carried @ diff = q_on: a turn round the limb's length
            if diff.w < 0:
                diff.negate()
            ang = diff.angle if diff.axis.dot(down) >= 0 else -diff.angle
            q = carried @ Quaternion(down, max(-TWIST6, min(TWIST6, ang)))
            fr["rot"][p6] = q
        prev = q.copy()
for p6 in ("Left Arm", "Right Arm", "Left Leg", "Right Leg"):
    qs = [fr["rot"][p6].copy() for fr in frames6]
    for i in range(1, len(qs)):
        if qs[i].dot(qs[i - 1]) < 0:
            qs[i].negate()
    for i, fr in enumerate(frames6):
        # each neighbour counts less the further it has turned, and not at all past 60 degrees (averaging turns 60
        # degrees apart made nonsense, 9.7-stud jumps; switching the average off on fast frames only made a fast
        # swing lurch, 1.85 studs a frame in the bar climb's throw, Dec 1)
        acc = Quaternion((0, 0, 0, 0))
        for k, base in zip((-2, -1, 0, 1, 2), (1, 2, 3, 2, 1)):
            q = qs[min(max(i + k, 0), len(qs) - 1)]
            w = base * max(0.0, 1.0 - 2 * math.acos(min(1.0, abs(q.dot(qs[i])))) / math.radians(60))
            acc = Quaternion([acc[j] + w * q[j] for j in range(4)])
        fr["rot"][p6] = acc.normalized()
for f, fr in zip(range(start, end + 1), frames6):
    r6, off, st = fr["rot"], fr["root"], stretch_at(f)
    mats = {"HumanoidRootPart": rest6["HumanoidRootPart"]}
    for p in ("Torso", "Head", "Left Arm", "Right Arm", "Left Leg", "Right Leg"):
        g = M @ r6[p].to_matrix() @ M
        pp = PARENT6[p]
        if p == "Torso":
            head = rest6[p].translation + M @ off
        else:
            gp = M @ r6[pp].to_matrix() @ M
            head = mats[pp].translation + gp @ (rest6[p].translation - rest6[pp].translation)
        m = (g @ rest6[p].to_3x3()).to_4x4()
        limb = next((l for l, b in STRETCH6.items() if b == p), None)
        if limb in LIMBS:               # R6: the whole limb shoots out along itself; the tube fills the shoulder or hip
            out_head = head + m.to_3x3().col[1].normalized() * st.get(limb, 0.0) * H
            place(tubes6[limb], rig6.matrix_world @ head, rig6.matrix_world @ out_head, f)   # world (r6_side)
            head = out_head
        m.translation = head
        mats[p] = m
        loc, q, _ = basis(p, pp, mats, rest6).decompose()
        if p in last6 and last6[p].dot(q) < 0:
            q.negate()
        last6[p] = q.copy()
        pb = rig6.pose.bones[p]
        pb.rotation_quaternion = q
        pb.keyframe_insert("rotation_quaternion", frame=f)
        if p == "Torso" or limb in LIMBS:
            pb.location = loc
            pb.keyframe_insert("location", frame=f)
            if p == "Torso":
                torso_loc6[f] = loc.copy()


# R6 can't bend an arm or a leg, so its rigid limbs can reach where R15's bent ones don't: keep it out of the
# obstacles the same way (here it stands R6OFF beside R15), and its root in the bake with it
BODY6 = [o for o in scene.objects if o.type == "MESH"
         and any(m.type == "ARMATURE" and m.object == rig6 for m in o.modifiers)]
torso6 = rig6.pose.bones["Torso"]


def move6(f, v):
    torso_loc6[f] = torso_loc6[f] + rest6["Torso"].to_3x3().inverted() @ v
    torso6.location = torso_loc6[f]
    torso6.keyframe_insert("location", frame=f)
    frames6[f - start]["root"] = frames6[f - start]["root"] + M @ v


raw6 = {f: Vector((0, 0, 0)) for f in FRAMES}
done6 = {f: Vector((0, 0, 0)) for f in FRAMES}
for rnd in range(8):
    need6 = {}
    for f in FRAMES:
        scene.frame_set(f)
        need6[f] = push_out(f, obb.piece_boxes(rig6, BODY6, R6_WORLD), bar_ok=False)
    worst6 = max((v.length, f) for f, v in need6.items())
    print("SMOOTH R6 round %d: largest need %.2f studs at frame %d" % (rnd, *worst6))
    if worst6[0] < 0.01:
        break
    for f in FRAMES:
        raw6[f] = raw6[f] + need6[f]
    corr6 = envelope(raw6)
    for f in FRAMES:
        if (corr6[f] - done6[f]).length > 1e-6:
            move6(f, corr6[f] - done6[f])
            done6[f] = corr6[f]
strict6 = 0
for f in FRAMES:
    scene.frame_set(f)
    v = push_out(f, obb.piece_boxes(rig6, BODY6, R6_WORLD), bar_ok=False)
    if v.length > 0.005:
        move6(f, v)
        strict6 += 1
print("SMOOTH R6 strict pass moved it on", strict6, "frames")


# ---- for Roblox: every frame, each part's rotation against HumanoidRootPart, and the root's move ----
def bake(frames, parts, stretch_parts, along):
    return {"parts": parts,
            "rot": [[[round(v, 5) for v in (fr["rot"][p].x, fr["rot"][p].y, fr["rot"][p].z, fr["rot"][p].w)]
                     for p in parts] for fr in frames],
            "root": [[round(v / H, 5) for v in fr["root"]] for fr in frames],   # body heights
            "stretch_parts": stretch_parts, "stretch_along": along,
            "stretch": [[round(v, 4) for v in fr["stretch"]] for fr in frames],
            "travel": [[round(v, 5) for v in fr["travel"]] for fr in frames]}   # already inside root


data = {"name": NAME, "fps": scene.render.fps, "start": start, "end": end, "hits": sorted(hits),
        "note": "rot: each part's rotation against HumanoidRootPart (x, y, z, w; Roblox axes; rest = identity). "
                "root: LowerTorso's (R15) or Torso's (R6) move from rest, in body heights (Roblox axes). "
                "stretch: how far each stretch part flies out, in body heights: along 'parent' = along the "
                "segment above its joint (R15: the forearm, the thigh), 'self' = along the part itself (R6). "
                "travel: the combo's movement over the ground (body heights, Roblox axes), already inside root: "
                "subtract it for an in-place version and move HumanoidRootPart by it instead.",
        "r15": bake(frames15, ORDER, ["RightHand", "LeftHand", "RightLowerLeg", "LeftLowerLeg"], "parent"),
        "r6": bake(frames6, ["Torso", "Head", "Left Arm", "Right Arm", "Left Leg", "Right Leg"],
                   ["Right Arm", "Left Arm", "Right Leg", "Left Leg"], "self")}
(OUTDIR / f"{NAME}.json").write_text(json.dumps(data), encoding="utf-8")
bpy.ops.wm.save_as_mainfile(filepath=str(OUTDIR / f"{NAME}.blend"))
print("KEYED", NAME, "frames", start, "to", end, "hits", sorted(hits))

if RENDER:
    fdir = OUTDIR / "frames" / NAME
    fdir.mkdir(parents=True, exist_ok=True)
    scene.render.resolution_x = scene.render.resolution_y = 480
    for cam in ("CamGame", "CamSide", "CamRef"):
        scene.camera = bpy.data.objects[cam]
        for o in scene.objects:
            if o.name.startswith("R6_"):
                o.hide_render = cam != "CamGame"     # side and behind: R15 alone
            elif COPY6 and o.name.startswith(("R15_", "Prop")):
                o.hide_render = cam == "CamGame"     # R6 on its own course: R6 alone
        scene.render.filepath = str(fdir / f"{cam}_")
        bpy.ops.render.render(animation=True)
    print("RENDERED", fdir)
