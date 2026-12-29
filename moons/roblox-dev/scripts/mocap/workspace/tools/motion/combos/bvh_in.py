"""A take from RGB MoCap (its BVH export: SMPL joints with Mixamo-style names, Y up) as R15 part rotations, for
poses.from_rgbmocap and combos.py (the owner's test of github.com/toyxyz/toyxyz_RGBMocap, Dec 1).

    blender -b --factory-startup -P tools/motion/combos/bvh_in.py -- <take.bvh> <out.npz> [--contacts <contacts.json>]

Every R15 part takes the whole rotation of one SMPL bone, twist included (aiming along the bones, as
poses.from_flowhmr does, loses the forearm's twist and flips a straight arm, which every punch is):

    LowerTorso Hips, UpperTorso Spine2, Head Head, UpperArm Arm, LowerArm ForeArm, Hand Hand,
    UpperLeg UpLeg, LowerLeg Leg, Foot Foot.

At the BVH's rest every joint's rotation is nothing, and the person stands upright facing forward: the torso,
head, legs and feet then line up with R15's rest as they are. Only the arms rest differently (straight out
or angled down, against R15's hanging straight down), so each arm part is first turned from hanging down onto its
own bone at the BVH's rest, the shortest way, which keeps the palm's side: a T pose's palms face down, as a
hanging R15 hand's face in.

Writes, in Roblox's axes (X right, Y up, Z back; the body faces -Z on the first frames, turned about the vertical
so it does) and the BVH's own units:
    fps, parts (15 names), R (frames x 15 x 3 x 3: each part's rotation against the facing),
    J (frames x 22 x 3: SMPL's 22 body joints, the hips over the origin on the first frame, the floor at 0),
    contacts (frames x 2: left foot, right foot on the floor), leg (the hips' standing height).
Contacts come from RGB MoCap's own lock intervals (`RGBMoCapCLI.cmd contacts list <project> --json`) when given,
else from the feet: under 4 % of the leg's length over the floor and slower than half a leg length a second.
"""
import json
import math
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

argv = sys.argv[sys.argv.index("--") + 1:]
BVH, OUT = argv[0], argv[1]
CONTACTS = argv[argv.index("--contacts") + 1] if "--contacts" in argv else None
# a pair (the owner, Dec 1: "i thought rgb mocap could do 2 characters at the same time"): --align <first take.npz>
# turns, floors and centres this take exactly as that one, so the two stay where they were against each other, and
# writes where this one starts against the first ("start"); --range a b keeps the take's frames a to b-1
ALIGN = argv[argv.index("--align") + 1] if "--align" in argv else None
RANGE = (int(argv[argv.index("--range") + 1]), int(argv[argv.index("--range") + 2])) if "--range" in argv else None

BODY = ["Hips", "LeftUpLeg", "RightUpLeg", "Spine", "LeftLeg", "RightLeg", "Spine1", "LeftFoot", "RightFoot",
        "Spine2", "LeftToeBase", "RightToeBase", "Neck", "LeftShoulder", "RightShoulder", "Head",
        "LeftArm", "RightArm", "LeftForeArm", "RightForeArm", "LeftHand", "RightHand"]
PARTS = {   # R15 part: (SMPL bone, the bone's child that gives its direction at rest, or None: upright as R15)
    "LowerTorso": ("Hips", None), "UpperTorso": ("Spine2", None), "Head": ("Head", None),
    "LeftUpperArm": ("LeftArm", "LeftForeArm"), "LeftLowerArm": ("LeftForeArm", "LeftHand"),
    "LeftHand": ("LeftHand", "LeftHandMiddle1"),
    "RightUpperArm": ("RightArm", "RightForeArm"), "RightLowerArm": ("RightForeArm", "RightHand"),
    "RightHand": ("RightHand", "RightHandMiddle1"),
    "LeftUpperLeg": ("LeftUpLeg", None), "LeftLowerLeg": ("LeftLeg", None), "LeftFoot": ("LeftFoot", None),
    "RightUpperLeg": ("RightUpLeg", None), "RightLowerLeg": ("RightLeg", None), "RightFoot": ("RightFoot", None),
}
M = Matrix(((-1, 0, 0), (0, 0, 1), (0, 1, 0)))   # Blender (this import: the body faces -Y) to Roblox axes, and back

for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
bpy.ops.import_anim.bvh(filepath=BVH, axis_forward="-Z", axis_up="Y", rotate_mode="QUATERNION",
                        update_scene_fps=True, update_scene_duration=True)
arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
scene = bpy.context.scene
fps = scene.render.fps / scene.render.fps_base
f0, f1 = (int(round(v)) for v in arm.animation_data.action.frame_range)   # the scene's own range only ever grows
names = {b.name.rsplit(":", 1)[-1]: b.name for b in arm.data.bones}   # the export's names, prefixes dropped
missing = [n for n in BODY + [p[0] for p in PARTS.values()] if n not in names]
if missing:
    raise SystemExit(f"BVH without {missing}; bones: {list(names)[:30]}")
