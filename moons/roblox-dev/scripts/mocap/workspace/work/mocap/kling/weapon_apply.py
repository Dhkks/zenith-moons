"""Put one of our weapon models in the right hand of a finished Kling take (R15 and R6) and turn it, frame by frame, to
the direction the weapon has in the source video (weapon_fit.py), then save and render the comparison (main session, Dec 2).

    blender -b --factory-startup "<take>.blend" -P weapon_apply.py -- <weapon.blend> <colour.png> <weapon-fit.json>
            <out dir> <label> [test|full] [--grip-shift m]

- The weapon file is our pipeline's model: in Blender forward is -Y, up +Z, the grip at the origin, the far end toward
  -Y. At the rest pose it sits in Roblox's sword grip: out of the fist's thumb side, pointing forward.
- The fit gives, per video frame, the weapon's direction relative to the body's torso (x toward the body's left, y up the
  spine, z = x cross y). On each rig the same torso frame is built (R15 from its shoulder, neck and hip joints, R6 from
  its rigid torso), so the weapon points the same way relative to the body as in the video.
- R15: the RightHand bone is turned about the wrist, by the smallest turn that lays the weapon along that direction, and
  keyed on every frame. The weapon rides the hand rigidly, as a Roblox tool does.
- R6 has no hand: a RightGrip bone is added under the Right Arm block at the fist (0.75 stud below the arm's centre),
  the weapon rides it, and it is keyed on every frame (in Roblox, a Motor6D grip between the arm and the tool's handle).
- Checks: at every frame the weapon's direction is measured against the target, and the hand's own vertices must still
  ride the hand bone. The scene is saved as a new file (full mode); the take's own files are not changed.
"""
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector, Matrix, Quaternion

argv = sys.argv[sys.argv.index("--") + 1:]
WEAPON, TEX, FIT, OUT, LABEL = argv[:5]
MODE = argv[5] if len(argv) > 5 and not argv[5].startswith("--") else "test"
GRIP_SHIFT = float(argv[argv.index("--grip-shift") + 1]) if "--grip-shift" in argv else 0.0
# the recipe's GripAt point, in gun space (x right, y up, z back), becomes Blender (-x, z, y)
_g = [float(v) for v in argv[argv.index("--grip-at") + 1].split(",")] if "--grip-at" in argv else [0.0, 0.0, 0.0]
GRIP_AT = Vector((-_g[0], _g[2], _g[1]))
UPRIGHT = "--upright" in argv  # guns: no cant, the top of the weapon toward the sky
WS = float(argv[argv.index("--weapon-scale") + 1]) if "--weapon-scale" in argv else 1.0  # owner: bigger guns
WSM = float(argv[argv.index("--manny-scale") + 1]) if "--manny-scale" in argv else 1.0
MANNY_FBX = argv[argv.index("--manny") + 1] if "--manny" in argv else None  # RGB MoCap's UE5 Manny export of the take
MANNY_LEN = float(argv[argv.index("--manny-length") + 1]) if "--manny-length" in argv else None  # metres, end to end
RW, RH = 960, 540  # each panel; four make a 1920 x 1080 grid
# the take's first frame in the source video (a take can start after the clip does)
_cap = os.path.join(os.path.dirname(bpy.data.filepath), "capture.json")
OFFSET = float(json.load(open(_cap, encoding="utf-8-sig")).get("offset", 0.0)) if os.path.exists(_cap) else 0.0
os.makedirs(OUT, exist_ok=True)
s = bpy.context.scene
vl = bpy.context.view_layer
R15 = bpy.data.objects["R15"]
R6 = bpy.data.objects["R6"]
FWD = Vector((0, -1, 0))
fit = json.load(open(FIT, encoding="utf-8"))
FPS_V = fit["fps"]


def wmat(arm, bone):
    return arm.matrix_world @ arm.pose.bones[bone].matrix


def deform(arm, bone):
    pb = arm.pose.bones[bone]
    return arm.matrix_world @ pb.matrix @ pb.bone.matrix_local.inverted() @ arm.matrix_world.inverted()


# ---------- the target directions, per rig frame ----------
D = np.array([f["dir_torso"] for f in fit["frames"]], float)
D /= np.linalg.norm(D, axis=1, keepdims=True)
sys.path.insert(0, os.path.dirname(os.path.abspath(sys.argv[sys.argv.index("-P") + 1])))
import anim_polish
# Smoothed in time, each video frame by its own width: wide where the weapon turns slowly, almost none in a fast swing,
# and wider for guns (owner, Dec 2: "make sure weapons dont shake ... focus on making sure it aims correctly ... rather
# than trying to follow the video"). Until then: a fixed one-frame smoothing, and straight lines between video frames,
# whose speed kinked 24 times a second.
STEADY = "--old-smoothing" not in argv
if STEADY:
    sp_v = np.zeros(len(D))
    sp_v[1:-1] = np.degrees(np.arccos(np.clip((D[2:] * D[:-2]).sum(1), -1, 1))) / 2  # degrees a video frame
    SM = (3.5, 1.0, 6.0) if UPRIGHT else (2.0, 0.4, 10.0)  # width held, width swung (video frames), speed between
    Ds = anim_polish.smooth_series(D, anim_polish.adaptive_sigmas(sp_v, *SM))
else:
    k = np.array([0.25, 0.5, 0.25])
    Ds = D.copy()
    Ds[1:-1] = k[0] * D[:-2] + k[1] * D[1:-1] + k[2] * D[2:]
Ds /= np.linalg.norm(Ds, axis=1, keepdims=True)


def target_torso(frame):
    x = (frame / s.render.fps + OFFSET) * FPS_V
    n = len(Ds)
    i1 = int(np.clip(math.floor(x), 0, n - 1))
    i2 = min(i1 + 1, n - 1)
    a = float(np.clip(x - i1, 0, 1))
    if not STEADY:
        v = Ds[i1] * (1 - a) + Ds[i2] * a
        return v / np.linalg.norm(v)
    p0, p1, p2, p3 = Ds[max(i1 - 1, 0)], Ds[i1], Ds[i2], Ds[min(i2 + 1, n - 1)]  # a curve through the video frames
    v = 0.5 * (2 * p1 + (p2 - p0) * a + (2 * p0 - 5 * p1 + 4 * p2 - p3) * a * a + (3 * p1 - p0 - 3 * p2 + p3) * a ** 3)
    return v / np.linalg.norm(v)


def torso_r15():
    L = wmat(R15, "LeftUpperArm").translation
    R = wmat(R15, "RightUpperArm").translation
    N = wmat(R15, "Head").translation
    H = 0.5 * (wmat(R15, "LeftUpperLeg").translation + wmat(R15, "RightUpperLeg").translation)
    x = (L - R).normalized()
    up = N - H
    y = (up - x * up.dot(x)).normalized()
    return x, y, x.cross(y)


def torso_r6():
    Rt = deform(R6, "Torso").to_3x3()
    x = (Rt @ Vector((1, 0, 0))).normalized()
    y = (Rt @ Vector((0, 0, 1)))
    y = (y - x * y.dot(x)).normalized()
    return x, y, x.cross(y)


def world_dir(frame_axes, t):
    x, y, z = frame_axes
    return (x * t[0] + y * t[1] + z * t[2]).normalized()


# ---------- the weapon ----------
with bpy.data.libraries.load(WEAPON, link=False) as (src, dst):
    dst.objects = [n for n in src.objects]
parts = [o for o in dst.objects if o and o.type == "MESH"]
assert parts, "no mesh in the weapon file"
for o in parts:
    s.collection.objects.link(o)
# the reload (owner, Dec 2: "for gun reload animation we have one in the game so make the magazine fall and place new
# one"): the magazine stays its own part, as the game's models keep it (their Mag track)
MAG_DROP = "--mag-drop" in argv
mag_src = None
if MAG_DROP:
    mag_src = next((o for o in parts if o.name.split(".")[0] == "Mag"), None)
    assert mag_src is not None, "--mag-drop: the weapon has no part named Mag"
    parts = [o for o in parts if o is not mag_src]
if len(parts) > 1:  # moving parts (magazine, bolt) stay put in these clips: one rigid weapon
    for o in bpy.context.selected_objects:
        o.select_set(False)
    for o in parts:
        o.select_set(True)
    body = next((o for o in parts if o.name.startswith("Body")), parts[0])
    vl.objects.active = body
    bpy.ops.object.join()
    parts = [body]
