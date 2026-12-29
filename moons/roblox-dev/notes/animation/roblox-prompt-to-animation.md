---
title: Roblox Prompt to Animation reference
---

<!-- tldr:start -->
Zero-dependency Blender 5.x + NumPy toolkit for generating editable Roblox R15/R6 combat animations from text descriptions via a human-proportion 4x3 12-pose key sheet: joint-dot renderer, pure-NumPy CIE-Lab dot detector, 3D depth lift, planted-foot IK solver, R15 armature builder, and uneven 60fps cascade combat polish.
<!-- tldr:end -->

## Workflow Timing and Sheet Prompt

Blocky rigs make image models misread depth and sink arms into the chest (~7 of 12 poses fail). Generate the 4×3 sheet on a **human-proportioned figure** (`make_person()`), extract joints in pure NumPy (`read_key_sheet()`), lift to 3D (`lift_sheet()`), then pose onto your dressed R15 rig (`pose_from_points()`).

### 60 fps Combat Timing Table

| Beat | Frames (60 fps) | Notes |
| --- | --- | --- |
| Big punch / sword cut wind-up (held) | `8–14` | Full arm behind shoulder, hips/chest coiled away |
| Kick wind-up, then kick | `10–16`, then `6–10` | Clear knee chamber before extension |
| Punch strike (back to full extension) | `5–6` | Travel ~5 studs on R15; fist drops past hip, not folded |
| Blade cut across body | `4–6` | Finisher: `8`; slow rising cut: `13` |
| End pose hold (with subtle drift) | `18–27` | Fast combo: `12–17`; big finisher: `54–60` |
| Gap between hits | `13–64` | Uneven on purpose; even beats feel robotic |

### 4×3 Key Sheet Prompt Template

Send `side.png` first and `three.png` second (16:9 or 4:3, high resolution):

```text
One clean reference grid sheet with 12 cells arranged in 4 columns and 3 rows on a plain uniform light grey background (#f3f3f1), subtle thin dividers. Every cell shows the EXACT SAME grey jointed humanoid figure from the reference images, seen from the same right side profile view, large and centered in its cell, holding the same sword.
Keep the EXACT marker system on EVERY pose: aqua/blue dots and thin lines for the left limbs, orange/amber dots and thin lines for the right limbs, pearl/white dots and thin lines for head/neck/chest/waist/hips spine, and 3 pink dots joined by a pink line along the sword (pommel, guard, tip). Every dot sits inside a thin dark ring.
Row 1 (left to right): [Pose 1 description]; [Pose 2 description]; [Pose 3 description]; [Pose 4 description].
Row 2 (left to right): [Pose 5 description]; [Pose 6 description]; [Pose 7 description]; [Pose 8 description].
Row 3 (left to right): [Pose 9 description]; [Pose 10 description]; [Pose 11 description]; [Pose 12 description].
Leave out: text, labels, numbers, watermarks, bones, skulls, speed lines, glow, sparks, effects, dramatic shadows, perspective warp, extra limbs, missing sword.
```

Describe each pose purely by mechanics (front foot, hip height, chest twist, hand spot, blade angle). Never name characters, shows, or "skeleton".

### In-Between Polish Rules

1. **Order of wave:** `hips -> chest -> shoulder -> elbow -> hand -> weapon tip`. Offset each child `1–3` frames later (`polish_combat_action`).
2. **Charge every big hit:** pull weapon hand far behind the shoulder, turn hips/chest away, load back leg, hold briefly, then whip forward.
3. **Never freeze dead:** add subtle `1.5°` drift on holds `>= 14` frames.
4. **Always check saved & reopened scenes** with `roblox-motion-repair` (`human_limits`, `twitches`, `grip_check`).

## Toolkit Part 1 Body Points

```python
import bpy, json, math, os, sys
import numpy as np
from mathutils import Matrix, Vector

def _bp_sides(l, r, **names):
    return {k + s: v.format(x) for k, v in names.items() for s, x in ((".L", l), (".R", r))}

KNOWN_RIGS = [
    dict(_bp_sides("Left", "Right", upperarm="{}UpperArm", lowerarm="{}LowerArm", hand="{}Hand", thigh="{}UpperLeg", shin="{}LowerLeg", foot="{}Foot"), head="Head", hips="LowerTorso"),
    dict(_bp_sides("l", "r", upperarm="upperarm_{}", lowerarm="lowerarm_{}", hand="hand_{}", thigh="thigh_{}", shin="calf_{}", foot="foot_{}", toe="ball_{}", middle="middle_01_{}"), head="head", neck="neck_01", hips="pelvis"),
    dict(_bp_sides("Left", "Right", upperarm="{}Arm", lowerarm="{}ForeArm", hand="{}Hand", thigh="{}UpLeg", shin="{}Leg", foot="{}Foot", toe="{}ToeBase", middle="{}HandMiddle1"), head="Head", neck="Neck", hips="Hips"),
    dict(_bp_sides("L", "R", upperarm="upper_arm.{}", lowerarm="forearm.{}", hand="hand.{}", thigh="thigh.{}", shin="shin.{}", foot="foot.{}", toe="toe.{}", middle="f_middle.01.{}"), head="spine.006", neck="spine.004", hips="spine"),
]
NEEDED_ROLES = [x + s for x in ("upperarm", "lowerarm", "hand", "thigh", "shin", "foot") for s in (".L", ".R")] + ["head"]
BP_CHAIN = [("waist", "hips", "hips"), ("chest", "waist", "waist"), ("neck", "chest", "chest"), ("head", "neck", "neck")]
BP_CHAIN += [(a + s, b if b in ("neck", "hips") else b + s, n) for s in "LR" for a, b, n in (("shoulder", "neck", "shoulder"), ("elbow", "shoulder", "elbow"), ("wrist", "elbow", "wrist"), ("hand", "wrist", "hand"), ("hip", "hips", "hip"), ("knee", "hip", "knee"), ("ankle", "knee", "ankle"), ("toe", "ankle", "toe"))]

def bp_unit(v):
    v = np.asarray(v, float)
    return v / max(np.linalg.norm(v), 1e-12)

def bp_orth(v, n):
    return bp_unit(v - np.dot(v, n) * np.asarray(n))

def roles_of(arm, given=None):
    bones = [b.name for b in arm.data.bones]
    for m in ([given] if given else KNOWN_RIGS):
        got = {role: next((b for b in bones if b == n or b.split(":")[-1] == n), None) for role, n in m.items()}
        if all(got.get(r) for r in NEEDED_ROLES):
            return {r: b for r, b in got.items() if b}

def find_rig(name=None, given=None):
    for o in bpy.data.objects:
        if o.type == "ARMATURE" and name in (None, o.name):
            r = roles_of(o, given)
            if r:
                return o, r
    raise ValueError("No armature with known bone names found.")

def up_from(arm, bone):
    b, out = arm.data.bones[bone], []
    while b:
        out.append(b.name)
        b = b.parent
    return out

def meshes_of(arm):
    return [o for o in bpy.data.objects if o.type == "MESH" and not o.hide_render and (o.parent == arm or any(m.type == "ARMATURE" and m.object == arm for m in o.modifiers))]

def rest_points(o, arm):
    M = np.array(arm.matrix_world.inverted() @ o.matrix_world)
    V = np.array([v.co for v in o.data.vertices]) @ M[:3, :3].T + M[:3, 3] if len(o.data.vertices) else np.zeros((0, 3))
    if o.parent == arm and o.parent_type == "BONE":
        P, B = arm.pose.bones[o.parent_bone], arm.data.bones[o.parent_bone]
        K = np.array(B.matrix_local @ P.matrix.inverted())
        return {o.parent_bone: V @ K[:3, :3].T + K[:3, 3]}
    names, out = {g.index: g.name for g in o.vertex_groups}, {}
    for v in o.data.vertices:
        g = max(v.groups, key=lambda g: g.weight, default=None)
        if g:
            out.setdefault(names.get(g.group), []).append(V[v.index])
    return {k: np.array(v) for k, v in out.items() if k in arm.data.bones}
```

## Toolkit Part 1b Body Class

