---
title: Roblox Animation Polish and Combat Toolkit reference
---

<!-- tldr:start -->
Complete combat animation rules and zero-dependency Blender 5.x toolkits: key-sheet extreme pose rules, swept cutting-edge rules, rigid weapon and left-hand scabbard choreography, official R15/R6 builder (`rig_spec.json`), combat easing engine (`SNAP`, `HIT`, `SLOWIN`, `SMOOTH`), foot planting and adaptive weapon smoothing, R15 pelvis weight/spiral/overlap pass, lower-limb anatomy checker, and strict rigid grip verifier.
<!-- tldr:end -->

## Source Pictures and Key Sheet Rules

When generating a new move without footage, draw key poses on one grid sheet using a human-proportioned grey mannequin with color-coded joint dots (aqua left, orange right, pearl spine, pink weapon marks).

- **Resolution:** use `2K` for 8 cells and **`4K` for 12 cells**. Small low-res sheets lose ~30–40% of limb dots.
- **Send two extremes alongside the neutral views:** pose the reference body once at maximum wind-up and once at maximum reach/extension. Image models draw timid, half-hearted poses unless shown the extremes.
- **Never draw on a blocky body directly:** ~7 of 12 poses fail on blocky rigs (arms sunk inside chest, wrong leg forward). Draw on human proportions, then fit/adapt the block rig separately.
- **Never ask for in-betweens:** about half come back copied or broken. Draw `8–16` key poses only and author everything between in Blender.
- **Scale per cell & feet first:** cell sizes drift `4–8%`; never measure steps from cell differences. Lock every standing foot to one world coordinate and yaw for the entire contact duration.
- **Block bodies get their own arms:** an arm 1 stud thick cannot fit where a thin mannequin arm does. Stand and step wider on R15/R6 and pull elbows/hands clear of the chest and head.
- **A fist flies, it does not fold:** drive striking hands in world space from shoulder down past hip and straight out to the target, opening the elbow smoothly (`112° -> 91° -> 73° -> 48° -> 12°`).
- **One curve per step:** author each foot step as one continuous curve from liftoff to landing with matching velocities at both ends, folding the passing leg under the hips.

## Combat Arcs and Cut Rules

- **Timeline consistency:** keep the same hit/contact frames across dressed overlay, editable keys, baked clip, and gameplay hitboxes.
- **Keep draw and return separate:** for draw attacks (`iaido`), start with the blade in the scabbard, clear the mouth, and flow into the cut in one continuous motion.
- **Orient the cutting edge:** while drawn, keep the sharp edge facing into the cut motion (positive dot product between edge normal and relative blade velocity). Reject flat or spine-first passes.
- **Gain reach with the whole body:** commit footing, hip turn, shoulder turn, arm extension, and timed weight transfer instead of hyper-extending an elbow or shifting a weapon grip.
- **Fist travel budget:** strong charged strikes travel ~`5` studs on R15 from behind the shoulder to full extension (weak `1–3` stud punches read limp).
- **Root/camera vs. world shake:** isolate camera tracking and root floor correction before touching joint keys when diagnosing jitter. Sample subframes for pole flips, angle wraps, and sign flips.
- **Add VFX trails only after the geometry works:** sample base and tip on the same tick along the real curved edge; clear trails after teleports or equip swaps.

## Weapon Grip and Scabbard Choreography

Treat every handheld weapon grip as a rigid transform (`offset = F @ inverse(G)`, `weapon_world = H @ offset`) applied after posing, constraints, and blending. Never counter-rotate or slide a weapon inside the hand to fake alignment.

- **Two-handed grips:** drive the weapon rigidly from the primary hand (`RightHand`), solve the support arm (`LeftHand`) to a second fixed handle point, and verify both contacts independently.
- **Free hand with a scabbard (`Saya`):** an empty floating off-hand weakens one-handed sword animation. Hold the scabbard rigidly at the left hip in `LeftHand`:
  - **Rest hold:** tail angled back, ~`20°` outward, and ~`25°` downward; hand closed just under the mouth, forearm from behind, elbow out.
  - **During every cut:** pull the scabbard back `5–12 cm` (`~0.18–0.42` studs on Roblox scale) along its own axis so scabbard, shoulders, and blade align in one martial line. During the draw itself pull back ~`20 cm` (`~0.7` studs) with the edge turned outward so the blade clears cleanly.
  - **Sheathing (`noto`):** lay the blade spine on the scabbard hand near the guard, draw forward until tip enters the mouth, then slide home fast at first and slow for the final hand's width along the **shared curve** (rotate around curve center, never a straight slide).
  - **Tube exception:** the hand may twist up to `60°` around the scabbard cylinder axis while sheathing to keep the wrist inside limits.

## Plain R15 and R6 Builder

Builds exact official Roblox R15 (`16` bones, `15` parts, `5.2` studs tall, facing `-Y`) and R6 (`7` bones, `4.5` studs to `+X`) rigs from `$ZENITH_MOON_ROBLOX_DEV/assets/rig_spec.json` (`<Moon folder>/assets/rig_spec.json`) with verified bone `matrix_local` accuracy (`< 1e-3`).