pb = {n: arm.pose.bones[names[n]] for n in names}
W3 = arm.matrix_world.to_3x3().normalized()

# the arms' rest turn: from hanging straight down (R15's rest, -Z here) onto the bone's own direction at rest
align = {}
for part, (bone, child) in PARTS.items():
    if child is None:
        align[part] = Matrix.Identity(3)
        continue
    d = (W3 @ (arm.data.bones[names[child]].head_local - arm.data.bones[names[bone]].head_local)).normalized()
    align[part] = Vector((0, 0, -1)).rotation_difference(d).to_matrix()

n = f1 - f0 + 1
R = np.zeros((n, len(PARTS), 3, 3))
J = np.zeros((n, len(BODY), 3))
for i, f in enumerate(range(f0, f1 + 1)):
    scene.frame_set(f)
    for k, (part, (bone, _)) in enumerate(PARTS.items()):
        b = pb[bone]
        # the bone's turn from its rest, in the world: posed times rest inverted, both seen from the world
        delta = W3 @ b.matrix.to_3x3() @ b.bone.matrix_local.to_3x3().inverted() @ W3.inverted()
        R[i, k] = np.array(delta @ align[part])
    for k, name in enumerate(BODY):
        J[i, k] = np.array(arm.matrix_world @ pb[name].head)
first = 0
if RANGE:
    first = max(0, RANGE[0])
    R, J = R[first:RANGE[1]], J[first:RANGE[1]]
    n = len(R)

ref = np.load(ALIGN) if ALIGN else None
if ref is not None:                                             # the pair's first take decides the turn and floor
    yaw = float(ref["yaw"])
else:
    # turn about the vertical so the first 0.3 s face -Y (Blender) = -Z (Roblox): the hips' forward, averaged
    w = max(1, int(round(0.3 * fps)))
    fwd = Vector(np.mean([R[i, 0] @ np.array((0, -1, 0)) for i in range(min(w, n))], axis=0))
    yaw = math.atan2(fwd.x, -fwd.y)                            # how far the facing is turned from -Y, about +Z
Tz = Matrix.Rotation(-yaw, 3, "Z")
T = np.array(M @ Tz)                                            # Blender to Roblox, facing forward
Mn = np.array(M)
R = np.einsum("ab,nkbc,cd->nkad", T, R, Mn)                     # each part's rotation, in Roblox's axes
J = np.einsum("ab,nkb->nka", T, J)
# ankles and toes: the floor (0 after RGB MoCap's correction)
floor = float(ref["floor"]) if ref is not None else float(np.percentile(J[:, [7, 8, 10, 11], 1], 1))
J[:, :, 1] -= floor
origin = np.array(ref["origin"]) if ref is not None else J[0, 0, [0, 2]].copy()
start = J[0, 0, [0, 2]] - origin                                # where this take starts against the pair's first
J[:, :, [0, 2]] -= J[0, 0, [0, 2]]

leg_len = float(np.linalg.norm(J[0, 1] - J[0, 4]) + np.linalg.norm(J[0, 4] - J[0, 7]))   # hip to knee to ankle
contacts = np.zeros((n, 2), bool)
if CONTACTS:
    data = json.loads(open(CONTACTS, encoding="utf-8").read())
    # the CLI's JSON: "ranges" (edited by hand, else null) or "automatic", each [left foot, right foot, left hand,
    # right hand] lists of [start, end) frames of the take
    found = data["ranges"] if data.get("ranges") else data["automatic"]
    for side in (0, 1):
        for a, b in found[side]:                                # the take's frames; --range moved its first
            a, b = int(a) - first, int(b) - first
            if b > 0 and a < n:
                contacts[max(0, a):min(n, b), side] = True
else:
    for side, (ankle, toe) in enumerate(((7, 10), (8, 11))):
        h = np.minimum(J[:, ankle, 1], J[:, toe, 1])
        p = (J[:, ankle] + J[:, toe]) / 2
        v = np.zeros(n)
        v[1:] = np.linalg.norm(np.diff(p[:, [0, 2]], axis=0), axis=1) * fps
        on = (h < 0.04 * leg_len) & (v < 0.5 * leg_len)
        for j in range(1, n - 1):                               # a frame alone, in or out, follows its neighbours
            if on[j - 1] == on[j + 1] != on[j]:
                on[j] = on[j - 1]
        contacts[:, side] = on