```python
class Body:
    def __init__(s, arm, roles):
        s.arm, s.roles = arm, roles
        s.rest = {b.name: np.array(b.matrix_local) for b in arm.data.bones}
        s.parent = {b.name: b.parent.name if b.parent else None for b in arm.data.bones}
        H = lambda r: s.rest[roles[r]][:3, 3]
        a, b = up_from(arm, roles["thigh.L"]), up_from(arm, roles["thigh.R"])
        s.hips = roles.get("hips") if roles.get("hips") in s.rest else next(x for x in a[1:] if x in b)
        a, b = up_from(arm, roles["upperarm.L"]), up_from(arm, roles["upperarm.R"])
        s.chest = next(x for x in a[1:] if x in b)
        chain = up_from(arm, s.chest)
        s.spine = chain[:chain.index(s.hips)][::-1] if s.hips in chain else [s.chest]
        parts = {}
        for o in meshes_of(arm):
            for k, v in rest_points(o, arm).items():
                parts.setdefault(k, []).append(v)
        parts = {k: np.concatenate(v) for k, v in parts.items()}
        mid = lambda r: (H(r + ".L") + H(r + ".R")) / 2
        s.up = bp_unit(mid("upperarm") - mid("thigh"))
        s.left = bp_orth(H("thigh.L") - H("thigh.R"), s.up)
        s.fwd = np.cross(s.left, s.up) * 1.0
        s.at = {}
        put = lambda j, bone, p: s.at.__setitem__(j, (bone, np.asarray(p, float)))
        put("hips", s.hips, s.rest[s.hips][:3, 3])
        put("waist", s.spine[0], s.rest[s.spine[0]][:3, 3])
        neck = s.rest[roles["neck"]][:3, 3] if roles.get("neck") in s.rest else H("head")
        put("neck", s.chest, neck)
        put("chest", s.chest, s.at["waist"][1] * .5 + neck * .5)
        if np.linalg.norm(s.at["waist"][1] - s.at["hips"][1]) < .02 * np.linalg.norm(neck - s.at["hips"][1]):
            s.at["waist"] = (s.spine[0], s.at["hips"][1] * .8 + neck * .2)
        h = parts.get(roles["head"])
        put("head", roles["head"], H("head") + s.up * (.55 * np.ptp(h @ s.up) if h is not None else .12 * np.linalg.norm(neck - s.at["hips"][1])))
        for x in "LR":
            S = "." + x
            put("shoulder" + x, roles["upperarm" + S], H("upperarm" + S)), put("elbow" + x, roles["lowerarm" + S], H("lowerarm" + S)), put("wrist" + x, roles["hand" + S], H("hand" + S))
            fore = H("hand" + S) - H("lowerarm" + S)
            put("hand" + x, roles["hand" + S], H("middle" + S) if roles.get("middle" + S) else H("hand" + S) + fore * .32)
            put("hip" + x, roles["thigh" + S], H("thigh" + S)), put("knee" + x, roles["shin" + S], H("shin" + S)), put("ankle" + x, roles["foot" + S], H("foot" + S))
            f = parts.get(roles["foot" + S])
            if roles.get("toe" + S):
                toe = H("toe" + S)
            elif f is not None:
                along, low = f @ s.fwd, f @ s.up
                toe = H("foot" + S) + s.fwd * (.82 * along.max() + .18 * along.min() - H("foot" + S) @ s.fwd) + s.up * (.8 * low.min() + .2 * low.max() - H("foot" + S) @ s.up)
            else:
                toe = H("foot" + S) + (s.fwd * .30 - s.up * .12) * np.linalg.norm(H("foot" + S) - H("shin" + S))
            put("toe" + x, roles["foot" + S], toe)
        s.floor = min((v @ s.up).min() for v in parts.values()) if parts else min(s.at["toe" + x][1] @ s.up for x in "LR")
        s.height = max((v @ s.up).max() for v in parts.values()) - s.floor if parts else (s.at["head"][1] @ s.up - s.floor) * 1.08
        s.scale = float(np.mean(arm.matrix_world.to_scale()))

    def lengths(s):
        out = {}
        for a, b, n in BP_CHAIN:
            out.setdefault(n, []).append(np.linalg.norm(s.at[a][1] - s.at[b][1]) * s.scale)
        return {k: round(float(np.mean(v)), 4) for k, v in out.items()}

    def now(s):
        W, out = np.array(s.arm.matrix_world), {}
        for j, (b, p) in s.at.items():
            K = W @ np.array(s.arm.pose.bones[b].matrix) @ np.linalg.inv(s.rest[b])
            out[j] = K[:3, :3] @ p + K[:3, 3]
        return out
```

## Toolkit Part 2 Make Person

```python
def make_person(out_path=None, studs=False):
    K = 5.2 / 1.8 if studs else 1.0
    MID = {"pelvis": (None, (0, 0, .985), (0, 0, 1.07)), "spine_01": ("pelvis", (0, 0, 1.07), (0, .005, 1.20)), "spine_03": ("spine_01", (0, .005, 1.20), (0, .01, 1.49)),
           "neck_01": ("spine_03", (0, .01, 1.49), (0, -.005, 1.585)), "head": ("neck_01", (0, -.005, 1.585), (0, -.01, 1.80))}
    LEFT = {"clavicle": ("spine_03", (.02, 0, 1.45), (.175, .01, 1.455)), "upperarm": ("clavicle", (.175, .01, 1.455), (.255, .015, 1.175)), "lowerarm": ("upperarm", (.255, .015, 1.175), (.315, -.01, .925)),
            "hand": ("lowerarm", (.315, -.01, .925), (.335, -.02, .83)), "thigh": ("pelvis", (.095, 0, .945), (.115, -.005, .515)), "calf": ("thigh", (.115, -.005, .515), (.125, .02, .09)),
            "foot": ("calf", (.125, .02, .09), (.135, -.12, .025)), "ball": ("foot", (.135, -.12, .025), (.14, -.19, .02))}
    BONES = {k: (p, np.array(a), np.array(b)) for k, (p, a, b) in MID.items()}
    for k, (p, a, b) in LEFT.items():
        for s, x in (("_l", 1), ("_r", -1)):
            BONES[k + s] = (p if p in MID else p + s, np.array(a) * [x, 1, 1], np.array(b) * [x, 1, 1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.fps = 60
    data = bpy.data.armatures.new("Person")
    arm = bpy.data.objects.new("Person", data)
    sc.collection.objects.link(arm)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    for k, (p, a, b) in BONES.items():
        e = data.edit_bones.new(k)
        e.head, e.tail = Vector(a * K), Vector(b * K)
        e.align_roll(Vector((0, -1, 0)))
        if p:
            e.parent = data.edit_bones[p]
    bpy.ops.object.mode_set(mode="OBJECT")
    for b in arm.pose.bones:
        b.rotation_mode = "QUATERNION"
    grey = bpy.data.materials.new("Grey")
    grey.diffuse_color = (.62, .62, .65, 1)
    loft = lambda name, bone, rings, n=20: _mp_loft(arm, name, bone, rings, K, grey, n)
    tube_ = lambda name, bone, a, b, radii, squash=1.0, bow=(0, 0, 0): _mp_tube(arm, name, bone, a, b, radii, K, grey, squash, bow)
    loft("Pelvis", "pelvis", [((0, .01, .86), .05, .06, 2), ((0, .012, .895), .125, .098, 2.2), ((0, .015, .955), .168, .108, 2.3), ((0, .008, 1.01), .158, .1, 2.3), ((0, .002, 1.07), .138, .09, 2.2), ((0, 0, 1.10), .12, .08, 2.2)])
    loft("Belly", "spine_01", [((0, 0, 1.055), .125, .08, 2.2), ((0, 0, 1.09), .136, .09, 2.2), ((0, .002, 1.15), .135, .09, 2.3), ((0, .004, 1.22), .142, .096, 2.3), ((0, .005, 1.25), .13, .088, 2.2)])
    loft("Chest", "spine_03", [((0, .004, 1.19), .13, .09, 2.2), ((0, .004, 1.24), .152, .104, 2.4), ((0, 0, 1.32), .172, .118, 2.5), ((0, .002, 1.40), .175, .112, 2.5), ((0, .008, 1.455), .15, .092, 2.3), ((0, .01, 1.495), .085, .068, 2.1), ((0, .01, 1.515), .055, .055, 2)])
    tube_("Neck", "neck_01", (0, .01, 1.49), (0, -.002, 1.60), [.058, .054, .053, .054])
    loft("Head", "head", [((0, -.03, 1.572), .03, .035, 2), ((0, -.028, 1.59), .05, .06, 2), ((0, -.018, 1.625), .066, .082, 2), ((0, -.006, 1.68), .076, .098, 2), ((0, 0, 1.73), .076, .1, 2), ((0, .004, 1.77), .062, .082, 2), ((0, .006, 1.79), .035, .048, 2), ((0, .006, 1.796), .012, .016, 2)])
    tube_("Nose", "head", (0, -.092, 1.672), (0, -.099, 1.65), [.011, .014])
    for s, x in (("_l", 1), ("_r", -1)):
        A_ = lambda k, i: BONES[k + s][i]
        tube_("Shoulder" + s, "upperarm" + s, A_("upperarm", 1) + [x * .002, 0, .004], A_("upperarm", 1) + [x * .022, 0, -.075], [.057, .058, .052])
        tube_("Upper arm" + s, "upperarm" + s, A_("upperarm", 1), A_("upperarm", 2), [.046, .05, .049, .043, .037], bow=(0, -.004, 0))
        tube_("Lower arm" + s, "lowerarm" + s, A_("lowerarm", 1), A_("lowerarm", 2), [.038, .043, .039, .031, .026])
        h, t = A_("hand", 1), A_("hand", 2)
        loft("Hand" + s, "hand" + s, [(h + (t - h) * u, a, b, 2.6) for u, a, b in ((-.12, .018, .022), (.05, .02, .03), (.45, .017, .041), (.85, .015, .042), (1.35, .012, .036), (1.75, .009, .026))])
        tube_("Thumb" + s, "hand" + s, h + (t - h) * .35 + [0, -.034, 0], h + (t - h) * 1.0 + [0, -.058, 0], [.013, .012, .01])
        tube_("Thigh" + s, "thigh" + s, A_("thigh", 1) + [0, 0, .01], A_("thigh", 2), [.083, .087, .079, .067, .056], bow=(x * .006, -.012, 0))
        tube_("Shin" + s, "calf" + s, A_("calf", 1), A_("calf", 2), [.054, .058, .056, .044, .035], bow=(0, .012, 0))
        a = A_("foot", 1)
        loft("Foot" + s, "foot" + s, [((a[0], .075, .035), .022, .022, 2.2), ((a[0], .055, .042), .036, .04, 2.4), ((a[0], .01, .048), .038, .046, 2.4), ((a[0] + x * .004, -.05, .039), .043, .037, 2.5), ((a[0] + x * .008, -.105, .029), .048, .027, 2.6), ((a[0] + x * .009, -.13, .025), .047, .023, 2.6)])
        loft("Toes" + s, "ball" + s, [((a[0] + x * .009, -.115, .026), .046, .023, 2.6), ((a[0] + x * .009, -.155, .021), .044, .019, 2.6), ((a[0] + x * .005, -.19, .017), .034, .014, 2.4), ((a[0], -.205, .015), .016, .009, 2)])
    if out_path:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(out_path))
    return arm
```