base = parts[0]
FLAT = TEX.startswith("#")  # an unpainted (clay) weapon: one flat matte colour, e.g. "#53516a"
img = None if FLAT else bpy.data.images.load(TEX)
if img:
    img.pack()
mat = bpy.data.materials.new("WeaponPaint")
try:
    mat.use_nodes = True
except Exception:
    pass
nt = mat.node_tree
bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
if bsdf is None:
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    outn = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None) or nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(bsdf.outputs[0], outn.inputs[0])
bsdf.inputs["Roughness"].default_value = 1.0
if img:
    tn = nt.nodes.new("ShaderNodeTexImage")
    tn.image = img
    nt.links.new(tn.outputs["Color"], bsdf.inputs["Base Color"])
    nt.nodes.active = tn
    mat.diffuse_color = (0.55, 0.57, 0.6, 1)
else:
    rgb = tuple((int(TEX[i:i + 2], 16) / 255) ** 2.2 for i in (1, 3, 5))
    bsdf.inputs["Base Color"].default_value = (*rgb, 1)
    mat.diffuse_color = (*rgb, 1)
mat.roughness = 1.0
base.data.materials.clear()
base.data.materials.append(mat)
if mag_src is not None:
    mag_src.data.materials.clear()
    mag_src.data.materials.append(mat)
    assert mag_src.matrix_world == Matrix.Identity(4) and base.matrix_world == Matrix.Identity(4), "parts not at the origin"
    s.collection.objects.unlink(mag_src)  # only its copies are seen


def mag_on(w, name):
    """The magazine in its well, riding the weapon object w (so a hand-off that puts w away puts it away too)."""
    m = mag_src.copy()
    s.collection.objects.link(m)
    m.name = name
    m.parent = w
    m.matrix_parent_inverse = Matrix.Identity(4)
    m.matrix_basis = Matrix.Identity(4)
    return m


def hold(grip):
    M = Matrix.Diagonal((WS, WS, WS, 1.0))  # the weapon's axes are the rig's axes at rest; scaled about its grip
    M.translation = grip - WS * GRIP_AT + Vector((0, WS * GRIP_SHIFT, 0))
    return M


def attach(arm, bone_name, M, name):
    w = base.copy()
    s.collection.objects.link(w)
    w.name = name
    b = arm.data.bones[bone_name]
    rest_parent = arm.matrix_world @ b.matrix_local @ Matrix.Translation((0, b.length, 0))
    w.parent = arm
    w.parent_type = "BONE"
    w.parent_bone = bone_name
    w.matrix_parent_inverse = rest_parent.inverted()
    w.matrix_basis = M
    return w


def rest_box(name):
    o = bpy.data.objects[name]
    pts = [o.matrix_world @ v.co for v in o.data.vertices]
    lo = Vector([min(p[i] for p in pts) for i in range(3)])
    hi = Vector([max(p[i] for p in pts) for i in range(3)])
    return (lo + hi) / 2, hi - lo


g15, _ = rest_box("R15_RightHand")
M15 = hold(g15)
w15 = attach(R15, "RightHand", M15, "R15_Weapon")

c6, size6 = rest_box("R6_BlockRightArm")
g6 = c6 + Vector((0, 0, -0.75))
# the R6 grip bone, under the Right Arm block, at the fist, pointing along the weapon at rest
R6.hide_viewport = False
R6.hide_set(False)
for o in bpy.context.selected_objects:
    o.select_set(False)
vl.objects.active = R6
R6.select_set(True)
bpy.ops.object.mode_set(mode="EDIT")
eb = R6.data.edit_bones.new("RightGrip")
inv = R6.matrix_world.inverted()
eb.head = inv @ g6
eb.tail = inv @ (g6 + FWD * 0.5)
eb.roll = 0.0
eb.parent = R6.data.edit_bones["Right Arm"]
eb.use_connect = False
bpy.ops.object.mode_set(mode="OBJECT")
pg = R6.pose.bones["RightGrip"]
pg.rotation_mode = "QUATERNION"
M6 = hold(g6)
w6 = attach(R6, "RightGrip", M6, "R6_Weapon")
MAGS = {}
if mag_src is not None:
    MAGS = {"R15": mag_on(w15, "R15_Mag"), "R6": mag_on(w6, "R6_Mag")}
bpy.data.objects.remove(base)
vl.update()


def blade_dir(w):
    return (w.matrix_world.to_3x3() @ FWD).normalized()


def turn_to(w, d, prev_up):
    """The turn that lays the weapon along d: the smallest one for a blade (the hand keeps its roll); for a gun, the
    one that also stands its top toward the sky (no cant)."""
    if not UPRIGHT:
        return blade_dir(w).rotation_difference(d), prev_up
    up = Vector((0, 0, 1))
    up = up - d * up.dot(d)
    if up.length < 0.2:  # pointing almost straight up or down: keep the last up
        up = prev_up - d * prev_up.dot(d)
    up.normalize()
    y = -d                                   # the weapon's +Y is its back
    x = y.cross(up).normalized()
    R = Matrix((x, y, up)).transposed()      # the weapon's axes in the world
    cur = w.matrix_world.to_3x3().normalized()
    return (R @ cur.inverted()).to_quaternion(), up


def turn_bone(arm, bone, Q):
    """Turn a pose bone about its own head by the world rotation Q and key its rotation."""
    pb = arm.pose.bones[bone]
    loc = pb.location.copy()
    M = arm.matrix_world @ pb.matrix
    h = M.translation.copy()
    newM = Matrix.Translation(h) @ Q.to_matrix().to_4x4() @ Matrix.Translation(-h) @ M
    pb.matrix = arm.matrix_world.inverted() @ newM
    pb.location = loc
    mode = pb.rotation_mode
    pb.keyframe_insert("rotation_quaternion" if mode == "QUATERNION" else
                       ("rotation_axis_angle" if mode == "AXIS_ANGLE" else "rotation_euler"))


# ---------- the other hand on the weapon (two-handed moments in the video) ----------
# how far along the weapon the other fist is in the video (metres), turned into studs by the weapon's own scale;
# blocky Roblox hands are a stud wide, so two fists on one handle sit at least 0.8 stud apart
ON = np.array([1.0 if f.get("other_on") else 0.0 for f in fit["frames"]])
ALONG = np.array([f.get("other_along", 0.0) for f in fit["frames"]])
kern = np.ones(7) / 7.0
ONs = np.convolve(np.pad(ON, 3, mode="edge"), kern, mode="valid")  # eases the hand on and off over ~0.3 s


def other_weight(frame):
    x = (frame / s.render.fps + OFFSET) * FPS_V
    i0 = int(np.clip(math.floor(x), 0, len(ONs) - 1))
    i1 = min(i0 + 1, len(ONs) - 1)
    a = float(np.clip(x - i0, 0, 1))
    w = ONs[i0] * (1 - a) + ONs[i1] * a
    al = ALONG[i0] * (1 - a) + ALONG[i1] * a
    return float(np.clip((w - 0.25) / 0.5, 0, 1)), float(al)


def ik_two_bone(arm, upper, lower, hand_bone, target_wrist, weight):
    """Move the wrist (head of hand_bone) toward target_wrist by weight: an analytic two-bone solve that keeps the
    elbow on the side it is on. Keys both bones."""
    S = wmat(arm, upper).translation
    E = wmat(arm, lower).translation
    W = wmat(arm, hand_bone).translation
    T = W.lerp(target_wrist, weight)
    a, b = (E - S).length, (W - E).length
    v = T - S
    dist = min(max(v.length, abs(a - b) + 1e-3), a + b - 1e-3)
    u = v.normalized()
    pole = (E - S) - u * (E - S).dot(u)
    if pole.length < 1e-4:
        pole = Vector((0, 0, -1)) - u * Vector((0, 0, -1)).dot(u)
    pole.normalize()
    ca = (a * a + dist * dist - b * b) / (2 * a * dist)
    al = math.acos(max(-1.0, min(1.0, ca)))
    E2 = S + a * (math.cos(al) * u + math.sin(al) * pole)
    turn_bone(arm, upper, (E - S).rotation_difference(E2 - S))
    vl.update()
    E3 = wmat(arm, lower).translation
    W3 = wmat(arm, hand_bone).translation
    turn_bone(arm, lower, (W3 - E3).rotation_difference(S + u * dist - E3))
    vl.update()