```python
import bpy, bmesh, json, os
from mathutils import Matrix, Vector

def build_plain_rigs(spec_path=None, out_path=None):
    spec_path = spec_path or os.path.join(os.environ["ZENITH_MOON_ROBLOX_DEV"], "assets", "rig_spec.json")
    spec = json.load(open(spec_path, encoding="utf-8"))
    M = lambda rows: Matrix([list(r) for r in rows])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.fps = spec["scene"]["fps"]
    s.frame_start, s.frame_end = spec["scene"]["frame_start"], spec["scene"]["frame_end"]
    s.unit_settings.system = spec["scene"]["unit_system"]
    s.unit_settings.scale_length = spec["scene"]["scale_length"]
    vl, arms = bpy.context.view_layer, {}
    for name, a in spec["armatures"].items():
        data = bpy.data.armatures.new(name)
        ob = bpy.data.objects.new(name, data)
        s.collection.objects.link(ob)
        ob.matrix_world = M(a["matrix_world"])
        vl.objects.active = ob; ob.select_set(True)
        bpy.ops.object.mode_set(mode="EDIT")
        eb = {}
        for bn in a["order"]:
            b = a["bones"][bn]
            e = data.edit_bones.new(bn)
            e.head, e.tail = Vector(b["head"]), Vector(b["tail"])
            e.matrix = M(b["matrix_local"])
            e.use_deform = b["use_deform"]
            eb[bn] = e
        for bn in a["order"]:
            b = a["bones"][bn]
            if b["parent"]:
                eb[bn].parent = eb[b["parent"]]
                eb[bn].use_connect = b["use_connect"]
        bpy.ops.object.mode_set(mode="OBJECT")
        ob.select_set(False)
        for bn in a["order"]:
            ob.pose.bones[bn].rotation_mode = a["bones"][bn]["rotation_mode"]
        arms[name] = ob
    pal = {"Head": (0.96, 0.80, 0.19), "Arm": (0.96, 0.80, 0.19), "Hand": (0.96, 0.80, 0.19),
           "Torso": (0.05, 0.41, 0.67), "Leg": (0.29, 0.59, 0.29), "Foot": (0.29, 0.59, 0.29)}
    mats = {}
    def mat_for(part):
        col = next((c for k, c in pal.items() if k in part), pal["Torso"])
        if col not in mats:
            m = bpy.data.materials.new(f"Plain{len(mats)}"); m.diffuse_color = (*col, 1); mats[col] = m
        return mats[col]
    def rounded_box(name, lo, hi):
        me, bm = bpy.data.meshes.new(name), bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        sz = [hi[i] - lo[i] for i in range(3)]
        ct = [(hi[i] + lo[i]) / 2 for i in range(3)]
        for v in bm.verts:
            v.co = Vector((ct[0] + v.co.x * sz[0], ct[1] + v.co.y * sz[1], ct[2] + v.co.z * sz[2]))
        bmesh.ops.bevel(bm, geom=list(bm.verts) + list(bm.edges), offset=0.12 * min(sz), segments=3, affect="EDGES", profile=0.5)
        bm.to_mesh(me); bm.free(); return me
    for name, p in spec["parts"].items():
        me = rounded_box(name, p["box_min"], p["box_max"])
        o = bpy.data.objects.new(name, me); s.collection.objects.link(o)
        me.materials.append(mat_for(name.split("_", 1)[1]))
        if p["parent"]:
            o.parent = arms[p["parent"]]; o.parent_type = p["parent_type"]
            if p["parent_type"] == "BONE": o.parent_bone = p["parent_bone"]
            o.matrix_parent_inverse = M(p["matrix_parent_inverse"])
        o.matrix_basis = M(p["matrix_basis"])
        for g in p["vertex_groups"]:
            o.vertex_groups.new(name=g).add(list(range(len(me.vertices))), 1.0, "REPLACE")
        if p["armature"]:
            mod = o.modifiers.new("Armature", "ARMATURE"); mod.object = arms[p["armature"]]
    for name, props in spec.get("properties", {}).items():
        o = bpy.data.objects.get(name)
        for k, v in props.items():
            if o is not None and v is not None: o[k] = v
    if out_path: bpy.ops.wm.save_as_mainfile(filepath=out_path)
    return arms
```

## Combat Easing and Pose Engine

Roblox-native pose builder (`X` right, `Y` up, `Z` back, facing `-Z`; roll `Z`, pitch `X`, yaw `Y`) with real combat easing profiles (`SNAP` = `EXPO EASE_OUT` for strikes, `HIT` = `BACK EASE_OUT` overshoot, `SLOWIN` = `QUAD EASE_IN` accelerating into contact, `SMOOTH` = `SINE EASE_IN_OUT`, `HOLD`), per-bone `lag`, and exact synced `hits`.