## Toolkit Part 2b Hold Weapon

```python
def _mp_loft(arm, name, bone, rings, K, mat, n=20):
    V, F, C = [], [], [np.array(r[0], float) for r in rings]
    for i, (c, rx, ry, q) in enumerate(rings):
        t = C[min(i + 1, len(C) - 1)] - C[max(i - 1, 0)]
        t = t / np.linalg.norm(t)
        x = np.array([1.0, 0, 0]) - t[0] * t
        x = x / np.linalg.norm(x)
        y = np.cross(t, x)
        for a in np.linspace(0, 2 * np.pi, n, endpoint=False):
            u, v = np.cos(a), np.sin(a)
            V.append(C[i] + x * rx * np.sign(u) * abs(u) ** (2 / q) + y * ry * np.sign(v) * abs(v) ** (2 / q))
    for i in range(len(rings) - 1):
        F += [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for j in range(n)]
    F += [tuple(range(n))[::-1], tuple(range((len(rings) - 1) * n, len(rings) * n))]
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(np.array(v) * K) for v in V], [], F)
    for p in me.polygons:
        p.use_smooth = len(p.vertices) == 4
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.parent, ob.parent_type, ob.parent_bone = arm, "BONE", bone
    b = arm.data.bones[bone]
    ob.matrix_parent_inverse = (arm.matrix_world @ b.matrix_local @ Matrix.Translation((0, b.length, 0))).inverted()
    return ob

def _mp_tube(arm, name, bone, a, b, radii, K, mat, squash=1.0, bow=(0, 0, 0)):
    a, b, bow = np.array(a, float), np.array(b, float), np.array(bow, float)
    d = b - a
    L, r0, r1, m = np.linalg.norm(d), radii[0], radii[-1], len(radii)
    R = [(a - d / L * r0 * s, r0 * c, r0 * c * squash, 2) for s, c in ((.95, .3), (.6, .8))]
    R += [(a + d * i / (m - 1) + bow * np.sin(np.pi * i / (m - 1)), r, r * squash, 2) for i, r in enumerate(radii)]
    R += [(b + d / L * r1 * s, r1 * c, r1 * c * squash, 2) for s, c in ((.6, .8), (.95, .3))]
    return _mp_loft(arm, name, bone, R, K, mat)

def hold_weapon(out_path=None, obj_name=None, length=1.1, hand="right", down=40.0, rig_name=None, bone_map=None):
    arm, roles = find_rig(rig_name, bone_map)
    B, W = Body(arm, roles), arm.matrix_world
    s = ".L" if hand == "left" else ".R"
    k = B.height * B.scale / 1.8
    if obj_name:
        gun = bpy.data.objects[obj_name]
        c = np.array([(gun.matrix_world.inverted() @ x.matrix_world) @ Vector(b) for x in [gun, *gun.children_recursive] if x.type == "MESH" for b in x.bound_box])
        size = np.ptp(c, 0) * np.abs(np.array(gun.matrix_world.to_scale()))
        a, b = np.argsort(-size)[:2]
        axis, far, second = int(a), 1 if c[:, a].max() > -c[:, a].min() else -1, int(b)
    else:
        V, F = [], []
        def box(x, y0, y1, z):
            n = len(V)
            V.extend([(ax, by, cz) for ax in (-x, x) for by in (y0, y1) for cz in (-z, z)])
            F.extend([[n + i for i in f] for f in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3))])
        grip = .145 * length
        box(.006 * k, -(length - grip) * k, grip * k, .015 * k)
        box(.012 * k, -.075 * k, -.055 * k, .055 * k)
        me = bpy.data.meshes.new("Sword")
        me.from_pydata(V, [], F)
        gun = bpy.data.objects.new("Sword", me)
        bpy.context.scene.collection.objects.link(gun)
        axis, far, second = 1, -1, 2
    wrist, elbow = (W @ arm.pose.bones[roles[r + s]].head for r in ("hand", "lowerarm"))
    down_v = (wrist - elbow).normalized()
    ahead = (W.to_3x3() @ Vector(B.fwd))
    ahead = (ahead - down_v * ahead.dot(down_v)).normalized()
    t = math.radians(down)
    tip, up = ahead * math.cos(t) + down_v * math.sin(t), down_v * math.cos(t) - ahead * math.sin(t)
    R = [None] * 3
    R[axis], R[second] = tip * far, up
    third = 3 - axis - second
    R[third] = R[(third + 1) % 3].cross(R[(third + 2) % 3])
    size = gun.matrix_world.to_scale()
    gun.parent = None
    M = Matrix((R[0], R[1], R[2])).transposed().to_4x4()
    M.translation = wrist + down_v * .08 * k
    M = M @ Matrix.Diagonal((*size, 1))
    gun.parent, gun.parent_type, gun.parent_bone = arm, "BONE", roles["hand" + s]
    bpy.context.view_layer.update()
    gun.matrix_world = M
    bpy.context.view_layer.update()
    if out_path:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(out_path))
    return gun
```

## Toolkit Part 3 First Pictures Drawing

```python
FP_BLUE, FP_ORANGE, FP_GREY, FP_PINK, FP_PEARL, FP_DARK = (.157, .804, .91), (.98, .667, .176), (.72, .72, .745), (.933, .259, .729), (.953, .953, .941), (.07, .075, .09)
FP_FLOOR = (.955, .955, .948)
_fp_lin = lambda c: tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c)

def _fp_paint(arm, body):
    mats = {}
    for k, c in (("L", FP_BLUE), ("R", FP_ORANGE), ("M", FP_GREY)):
        m = bpy.data.materials.new("first_pic_" + k)
        if bpy.app.version < (5, 0, 0):
            m.use_nodes = True
        p = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        p.inputs["Base Color"].default_value, p.inputs["Roughness"].default_value = (*_fp_lin(tuple(.82 * x + .06 for x in c)), 1), .75
        mats[k] = m
    side = {}
    for x in "LR":
        for r in ("upperarm", "thigh"):
            stack = [arm.data.bones[body.roles[f"{r}.{x}"]]]
            while stack:
                b = stack.pop()
                side[b.name] = x
                stack += list(b.children)
    for i, o in enumerate(meshes_of(arm)):
        me = o.data = o.data.copy()
        if o.parent_type == "BONE" and len(me.vertices):
            V = np.array([v.co for v in me.vertices])
            m = (V.max(0) + V.min(0)) / 2
            me.vertices.foreach_set("co", (m + (V - m) * (1 - .0012 * (i % 6))).astype(np.float32).ravel())
        if o.parent == arm and o.parent_type == "BONE":
            who = [side.get(o.parent_bone, "M")] * len(me.polygons)
        else:
            names = {g.index: g.name for g in o.vertex_groups}
            top = [side.get(names.get(max(v.groups, key=lambda g: g.weight).group), "M") if v.groups else "M" for v in me.vertices]
            who = [max(set(q), key=q.count) for q in ([top[i] for i in p.vertices] for p in me.polygons)]
        me.materials.clear()
        for k in "LRM":
            me.materials.append(mats[k])
        me.polygons.foreach_set("material_index", ["LRM".index(k) for k in who])

def _fp_weapon_marks(o, marks_str, hand):
    if marks_str:
        P = [Vector([float(x) for x in p.split(",")]) for p in marks_str.split(";")]
    else:
        q = [Vector(c) for x in [o] + list(o.children_recursive) if x.type == "MESH" for c in ((o.matrix_world.inverted() @ x.matrix_world) @ Vector(b) for b in x.bound_box)]
        lo, hi = (Vector([f(v[i] for v in q) for i in range(3)]) for f in (min, max))
        k, m = max(range(3), key=lambda i: hi[i] - lo[i]), (lo + hi) / 2
        a, b = m.copy(), m.copy()
        a[k], b[k] = lo[k], hi[k]
        h = o.matrix_world.inverted() @ Vector(hand)
        a, b = (a, b) if (a - h).length < (b - h).length else (b, a)
        P = [a, h + (b - a).normalized() * (b - a).length * .10, b]
        P[1] = a + (b - a) * max(0, min(1, (P[1] - a).dot(b - a) / (b - a).length_squared))
    return [np.array(o.matrix_world @ p) for p in P]

def fp_load_pixels(file):
    im = bpy.data.images.load(file, check_existing=False)
    a = np.empty(len(im.pixels), np.float32)
    im.pixels.foreach_get(a)
    a = a.reshape(im.size[1], im.size[0], 4)[::-1].copy()
    bpy.data.images.remove(im)
    a[..., :3] = a[..., :3] * a[..., 3:] + np.array(FP_FLOOR, np.float32) * (1 - a[..., 3:]) if a[..., 3].min() < 1 else a[..., :3]
    a[..., 3] = 1
    return a

def fp_save_png(a, file):
    h, w = a.shape[:2]
    im = bpy.data.images.new("fp_out", w, h, alpha=False)
    rgba = a if a.shape[2] == 4 else np.dstack([a, np.ones((h, w), np.float32)])
    im.pixels.foreach_set(np.clip(rgba[::-1], 0, 1).astype(np.float32).ravel())
    im.filepath_raw, im.file_format = file, "PNG"
    im.save()
    bpy.data.images.remove(im)

def _fp_lay(a, d, x0, y0, col):
    m = np.clip(.5 - d, 0, 1)[..., None]
    q = a[y0:y0 + d.shape[0], x0:x0 + d.shape[1], :3]
    q[:] = q * (1 - m) + np.array(col, np.float32) * m

def _fp_field(a, pts, grow):
    x0, y0 = (int(max(0, min(p[i] for p in pts) - grow - 2)) for i in (0, 1))
    x1, y1 = (int(min(a.shape[1 - i], max(p[i] for p in pts) + grow + 3)) for i in (0, 1))
    return (None, 0, 0) if x1 <= x0 or y1 <= y0 else (np.stack(np.meshgrid(np.arange(x0, x1) + .5, np.arange(y0, y1) + .5), -1), x0, y0)

def fp_disc(a, p, r, col):
    for q, c in ((r + r * .28 + 1, FP_DARK), (r, col)):
        g, x, y = _fp_field(a, [p], q)
        if g is not None:
            _fp_lay(a, np.hypot(g[..., 0] - p[0], g[..., 1] - p[1]) - q, x, y, c)

def fp_line(a, p, q, w, col):
    p, q = np.array(p, float), np.array(q, float)
    for t, c in ((w + 1.2, FP_DARK), (w, col)):
        g, x, y = _fp_field(a, [p, q], t)
        if g is not None:
            u = np.clip(((g - p) @ (q - p)) / max((q - p) @ (q - p), 1e-9), 0, 1)
            _fp_lay(a, np.linalg.norm(g - p - u[..., None] * (q - p), axis=-1) - t, x, y, c)
```