HAND_REACH = GRIP_AT.y - min(v.co.y for v in w15.data.vertices)  # studs from the grip to the far end
STUDS_PER_M = WS * HAND_REACH / float(fit.get("length", 1.0))
TWO_HANDS = "--no-other-hand" not in argv
# for before-and-after films (Dec 2, the owner's video): --no-turn leaves the weapon in Roblox's rest grip (the first
# try), --no-edge skips the edge-first roll, --no-clear the turn out of the body; --rigs R15,R6 renders only those
NO_TURN = "--no-turn" in argv
NO_EDGE = "--no-edge" in argv or NO_TURN
NO_CLEAR = "--no-clear" in argv or NO_TURN
ONLY = argv[argv.index("--rigs") + 1].split(",") if "--rigs" in argv else None
if NO_TURN:
    TWO_HANDS = False
lh_rest, _ = rest_box("R15_LeftHand")
la_rest, _ = rest_box("R6_BlockLeftArm")
la_hand = la_rest + Vector((0, 0, -0.75))


def other_hand(f):
    """Put the left fist on the weapon where the video has it (R15 by a two-bone reach, R6 by aiming its block)."""
    w, al = other_weight(f)
    if w <= 0 or not TWO_HANDS:
        return 0.0
    st = al * STUDS_PER_M
    st = math.copysign(max(abs(st), 0.8), st if st != 0 else -1.0)
    d = blade_dir(w15)
    C = w15.matrix_world @ GRIP_AT + d * st
    hc = deform(R15, "LeftHand") @ lh_rest
    wrist = wmat(R15, "LeftHand").translation
    ik_two_bone(R15, "LeftUpperArm", "LeftLowerArm", "LeftHand", C - (hc - wrist), w)
    if not UPRIGHT:  # both fists on one hilt: the left hand turns like the right one
        cur = wmat(R15, "LeftHand").to_quaternion()
        want = wmat(R15, "RightHand").to_quaternion()
        turn_bone(R15, "LeftHand", Quaternion().slerp(cur.rotation_difference(want), w))
        vl.update()
    d6 = blade_dir(w6)
    C6 = w6.matrix_world @ GRIP_AT + d6 * st
    top = wmat(R6, "Left Arm").translation
    hand6 = deform(R6, "Left Arm") @ la_hand
    turn_bone(R6, "Left Arm", (hand6 - top).rotation_difference(hand6.lerp(C6, w) - top))
    vl.update()
    return w


# ---------- the arm that holds the weapon, steadied where it moves slowly (its hand is turned to the target below) ----
ARM_SM = dict(slow=3.0, fast=0.6, v0_deg=3.0) if UPRIGHT else dict(slow=2.0, fast=0.5, v0_deg=5.0)
if STEADY:
    STEADIED = {"R15": anim_polish.adaptive_smooth(R15, {"RightUpperArm", "RightLowerArm"}, **ARM_SM),
                "R6": anim_polish.adaptive_smooth(R6, {"Right Arm"}, **ARM_SM)}
    vl.update()
    print("STEADY arm keys", json.dumps(STEADIED), flush=True)

# ---------- key every frame ----------
pb15 = R15.pose.bones["RightHand"]
turns15, err15, err6, on_w = [], [], [], []
frames = list(range(s.frame_start, s.frame_end + 1))
# hand-offs (a reload): where the fists are further apart than HANDOFF metres in the video, the weapon hand is away
# (fetching a magazine) and the other hand carries the weapon, frozen in the hold it had at the release
HANDOFF = float(argv[argv.index("--handoff") + 1]) if "--handoff" in argv else None
GAP = np.array([f.get("fist_gap", 0.0) for f in fit["frames"]])
away = set()
if HANDOFF:
    for f in frames:
        x = int(np.clip(round((f / s.render.fps + OFFSET) * FPS_V), 0, len(GAP) - 1))
        if GAP[x] > HANDOFF:
            away.add(f)
    runs, cur = [], []
    for f in frames:
        if f in away:
            cur.append(f)
        elif cur:
            runs.append(cur); cur = []
    if cur:
        runs.append(cur)
    away = set(f for r_ in runs if len(r_) >= 12 for f in r_)  # a fifth of a second at least
WINDOWS = []
for f in frames:
    if f in away and (not WINDOWS or WINDOWS[-1][1] != f - 1):
        WINDOWS.append([f, f])
    elif f in away:
        WINDOWS[-1][1] = f
print("HANDOFF windows", WINDOWS, flush=True)
up15 = up6 = Vector((0, 0, 1))
for f in frames:
    s.frame_set(f)
    if f in away:
        continue
    t = target_torso(f)
    d15 = world_dir(torso_r15(), t)
    if NO_TURN:
        turns15.append(0.0)
        continue
    Q, up15 = turn_to(w15, d15, up15)
    turns15.append(math.degrees(Q.angle))
    turn_bone(R15, "RightHand", Q)
    d6 = world_dir(torso_r6(), t)
    vl.update()
    Q6, up6 = turn_to(w6, d6, up6)
    turn_bone(R6, "RightGrip", Q6)
    vl.update()
    on_w.append(other_hand(f))
    err15.append(math.degrees(blade_dir(w15).angle(d15)))
    err6.append(math.degrees(blade_dir(w6).angle(d6)))

# check again from the keys alone (fresh evaluation of every 5th frame) and that the hand's vertices ride the hand
chk15, chk6, verr = [], [], 0.0
hand = bpy.data.objects["R15_RightHand"]
rest_h = [hand.matrix_world @ v.co for v in hand.data.vertices]
for f in frames[::5]:
    if f in away:
        continue
    s.frame_set(f)
    t = target_torso(f)
    chk15.append(math.degrees(blade_dir(w15).angle(world_dir(torso_r15(), t))))
    chk6.append(math.degrees(blade_dir(w6).angle(world_dir(torso_r6(), t))))
    Dm = deform(R15, "RightHand")
    ev = hand.evaluated_get(bpy.context.evaluated_depsgraph_get())
    for p0, v in zip(rest_h, ev.data.vertices):
        verr = max(verr, ((Dm @ p0) - (ev.matrix_world @ v.co)).length)
report = dict(label=LABEL, frames=len(frames), hand_turn_deg=dict(median=float(np.median(turns15)), p90=float(np.percentile(turns15, 90)),
              max=float(np.max(turns15))), weapon_error_deg=dict(r15_max=float(max(chk15)), r6_max=float(max(chk6))),
              hand_vertices_off_bone=float(verr), other_hand_frames=int(sum(1 for x in on_w if x > 0.5)),
              studs_per_m=float(STUDS_PER_M))
print("APPLY", json.dumps(report), flush=True)
assert NO_TURN or (max(chk15) < 1.0 and max(chk6) < 1.0 and verr < 1e-3), report
json.dump(report, open(os.path.join(OUT, "apply-report.json"), "w"), indent=1)