# Feet that skim the floor (FlowHMR keeps a stepping foot within a few cm of it) read as skating on R15's flat
# blocks (the owner's bar: no sliding feet). So a foot that is low and slow is planted too, and a gap of one or two
# frames between plants is filled. Height is the lower of ankle and toe, each over its own planted height. Lifting
# the swings between plants is the keyer's job (rgbmocap_keys.py), where R15's own foot block is known.
for side, (ankle, toe) in enumerate(((7, 10), (8, 11))):
    c = contacts[:, side].copy()
    ah = float(np.median(J[c, ankle, 1])) if c.any() else float(np.percentile(J[:, ankle, 1], 5))
    th = float(np.median(J[c, toe, 1])) if c.any() else float(np.percentile(J[:, toe, 1], 5))
    h = np.minimum(J[:, ankle, 1] - ah, J[:, toe, 1] - th)
    mid = (J[:, ankle] + J[:, toe]) / 2
    v = np.zeros(n)
    v[1:] = np.linalg.norm(np.diff(mid[:, [0, 2]], axis=0), axis=1) * fps
    c |= (h < 0.025 * leg_len / 0.8) & (v < 0.25 * leg_len / 0.8)      # 2.5 cm, 25 cm/s on a 0.8 m leg
    # Running steps (the parkour run, Dec 1): at 4.5 m/s FlowHMR's feet come within 5 cm of the floor for 2 to 4
    # frames a step, still sliding at 1 m/s, and some steps stay 5 to 10 cm up. A real stance at that speed is
    # about 0.2 s with the foot still. So every low point of the foot's height under 12 cm, while the foot moves
    # slower than the hips, is a step: planted for 0.22 s around it while it stays within 3 cm of that low.
    hips_v = np.zeros(n)
    hips_v[1:] = np.linalg.norm(np.diff(J[:, 0, [0, 2]], axis=0), axis=1) * fps
    half = max(1, int(round(0.11 * fps)))
    steps = 0
    for j in range(1, n - 1):
        if not (h[j] <= h[j - 1] and h[j] <= h[j + 1] and h[j] < 0.12 * leg_len / 0.8):
            continue
        if hips_v[j] < 1.5 or c[j] or v[j] > max(0.6 * hips_v[j], 0.25):   # a run only, foot slower than the body
            continue
        lo, hi = j, j
        while lo > max(0, j - half) and h[lo - 1] < h[j] + 0.03:
            lo -= 1
        while hi < min(n - 1, j + half) and h[hi + 1] < h[j] + 0.03:
            hi += 1
        c[lo:hi + 1] = True
        steps += 1
    print(f"BVHIN {('left', 'right')[side]} foot: {steps} running steps planted")
    for j in range(1, n - 2):                                          # gaps of 1 or 2 frames: still planted
        if c[j - 1] and not c[j] and (c[j + 1] or c[j + 2]):
            c[j] = True
    contacts[:, side] = c

# stand: the hips' height standing up straight, over the toes, from the BVH's own rest pose (the floor above is the
# toes' level too). The hips' median with both feet down was a fighting crouch (0.79 m against 0.95 standing): it
# made R15's straight-legged rest equal her crouch, so its bent legs couldn't reach the floor (Dec 1, the pair).
rest_z = {nm: (arm.matrix_world @ arm.data.bones[names[nm]].head_local).z for nm in ("Hips", "LeftToeBase", "RightToeBase")}
stand = float(rest_z["Hips"] - (rest_z["LeftToeBase"] + rest_z["RightToeBase"]) / 2)
both = contacts.all(1)
crouch = float(np.median(J[both, 0, 1])) if both.any() else float("nan")
print(f"BVHIN hips stand {stand:.3f} upright (rest pose), {crouch:.3f} on both feet in the take")
# scale_leg: the hips' height that sets metres to studs. A pair shares the first take's, or the gap between the two
# drifts as they move (each scaled by its own legs).
scale_leg = float(ref["scale_leg"]) if ref is not None else stand
np.savez(OUT, fps=fps, parts=np.array(list(PARTS)), R=R, J=J, contacts=contacts, leg=stand, leg_len=leg_len,
         yaw=yaw, floor=floor, origin=origin, start=start, scale_leg=scale_leg)
if ALIGN:
    print(f"BVHIN paired with {ALIGN}: starts {start[0]:+.2f} right, {-start[1]:+.2f} forward of it (take units)")
print(f"BVHIN {n} frames at {fps:g} fps, facing turned {math.degrees(yaw):.0f} deg, legs {leg_len:.3f}, "
      f"hips stand {stand:.3f}, floor was {floor:.3f}, contacts L {contacts[:, 0].mean():.0%} R {contacts[:, 1].mean():.0%}")
for part in ("LeftUpperArm", "RightUpperArm", "LeftHand"):
    print("BVHIN rest turn", part, [round(math.degrees(a)) for a in align[part].to_euler("ZXY")])