## Toolkit Part 3b First Pictures Render

```python
class _FPView:
    def __init__(s, az, el, mid, tall, W, H):
        a, e = math.radians(az), math.radians(el)
        s.to = np.array([math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)])
        s.right = np.array([math.cos(a), math.sin(a), 0.0])
        s.up, s.mid, s.px, s.W, s.H = np.cross(s.to, s.right), np.asarray(mid, float), H / tall, W, H
    def see(s, p):
        d = np.asarray(p) - s.mid
        return [float(s.W / 2 + d @ s.right * s.px), float(s.H / 2 - d @ s.up * s.px)]
    def shoot(s, file, far):
        sc = bpy.context.scene
        cam = sc.camera
        cam.matrix_world = Matrix([[*r, 0] for r in np.stack([s.right, s.up, s.to], 1).tolist()] + [[0, 0, 0, 1]])
        cam.location = Vector(s.mid + s.to * far)
        cam.data.ortho_scale = max(s.W, s.H) / s.px
        sc.render.resolution_x, sc.render.resolution_y, sc.render.filepath = s.W, s.H, file
        bpy.ops.render.render(write_still=True)

def render_first_pictures(out_dir, views=("front", "three", "side"), side="right", height=1024, weapon=None, marks=None, frame=0, plain=False, rig_name=None, bone_map=None):
    out = os.path.abspath(out_dir)
    os.makedirs(out, exist_ok=True)
    arm, roles = find_rig(rig_name, bone_map)
    sc, B = bpy.context.scene, Body(arm, roles)
    _fp_paint(arm, B)
    gun = bpy.data.objects.get(weapon) if weapon else None
    keep = set(meshes_of(arm)) | ({gun, *gun.children_recursive} if gun else set())
    for x in bpy.data.objects:
        if x.type not in ("ARMATURE", "EMPTY") and x not in keep:
            x.hide_render = True
    cam = bpy.data.objects.new("fp_cam", bpy.data.cameras.new("fp_cam"))
    cam.data.type, cam.data.clip_end = "ORTHO", 1e4
    sc.collection.objects.link(cam)
    sc.camera = cam
    sc.render.engine, sc.cycles.device, sc.cycles.samples, sc.cycles.use_denoising = "CYCLES", "CPU", 16, False
    sc.render.film_transparent, sc.view_settings.view_transform = True, "Standard"
    sc.render.image_settings.media_type = "IMAGE"
    sc.render.image_settings.file_format, sc.render.image_settings.color_mode = "PNG", "RGBA"
    sc.world = bpy.data.worlds.new("fp_world")
    if bpy.app.version < (5, 0, 0):
        sc.world.use_nodes = True
    next(n for n in sc.world.node_tree.nodes if n.type == "BACKGROUND").inputs[0].default_value = (.62, .63, .66, 1)
    sun = bpy.data.objects.new("fp_sun", bpy.data.lights.new("fp_sun", "SUN"))
    sun.data.energy, sun.data.angle = 2.6, .2
    sc.collection.objects.link(sun)
    S, tall = B.scale, B.height * B.scale
    sx = -90 if side == "right" else 90
    face = math.degrees(math.atan2((np.array(arm.matrix_world.to_3x3()) @ B.fwd)[0], -(np.array(arm.matrix_world.to_3x3()) @ B.fwd)[1]))
    VIEWS = dict(front=(0, 0), three=(sx * .5, 8), side=(sx, 5))
    sc.frame_set(int(frame))
    J = B.now()
    hand = min((J["handL"], J["handR"]), key=lambda h: (Vector(h) - gun.matrix_world.translation).length) if gun else None
    wmarks = _fp_weapon_marks(gun, marks, hand) if gun else []
    P = np.array(list(J.values()) + list(wmarks))
    info = dict(space={k: [round(float(x), 4) for x in p] for k, p in J.items()}, weapon=[[round(float(x), 4) for x in p] for p in wmarks], views={})
    for name in views:
        az, el = VIEWS[name][0] + face, VIEWS[name][1]
        v = _FPView(az, el, (0, 0, 0), tall, height, height)
        x, y = P @ v.right, P @ v.up
        wide, high = np.ptp(x) + .34 * tall, max(np.ptp(y) + .24 * tall, 1.16 * tall)
        mid = v.right * (x.max() + x.min()) / 2 + v.up * (y.max() + y.min()) / 2
        v = _FPView(az, el, mid, high, int(max(height * wide / high, height * .6)) // 2 * 2, height)
        sun.rotation_euler = Vector(-(v.to * .62 + v.up * .9 + v.right * .45)).to_track_quat("-Z", "Y").to_euler()
        path = os.path.join(out, name + ".png")
        v.shoot(path, tall * 6)
        a, seen, m = fp_load_pixels(path), {k: v.see(p) for k, p in J.items()}, [v.see(p) for p in wmarks]
        if not plain:
            r = max(3.2, tall * v.px / 108)
            col = lambda j: FP_BLUE if j.endswith("L") else FP_ORANGE if j.endswith("R") else FP_PEARL
            for j, b, _ in BP_CHAIN:
                if j in seen and b in seen:
                    fp_line(a, seen[b], seen[j], r * .2, col(j))
            for p, q in zip(m, m[1:]):
                fp_line(a, p, q, r * .2, FP_PINK)
            for j in sorted(seen, key=lambda j: j[-1] in "LR"):
                fp_disc(a, seen[j], r, col(j))
            for p in m:
                fp_disc(a, p, r, FP_PINK)
        fp_save_png(a, path)
        info["views"][name] = dict(az=round(az, 1), el=el, pixels_a_unit=round(v.px, 3), size=[v.W, v.H], joints={k: [round(q, 1) for q in p] for k, p in seen.items()}, weapon=[[round(q, 1) for q in p] for p in m])
    json.dump(info, open(os.path.join(out, "joints.json"), "w"), indent=1)
    fig = dict(lengths=B.lengths(), view=dict(az=round(sx + face, 1), el=5), near={}, scale=None)
    json.dump(fig, open(os.path.join(out, "figure.json"), "w"), indent=1)
    return info, fig
```

## Toolkit Part 4 Read Key Sheet Core