# ---------- the Unreal mannequin (Manny), from RGB MoCap's own retarget of the take ----------
MAN, wm = None, None
if MANNY_FBX:
    from bpy_extras import anim_utils
    before = set(bpy.data.objects)
    fps0, fs0, fe0 = s.render.fps, s.frame_start, s.frame_end
    bpy.ops.import_scene.fbx(filepath=MANNY_FBX)
    s.render.fps, s.frame_start, s.frame_end = fps0, fs0, fe0
    new = [o for o in bpy.data.objects if o not in before]
    MAN = next(o for o in new if o.type == "ARMATURE")
    MAN.name = "Manny"
    man_meshes = [o for o in new if o.type == "MESH"]
    for o in man_meshes:
        o.name = "Manny_" + o.name
    # its keys sit one per capture frame from frame 1: lay them over the take's frames in this scene
    cb = anim_utils.action_get_channelbag_for_slot(MAN.animation_data.action, MAN.animation_data.action_slot)
    ks = [k.co.x for fc in cb.fcurves for k in fc.keyframe_points]
    k0, k1 = min(ks), max(ks)
    ratio = (fe0 - fs0) / max(1.0, k1 - k0)
    for fc in cb.fcurves:
        for k in fc.keyframe_points:
            for attr in ("co", "handle_left", "handle_right"):
                v = getattr(k, attr)
                v.x = fs0 + (v.x - k0) * ratio
        fc.update()
    vl.update()
    print(f"MANNY keys {k0:.0f}-{k1:.0f} laid over frames {fs0}-{fe0} (x{ratio:.3f})", flush=True)

    def rest_world(bone):
        return MAN.matrix_world @ MAN.data.bones[bone].head_local

    man_h = max((o.matrix_world @ v.co).z for o in man_meshes for v in o.data.vertices)
    r15_h = max((o.matrix_world @ v.co).z for o in bpy.data.objects if o.type == "MESH" and o.name.startswith("R15_")
                and o.name != "R15_Weapon" for v in o.data.vertices)
    SM = man_h / r15_h  # the weapon, at Manny's size as it is at the R15's
    if MANNY_LEN:  # or at a real weapon's size on a real-sized body
        ys = [v.co.y for v in w15.data.vertices]
        SM = MANNY_LEN / (max(ys) - min(ys))
    SM *= WSM
    gm = 0.35 * rest_world("hand_r") + 0.65 * rest_world("middle_01_r")
    wm = w15.copy()
    s.collection.objects.link(wm)
    wm.name = "Manny_Weapon"
    if mag_src is not None:
        MAGS["MANNY"] = mag_on(wm, "Manny_Mag")
    b = MAN.data.bones["hand_r"]
    wm.parent, wm.parent_type, wm.parent_bone = MAN, "BONE", "hand_r"
    wm.matrix_parent_inverse = (MAN.matrix_world @ b.matrix_local @ Matrix.Translation((0, b.length, 0))).inverted()
    Mm = Matrix.Diagonal((SM, SM, SM, 1.0))
    Mm.translation = gm - SM * GRIP_AT + Vector((0, SM * GRIP_SHIFT, 0))
    wm.matrix_basis = Mm
    vl.update()

    def torso_man():
        L, R = wmat(MAN, "upperarm_l").translation, wmat(MAN, "upperarm_r").translation
        N = wmat(MAN, "neck_01").translation
        H = 0.5 * (wmat(MAN, "thigh_l").translation + wmat(MAN, "thigh_r").translation)
        x = (L - R).normalized()
        up = N - H
        y = (up - x * up.dot(x)).normalized()
        return x, y, x.cross(y)

    if STEADY:
        anim_polish.adaptive_smooth(MAN, {"upperarm_r", "lowerarm_r"}, **ARM_SM)
        vl.update()
    upm = Vector((0, 0, 1))
    chk_m = []
    for f in frames:
        s.frame_set(f)
        if f in away:
            continue
        dm = world_dir(torso_man(), target_torso(f))
        if not NO_TURN:
            Q, upm = turn_to(wm, dm, upm)
            turn_bone(MAN, "hand_r", Q)
            vl.update()
        w, al = other_weight(f)
        if w > 0 and TWO_HANDS:  # the left fist on the hilt or handguard, a real hand's width apart at least
            st = math.copysign(max(abs(al), 0.09), al if al != 0 else -1.0)
            C = wm.matrix_world @ GRIP_AT + blade_dir(wm) * st
            fist_l = 0.35 * wmat(MAN, "hand_l").translation + 0.65 * wmat(MAN, "middle_01_l").translation
            ik_two_bone(MAN, "upperarm_l", "lowerarm_l", "hand_l", C - (fist_l - wmat(MAN, "hand_l").translation), w)
        chk_m.append(math.degrees(blade_dir(wm).angle(dm)))
    print("MANNY weapon error max %.3f deg, weapon scale %.3f" % (max(chk_m), SM), flush=True)
    assert NO_TURN or max(chk_m) < 1.0
    report["manny_weapon_error_deg"] = float(max(chk_m))
    json.dump(report, open(os.path.join(OUT, "apply-report.json"), "w"), indent=1)

def hand_off(w, arm, bone, tag):
    """For each window: a copy of w on the other hand, holding w's pose at the release; the two swap by keyed scale."""
    sc = w.scale.copy()
    for k, (a_, b_) in enumerate(WINDOWS):
        s.frame_set(max(s.frame_start, a_ - 1))
        vl.update()
        c = w.copy()
        c.animation_data_clear()  # its own keys, not w's action
        s.collection.objects.link(c)
        c.name = f"{tag}_Weapon_Other{k}"
        c.parent, c.parent_type, c.parent_bone = arm, "BONE", bone
        c.matrix_parent_inverse = Matrix.Identity(4)
        vl.update()
        c.matrix_world = w.matrix_world.copy()
        vl.update()
        csc = c.scale.copy()
        for obj, on, off in ((w, (0, 0, 0), sc), (c, csc, (0, 0, 0))):
            for fr, val in ((s.frame_start, off), (a_, on), (b_ + 1, off)):
                obj.scale = val
                obj.keyframe_insert("scale", frame=fr)
        for fc in anim_fcurves(c) + anim_fcurves(w):
            if fc.data_path == "scale":
                for kp in fc.keyframe_points:
                    kp.interpolation = "CONSTANT"


def anim_fcurves(obj):
    from bpy_extras import anim_utils as au
    ad = obj.animation_data
    if not ad or not ad.action:
        return []
    return list(au.action_get_channelbag_for_slot(ad.action, ad.action_slot).fcurves)


# ---------- no stabbing himself (owner, Dec 2: "make sure he isnt stabbing himself") ----------
# Each frame, points along the blade (past the hilt) are tested against the body: R15 and R6 parts as their own boxes
# moved by their bones, Manny as capsules between joints. Where any is inside, the weapon turns by the smallest angle
# that clears the body (searched in rings of 6 degrees round its direction), so it stays as near the video as it can.
def boxes(prefix, arm, skip, pad=0.04):
    out = []
    for o in bpy.data.objects:
        if o.type != "MESH" or not o.name.startswith(prefix) or "Weapon" in o.name or o.name in skip:
            continue
        bone = next((g.name for g in o.vertex_groups if g.name in arm.pose.bones), o.name[len(prefix):])
        if bone not in arm.pose.bones:
            continue
        pts = [o.matrix_world @ v.co for v in o.data.vertices]
        pv = Vector((pad, pad, pad))
        out.append((bone, Vector([min(p[i] for p in pts) for i in range(3)]) - pv,
                    Vector([max(p[i] for p in pts) for i in range(3)]) + pv))
    return out


def hits_boxes(arm, parts, pts):
    for bone, lo, hi in parts:
        Dinv = deform(arm, bone).inverted()
        for p in pts:
            q = Dinv @ p
            if lo.x <= q.x <= hi.x and lo.y <= q.y <= hi.y and lo.z <= q.z <= hi.z:
                return True
    return False


CAPS = [("pelvis", "spine_03", .15), ("spine_03", "neck_01", .16), ("neck_01", "head", .07), ("head", "head", .12),
        ("thigh_l", "calf_l", .09), ("calf_l", "foot_l", .065), ("thigh_r", "calf_r", .09), ("calf_r", "foot_r", .065),
        ("upperarm_l", "lowerarm_l", .06), ("upperarm_r", "lowerarm_r", .06)]


def hits_caps(pts, skip_left):
    for a, b, r in CAPS:
        if skip_left and a.endswith("_l") and a.startswith("upperarm"):
            continue
        A, Bp = wmat(MAN, a).translation, wmat(MAN, b).translation
        AB = Bp - A
        L2 = max(AB.length_squared, 1e-9)
        for p in pts:
            t_ = max(0.0, min(1.0, (p - A).dot(AB) / L2))
            if (p - (A + AB * t_)).length < r:
                return True
    return False


NPTS = 24  # points along the blade, 0.3 of its reach to its end (12 missed a corner between two, Dec 2)


def blade_pts(w, reach):
    g = w.matrix_world @ GRIP_AT
    d = blade_dir(w)
    return g, d, [g + d * (reach * k) for k in np.linspace(0.3, 1.0, NPTS)]


def screen_of(v, view):
    return v - view * v.dot(view)