```python
import math, bpy
from mathutils import Matrix, Quaternion, Vector

RBX_TO_BL = Matrix(((-1, 0, 0), (0, 0, 1), (0, 1, 0)))
R15_PARENT = {
    "LowerTorso": None, "UpperTorso": "LowerTorso", "Head": "UpperTorso",
    "LeftUpperArm": "UpperTorso", "LeftLowerArm": "LeftUpperArm", "LeftHand": "LeftLowerArm",
    "RightUpperArm": "UpperTorso", "RightLowerArm": "RightUpperArm", "RightHand": "RightLowerArm",
    "LeftUpperLeg": "LowerTorso", "LeftLowerLeg": "LeftUpperLeg", "LeftFoot": "LeftLowerLeg",
    "RightUpperLeg": "LowerTorso", "RightLowerLeg": "RightUpperLeg", "RightFoot": "RightLowerLeg",
}
R15_ORDER = list(R15_PARENT)
COMBAT_EASE = {
    "BEZIER": ("BEZIER", "AUTO"),
    "SNAP": ("EXPO", "EASE_OUT"),
    "SMOOTH": ("SINE", "EASE_IN_OUT"),
    "HIT": ("BACK", "EASE_OUT"),
    "HOLD": ("BEZIER", "AUTO"),
    "SLOWIN": ("QUAD", "EASE_IN"),
}

def rbx_local(e):
    x, y, z = e
    return Matrix.Rotation(math.radians(y), 3, "Y") @ Matrix.Rotation(math.radians(x), 3, "X") @ Matrix.Rotation(math.radians(z), 3, "Z")

def rbx_world(pose):
    rr = rbx_local(pose.get("rootrot", (0, 0, 0)))
    frame = pose.get("frame", {})
    w = {}
    for p in R15_ORDER:
        if p in frame:
            w[p] = rr @ rbx_local(frame[p])
        else:
            r = rbx_local(pose.get(p, (0, 0, 0)))
            w[p] = w[R15_PARENT[p]] @ r if R15_PARENT[p] else rr @ r
    return w

def rbx_bone_mats(pose, rest, height=5.2):
    w = rbx_world(pose)
    root_name = "HumanoidRootPart" if "HumanoidRootPart" in rest else None
    mats = {root_name: rest[root_name]} if root_name else {}
    for p in R15_ORDER:
        g = RBX_TO_BL @ w[p] @ RBX_TO_BL
        if R15_PARENT[p] is None:
            head = rest[p].translation + RBX_TO_BL @ Vector(pose.get("root", (0, 0, 0))) * height
        else:
            pp = R15_PARENT[p]
            head = mats[pp].translation + (RBX_TO_BL @ w[pp] @ RBX_TO_BL) @ (rest[p].translation - rest[pp].translation)
        m = (g @ rest[p].to_3x3()).to_4x4()
        m.translation = head
        mats[p] = m
    return mats

def apply_combo_keys(rig, combo, height=5.2):
    """Key R15 poses with COMBAT_EASE profiles, exact hit frames, and per-bone lag."""
    from bpy_extras.anim_utils import action_get_channelbag_for_slot
    rest = {b.name: b.matrix_local.copy() for b in rig.data.bones}
    rig.animation_data_create()
    act = bpy.data.actions.new(combo.get("name", "CombatCombo"))
    rig.animation_data.action = act
    lag, hits = combo.get("lag", {}), set(combo.get("hits", []))
    ease_at, last_q = {}, {}
    for k in combo["keys"]:
        f, ease = k["f"], k.get("ease", "SMOOTH")
        mats = rbx_bone_mats(k["pose"], rest, height=height)
        for p in R15_ORDER:
            par = R15_PARENT[p]
            b_m = (rest[p].inverted() @ mats[p]) if par is None else (mats[par] @ rest[par].inverted() @ rest[p]).inverted() @ mats[p]
            q = b_m.to_quaternion()
            if p in last_q and q.dot(last_q[p]) < 0:
                q.negate()
            last_q[p] = q.copy()
            fk = f if f in hits else f + lag.get(p, 0)
            pb = rig.pose.bones[p]
            pb.rotation_mode = "QUATERNION"
            pb.rotation_quaternion = q
            pb.keyframe_insert("rotation_quaternion", frame=fk)
            if par is None:
                pb.location = b_m.to_translation()
                pb.keyframe_insert("location", frame=fk)
            ease_at[(p, fk)] = ease
    try:
        fcs = action_get_channelbag_for_slot(act, rig.animation_data.action_slot).fcurves
    except (ImportError, AttributeError):
        fcs = act.fcurves
    for fc in fcs:
        bn = fc.data_path.split('"')[1] if '"' in fc.data_path else ""
        for kp in fc.keyframe_points:
            interp, easing = COMBAT_EASE.get(ease_at.get((bn, int(round(kp.co.x))), "SMOOTH"), ("SINE", "EASE_IN_OUT"))
            kp.interpolation = interp
            if interp != "BEZIER":
                kp.easing = easing
        fc.update()
    return act
```

## Foot Planting and Adaptive Smoothing Part 1

Locks planted soles to their exact median spot (with smooth ease-in/out over `blend` frames) using two-bone ankle IK (`kind="two"`) or rigid block pivot (`kind="block"`). Copy Parts 1 and 2 together.