```python
RK_NAMES = {"L": (40, 205, 232), "R": (250, 170, 45), "W": (238, 66, 186), "P": (243, 243, 240)}
RK_SPINE = ["head", "neck", "chest", "waist", "hips"]
RK_ARM, RK_LEG = ["shoulder", "elbow", "wrist", "hand"], ["hip", "knee", "ankle", "toe"]
RK_LONG = dict(neck=.165, chest=.205, waist=.105, hips=.075, shoulder=.125, elbow=.175, wrist=.170, hand=.085, hip=.080, knee=.270, ankle=.245, toe=.105)
RK_LIMIT = dict(L=30, R=30, W=34, P=13)
RK_SIG = dict(L=17.0, R=20.0, W=22.0, P=7.0)

def _rk_load_rgb(path):
    im = bpy.data.images.load(path, check_existing=False)
    w, h = im.size
    a = np.empty(w * h * 4, np.float32)
    im.pixels.foreach_get(a)
    bpy.data.images.remove(im)
    return np.clip(a.reshape(h, w, 4)[::-1, :, :3], 0.0, 1.0)

def _rk_rgb_to_lab(rgb):
    lin = np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)
    X = lin[..., 0] * 0.4124564 + lin[..., 1] * 0.3575761 + lin[..., 2] * 0.1804375
    Y = lin[..., 0] * 0.2126729 + lin[..., 1] * 0.7151522 + lin[..., 2] * 0.0721750
    Z = lin[..., 0] * 0.0193339 + lin[..., 1] * 0.1191920 + lin[..., 2] * 0.9503041
    def f(t):
        return np.where(t > 0.008856, np.cbrt(np.maximum(t, 0.0)), 7.787 * t + 16.0 / 116.0)
    fx, fy, fz = f(X / 0.95047), f(Y), f(Z / 1.08883)
    return np.stack([116.0 * fy - 16.0, 500.0 * (fx - fy), 200.0 * (fy - fz)], -1).astype(np.float32)

_RK_TONES = {k: _rk_rgb_to_lab(np.array([[v]], np.float32) / 255.0)[0, 0] for k, v in RK_NAMES.items()}

def _rk_off(lab, k):
    d = lab - _RK_TONES[k]
    if k == "P":
        return np.sqrt(d[..., 0] ** 2 + (1.6 * d[..., 1]) ** 2 + (1.6 * d[..., 2]) ** 2)
    return np.sqrt((d[..., 0] * .45) ** 2 + d[..., 1] ** 2 + d[..., 2] ** 2)

def _rk_conv2(img, ker):
    kh, kw = ker.shape
    ph, pw = kh // 2, kw // 2
    pad = np.pad(img, ((ph, ph), (pw, pw)), mode="edge")
    H, W = pad.shape
    fh = 1 << int(np.ceil(np.log2(max(H, 2))))
    fw = 1 << int(np.ceil(np.log2(max(W, 2))))
    fk = np.zeros((fh, fw), np.float32)
    fk[:kh, :kw] = ker
    fk = np.roll(np.roll(fk, -ph, 0), -pw, 1)
    out = np.fft.irfft2(np.fft.rfft2(pad, s=(fh, fw)) * np.fft.rfft2(fk), s=(fh, fw)).real
    return out[ph:ph + img.shape[0], pw:pw + img.shape[1]].astype(np.float32)

def _rk_dilate(arr, r):
    r = max(1, int(r))
    out = arr.copy()
    for axis in (0, 1):
        pad = np.pad(out, ((r, r), (0, 0)) if axis == 0 else ((0, 0), (r, r)), mode="edge")
        if axis == 0:
            wins = np.lib.stride_tricks.sliding_window_view(pad, 2 * r + 1, axis=0)
        else:
            wins = np.lib.stride_tricks.sliding_window_view(pad, 2 * r + 1, axis=1)
        out = wins.max(axis=-1)
    return out

def _rk_erode(arr, r):
    return -_rk_dilate(-arr.astype(np.float32), r)

def _rk_centroids(mask):
    H, W = mask.shape
    seen = np.zeros_like(mask, bool)
    ys, xs = np.nonzero(mask)
    pts = []
    for y0, x0 in zip(ys.tolist(), xs.tolist()):
        if seen[y0, x0]:
            continue
        stack = [(y0, x0)]
        seen[y0, x0] = True
        sy = sx = cnt = 0
        while stack:
            cy, cx = stack.pop()
            sy += cy; sx += cx; cnt += 1
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    ny, nx = cy + dy, cx + dx
                    if 0 <= ny < H and 0 <= nx < W and mask[ny, nx] and not seen[ny, nx]:
                        seen[ny, nx] = True
                        stack.append((ny, nx))
        pts.append((sx / cnt, sy / cnt))
    return pts
```

## Toolkit Part 4b Key Sheet Detectors

```python
def _rk_ringed(lab, r, colours="LRWP"):
    R = int(np.ceil(r + 3))
    y, x = np.mgrid[-R:R + 1, -R:R + 1]
    d = np.hypot(x, y)
    inner = np.float32(np.clip(r - .6 - d + .5, 0, 1))
    ring = np.float32(np.clip(1.6 - np.abs(d - (r + 1.0)), 0, 1))
    dark = np.clip((66 - lab[..., 0]) / 34, 0, 1).astype(np.float32)
    g = _rk_conv2(dark, ring / max(ring.sum(), 1e-6))
    out = {}
    for k in colours:
        m = np.exp(-(_rk_off(lab, k) / RK_SIG[k]) ** 2).astype(np.float32)
        out[k] = _rk_conv2(m, inner / max(inner.sum(), 1e-6)) * np.clip(g * 1.15, 0, 1)
    return out

def _rk_tops(m, r, low):
    pk = (m >= _rk_dilate(m, max(1, int(.8 * r))) - 1e-7) & (m > low)
    return [(float(x), float(y), float(m[int(round(y)), int(round(x))])) for x, y in _rk_centroids(pk)]

def _rk_radius(lab):
    def score(r):
        q = _rk_ringed(lab, r, "LR")
        return sum(sorted((t[2] for k in "LR" for t in _rk_tops(q[k], r, .30)), reverse=True)[:16])
    v = {r: score(r) for r in (3.5, 4.5, 5.5, 7.0, 8.5, 10.0)}
    r = max(v, key=v.get)
    v.update({x: score(x) for x in (max(2.5, r - .75), r + .75)})
    return float(max(v, key=v.get))

def _rk_discs(lab, r0, low=.22):
    q = _rk_ringed(lab, r0)
    out = [(k, x, y, r0, v) for k in RK_NAMES for x, y, v in _rk_tops(q[k], r0, low)]
    out.sort(key=lambda o: -o[4])
    keep = []
    for o in out:
        if all(np.hypot(o[1] - p[1], o[2] - p[2]) > .75 * r0 for p in keep):
            keep.append(o)
    return keep

def _rk_pairs(M, A, B, col, r0, n=36):
    if not len(A) or not len(B):
        return np.zeros((len(A), len(B))), np.zeros((len(A), len(B)))
    m, (H, W) = M[col], M[col].shape
    p, q = np.array([a[1:3] for a in A])[:, None], np.array([b[1:3] for b in B])[None]
    L = np.linalg.norm(q - p, axis=-1)
    u = (q - p) / np.maximum(L, 1e-6)[..., None]
    lo = np.minimum(1.35 * r0, L * .5)
    t = lo[..., None] + (L - 2 * lo)[..., None] * np.linspace(0, 1, n)
    P = p[:, :, None] + u[:, :, None] * t[..., None]
    x, y = np.clip(np.round(P[..., 0]), 0, W - 1).astype(int), np.clip(np.round(P[..., 1]), 0, H - 1).astype(int)
    S = np.where(L < 3.0 * r0, np.maximum(m[y, x].mean(-1), .75), m[y, x].mean(-1))
    return np.where(L < 1e-3, 0, S), L

def _rk_chain(s0, l0, S, L, names, H, keep=80, gap=.30):
    n, paths = len(S), [(0.0, [])]
    for nm in names:
        top, new = RK_LONG[nm] * H * 1.12, []
        for sc, path in paths:
            last = path[-1] if path else -1
            for j in range(n):
                if j in path:
                    continue
                if last is None:
                    new.append((sc - .10, path + [j])); continue
                s, l = (s0[j], l0[j]) if last == -1 else (S[last, j], L[last, j])
                if l > top * 1.3 or (s < .30 and l > .16 * H):
                    continue
                new.append((sc + (s if s >= .30 else s - .30) - max(0, l / top - 1) * 4 - .35 * l / H, path + [j]))
            new.append((sc - gap, path + [None]))
        new.sort(key=lambda o: -o[0])
        paths = new[:keep]
    return paths
```

## Toolkit Part 4c Key Sheet Runner