def clear_turn(w, test, reach, prefer=None, view=None):
    """The world turn that takes the blade out of the body at the least cost, searched in rings of 6 degrees round its
    direction up to 90. Seen along `view` (the camera the figures are filmed through, as in the video), the cost is
    how far its line turns on screen, plus 0.3 of the turn itself, plus a charge where it would point into or out of
    the screen. So a turn toward or away from the camera, which keeps the line the video shows, comes first: that lean
    is what a single camera can't see, and was capped at 40 degrees (Dec 2: the sword's blade, behind the head in the
    video, went through the head, and the old smallest turn swung it 105 degrees off the video's line). `prefer`, the
    last frame's turn, is charged against too, so neighbours turn alike. None: already out. False: nothing clears."""
    g, d, pts = blade_pts(w, reach)
    if not test(pts):
        return None
    ax0 = d.orthogonal().normalized()
    axes = [Quaternion(d, 2 * math.pi * k / 16) @ ax0 for k in range(16)]
    sd = screen_of(d, view) if view is not None else None
    if view is not None:
        a = d.cross(view)
        if a.length > 0.05:
            axes += [a.normalized(), -a.normalized()]
    best = None
    for ang in range(6, 96, 6):
        if best is not None and 0.3 * ang >= best[0]:
            break
        for axis in axes:
            nd = Quaternion(axis, math.radians(ang)) @ d
            q = d.rotation_difference(nd)
            if view is None or sd.length < 0.2:
                cost = 1.3 * ang
            else:
                sn = screen_of(nd, view)
                dev = math.degrees(sn.angle(sd)) if sn.length > 1e-4 else 90.0
                cost = dev + 0.3 * ang + 40.0 * max(0.0, 0.4 - sn.length)
            if prefer is not None:
                cost += 0.2 * math.degrees(q.rotation_difference(prefer).angle)
            if best is not None and cost >= best[0]:
                continue
            if not test([g + nd * (reach * s_) for s_ in np.linspace(0.3, 1.0, NPTS)]):
                best = (cost, q)
    return best[1] if best is not None else False


# The turn out of the body runs last, after the feet are planted and the keys polished: run before them, the polish
# read its one-frame turns as twitches and took them out again, and the planted legs moved into the blade (measured
# Dec 2 on the sword: 55 R15, 101 R6 and 52 Manny frames still inside after the old order). Each turn eases in and out
# over EASE frames either side, so it never twitches; rounds repeat until no frame is in (a turn moves its neighbours).
EASE = 6


def ease_clear(w, arm, bone, test_at, reach, rounds=8, view=None, regrip=None):
    """regrip(f): puts the other fist back on the turned weapon at frame f where the video has both hands on it,
    inside each round, so the next round tests the arm where it ends up. Returns (frames turned, frames no turn
    clears, frames regripped)."""
    turned, stuck, regripped = set(), [], set()
    if NO_CLEAR:
        return turned, stuck, regripped
    for _ in range(rounds):
        need, stuck, prev = {}, [], None
        for f in frames:
            if f in away:
                continue
            s.frame_set(f)
            q = clear_turn(w, test_at(f), reach, prev, view)
            if q is None or q is False:
                if q is False:
                    stuck.append(f)
                prev = None
                continue
            need[f] = prev = q
        if not need:
            break
        share = {}
        for f, q in need.items():
            for g_ in range(f - EASE, f + EASE + 1):
                if g_ < s.frame_start or g_ > s.frame_end or g_ in away:
                    continue
                x = 1.0 - abs(g_ - f) / (EASE + 1)
                x = x * x * (3 - 2 * x)
                if g_ not in share or q.angle * x > share[g_][0]:
                    share[g_] = (q.angle * x, Quaternion().slerp(q, x))
        for f, q in need.items():  # a frame that is in takes its own turn: a neighbour's could lean another way
            share[f] = (q.angle, q)
        for g_ in sorted(share):
            s.frame_set(g_)
            turn_bone(arm, bone, share[g_][1])
            vl.update()
            turned.add(g_)
            if regrip is not None and regrip(g_):
                regripped.add(g_)
    # held, the turns out of the body are smoothed too: a blade resting on a shoulder needed a slightly different turn
    # every frame and wobbled (the greatsword, Dec 2: 12 degrees on single held frames of R6 and Manny)
    if STEADY and turned:
        anim_polish.adaptive_smooth(arm, {bone}, slow=3.0, fast=0.6, v0_deg=4.0)
        vl.update()
    # last touches, unchecked by any round so far: a turned frame still in takes its own turn, alone (Dec 2: the
    # last round's eased turns left the sword's R6 blade in the head on 3 frames)
    for _ in range(3):
        stuck, prev, touched = [], None, 0
        for f in sorted(turned):
            s.frame_set(f)
            q = clear_turn(w, test_at(f), reach, prev, view)
            if q is None or q is False:
                if q is False:
                    stuck.append(f)
                prev = None
                continue
            turn_bone(arm, bone, q)
            vl.update()
            touched += 1
            prev = q
            if regrip is not None and regrip(f):
                regripped.add(f)
        if not touched:
            break
    return turned, stuck, regripped


R15_REACH = HAND_REACH * WS


# ---------- swords cut with the edge (owner, Dec 2: "make sure he is swinging with swords cutting side always") ----------
# Where the blade swings (its tip moving across its own line faster than 2 units a second, fully by 6), it rolls about
# its own length so the nearer of its two edges faces the way it moves. A roll keeps where it points.
ROLL_HOLD = 0.985  # between swings the roll stays, easing back by 1.5% a frame (half gone in about 0.75 s)
ROLL_MAX = math.radians(120)  # a wrist turns no further


def edge_lead(w, arm, bone, reach):
    tips = []
    for f in frames:
        s.frame_set(f)
        g, d, _ = blade_pts(w, reach)
        tips.append(g + d * reach)
    if not STEADY:  # the first way: each frame on its own, the nearer edge (its roll could flip and flicker)
        turned = 0
        for i, f in enumerate(frames):
            if f in away or i == 0 or i == len(frames) - 1:
                continue
            v = (tips[i + 1] - tips[i - 1]) * (s.render.fps / 2.0)
            s.frame_set(f)
            d = blade_dir(w)
            vp = v - d * v.dot(d)
            wgt = min(1.0, max(0.0, (vp.length - 2.0) / 4.0))
            wgt = wgt * wgt * (3 - 2 * wgt)
            if wgt <= 0:
                continue
            t_ = vp.normalized()
            e = w.matrix_world.to_3x3().normalized() @ Vector((0, 0, 1))
            e = (e - d * e.dot(d)).normalized()
            if e.dot(t_) < 0:
                e = -e
            ang = math.atan2(e.cross(t_).dot(d), e.dot(t_))
            if abs(ang) < math.radians(3):
                continue
            turn_bone(arm, bone, Quaternion(d, ang * wgt))
            vl.update()
            turned += 1
        return turned
    # Now (owner, Dec 2: the greatsword "needs slight adjustments so it doesnt shake and swings with bladed side"): the
    # roll each frame wants is worked out first, then given out smoothly. Of the two edges, the one nearer the roll
    # already given leads (the blade never flips to its other edge mid-swing), within what a wrist can turn; between
    # swings the roll holds and eases back; and the whole roll is smoothed in time, so the flat never flickers.
    want, prev, tipspeed = {}, 0.0, {}
    for i, f in enumerate(frames):
        if f in away or i == 0 or i == len(frames) - 1:
            continue
        v = (tips[i + 1] - tips[i - 1]) * (s.render.fps / 2.0)
        s.frame_set(f)
        d = blade_dir(w)
        vp = v - d * v.dot(d)
        tipspeed[f] = vp.length
        wgt = min(1.0, max(0.0, (vp.length - 2.0) / 4.0))
        wgt = wgt * wgt * (3 - 2 * wgt)
        ang = prev
        if wgt > 0:
            t_ = vp.normalized()
            e = w.matrix_world.to_3x3().normalized() @ Vector((0, 0, 1))
            e = (e - d * e.dot(d)).normalized()
            a0 = math.atan2(e.cross(t_).dot(d), e.dot(t_))  # turns +e onto the motion; a0 +- pi turns -e onto it
            cands = [c for c in (a0, a0 - math.pi, a0 + math.pi) if abs(c) <= ROLL_MAX] or [min((a0, a0 - math.pi, a0 + math.pi), key=abs)]
            ang = min(cands, key=lambda c: abs(c - prev))
        r_ = wgt * ang + (1 - wgt) * prev * ROLL_HOLD
        want[f] = r_
        prev = r_
    fs = sorted(want)
    if not fs:
        return 0
    # wide where the blade is slow (no flicker), almost none mid-swing (a fixed 2.5 frames lagged the start of each
    # swing: the edge led on 76 to 82% of the greatsword's swing frames instead of 89 to 94)
    sig = anim_polish.adaptive_sigmas([tipspeed[f] for f in fs], 3.0, 0.5, 8.0)
    sm = anim_polish.smooth_series(np.array([[want[f]] for f in fs]), sig)[:, 0]
    turned = 0
    for f, r_ in zip(fs, sm):
        if abs(r_) < math.radians(0.5):
            continue
        s.frame_set(f)
        turn_bone(arm, bone, Quaternion(blade_dir(w), float(r_)))
        vl.update()
        turned += 1
    return turned