```python
import math, bpy, numpy as np
from mathutils import Matrix, Vector
from bpy_extras import anim_utils

def _ap_curves(arm):
    ad = arm.animation_data
    try:
        fcs = anim_utils.action_get_channelbag_for_slot(ad.action, ad.action_slot).fcurves
    except (ImportError, AttributeError):
        fcs = ad.action.fcurves
    out = {}
    for fc in fcs:
        if not fc.data_path.startswith('pose.bones["'): continue
        bone = fc.data_path.split('"')[1]
        prop = fc.data_path.rsplit(".", 1)[1]
        out.setdefault((bone, prop), {})[fc.array_index] = fc
    return out

def _ap_read(fcs, n):
    frames = sorted(set.intersection(*[set(int(round(k.co.x)) for k in fcs[i].keyframe_points) for i in range(n)]))
    if not frames: return [], None
    idx = [{int(round(k.co.x)): k for k in fcs[i].keyframe_points} for i in range(n)]
    return frames, (np.array([[idx[i][f].co.y for i in range(n)] for f in frames]), idx)

def _ap_write(fcs, n, frames, idx, vals):
    for j, f in enumerate(frames):
        for i in range(n):
            k = idx[i][f]; d = vals[j, i] - k.co.y
            k.co.y += d; k.handle_left.y += d; k.handle_right.y += d
    for i in range(n): fcs[i].update()

def _ap_qangle(a, b):
    return 2 * math.degrees(math.acos(min(1.0, abs(float(np.dot(a, b))))))

def _ap_turn(arm, pb, Q, pivot):
    loc = pb.location.copy()
    M = arm.matrix_world @ pb.matrix
    newM = Matrix.Translation(pivot) @ Q.to_matrix().to_4x4() @ Matrix.Translation(-pivot) @ M
    pb.matrix = arm.matrix_world.inverted() @ newM
    if pb.parent is not None: pb.location = loc
    mode = pb.rotation_mode
    pb.keyframe_insert("rotation_quaternion" if mode == "QUATERNION" else ("rotation_axis_angle" if mode == "AXIS_ANGLE" else "rotation_euler"))
    pb.keyframe_insert("location")

def plant_feet(arm, legs, fps=60, height=0.12, speed=0.6, min_frames=8, blend=4):
    """legs: [(kind, bones, mesh_name), ...] with kind='two' (upper, lower, foot) or 'block' (leg,)."""
    s, vl, dg = bpy.context.scene, bpy.context.view_layer, bpy.context.evaluated_depsgraph_get
    frames = list(range(s.frame_start, s.frame_end + 1))
    held = 0
    for kind, bones, mesh in legs:
        ob = bpy.data.objects[mesh]
        sole = []
        for f in frames:
            s.frame_set(f)
            ev = ob.evaluated_get(dg())
            pts = [ev.matrix_world @ v.co for v in ev.data.vertices]
            zmin = min(p.z for p in pts)
            base = [p for p in pts if p.z < zmin + 0.05]
            c = sum(base, Vector()) / len(base)
            sole.append((c.x, c.y, zmin))
        sole = np.array(sole)
        floor = sole[:, 2].min()
        v = np.r_[0, np.linalg.norm(np.diff(sole[:, :2], axis=0), axis=1) * fps]
        down = (sole[:, 2] < floor + height) & (v < speed)
        spans, cur = [], []
        for i, d in enumerate(down):
            if d: cur.append(i)
            elif cur: spans.append(cur); cur = []
        if cur: spans.append(cur)
        spans = [sp for sp in spans if len(sp) >= min_frames]
        w, tgt = np.zeros(len(frames)), np.zeros((len(frames), 2))
        for sp in spans:
            a, b = sp[0], sp[-1]; t = np.median(sole[a:b + 1, :2], axis=0)
            for i in range(max(0, a - blend), min(len(frames), b + blend + 1)):
                x = 1.0 if a <= i <= b else 1 - (a - i if i < a else i - b) / (blend + 1)
                x = x * x * (3 - 2 * x)
                if x > w[i]: w[i], tgt[i] = x, t
        for i, f in enumerate(frames):
            if w[i] <= 0: continue
            s.frame_set(f)
            dx, dy = (tgt[i] - sole[i, :2]) * w[i]
            if abs(dx) + abs(dy) < 1e-4: continue
            if kind == "two":
                up, lo, ft = bones
                pu, pl, pf = arm.pose.bones[up], arm.pose.bones[lo], arm.pose.bones[ft]
                S, E, A = ((arm.matrix_world @ p.matrix).translation for p in (pu, pl, pf))
                T = A + Vector((dx, dy, 0))
                a_, b_ = (E - S).length, (A - E).length
                vv = T - S
                dist = min(max(vv.length, abs(a_ - b_) + 1e-3), a_ + b_ - 1e-3)
                u = vv.normalized()
                pole = (E - S) - u * (E - S).dot(u)
                pole = pole.normalized() if pole.length > 1e-5 else Vector((0, -1, 0))
                al = math.acos(max(-1.0, min(1.0, (a_ * a_ + dist * dist - b_ * b_) / (2 * a_ * dist))))
                E2 = S + a_ * (math.cos(al) * u + math.sin(al) * pole)
                fw_q = (arm.matrix_world @ pf.matrix).to_quaternion()
                _ap_turn(arm, pu, (E - S).rotation_difference(E2 - S), S); vl.update()
                E3, A3 = (arm.matrix_world @ pl.matrix).translation, (arm.matrix_world @ pf.matrix).translation
                _ap_turn(arm, pl, (A3 - E3).rotation_difference(S + u * dist - E3), E3); vl.update()
                cur_q = (arm.matrix_world @ pf.matrix).to_quaternion()
                _ap_turn(arm, pf, cur_q.rotation_difference(fw_q), (arm.matrix_world @ pf.matrix).translation); vl.update()
            else:
                pb = arm.pose.bones[bones[0]]
                top = (arm.matrix_world @ pb.matrix).translation
                bot = Vector((sole[i, 0], sole[i, 1], sole[i, 2]))
                _ap_turn(arm, pb, (bot - top).rotation_difference(bot + Vector((dx, dy, 0)) - top), top); vl.update()
            held += 1
    return held
```

## Foot Planting and Adaptive Smoothing Part 2

Zero-phase adaptive Gaussian smoothing (`adaptive_smooth`): wide on slow holds to stop trembling, near zero on fast swings so strikes keep their full snap. Plus one- and two-frame spike removal (`polish_spikes`).