```python
def _rk_read_cell(lab, r0, H, weapon=0, D=None):
    D = D if D is not None else _rk_discs(lab, r0)
    rd = max(1, int(round(.34 * r0)))
    M = {c: _rk_dilate((_rk_off(lab, c) < RK_LIMIT[c] * 1.2).astype(np.float32), rd) > 0.5 for c in RK_NAMES}
    got, sure, P = {}, {}, [d for d in D if d[0] == "P"]
    if len(P) >= 2:
        S, L = _rk_pairs(M, P, P, "P", r0)
        hub = {}
        for nm in ("shoulder", "hip"):
            v = np.zeros(len(P))
            for c in "LR":
                C = [d for d in D if d[0] == c]
                if C:
                    s_, l_ = _rk_pairs(M, P, C, c, r0)
                    v += .5 * np.where(l_ < RK_LONG[nm] * H * 1.3, s_, 0).max(1)
            hub[nm] = v
        best = (-9, None)
        for a in range(len(P)):
            for sc, path in _rk_chain(S[a], L[a], S, L, RK_SPINE[1:], H, keep=24, gap=.55):
                if a in path or path[0] is None or path[3] is None:
                    continue
                X = [np.array(P[i][1:3]) for i in [a] + path if i is not None]
                if any((X[i + 1] - X[i]) @ (X[i + 2] - X[i + 1]) < 0 for i in range(len(X) - 2)):
                    continue
                q = sc + .35 * sum(np.linalg.norm(v - u) for u, v in zip(X, X[1:])) / H + hub["shoulder"][path[0]] + hub["hip"][path[3]] + .3 * np.mean([P[i][4] for i in [a] + path if i is not None])
                if q > best[0]:
                    best = (q, [a] + path)
        if best[1] is not None:
            for nm, idx in zip(RK_SPINE, best[1]):
                if idx is not None:
                    got[nm] = P[idx][1:3]
            sure["spine"] = round(float(best[0]) / 6, 2)
    for s in "LR":
        C = [d for d in D if d[0] == s]
        if "neck" not in got or "hips" not in got or not C:
            continue
        S, L = _rk_pairs(M, C, C, s, r0)
        sn, ln = _rk_pairs(M, [("P",) + tuple(got["neck"])], C, s, r0)
        sh, lh = _rk_pairs(M, [("P",) + tuple(got["hips"])], C, s, r0)
        A_, B_ = _rk_chain(sn[0], ln[0], S, L, RK_ARM, H), _rk_chain(sh[0], lh[0], S, L, RK_LEG, H)
        best = (-9, None, None)
        for a in A_:
            ia = {x for x in a[1] if x is not None}
            for b in B_:
                if a[0] + b[0] <= best[0]:
                    break
                if ia & {x for x in b[1] if x is not None}:
                    continue
                best = (a[0] + b[0], a, b)
        if best[1] is None:
            continue
        for nm, (sc, path) in ((RK_ARM, best[1]), (RK_LEG, best[2])):
            for n, j in zip(nm, path):
                if j is not None:
                    got[n + s] = C[j][1:3]
            sure[nm[0] + s] = round(float(sc) / 4, 2)
    if weapon:
        got["weapon"] = [c[1:3] for c in D if c[0] == "W"]
    return got, sure, D

def read_key_sheet(path, cols=4, rows=3, weapon=False, fix_path=None):
    stem = os.path.splitext(path)[0]
    rgb = _rk_load_rgb(path)
    h, w = rgb.shape[:2]
    trim = int(0.012 * h / rows * 2)
    boxes = [(int(c * w / cols) + trim, int(r * h / rows) + trim, int((c + 1) * w / cols) - trim, int((r + 1) * h / rows) - trim) for r in range(rows) for c in range(cols)]
    up = 2 if (h / rows) < 480 else 1
    def _up(img):
        return np.repeat(np.repeat(img, up, axis=0), up, axis=1) if up > 1 else img
    labs = [_rk_rgb_to_lab(_up(rgb[y0:y1, x0:x1])) for x0, y0, x1, y1 in boxes]
    r0 = _rk_radius(labs[min(1, len(labs) - 1)])
    Ds = [_rk_discs(l, r0) for l in labs]
    hs = [max(y) - min(y) for d_ in Ds if len(y := [d[2] for d in d_ if d[0] != "W"]) > 8]
    H = float(np.percentile(hs, 85)) if hs else float(h * up / rows * 0.75)
    fix = json.load(open(fix_path, encoding="utf-8")) if (fix_path and os.path.exists(fix_path)) else {}
    want = RK_SPINE + [a + s for s in "LR" for a in RK_ARM + RK_LEG]
    out_cells, vis = [], rgb * 0.5 + 0.5
    for i, ((x0, y0, x1, y1), l, D) in enumerate(zip(boxes, labs, Ds)):
        g, s, D = _rk_read_cell(l, r0, H, int(weapon), D)
        g = {n: ([p[0] / up + x0, p[1] / up + y0] if n != "weapon" else [[q[0] / up + x0, q[1] / up + y0] for q in p]) for n, p in g.items()}
        k_ = fix.get("scale", 1.0)
        for n, p in fix.get(str(i + 1), {}).items():
            if p is None:
                g.pop(n, None); continue
            if n == "weapon":
                g[n] = {m_: [round(float(v[0]) * k_, 1), round(float(v[1]) * k_, 1)] for m_, v in p.items()}
            else:
                g[n] = [round(float(p[0]) * k_, 1), round(float(p[1]) * k_, 1)]
        for a, b, _ in BP_CHAIN:
            if a in g and b in g:
                fp_line(vis, g[b], g[a], 2.0, (0.05, 0.65, 0.15))
        for n, p in g.items():
            if n != "weapon":
                fp_disc(vis, p, max(4.0, r0 * 0.7), FP_BLUE if n.endswith("L") else FP_ORANGE if n.endswith("R") else FP_PEARL)
        wpts = g.get("weapon", {})
        for q in (wpts.values() if isinstance(wpts, dict) else wpts):
            fp_disc(vis, q, max(4.5, r0 * 0.8), FP_PINK)
        miss = [n for n in want if n not in g]
        out_cells.append(dict(points={n: ([round(p[0], 1), round(p[1], 1)] if n != "weapon" else p) for n, p in g.items()}, missing=miss, sure=s))
    js = dict(sheet=path, size=[w, h], cols=cols, rows=rows, disc_radius=round(r0, 2), height=round(H, 1), cells=out_cells)
    json.dump(js, open(stem + ".points.json", "w", encoding="utf-8"), indent=1)
    fp_save_png(vis, stem + ".read.png")
    return js
```

## Toolkit Part 5 Lift Points

```python
LP_LONG = ("elbow", "wrist", "knee", "ankle")

def _lp_axes(az, el):
    a, e = np.radians(az), np.radians(el)
    to = np.array([np.sin(a) * np.cos(e), -np.cos(a) * np.cos(e), np.sin(e)])
    right = np.array([np.cos(a), np.sin(a), 0.0])
    return right, np.cross(to, right), to

def _lp_scale(cells, length):
    v = []
    for a, b, n in BP_CHAIN:
        if n in LP_LONG:
            l = sorted(np.hypot(*(np.subtract(c[a], c[b]))) / length[n] for c in cells if a in c and b in c)
            if len(l) > 1:
                v.append(np.mean(l[-2:]))
    return float(np.median(v)) if v else 100.0

def lift_cell(points, length, view, near=(), px=1.0):
    right, up, to = _lp_axes(view.get("az", -90), view.get("el", 0))
    reach = sum(length[n] for n in ("shoulder", "elbow", "wrist", "hand"))
    seen = [np.hypot(*np.subtract(points[a], points[b])) / px / length[n] for a, b, n in BP_CHAIN if n in LP_LONG and a in points and b in points]
    size = max(1.0, float(np.sort(seen)[-2:].mean())) if len(seen) > 1 else 1.0
    out, choose, over = {"hips": np.zeros(3)}, [], []
    for a, b, n in BP_CHAIN:
        if a not in points or b not in points or b not in out:
            continue
        d = np.subtract(points[a], points[b]) / (px * size) * [1, -1]
        L, s = length[n], float(np.hypot(*d))
        if s > L:
            if s > 1.06 * L:
                over.append([a, round(s / L, 2)])
            d, s = d * L / s, L
        deep = float(np.sqrt(max(L * L - s * s, 0)))
        if 2 * deep > .1 * reach:
            choose.append([a, round(2 * deep, 3)])
        out[a] = out[b] + right * d[0] + up * d[1] + to * (deep if a in near else -deep)
    return {k: v.round(4).tolist() for k, v in out.items()}, round(size, 3), sorted(choose, key=lambda x: -x[1]), over

def lift_sheet(points_json_path, figure_json_path, out_path=None):
    sheet = json.load(open(points_json_path, encoding="utf-8"))
    fig = json.load(open(figure_json_path, encoding="utf-8"))
    cells = [c["points"] for c in sheet["cells"]]
    px = fig.get("scale") or _lp_scale(cells, fig["lengths"])
    res = dict(sheet=sheet.get("sheet"), pixels_a_unit=round(px, 2), view=fig["view"], cells={})
    for i, c in enumerate(cells, 1):
        if "hips" not in c:
            continue
        P, size, choose, over = lift_cell(c, fig["lengths"], fig["view"], fig.get("near", {}).get(str(i), ()), px)
        res["cells"][str(i)] = dict(joints=P, size=size, choose=choose, too_long=over)
    out = out_path or points_json_path.replace(".points.json", "") + ".joints.json"
    json.dump(res, open(out, "w", encoding="utf-8"), indent=1)
    return res
```

## Toolkit Part 6 Pose Helpers and Plan

```python
_PF_Z = np.array([0, 0, 1.0])

def _pf_frame(a, b):
    a = bp_unit(a)
    b = bp_orth(b, a)
    return np.stack([a, b, np.cross(a, b)], 1)

def _pf_turn(axis, deg):
    return np.array(Matrix.Rotation(math.radians(deg), 3, Vector(axis)))

def _pf_least(a, b):
    return np.array(Vector(bp_unit(a)).rotation_difference(Vector(bp_unit(b))).to_matrix())

def _pf_part(R, w):
    q = Matrix(R.tolist()).to_quaternion()
    q = q if q.w >= 0 else -q
    return np.array(Matrix.Identity(3).to_quaternion().slerp(q, w).to_matrix())

def _pf_foot_way(J, x, right):
    ankle, toe, knee, hip = (J.get(j + x) for j in ("ankle", "toe", "knee", "hip"))
    look = np.array([0, -1.0])
    if "hipL" in J and "hipR" in J:
        s = (J["hipL"] - J["hipR"])[:2]
        look = np.array([s[1], -s[0]]) / max(np.linalg.norm(s), 1e-9)
    if hip is not None and knee is not None and ankle is not None:
        n = bp_unit(ankle - hip)
        pole = (knee - hip) - ((knee - hip) @ n) * n
        look = look + 2.2 * (pole / np.linalg.norm(knee - hip))[:2]
        look = look / max(np.linalg.norm(look), 1e-9)
    if ankle is not None and toe is not None:
        t, r = toe - ankle, right[:2] / np.linalg.norm(right[:2])
        flat = math.sqrt(max(t @ t - t[2] ** 2, 0)) / max(np.linalg.norm(t), 1e-9)
        p = float(np.clip(t[:2] @ r / max(flat * np.linalg.norm(t), 1e-9), -1, 1))
        q, w = np.array([-r[1], r[0]]) * math.sqrt(1 - p * p), .5 * max(0, min(1, (flat - .45) / .4))
        look = max((r * p + q, r * p - q), key=lambda v: v @ look) * w + look * (1 - w)
    return round(math.degrees(math.atan2(look[0], -look[1])))

def guess_pose_plan(cells, B, every, right, k_len):
    plan, was, before, hips = {}, {}, {}, np.zeros(2)
    for n, k in enumerate(sorted(cells, key=int)):
        J = {j: np.array(p) * k_len for j, p in cells[k]["joints"].items()}
        low = {x: J["toe" + x][2] for x in "LR" if "toe" + x in J}
        if not low:
            plan[k] = dict(frame=n * every, stand={})
            continue
        down = [x for x in low if low[x] < min(low.values()) + .07 * B.height * B.scale]
        spots, both = {}, [x for x in down if x in was]
        if len(both) == 2:
            gap = np.linalg.norm((J["toeL"] - J["toeR"])[:2] - (np.array(was["L"][:2]) - was["R"][:2]))
            if gap > .06 * B.height * B.scale:
                x = max("LR", key=lambda x: np.linalg.norm(J["toe" + x] - before["toe" + x]))
                both = [q for q in both if q != x]
                was = {q: v for q, v in was.items() if q != x}
        if both:
            hips = np.mean([np.array(was[x][:2]) - J["toe" + x][:2] for x in both], 0)
        for x in down:
            spots[x] = was.get(x) or [round(float(q), 3) for q in hips + J["toe" + x][:2]] + [_pf_foot_way(J, x, right)]
        plan[k] = dict(frame=n * every, stand=spots)
        for x in down:
            t = J["toe" + x] - J.get("ankle" + x, J["toe" + x])
            up = math.degrees(math.asin(max(-1, min(1, -t[2] / max(np.linalg.norm(t), 1e-9))))) - B.sole[x]
            if up > 22:
                plan[k].setdefault("heel", {})[x] = int(min(85, round(up)))
        was, before = spots, J
    return plan
```