if not UPRIGHT and not NO_EDGE:
    EDGE ={"R15": edge_lead(w15, R15, "RightHand", R15_REACH), "R6": edge_lead(w6, R6, "RightGrip", R15_REACH)}
    if MAN is not None:
        EDGE["Manny"] = edge_lead(wm, MAN, "hand_r", HAND_REACH * SM)
    print("EDGE frames rolled so the edge leads the swing", json.dumps(EDGE), flush=True)
    report["edge"] = EDGE

sys.path.insert(0, os.path.dirname(os.path.abspath(sys.argv[sys.argv.index("-P") + 1])))
import anim_polish
PLANT = {"R15": anim_polish.plant_feet(R15, [("two", ("LeftUpperLeg", "LeftLowerLeg", "LeftFoot"), "R15_LeftFoot"),
                                             ("two", ("RightUpperLeg", "RightLowerLeg", "RightFoot"), "R15_RightFoot")],
                                        speed=2.5, min_frames=6)}  # held whenever down, sliding or not (R6 keeps its own locks)
print("PLANT frames held", json.dumps(PLANT), flush=True)
POLISH = {"R15": anim_polish.polish(R15, sigma=1.0, smooth_bones={"RightHand", "LeftUpperArm", "LeftLowerArm", "LeftHand"},
                                    roots=("HumanoidRootPart", "LowerTorso")),
          "R6": anim_polish.polish(R6, sigma=1.0, smooth_bones={"RightGrip", "Left Arm"}, roots=("HumanoidRootPart", "Torso"))}
if MAN is not None:
    POLISH["Manny"] = anim_polish.polish(MAN, sigma=1.0, smooth_bones={"hand_r", "upperarm_l", "lowerarm_l", "hand_l"},
                                         spike_loc=6.0, roots=("root", "pelvis"))
after = []
for f in frames[::5]:
    if f in away:
        continue
    s.frame_set(f)
    t_ = target_torso(f)
    after.append(math.degrees(blade_dir(w15).angle(world_dir(torso_r15(), t_))))
POLISH["weapon_error_after_smoothing_deg"] = dict(median=float(np.median(after)), max=float(max(after)))
print("POLISH", json.dumps(POLISH), flush=True)
report["polish"] = POLISH

NV = len(fit["frames"])
# each video frame's frame in this scene (the take starts OFFSET seconds into the video); None outside the take
VFR = []
for i in range(NV):
    f = int(round((i / FPS_V - OFFSET) * s.render.fps))
    VFR.append(f if s.frame_start <= f <= s.frame_end else None)
inside = [i for i in range(NV) if VFR[i] is not None]
# the source video's own camera, in each figure's world: the rotation that best carries the body's torso frame as the
# camera saw it (SAM) onto that figure's torso frame, over the take; seen through it the figures stand as in the video
# (Manny's FBX lives in RGB MoCap's world, turned differently from the Roblox rigs' scene, so each gets its own).
# Worked out before the turn out of the body, which keeps the line the camera sees where it can.
def view_for(torso_fn):
    if not all("torso_cam" in fr for fr in fit["frames"]):
        DR = Vector((0.49207461561882443, -0.863288799331271, 0.11222754391306523)).normalized()  # Ropilot's camera
        f = -DR
        r = f.cross(Vector((0, 0, 1))).normalized()
        return f, r, r.cross(f).normalized(), "Ropilot's chapter camera"
    Msum = np.zeros((3, 3))
    for i in inside[::2]:
        s.frame_set(VFR[i])
        x, y, z = torso_fn()
        Tr = np.array([x[:], y[:], z[:]])                     # rows: torso axes in this figure's world
        Tc = np.array(fit["frames"][i]["torso_cam"])           # rows: torso axes in the camera
        Msum += Tr.T @ Tc                                      # camera vector -> torso coordinates -> figure's world
    U, _, Vt = np.linalg.svd(Msum)
    Wm = Matrix((U @ np.diag([1, 1, np.sign(np.linalg.det(U @ Vt))]) @ Vt).tolist())
    f = Wm @ Vector((0, 0, 1))
    f = Vector((f.x, f.y, 0)).normalized()  # held level, as the real camera is (FlowHMR's floor fit)
    up = Vector((0, 0, 1))
    return f, f.cross(up).normalized(), up, "the video's camera, level"


views = {"roblox": view_for(torso_r15)}
if MAN is not None:
    views["manny"] = view_for(torso_man)
for g, v in views.items():
    print("VIEW", g, v[3], "looks along", tuple(round(c, 3) for c in v[0]), flush=True)
VIEW = views["roblox"][3]


# ---------- no stabbing himself, last (see EASE) ----------
def two_at(f):
    return TWO_HANDS and other_weight(f)[0] > 0.3


def manny_left(f):
    """Manny's left fist back on the weapon (as when keyed), after a turn moved the weapon."""
    w_, al = other_weight(f)
    if w_ > 0 and TWO_HANDS:
        st = math.copysign(max(abs(al), 0.09), al if al != 0 else -1.0)
        C = wm.matrix_world @ GRIP_AT + blade_dir(wm) * st
        fist_l = 0.35 * wmat(MAN, "hand_l").translation + 0.65 * wmat(MAN, "middle_01_l").translation
        ik_two_bone(MAN, "upperarm_l", "lowerarm_l", "hand_l", C - (fist_l - wmat(MAN, "hand_l").translation), w_)


p15 = boxes("R15_", R15, {"R15_RightHand", "R15_RightLowerArm"})
p15_two = [x for x in p15 if x[0] not in ("LeftHand", "LeftLowerArm")]
p6 = boxes("R6_", R6, {"R6_BlockRightArm"})
p6_two = [x for x in p6 if x[0] != "Left Arm"]
moved, stuck = {}, {}
VR = views["roblox"][0]


def regrip_roblox(f):  # a fully two-handed frame takes its left fist back onto the turned weapon (R15 and R6)
    if TWO_HANDS and other_weight(f)[0] >= 0.999:
        other_hand(f)
        return True
    return False


def regrip_manny(f):
    if TWO_HANDS and other_weight(f)[0] >= 0.999:
        manny_left(f)
        vl.update()
        return True
    return False


t15, stuck["R15"], g15_ = ease_clear(w15, R15, "RightHand",
                                     lambda f: (lambda pts, P=(p15_two if two_at(f) else p15): hits_boxes(R15, P, pts)),
                                     R15_REACH, view=VR, regrip=regrip_roblox)
t6, stuck["R6"], g6_ = ease_clear(w6, R6, "RightGrip",
                                  lambda f: (lambda pts, P=(p6_two if two_at(f) else p6): hits_boxes(R6, P, pts)),
                                  R15_REACH, view=VR, regrip=regrip_roblox)
moved["R15"], moved["R6"] = len(t15), len(t6)
regrip = len(g15_ | g6_)
if MAN is not None:
    tm, stuck["Manny"], gm_ = ease_clear(wm, MAN, "hand_r", lambda f: (lambda pts, T=two_at(f): hits_caps(pts, T)),
                                         HAND_REACH * SM, view=views["manny"][0], regrip=regrip_manny)
    moved["Manny"] = len(tm)
    regrip += len(gm_)
# checked again with no pad round the body: frames the blade is still inside
q15 = boxes("R15_", R15, {"R15_RightHand", "R15_RightLowerArm"}, pad=0.0)
q15_two = [x for x in q15 if x[0] not in ("LeftHand", "LeftLowerArm")]
q6 = boxes("R6_", R6, {"R6_BlockRightArm"}, pad=0.0)
q6_two = [x for x in q6 if x[0] != "Left Arm"]
inside_after = {"R15": 0, "R6": 0, "Manny": 0}
fin = []
for f in frames:
    if f in away:
        continue
    s.frame_set(f)
    two = two_at(f)
    inside_after["R15"] += hits_boxes(R15, q15_two if two else q15, blade_pts(w15, R15_REACH)[2])
    inside_after["R6"] += hits_boxes(R6, q6_two if two else q6, blade_pts(w6, R15_REACH)[2])
    if MAN is not None:
        inside_after["Manny"] += hits_caps(blade_pts(wm, HAND_REACH * SM)[2], two)
    bd, td = blade_dir(w15), world_dir(torso_r15(), target_torso(f))
    sb, st_ = screen_of(bd, VR), screen_of(td, VR)
    fin.append((f, math.degrees(bd.angle(td)),
                math.degrees(sb.angle(st_)) if sb.length > 0.2 and st_.length > 0.2 else 0.0))