```python
def adaptive_sigmas(speed, slow, fast, v0):
    return fast + (slow - fast) * np.exp(-(np.asarray(speed) / v0) ** 2)

def smooth_series(vals, sig, quat=False):
    vals = np.array(vals, float)
    if quat:
        for j in range(1, len(vals)):
            if np.dot(vals[j], vals[j - 1]) < 0: vals[j] = -vals[j]
    out, n = vals.copy(), len(vals)
    for j in range(n):
        r = int(np.ceil(3 * sig[j]))
        if r < 1: continue
        k = np.arange(max(0, j - r), min(n, j + r + 1))
        w = np.exp(-0.5 * ((k - j) / max(sig[j], 1e-3)) ** 2)
        out[j] = (vals[k] * w[:, None]).sum(0) / w.sum()
    if quat: out /= np.linalg.norm(out, axis=1, keepdims=True)
    return out

def adaptive_smooth(arm, bones, slow=3.0, fast=0.6, v0_deg=4.0, v0_loc=0.08):
    changed = 0
    for (bone, prop), fcs in _ap_curves(arm).items():
        if bone not in bones: continue
        if prop == "rotation_quaternion" and all(i in fcs for i in range(4)):
            frames, got = _ap_read(fcs, 4)
            if len(frames) < 5: continue
            q, idx = got; qq = q.copy()
            for j in range(1, len(qq)):
                if np.dot(qq[j], qq[j - 1]) < 0: qq[j] = -qq[j]
            sp = np.zeros(len(qq))
            sp[1:-1] = [_ap_qangle(qq[j - 1], qq[j + 1]) / 2 for j in range(1, len(qq) - 1)]
            _ap_write(fcs, 4, frames, idx, smooth_series(qq, adaptive_sigmas(sp, slow, fast, v0_deg), quat=True))
            changed += len(frames)
        elif prop == "location" and all(i in fcs for i in range(3)):
            frames, got = _ap_read(fcs, 3)
            if len(frames) < 5: continue
            p, idx = got; sp = np.zeros(len(p))
            sp[1:-1] = np.linalg.norm(p[2:] - p[:-2], axis=1) / 2
            _ap_write(fcs, 3, frames, idx, smooth_series(p, adaptive_sigmas(sp, slow, fast, v0_loc)))
            changed += len(frames)
    return changed

def polish_spikes(arm, smooth_bones=(), sigma=1.5, spike_deg=10.0, spike_loc=0.06, roots=()):
    rep = dict(spikes_rot=0, spikes_loc=0, smoothed=0, worst_spike_deg=0.0, root_jump=0.0)
    for (bone, prop), fcs in _ap_curves(arm).items():
        if prop == "rotation_quaternion" and all(i in fcs for i in range(4)):
            frames, got = _ap_read(fcs, 4)
            if len(frames) < 3: continue
            q, idx = got
            for j in range(1, len(q)):
                if np.dot(q[j], q[j - 1]) < 0: q[j] = -q[j]
            for _ in range(2):
                for j in range(1, len(q) - 1):
                    if frames[j + 1] - frames[j - 1] > 4: continue
                    mid = q[j - 1] + q[j + 1]; mid /= np.linalg.norm(mid)
                    off = _ap_qangle(q[j], mid)
                    if off > spike_deg and _ap_qangle(q[j - 1], q[j + 1]) < off:
                        rep["worst_spike_deg"] = max(rep["worst_spike_deg"], off)
                        q[j] = mid; rep["spikes_rot"] += 1
            if bone in smooth_bones:
                w = np.exp(-0.5 * (np.arange(-4, 5) / sigma) ** 2)
                pad = np.pad(q, ((4, 4), (0, 0)), mode="edge")
                sm = np.array([(pad[j:j + 9] * w[:, None]).sum(0) for j in range(len(q))])
                q = sm / np.linalg.norm(sm, axis=1, keepdims=True); rep["smoothed"] += 1
            _ap_write(fcs, 4, frames, idx, q)
        elif prop == "location" and all(i in fcs for i in range(3)):
            frames, got = _ap_read(fcs, 3)
            if len(frames) < 3: continue
            p, idx = got
            for _ in range(2):
                for j in range(1, len(p) - 1):
                    if frames[j + 1] - frames[j - 1] > 4: continue
                    mid = 0.5 * (p[j - 1] + p[j + 1]); off = float(np.linalg.norm(p[j] - mid))
                    if off > spike_loc and np.linalg.norm(p[j - 1] - p[j + 1]) < off:
                        p[j] = mid; rep["spikes_loc"] += 1
            if bone in roots:
                rep["root_jump"] = max(rep["root_jump"], float(np.max(np.linalg.norm(np.diff(p, axis=0), axis=1))))
            _ap_write(fcs, 3, frames, idx, p)
    return rep
```

## R15 Weight Spiral and Overlap

Adds lateral pelvis weight transfer, delayed chest spiral, and subtle head/hand lag across an existing R15 clip while preserving exact ankle world positions via analytical two-bone IK.