## Toolkit Part 6b Pose Solver Core

```python
def _pf_aim(u0, f0, u1, f1, base, fold0, bw):
    h0 = np.cross(bp_unit(u0), bp_orth(fold0, bp_unit(u0)))
    car = _pf_least(base @ u0, u1) @ base @ h0
    h1 = np.cross(bp_unit(u1), bp_unit(f1))
    s = np.linalg.norm(h1)
    h1 = bp_unit(min(1, (s - .12) / .35) * (h1 / s * bw) + (1 - min(1, (s - .12) / .35)) * bp_unit(car)) if s > .12 else bp_unit(car)
    return _pf_frame(u1, h1) @ _pf_frame(u0, h0).T, _pf_frame(f1, h1) @ _pf_frame(f0, h0).T

def _pf_solve_pose(k, c, J, B, roles, at, IN, right, upv, to, sheet, cells, k_len, gun, held, blade, wmarks):
    d = lambda i, j, o: J[i] - J[j] if i in J and j in J else o
    hips = _pf_frame(d("chest", "hips", d("neck", "hips", B.up)), d("hipL", "hipR", B.left)) @ _pf_frame(at("neck") - at("hips"), B.left).T
    chest = _pf_frame(d("neck", "chest", d("neck", "hips", B.up)), d("shoulderL", "shoulderR", d("hipL", "hipR", B.left))) @ _pf_frame(at("neck") - at("chest"), B.left).T
    R = {B.hips: hips}
    for i, b in enumerate(B.spine):
        R[b] = _pf_part(chest @ hips.T, (i + 1) / len(B.spine)) @ hips
    look, seen = IN @ np.array([*c.get("look", [0, -1]), 0.0]), chest @ B.fwd
    side = max(-65.0, min(65.0, math.degrees(math.atan2(np.cross(bp_orth(seen, B.up), bp_orth(look, B.up)) @ B.up, bp_orth(seen, B.up) @ bp_orth(look, B.up)))))
    R[roles["head"]] = _pf_frame(bp_unit(bp_unit(d("head", "neck", B.up)) + .6 * (chest @ B.up)), _pf_turn(B.up, side) @ (chest @ B.left)) @ _pf_frame(B.up, B.left).T
    for x in "LR":
        S = "." + x
        ua, fa = _pf_aim(at("elbow" + x) - at("shoulder" + x), at("wrist" + x) - at("elbow" + x), d("elbow" + x, "shoulder" + x, chest @ (at("elbow" + x) - at("shoulder" + x))), d("wrist" + x, "elbow" + x, chest @ (at("wrist" + x) - at("elbow" + x))), chest, B.fwd, 1.0)
        R[roles["upperarm" + S]], R[roles["lowerarm" + S]] = ua, fa
        h0 = at("hand" + x) - at("wrist" + x)
        R[roles["hand" + S]] = _pf_part(_pf_least(fa @ h0, d("hand" + x, "wrist" + x, fa @ h0)), .7) @ fa
        if gun and x == held and blade.get(k) and len(blade[k]) > 1:
            P_ = np.array(blade[k][-2:], float)
            v = (P_[1] - P_[0]) * [1, -1] / (sheet["pixels_a_unit"] * cells[k]["size"]) * k_len / B.scale
            L_ = np.linalg.norm(wmarks[-1] - wmarks[-2])
            deep = math.sqrt(max(L_ * L_ - v @ v, 0)) * (1 if c.get("blade") == "near" else -1 if c.get("blade") == "far" else 0)
            T = _pf_least(R[roles["hand" + S]] @ (wmarks[-1] - wmarks[-2]), IN @ (right * v[0] + upv * v[1] + to * deep))
            q = Matrix(T.tolist()).to_quaternion()
            ax = bp_unit(fa @ (at("wrist" + x) - at("elbow" + x)))
            roll = ((2 * math.degrees(math.atan2(np.array(q.axis) @ ax * math.sin(q.angle / 2), math.cos(q.angle / 2)))) + 180) % 360 - 180
            R[roles["lowerarm" + S]] = _pf_turn(ax, max(-80, min(80, .8 * roll))) @ fa
            R[roles["hand" + S]] = T @ R[roles["hand" + S]]
    A = {x: hips @ (at("hip" + x) - at("hips")) for x in "LR"}
    spots, feet = {}, {}
    for x, s in c.get("stand", {}).items():
        tw = _pf_turn(B.up, s[2])
        heel = float(c.get("heel", {}).get(x, 0))
        F_ = tw @ _pf_turn(B.left, heel)
        ball = IN @ (np.array([s[0], s[1], 0.0]) / B.scale) + B.up * (at("toe" + x) @ B.up)
        feet[x], spots[x] = F_, ball - F_ @ (at("toe" + x) - at("ankle" + x))
    if spots:
        H = np.mean([spots[x] - A[x] - (d("knee" + x, "hip" + x, -B.up) + d("ankle" + x, "knee" + x, -B.up)) for x in spots], 0)
        for _ in range(40):
            worst = 0
            for x in spots:
                reach = np.linalg.norm(at("knee" + x) - at("hip" + x)) + np.linalg.norm(at("ankle" + x) - at("knee" + x))
                v = spots[x] - H - A[x]
                over = np.linalg.norm(v) - .985 * reach
                if over > 0:
                    H = H + bp_unit(v) * over * .7 - B.up * over * .1; worst = max(worst, over)
            if worst < 1e-4:
                break
    else:
        H = at("hips").copy()
        low = min(((H + J[j]) @ B.up for j in ("toeL", "toeR", "ankleL", "ankleR") if j in J), default=0.0)
        H = H + B.up * (B.floor + .06 * B.height - low)
    for x in "LR":
        S = "." + x
        u0, f0 = at("knee" + x) - at("hip" + x), at("ankle" + x) - at("knee" + x)
        u1, f1 = d("knee" + x, "hip" + x, hips @ u0), d("ankle" + x, "knee" + x, hips @ f0)
        if x in spots:
            v, l1, l2 = spots[x] - H - A[x], np.linalg.norm(u0), np.linalg.norm(f0)
            D, n = np.clip(np.linalg.norm(v), abs(l1 - l2) * 1.02, (l1 + l2) * .9995), bp_unit(v)
            pole = u1 - (u1 @ n) * n
            front = feet[x] @ B.fwd
            pole = bp_orth((bp_unit(pole) if np.linalg.norm(pole) > .12 * l1 else bp_orth(front, n)) + .35 * bp_orth(front, n), n)
            ca = np.clip((l1 * l1 + D * D - l2 * l2) / (2 * l1 * D), -1, 1)
            u1, f1 = (n * ca + pole * math.sqrt(1 - ca * ca)) * l1, n * D - (n * ca + pole * math.sqrt(1 - ca * ca)) * l1
        t_, s_ = _pf_aim(u0, f0, u1, f1, hips, -B.fwd, 1.0)
        R[roles["thigh" + S]], R[roles["shin" + S]] = t_, s_
        h0 = at("toe" + x) - at("ankle" + x)
        R[roles["foot" + S]] = feet[x] if x in feet else _pf_least(s_ @ h0, d("toe" + x, "ankle" + x, s_ @ h0)) @ s_
    return R, H
```

## Toolkit Part 6c Pose Solver Runner