far = [[f, round(e3, 1), round(es, 1)] for f, e3, es in fin if e3 > 20.0 or es > 10.0]
json.dump(dict(over_20_deg_or_10_on_screen=far, turned_R15=sorted(t15), turned_R6=sorted(t6)),
          open(os.path.join(OUT, "clear-frames.json"), "w"))
scr = [es for _, _, es in fin]
fin = [e3 for _, e3, _ in fin]
report["weapon_error_final_on_screen_deg"] = dict(median=float(np.median(scr)), p90=float(np.percentile(scr, 90)),
                                                  max=float(max(scr)))
moved.update(stuck={k: len(v) for k, v in stuck.items()}, inside_after=inside_after, regripped=regrip, ease=EASE)
print("CLEAR frames turned out of the body, eased", json.dumps(moved), flush=True)
report["clearance"] = moved
report["weapon_error_final_deg"] = dict(median=float(np.median(fin)), p90=float(np.percentile(fin, 90)),
                                        max=float(max(fin)))
print("FINAL weapon error", json.dumps(report["weapon_error_final_deg"]), "on screen",
      json.dumps(report["weapon_error_final_on_screen_deg"]), flush=True)
json.dump(report, open(os.path.join(OUT, "apply-report.json"), "w"), indent=1)

if WINDOWS:
    hand_off(w15, R15, "LeftHand", "R15")
    hand_off(w6, R6, "Left Arm", "R6")
    if MAN is not None:
        hand_off(wm, MAN, "hand_l", "Manny")
    print("HANDOFF copies made for", len(WINDOWS), "window(s)", flush=True)


# ---------- the magazine (owner, Dec 2: "make the magazine fall and place new one") ----------
# At each hand-off the magazine in the well drops: it keeps a little of the rifle's motion, falls under gravity
# tumbling about its thin side, lands and settles flat on the floor, where it stays. A new one appears in the free hand
# where that hand is furthest from the rifle (the pouch), rides the hand back, and from when the hand is within reach
# of the well it slides in; once the rifle is back in both hands, the rifle's own magazine is the new one.
def mag_reload():
    vs = mag_src.data.vertices
    lo = Vector([min(v.co[i] for v in vs) for i in range(3)])
    hi = Vector([max(v.co[i] for v in vs) for i in range(3)])
    c_loc = (lo + hi) / 2
    corners = [Vector((x, y, z)) for x in (lo.x, hi.x) for y in (lo.y, hi.y) for z in (lo.z, hi.z)]

    def ev_z(names, fr):
        out = []
        for f in fr:
            s.frame_set(f)
            dg = bpy.context.evaluated_depsgraph_get()
            for nm in names:
                ev = bpy.data.objects[nm].evaluated_get(dg)
                mw = ev.matrix_world
                out += [(mw @ v.co).z for v in ev.data.vertices]
        return out

    body = {"R15": [o.name for o in bpy.data.objects if o.type == "MESH" and o.name.startswith("R15_")
                    and "Weapon" not in o.name and "Mag" not in o.name],
            "R6": [o.name for o in bpy.data.objects if o.type == "MESH" and o.name.startswith("R6_")
                   and "Weapon" not in o.name and "Mag" not in o.name]}
    feet = {"R15": ["R15_LeftFoot", "R15_RightFoot"], "R6": ["R6_BlockLeftLeg", "R6_BlockRightLeg"]}
    hand = {"R15": lambda: wmat(R15, "RightHand"), "R6": lambda: wmat(R6, "Right Arm")}
    fist = {"R15": lambda: deform(R15, "RightHand") @ g15, "R6": lambda: deform(R6, "Right Arm") @ g6}
    if MAN is not None and "MANNY" in MAGS:
        mb = [o.name for o in man_meshes]
        body["MANNY"], feet["MANNY"] = mb, mb
        hand["MANNY"] = lambda: wmat(MAN, "hand_r")
        fist["MANNY"] = lambda: 0.35 * wmat(MAN, "hand_r").translation + 0.65 * wmat(MAN, "middle_01_r").translation
    zs = ev_z(body["R15"], [s.frame_start])
    ups = {k: (max(zs) - min(zs)) / 1.75 for k in ("R15", "R6")}  # units a metre: a person-sized fall
    if "MANNY" in body:
        zm = ev_z(body["MANNY"], [s.frame_start])
        ups["MANNY"] = (max(zm) - min(zm)) / 1.75
    every = list(range(s.frame_start, s.frame_end + 1, 10))
    report_mag = {}

    def key(o, f, M=None, hide=False):
        if M is not None:
            o.matrix_world = M
        if hide:
            o.scale = (0, 0, 0)
        for p in ("location", "rotation_quaternion", "scale"):
            o.keyframe_insert(p, frame=f)

    for tag, inwell in MAGS.items():
        floor = min(ev_z(feet[tag], every))
        g = 9.81 * ups[tag]
        for k, (a_, b_) in enumerate(WINDOWS):
            copy = bpy.data.objects[f"{'Manny' if tag == 'MANNY' else tag}_Weapon_Other{k}"]
            # the old one drops
            s.frame_set(max(s.frame_start, a_ - 3))
            p_before = inwell.matrix_world.translation.copy()
            s.frame_set(a_ - 1)
            loc0, rot0, sc0 = inwell.matrix_world.decompose()
            v0 = (loc0 - p_before) * (s.render.fps / 2.0) * 0.4 + Vector((0, 0, -0.6 * ups[tag]))
            side = (rot0 @ Vector((1, 0, 0))).normalized()
            d = mag_src.copy()
            s.collection.objects.link(d)
            d.name = f"{'Manny' if tag == 'MANNY' else tag}_MagDropped{k}"
            d.rotation_mode = "QUATERNION"
            key(d, s.frame_start, Matrix.Translation(loc0), hide=True)
            key(d, a_ - 1, Matrix.Translation(loc0), hide=True)
            land = None
            for f in range(a_, s.frame_end + 1):
                t = (f - a_) / s.render.fps
                if land is None:
                    q = Quaternion(side, 5.0 * t) @ rot0
                    p = loc0 + v0 * t + Vector((0, 0, -0.5 * g * t * t))
                    low = min((p + q @ Vector((c.x * sc0.x, c.y * sc0.y, c.z * sc0.z))).z for c in corners)
                    if low <= floor:
                        p.z += floor - low
                        land = (f, q.copy(), p.copy())
                if land is not None:  # settles flat, its thin side down, its length along the floor as it fell
                    u = min(1.0, (f - land[0]) / 6.0)
                    u = u * u * (3 - 2 * u)
                    xw = land[1] @ Vector((1, 0, 0))
                    xw = Vector((0, 0, 1.0 if xw.z >= 0 else -1.0))
                    zw = land[1] @ Vector((0, 0, 1))
                    zw.z = 0
                    zw = zw.normalized() if zw.length > 1e-6 else Vector((1, 0, 0))
                    flat = Matrix((xw, zw.cross(xw), zw)).transposed().to_quaternion()
                    q = land[1].slerp(flat, u)
                    p = land[2].copy()
                    low = min((p + q @ Vector((c.x * sc0.x, c.y * sc0.y, c.z * sc0.z))).z for c in corners)
                    p.z += floor - low
                d.location, d.rotation_quaternion, d.scale = p, q, sc0
                for pr in ("location", "rotation_quaternion", "scale"):
                    d.keyframe_insert(pr, frame=f)
                if land is not None and f - land[0] > 6:
                    break
            # the new one: from the pouch into the well. The pouch: where the free fist pauses lowest (above the hips)
            # after the release, before it rises with the magazine (Dec 2: the fist furthest from the well came
            # 0.5 s late; the video's hand already holds the new magazine by then)
            dist, low = {}, {}
            hips = {"R15": lambda: 0.5 * (wmat(R15, "LeftUpperLeg").translation + wmat(R15, "RightUpperLeg").translation),
                    "R6": lambda: deform(R6, "Torso").translation, "MANNY": lambda: wmat(MAN, "pelvis").translation}
            for f in range(a_, b_ + 1):
                s.frame_set(f)
                F = fist[tag]()
                dist[f] = (F - copy.matrix_world @ c_loc).length
                low[f] = F.z - hips[tag]().z
            span = [f for f in range(a_ + int(0.3 * (b_ - a_)), b_ - 9)] or list(range(a_, b_ + 1))
            g_ = min(span, key=low.get)
            # it rides the hand until the hand is back at the rifle (the hand-off ends when the fists meet again), then
            # slides in over the last 8 frames (Dec 2: "within reach of the well" was already true at the pouch, by the
            # hip, so it left the hand at once and floated)
            i_ = max(g_, b_ - 8)
            s.frame_set(i_)
            W_i = copy.matrix_world.copy()
            T_i = Matrix.Translation(fist[tag]() - W_i @ c_loc) @ W_i  # the well's turn, its middle in the fist
            OFF = hand[tag]().inverted() @ T_i
            n = mag_src.copy()
            s.collection.objects.link(n)
            n.name = f"{'Manny' if tag == 'MANNY' else tag}_MagNew{k}"
            n.rotation_mode = "QUATERNION"
            s.frame_set(g_)
            key(n, s.frame_start, hand[tag]() @ OFF, hide=True)
            key(n, g_ - 1, hand[tag]() @ OFF, hide=True)
            for f in range(g_, b_ + 1):
                s.frame_set(f)
                Mh = hand[tag]() @ OFF
                if f > i_:
                    u = (f - i_) / max(1, b_ - i_)
                    u = u * u * (3 - 2 * u)
                    l1, r1, s1 = Mh.decompose()
                    l2, r2, s2 = copy.matrix_world.decompose()
                    Mh = Matrix.LocRotScale(l1.lerp(l2, u), r1.slerp(r2, u), s1.lerp(s2, u))
                key(n, f, Mh)
            key(n, b_ + 1, None, hide=True)
            for o in (d, n):
                for fc in anim_fcurves(o):
                    if fc.data_path == "scale":
                        for kp in fc.keyframe_points:
                            kp.interpolation = "CONSTANT"
            report_mag[f"{tag}_{k}"] = dict(drop=a_, landed=land[0] if land else None, grab=g_, insert_from=i_,
                                            seated=b_, floor=round(floor, 3))
    print("MAGAZINE", json.dumps(report_mag), flush=True)
    report["magazine"] = report_mag
    json.dump(report, open(os.path.join(OUT, "apply-report.json"), "w"), indent=1)