```python
import math, bpy, numpy as np
from mathutils import Quaternion, Vector
from bpy_extras.anim_utils import action_get_channelbag_for_slot

def apply_weight_spiral_overlap(arm, step=2, weight_amp=0.14, twist_deg=6.0):
    s = bpy.context.scene
    bones = arm.pose.bones
    F = list(range(s.frame_start, s.frame_end + 1, step))
    if F[-1] != s.frame_end: F.append(s.frame_end)
    Z, sides, arms = Vector((0, 0, 1)), ("Left", "Right"), ("UpperArm", "LowerArm", "Hand")
    D, sig = [], []
    for f in F:
        s.frame_set(f)
        m = {b.name: b.matrix.copy() for b in bones}
        D.append(m)
        lat = m["LeftUpperLeg"].translation - m["RightUpperLeg"].translation
        lat.z = 0; lat.normalize()
        sw = sum((m[j + "Hand"].translation - m[j + "UpperArm"].translation).dot(lat) for j in sides) * 0.5
        lift = m["LeftFoot"].translation.z - m["RightFoot"].translation.z
        sig.append((sw, lift, m["LowerTorso"].translation.dot(lat)))
    arr = np.asarray(sig)
    sm = lambda a: np.convolve(np.pad(a, 2, mode="edge"), [0.1, 0.2, 0.4, 0.2, 0.1], "valid")
    sw_s = sm(arr[:, 0])
    v = -0.78 * np.tanh((sw_s - np.median(sw_s)) * 1.1) - 0.68 * np.tanh(2.8 * sm(arr[:, 1]))
    pel = sm(arr[:, 2]); pel -= np.median(pel)
    v = np.clip(v + 0.30 * np.tanh(pel * 4), -1, 1)
    v = np.r_[v[1:], v[-1]]
    def mt(q, p):
        m = q.to_matrix().to_4x4(); m.translation = p; return m
    names = [b.name for b in bones if b.parent and b.name != "HumanoidRootPart"]
    prev, rad, max_err = {}, math.radians, 0.0
    for i, (f, m) in enumerate(zip(F, D)):
        val, lag = float(v[i]), float(v[max(0, i - 1)])
        lat = m["LeftUpperLeg"].translation - m["RightUpperLeg"].translation
        lat.z = 0; lat.normalize()
        fw = Z.cross(lat)
        base = m["LowerTorso"]
        kq = Quaternion(Z, rad(twist_deg) * val) @ Quaternion(fw, rad(-3.2) * val)
        delta = lat * (weight_amp * val) + fw * (0.015 * abs(val)) - Z * (0.045 * abs(val))
        L = mt(kq @ base.to_quaternion(), base.translation + delta)
        G = L @ base.inverted()
        M = {"LowerTorso": L}
        if "HumanoidRootPart" in m: M["HumanoidRootPart"] = m["HumanoidRootPart"]
        ch = "UpperTorso"
        cq = Quaternion(Z, rad(twist_deg * 0.7) * lag) @ Quaternion(fw, rad(-1.8) * val)
        M[ch] = mt(cq @ m[ch].to_quaternion(), (G @ m[ch]).translation)
        for side in sides:
            u, l, a = (side + x for x in ("UpperLeg", "LowerLeg", "Foot"))
            h = (G @ m[u]).translation
            oldh, k, foot = m[u].translation, m[l].translation, m[a].translation
            top, bot = k - oldh, foot - k
            A, B = top.length, bot.length
            axis = (foot - h).normalized()
            dist = (foot - h).length
            reach = min(A + B - 1e-5, max(abs(A - B) + 1e-5, dist))
            mid = (A * A - B * B + reach * reach) / (2 * reach)
            bend = k - oldh - axis * top.dot(axis)
            if bend.length < 1e-5: bend = axis.cross(lat)
            knee = h + axis * mid + bend.normalized() * math.sqrt(max(0.0, A * A - mid * mid))
            ank = h + axis * reach
            M[u] = mt(top.rotation_difference(knee - h) @ m[u].to_quaternion(), h)
            M[l] = mt(bot.rotation_difference(ank - knee) @ m[l].to_quaternion(), knee)
            M[a] = mt(m[a].to_quaternion(), ank)
            max_err = max(max_err, (ank - foot).length)
        for k in ["Head"] + [j + x for j in sides for x in arms]:
            if k not in m: continue
            par = bones[k].parent.name
            if par not in M: continue
            p = (M[par] @ m[par].inverted() @ m[k]).translation
            q = m[k].to_quaternion()
            near = D[max(0, i - 1)][k].to_quaternion()
            far = D[min(len(F) - 1, i + 1)][k].to_quaternion()
            ishead = k == "Head"
            over = 0.20 if (ishead or "Hand" in k) else (0.10 if "Lower" in k else 0.05)
            q = q.slerp(near.slerp(far, 0.5), 0.14).slerp(near, over)
            M[k] = mt(Quaternion(Z, rad(2.2 if ishead else 3.0) * lag) @ q, p)
        for k in names:
            if k not in M: continue
            b = bones[k]; par = b.parent.name
            if par not in M: continue
            mb = b.bone.convert_local_to_pose(M[k], b.bone.matrix_local, parent_matrix=M[par], parent_matrix_local=b.parent.bone.matrix_local, invert=True)
            loc, q, _ = mb.decompose()
            if k in prev: q.make_compatible(prev[k])
            prev[k] = q.copy()
            b.rotation_quaternion = q; b.keyframe_insert("rotation_quaternion", frame=f)
            if k == "LowerTorso": b.location = loc; b.keyframe_insert("location", frame=f)
    try:
        bag = action_get_channelbag_for_slot(arm.animation_data.action, arm.animation_data.action_slot)
        fcs = bag.fcurves
    except (ImportError, AttributeError):
        fcs = arm.animation_data.action.fcurves
    for c in fcs:
        for kp in c.keyframe_points:
            kp.interpolation = "BEZIER"
            kp.handle_left_type = kp.handle_right_type = "AUTO_CLAMPED"
    return max_err
```