```python
def pose_from_points(joints_path, out_path=None, plan_path=None, points_path=None, weapon=None, marks=None, every=20, rig_name=None, bone_map=None):
    arm, roles = find_rig(rig_name, bone_map)
    B, sheet = Body(arm, roles), json.load(open(joints_path, encoding="utf-8"))
    cells, W = sheet["cells"], np.array(arm.matrix_world)
    G = W[:3, :3] / B.scale
    yaw = math.degrees(math.atan2((G @ B.fwd)[0], -(G @ B.fwd)[1]))
    IN, at = G.T @ _pf_turn(_PF_Z, yaw), lambda j: B.at[j][1]
    B.sole = {x: math.degrees(math.asin(max(-1, min(1, float(bp_unit(at("ankle" + x) - at("toe" + x)) @ B.up))))) for x in "LR"}
    V = sheet["view"]
    a, e = math.radians(V.get("az", -90)), math.radians(V.get("el", 0))
    to, right = np.array([math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)]), np.array([math.cos(a), math.sin(a), 0.0])
    upv = np.cross(to, right)
    legs = [sum(np.linalg.norm(np.subtract(c["joints"][a_ + x], c["joints"][b_ + x])) for a_, b_ in (("knee", "hip"), ("ankle", "knee"))) for c in cells.values() for x in "LR" if all(j + x in c["joints"] for j in ("hip", "knee", "ankle"))]
    mine = np.mean([np.linalg.norm(at("knee" + x) - at("hip" + x)) + np.linalg.norm(at("ankle" + x) - at("knee" + x)) for x in "LR"]) * B.scale
    k_len = float(mine / np.median(legs)) if legs else 1.0
    pfile = plan_path or joints_path.replace(".joints.json", "") + ".plan.json"
    if os.path.exists(pfile):
        plan = json.load(open(pfile, encoding="utf-8"))
    else:
        plan = guess_pose_plan(cells, B, every, right, k_len)
        json.dump(plan, open(pfile, "w", encoding="utf-8"), indent=1)
    gun, blade, wmarks, held = bpy.data.objects.get(weapon or ""), {}, None, None
    if gun:
        px = json.load(open(points_path, encoding="utf-8"))["cells"] if points_path else []
        blade = {str(i + 1): ([v[q] for q in ("pommel", "guard", "tip") if v.get(q)] if isinstance(v := c["points"].get("weapon"), dict) else v) for i, c in enumerate(px)}
        P = gun
        while P and not (P.parent == arm and P.parent_type == "BONE"):
            P = P.parent
        held = "L" if P.parent_bone in [b.name for b in [arm.data.bones[roles["hand.L"]], *arm.data.bones[roles["hand.L"]].children_recursive]] else "R"
        rel = np.linalg.inv(np.array(arm.pose.bones[P.parent_bone].matrix)) @ np.linalg.inv(W) @ np.array(gun.matrix_world)
        M = B.rest[P.parent_bone] @ rel
        c = np.array([(gun.matrix_world.inverted() @ x.matrix_world) @ Vector(b) for x in [gun, *gun.children_recursive] if x.type == "MESH" for b in x.bound_box])
        k_ax = int(np.ptp(c, 0).argmax())
        pa, pb = c.mean(0), c.mean(0)
        pa[k_ax], pb[k_ax] = c[:, k_ax].min(), c[:, k_ax].max()
        wmarks = [M[:3, :3] @ p + M[:3, 3] for p in (pa, pb)]
        if np.linalg.norm(wmarks[0] - at("wrist" + held)) > np.linalg.norm(wmarks[1] - at("wrist" + held)):
            wmarks = wmarks[::-1]
    order, stack = [], [b for b in arm.data.bones if not b.parent]
    while stack:
        b = stack.pop(0); order.append(b.name); stack += list(b.children)
    arm.animation_data_create()
    act = bpy.data.actions.new(arm.name + "_key_poses")
    arm.animation_data.action = act
    frames = []
    for k in sorted(cells, key=int):
        c = plan.get(k, {"skip": True})
        if c.get("skip"):
            continue
        J = {j: IN @ (np.array(p) * k_len / B.scale) for j, p in cells[k]["joints"].items()}
        R, H = _pf_solve_pose(k, c, J, B, roles, at, IN, right, upv, to, sheet, cells, k_len, gun, held, blade, wmarks)
        pose = {}
        for b in order:
            pb, r, p = arm.pose.bones[b], B.rest[b], B.parent[b]
            carried = pose[p] @ np.linalg.inv(B.rest[p]) @ r if p else r.copy()
            m = carried.copy()
            if b in R:
                m[:3, :3] = R[b] @ r[:3, :3]
            if b == B.hips:
                m[:3, 3] = H
            pose[b] = m
            basis = Matrix((np.linalg.inv(carried) @ m).tolist())
            if b in R:
                pb.rotation_mode = "QUATERNION"
                q = basis.to_quaternion()
                pb.rotation_quaternion = q if q.dot(pb.rotation_quaternion) >= 0 else -q
                pb.keyframe_insert("rotation_quaternion", frame=c["frame"])
                if b == B.hips:
                    pb.location = basis.to_translation()
                    pb.keyframe_insert("location", frame=c["frame"])
        frames.append(c["frame"])
    if out_path:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(out_path))
    return act, frames
```

## Toolkit Part 7 R15 Rig and Combat Polish

```python
R15_BONES = [
    ("LowerTorso", None, (0, 0, -1.0), (0, 0, -0.60)),
    ("UpperTorso", "LowerTorso", (0, 0, -0.60), (0, 0, 1.049)),
    ("Head", "UpperTorso", (0, 0, 1.049), (0, 0, 2.20)),
    ("LeftUpperArm", "UpperTorso", (1.0, 0, 0.79), (1.5, 0, 0.014)),
    ("LeftLowerArm", "LeftUpperArm", (1.5, 0, 0.014), (1.5, 0, -0.756)),
    ("LeftHand", "LeftLowerArm", (1.5, 0, -0.756), (1.5, 0, -1.008)),
    ("RightUpperArm", "UpperTorso", (-1.0, 0, 0.79), (-1.5, 0, 0.014)),
    ("RightLowerArm", "RightUpperArm", (-1.5, 0, 0.014), (-1.5, 0, -0.756)),
    ("RightHand", "RightLowerArm", (-1.5, 0, -0.756), (-1.5, 0, -1.008)),
    ("LeftUpperLeg", "LowerTorso", (0.5, 0, -1.0), (0.5, 0, -1.87)),
    ("LeftLowerLeg", "LeftUpperLeg", (0.5, 0, -1.87), (0.5, 0, -2.797)),
    ("LeftFoot", "LeftLowerLeg", (0.5, 0, -2.797), (0.5, -0.45, -2.99)),
    ("RightUpperLeg", "LowerTorso", (-0.5, 0, -1.0), (-0.5, 0, -1.87)),
    ("RightLowerLeg", "RightUpperLeg", (-0.5, 0, -1.87), (-0.5, 0, -2.797)),
    ("RightFoot", "RightLowerLeg", (-0.5, 0, -2.797), (-0.5, -0.45, -2.99)),
]

def build_r15_armature(char_objs, z0=3.0, name="R15Rig"):
    data = bpy.data.armatures.new(name)
    arm = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(arm)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    for bn, parent, h, t in R15_BONES:
        eb = data.edit_bones.new(bn)
        eb.head = Vector((h[0], h[1], h[2] + z0))
        eb.tail = Vector((t[0], t[1], t[2] + z0))
        eb.align_roll(Vector((0, -1, 0)))
        if parent:
            eb.parent = data.edit_bones[parent]
    bpy.ops.object.mode_set(mode="OBJECT")
    for pb in arm.pose.bones:
        pb.rotation_mode = "QUATERNION"
    bpy.context.view_layer.update()
    for o in char_objs:
        p = str(o.get("part") or o.name.split("__")[0])
        if p in ("scalp", "scalp_back", "cap") or p.startswith("hair_"):
            p = "Head"
        if p not in data.bones:
            continue
        mw = o.matrix_world.copy()
        b = data.bones[p]
        o.parent, o.parent_type, o.parent_bone = arm, "BONE", p
        o.matrix_parent_inverse = (arm.matrix_world @ b.matrix_local @ Matrix.Translation((0, b.length, 0))).inverted()
        o.matrix_world = mw
    bpy.context.view_layer.update()
    return arm

DEFAULT_CASCADE = {
    "LowerTorso": 0, "UpperTorso": 1, "Head": 3,
    "LeftUpperArm": 2, "RightUpperArm": 2,
    "LeftLowerArm": 3, "RightLowerArm": 3,
    "LeftHand": 4, "RightHand": 4,
    "LeftUpperLeg": 0, "RightUpperLeg": 0,
    "LeftLowerLeg": 1, "RightLowerLeg": 1,
    "LeftFoot": 1, "RightFoot": 1,
}

def _get_fcurves(arm):
    act = arm.animation_data.action
    try:
        from bpy_extras import anim_utils
        return anim_utils.action_get_channelbag_for_slot(act, arm.animation_data.action_slot).fcurves
    except (AttributeError, ImportError):
        return act.fcurves

def polish_combat_action(arm, frame_map=None, cascade_frames=None, fps=60):
    bpy.context.scene.render.fps = fps
    cascade = DEFAULT_CASCADE if cascade_frames is None else cascade_frames
    fcurves = _get_fcurves(arm)
    for fc in fcurves:
        bname = fc.data_path.split('"')[1] if '"' in fc.data_path else ""
        shift = cascade.get(bname, 0)
        pts = [(frame_map.get(int(round(kp.co.x)), kp.co.x) + shift, kp.co.y) for kp in fc.keyframe_points] if frame_map else [(kp.co.x + shift, kp.co.y) for kp in fc.keyframe_points]
        fc.keyframe_points.clear()
        for x, y in sorted(pts):
            kp = fc.keyframe_points.insert(x, y)
            kp.interpolation = "BEZIER"
            kp.handle_left_type = "AUTO_CLAMPED"
            kp.handle_right_type = "AUTO_CLAMPED"
        fc.update()
    bpy.context.view_layer.update()
    return fcurves
```


## Extra Key-Sheet Polish and Studio Parity Rules

- **Two-character hit reactions:** when a move strikes another body, stage and animate the second character in the same scene so contact timing and reaction match on the exact hit frame.
- **Extreme-pose reference attachment:** pose the reference rig once at max wind-up and once at max reach/extension and attach both frames to the image model so it draws committed silhouettes instead of timid poses.
- **Sparse editable curves after keying:** apply Graph Editor `Key > Density > Decimate` with a small Allowed Change, then immediately re-run `scripts/anim/twitch_check.py` to confirm no pops appeared.
- **Painted-front R6 check & hip gap:** paint one face of every R6 block (or dress it) so quarter-turn sideways feet stand out immediately; use `--hip-gap 0.17` bare vs `0.45` dressed.
- **Thick-boot floor offset & Studio parity:** account for boot sole height when locking grounded feet, and verify Studio `KeyframeSequenceProvider:RegisterKeyframeSequence` matches Blender within `<= 0.08` studs.
- **Multi-frame check sheet:** render contact frames (e.g. `0, 20, 40`) side-by-side against the drawn `4x3` key sheet before advancing to polish.