if MAGS and WINDOWS:
    mag_reload()

s.frame_set(s.frame_start)
if MODE == "full":
    name = os.path.splitext(os.path.basename(bpy.data.filepath))[0] + f" - with {LABEL}.blend"
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, name), copy=True)
    print("SAVED", os.path.join(OUT, name), flush=True)
    if "--no-render" in argv:  # a variant saved for other renders (video_render.py)
        print("DONE", flush=True)
        sys.exit(0)

# ---------- render both rigs ----------
s.render.engine = "BLENDER_WORKBENCH"
sh = s.display.shading
sh.light = "STUDIO"
sh.color_type = "TEXTURE"
sh.show_shadows = True
sh.shadow_intensity = 0.3
sh.show_cavity = True
sh.cavity_type = "WORLD"
sh.show_object_outline = True
sh.object_outline_color = (0.04, 0.06, 0.08)
s.display.render_aa = "16"
if s.world is None:
    s.world = bpy.data.worlds.new("W")


def lin(c):
    return tuple(((x / 255) ** 2.2) for x in c)


s.world.color = lin((31, 43, 58))
s.view_settings.view_transform = "Standard"
s.view_settings.look = "None"
s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = RW, RH, 100
s.render.image_settings.file_format = "PNG"


def colour(name):  # Ropilot's reel palette
    if "Head" in name:
        return (220, 229, 228)
    if name.startswith("R6_"):
        return (146, 163, 180) if "Torso" in name else (244, 165, 99) if "Left" in name else (115, 184, 207)
    return (53, 158, 166) if "Torso" in name else (109, 204, 204) if ("Lower" in name or "Foot" in name or "Hand" in name) else (74, 179, 183)


for o in bpy.data.objects:
    if o.type != "MESH" or "Weapon" in o.name or "Mag" in o.name:  # weapons (and magazines) keep their paint
        continue
    if o.name.startswith(("R15_", "R6_")):
        col = colour(o.name)
    elif o.name == "Floor":
        col = (58, 72, 88)
        o.scale = (o.scale[0] * 30, o.scale[1] * 30, o.scale[2])
    else:
        continue
    m = bpy.data.materials.new("flat_" + o.name)
    m.diffuse_color = (*lin(col), 1)
    m.roughness = 1.0
    o.data.materials.clear()
    o.data.materials.append(m)

cam_data = bpy.data.cameras.new("CompareCam")
cam_data.type = "ORTHO"
cam_data.sensor_fit = "VERTICAL"
cam_data.clip_start, cam_data.clip_end = 0.01, 600
cam = bpy.data.objects.new("CompareCam", cam_data)
s.collection.objects.link(cam)
s.camera = cam
STAGE = Vector((4.5, 0, 0))
rigs = {"R15": [o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith("R15_")],
        "R6": [o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith("R6_")]}
if MAN is not None:
    rigs["MANNY"] = [o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith("Manny_")]
if ONLY:  # the rest stay out of every picture
    for k in [k for k in rigs if k not in ONLY]:
        for o in rigs.pop(k):
            o.hide_render = True
group = {"R15": "roblox", "R6": "roblox", "MANNY": "manny"}
frame_of = {}
for g in set(group[k] for k in rigs):
    f_dir, right, upv, _ = views[g]
    P = np.array([right[:], upv[:], f_dir[:]])
    lo, hi, depth = np.full(2, 1e9), np.full(2, -1e9), []
    for i in inside[::3]:
        s.frame_set(VFR[i])
        dg = bpy.context.evaluated_depsgraph_get()
        for key, objs in rigs.items():
            if group[key] != g:
                continue
            shift = np.array(STAGE[:]) if key == "R6" else np.zeros(3)
            for o in objs:
                ev = o.evaluated_get(dg)
                n = len(ev.data.vertices)
                co = np.empty(n * 3)
                ev.data.vertices.foreach_get("co", co)
                mw = np.array(ev.matrix_world)
                sp = (co.reshape(n, 3) @ mw[:3, :3].T + mw[:3, 3] - shift) @ P.T
                lo, hi = np.minimum(lo, sp[:, :2].min(0)), np.maximum(hi, sp[:, :2].max(0))
                depth.append(sp[:, 2].mean())
    ext = (hi - lo) * 1.12
    frame_of[g] = (max(ext[1], ext[0] * RH / RW), (lo + hi) / 2, float(np.mean(depth)), float(max(ext)))
todo = [24, 72, 120, 168, 216] if MODE == "test" else list(range(NV))
todo = [i for i in todo if i < NV]
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.startswith("Manny_") and "Weapon" not in o.name:
        m = bpy.data.materials.new("flat_" + o.name)
        m.diffuse_color = (*lin((206, 208, 212)), 1)
        m.roughness = 1.0
        o.data.materials.clear()
        o.data.materials.append(m)
import shutil
for key, objs in rigs.items():
    for kk, v in rigs.items():
        for o in v:
            o.hide_render = kk != key
    scale, (cx, cy), cd, size = frame_of[group[key]]
    f_dir, right, upv, _ = views[group[key]]
    cam.rotation_euler = Matrix((right, upv, -f_dir)).transposed().to_euler()
    cam_data.ortho_scale = scale
    shift = STAGE if key == "R6" else Vector()
    cam.location = right * cx + upv * cy + f_dir * cd + shift - f_dir * size * 4
    cam_data.clip_end = size * 12
    fd = os.path.join(OUT, f"frames_{key}")
    os.makedirs(fd, exist_ok=True)
    blank = None
    for idx in todo:
        path = os.path.join(fd, f"{idx:04d}.png")
        if VFR[idx] is None:  # outside the take: an empty panel
            if blank is None:
                for o in objs:
                    o.hide_render = True
                s.render.filepath = os.path.join(fd, "_blank.png")
                bpy.ops.render.render(write_still=True)
                blank = s.render.filepath
                for o in objs:
                    o.hide_render = False
            shutil.copyfile(blank, path)
            continue
        s.frame_set(VFR[idx])
        s.render.filepath = path
        bpy.ops.render.render(write_still=True)
    print("RENDERED", key, len(todo), flush=True)
json.dump(dict(offset=OFFSET, inside=[inside[0], inside[-1]] if inside else None, view=VIEW,
               rigs=list(rigs)), open(os.path.join(OUT, "render.json"), "w"))
print("DONE", flush=True)