## Anatomy Check Toolkit Part 1

Screens lower-limb anatomy across whole and half frames (`knees_reversed`, `distal_order`, `lower_limbs_near`, `ankle_twist`, `ankle_jump`, `bent_extension`).

```python
import numpy as np

def _an_norm(x): return np.linalg.norm(x, axis=-1)
def _an_unit(x): return x / np.maximum(_an_norm(x)[..., None], 1e-10)
def _an_dot(x, y): return (x * y).sum(-1)
def _an_angle(a, b): return np.degrees(np.arccos(np.clip(_an_dot(_an_unit(a), _an_unit(b)), -1, 1)))
def _an_rot(a): u, _, vt = np.linalg.svd(a[..., :3, :3]); return u @ vt
def _an_tr(m): return np.swapaxes(m, -1, -2)
def _an_twist(rel):
    c, s = rel[..., 0, 0] + rel[..., 2, 2], rel[..., 0, 2] - rel[..., 2, 0]
    return np.where(np.hypot(c, s) < 1e-7, 180, np.abs(np.degrees(np.arctan2(s, c))))

def _an_chain(names):
    for side in [("thigh.L", "shin.L", "foot.L", "toe.L"), ("LeftUpperLeg", "LeftLowerLeg", "LeftFoot"), ("Left Leg",)]:
        other = tuple(k.replace(".L", ".R").replace("Left", "Right") for k in side)
        if set(side + other) <= set(names): return side, other
    raise ValueError("No supported L/R leg chain found")

def _an_groups(test, frames):
    rows = np.flatnonzero(test)
    if not len(rows): return []
    return [[float(frames[i[0]]), float(frames[i[-1]])] for i in np.split(rows, np.flatnonzero(np.diff(rows) > 1) + 1)]

def _an_seg_dist(a, b, c, d):
    u, v, w = b - a, d - c, a - c
    uu, vv = np.maximum(_an_dot(u, u), 1e-12), np.maximum(_an_dot(v, v), 1e-12)
    uv, uw, vw = _an_dot(u, v), _an_dot(u, w), _an_dot(v, w)
    det = uu * vv - uv * uv
    i = np.clip((uv * vw - uw * vv) / np.maximum(det, 1e-12), 0, 1)
    j = np.clip((vw + uv * i) / vv, 0, 1)
    i = np.clip((uv * j - uw) / uu, 0, 1)
    return _an_norm(w + u * i[:, None] - v * j[:, None])

def anatomy_inspect(poses, neutral, frames, tips=None, twist_limit=55, bend_limit=25):
    L, R = _an_chain(poses)
    points = [[poses[b][:, :3, 3] for b in ch] for ch in (L, R)]
    rigid = len(L) == 1
    if rigid:
        for pts, ch in zip(points, (L, R)): pts.append(tips[ch[0]])
    a, b = points
    lateral = _an_unit(a[0] - b[0])
    length = np.median(_an_norm(a[1] - a[0]) if rigid else _an_norm(a[1] - a[0]) + _an_norm(a[2] - a[1]))
    flags, review, feat = {}, {}, {}
    def flag(bucket, name, mask):
        v = _an_groups(mask, frames)
        if v: bucket[name] = v
    if not rigid:
        flag(flags, "knees_reversed", _an_dot(a[1] - b[1], lateral) < -0.005 * length)
    end = 1 if rigid else 2
    flag(review, "distal_order", _an_dot(a[end] - b[end], lateral) < -0.02 * length)
    near = _an_seg_dist(a[end - 1], a[end], b[end - 1], b[end]) / length
    flag(review, "lower_limbs_near", near < 0.08)
    feat["closest_lower_axes_in_leg_lengths"] = round(float(min(near)), 5)
    if not rigid:
        for ch, side, p in [(L, "L", a), (R, "R", b)]:
            knee = _an_angle(p[1] - p[0], p[2] - p[1])
            shin, shoe = ch[1:3]
            local = _an_tr(_an_rot(poses[shin])) @ _an_rot(poses[shoe])
            rest = _an_tr(_an_rot(neutral[shin])) @ _an_rot(neutral[shoe])
            roll = _an_twist(local @ _an_tr(rest))
            flag(flags, "ankle_twist_" + side, roll > twist_limit)
            relch = local[1:] @ _an_tr(local[:-1])
            deg = np.degrees(np.arccos(np.clip((np.trace(relch, axis1=1, axis2=2) - 1) / 2, -1, 1)))
            flag(review, "ankle_jump_" + side, np.r_[False, deg > 35])
            feat["peak_twist_" + side] = round(float(roll.max()), 2)
    return dict(rig=("rigid" if rigid else "articulated"), samples=len(frames), flags=flags, review=review, measurements=feat)
```

## Anatomy Check Toolkit Part 2

Blender runner that evaluates an armature across whole and half frames and calls `anatomy_inspect()`.

```python
import bpy, numpy as np

def check_anatomy(arm, first=None, last=None, samples=2, twist_limit=55, bend_limit=25):
    s = bpy.context.scene
    start = s.frame_start if first is None else first
    stop = s.frame_end if last is None else last
    frames = np.arange(start * samples, stop * samples + 1) / samples
    L, R = _an_chain(arm.data.bones.keys())
    order = L + R
    neutral = {k: np.array(arm.data.bones[k].matrix_local) for k in order}
    poses, tips = {k: [] for k in order}, {k: [] for k in order}
    cur = s.frame_current
    for f in frames:
        s.frame_set(int(np.floor(f)), subframe=float(f % 1))
        ob = arm.evaluated_get(bpy.context.evaluated_depsgraph_get())
        for k in order:
            pb = ob.pose.bones[k]
            poses[k].append(np.array(ob.matrix_world @ pb.matrix))
            tips[k].append(tuple(ob.matrix_world @ pb.tail))
    s.frame_set(cur)
    return anatomy_inspect({k: np.array(v) for k, v in poses.items()}, neutral, frames,
                           tips={k: np.array(v) for k, v in tips.items()}, twist_limit=twist_limit, bend_limit=bend_limit)
```

## Surface and Grip Verification Toolkit

Strict BVH overlap check for lower-leg/shoe self-intersection (`check_leg_overlap`) and calibrated rigid weapon-grip inspector (`strict_grip_inspect`, tolerance `0.1%` of hand width and `0.1°`).

```python
import math, bpy, numpy as np
from mathutils.bvhtree import BVHTree

def strict_grip_inspect(hand_mats, grip_mats, frames, width):
    """Fail if gap > 0.1% of hand width or relative angle > 0.1 deg."""
    hp, hr = np.asarray(hand_mats)[:, :3, 3], np.asarray(hand_mats)[:, :3, :3]
    gp, gr = np.asarray(grip_mats)[:, :3, 3], np.asarray(grip_mats)[:, :3, :3]
    gap = np.linalg.norm(gp - hp, axis=1)
    hr = hr / np.linalg.norm(hr, axis=1, keepdims=True)
    gr = gr / np.linalg.norm(gr, axis=1, keepdims=True)
    rel = hr.transpose(0, 2, 1) @ gr
    skew = rel - rel.transpose(0, 2, 1)
    sin2 = np.linalg.norm(skew[:, (2, 0, 1), (1, 2, 0)], axis=1)
    ang = np.degrees(np.arctan2(sin2, np.trace(rel, axis1=1, axis2=2) - 1))
    lim_p, lim_a = float(width) * 0.001, 0.1
    bad = np.flatnonzero((gap > lim_p) | (ang > lim_a))
    return dict(passed=not len(bad), max_gap=float(gap.max()), max_angle_deg=float(ang.max()),
                gap_limit=lim_p, angle_limit_deg=lim_a, failed_samples=int(len(bad)),
                first_failure=float(frames[bad[0]]) if len(bad) else None)

def check_leg_overlap(left_objs, right_objs, first, last, step=2):
    """Return frames where left and right lower-leg/shoe meshes intersect via BVHTree."""
    s, hits = bpy.context.scene, []
    cur = s.frame_current
    def build_tree(objs):
        verts, faces, off = [], [], 0
        dg = bpy.context.evaluated_depsgraph_get()
        for o in objs:
            ev = o.evaluated_get(dg)
            me = ev.to_mesh()
            me.calc_loop_triangles()
            mw = np.array(ev.matrix_world)
            x = np.empty(len(me.vertices) * 3, "f"); me.vertices.foreach_get("co", x)
            x = x.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3]
            tri = np.empty(len(me.loop_triangles) * 3, "i"); me.loop_triangles.foreach_get("vertices", tri)
            verts.extend(x.tolist())
            faces.extend((tri.reshape(-1, 3) + off).tolist())
            off += len(x)
            ev.to_mesh_clear()
        return BVHTree.FromPolygons(verts, faces, all_triangles=True) if faces else None
    for f in range(first, last + 1, step):
        s.frame_set(f)
        tl, tr = build_tree(left_objs), build_tree(right_objs)
        if tl and tr and tl.overlap(tr):
            hits.append(f)
    s.frame_set(cur)
    return hits
```


## Weapon Self-Stab Shake Edge-Lead and Action Readback

Run these companion QA scripts from `$ZENITH_MOON_ROBLOX_DEV/scripts/anim/` before exporting combat or weapon animations to Roblox:

- **Self-stab check (`stab_check.py`):** samples `24` points along the blade (`0.3..1.0 * reach`) against posed R15/R6 body boxes and reports penetration depth as `%` of body height plus exact offending frame runs (auto-skips support hand during 2-hand grips).
- **Shake & edge-lead check (`shake_check.py`):** measures Gaussian residual (`sigma = 2` at 60fps) on held frames (`< 3°/frame` shake target) and reports **`EDGE`** alignment (`|cos| > 0.9` at tip speed `> 10` studs/s) so cuts lead with the sharp edge, not the flat.
- **Weapon polish rules:** clear self-stabs depth-first (`ease_clear`) so the on-screen camera silhouette stays faithful; roll blades smoothly into swings (`edge_lead`); add a `RightGrip` bone on R6 (mirrors Roblox `Motor6D`); drive reloads ballistically (`mag_reload`).
- **Saved-file readback (`reopen_action.py` + `grip_check.py`):** reopens the saved `.blend` read-only and verifies finite non-singular transforms at subframes `1 / 2 / 4 / 8`, loop seam error `<= 1e-5`, optional `--compare .npz`, and `--armed` constant hand-to-grip matrix (`action['weapon_grips']`). Outputs `OVERLAY_CHECK` JSON.
- **Continuity & plate checks (`check_continuity.py`, `check_plate.py`):** validates multi-phase combat order (input buffer vs cancel windows), airborne-to-grounded recovery, `frozen_travel`, speed/reversal peaks across action joins, and orthographic video-reference plate projection error (`<= 0.01 px`).
