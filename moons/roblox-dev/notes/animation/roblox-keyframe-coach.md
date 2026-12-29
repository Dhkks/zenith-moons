---
title: Roblox Keyframe Coach reference
---

<!-- tldr:start -->
The 12 animation principles adapted for responsive game animation (style dials, 30/60 fps budgets, arcs, overlap, silhouettes, game loop rules), multi-leg creature gaits, engine export rules (Roblox, Unreal, Unity, Godot), and the read-only Blender 5.x action auditor (`audit.py`).
<!-- tldr:end -->

## Style Dials and 12 Principles

Frame counts below assume 30 fps. Double them for 60 fps (`x2`), multiply by `0.8` for 24 fps.

| Style | Exaggeration | Squash & stretch | Overshoot | Timing feel |
| --- | --- | --- | --- | --- |
| Realistic | Low (10-20% past natural) | None | Small, 2-4 frame settle | Smooth Bezier, few holds |
| Stylized/cartoony | High (30-60%) | Yes, if engine keeps scale | Big, 4-8 frame settle | Snappy accelerations, short holds |
| Blocky/rigid-part | Medium-high; sell it with poses | None (rigid parts) | Medium | Snappy; moves read well on twos |
| Anime/snappy | High in poses, low in between | Rare, impact frames only | Small | Fast transitions into long holds; 1-frame stretched smear poses |

### Principles

1. **Timing.** Count frames, do not eyeball them. At 30 fps: walk cycle `30-36` frames (2 steps), run `16-22`, idle loop `60-120`, player light attack startup `2-5` / active `2-4` / recovery `8-15`, heavy startup `8-15`, jump crouch `3-4` / land `4-8`. Mark contact and hit frames with timeline markers for gameplay code.
2. **Slow in / slow out.** Ease into and out of key poses with Bezier curves. Exceptions: loop seams need matching tangents on both ends, and a strike is **fastest just before contact**, with no ease there.
3. **Arcs.** Hands, feet, head, and weapon tips travel on smooth arcs. Enable Pose > Motion Paths and fix kinks with breakdown keys. A straight line between two keys means a breakdown is missing.
4. **Anticipation.** Player-triggered actions use `1-3` frames (every wind-up frame feels like input lag); put the weight in the follow-through. Enemy/AI attacks use long readable telegraphs (`10-30` frames).
5. **Follow-through and overlapping action.** Head, off-arm, hair, tail, cloth, and weapon lag the root motion by `1-3` frames and settle after it stops. Offset their keys in the Dope Sheet. If engine physics drives hair/cloth, do not key them too.
6. **Secondary action.** Breathing, blinks, finger curls, and weight shifts support the main action without competing and loop cleanly.
7. **Pose-to-pose.** Block key poses, then breakdowns, then splines. Straight-ahead makes loops and edits painful.
8. **Exaggeration.** Game characters are seen small and fast. Push key poses past viewport comfort and judge from the gameplay camera.
9. **Weight, balance, and silhouette.** Keep center of mass over the support foot. Avoid twinning (left/right limbs mirrored on identical frames). Check every key pose in flat black silhouette.
10. **Appeal.** Clear poses and readable intent from a single frozen frame.
11. **Squash and stretch.** Only if the target keeps bone scale (never on Roblox Motor6D). Preserve volume when scaling.
12. **Staging.** In gameplay the player orbits the camera, so poses must read from behind, above, and side.

### Game-only rules

- **Loops:** end frame equals start frame (or one frame before repeat, matching engine convention). Use a Cycles F-curve modifier while editing seams.
- **Root motion vs. in-place:** in-place slides planted feet backward at constant ground speed. Root motion carries travel on the root bone while planted feet stay locked in world space.
- **Blendability:** start/end near idle or neutral height and facing, and keep quaternions in the same hemisphere to prevent 360-degree flips.
- **Contact:** planted feet do not slide; hands on props stay locked rigidly.
- **Bake:** engines ignore Blender constraints and drivers. Always inspect the baked export.

## Multi-Leg Gaits

Phase is the fraction of one cycle when each foot plants. Stance is the fraction spent on the ground. Legs are numbered front to back (`L1` = left front).

| Creature, gait | Landing phases | Feet down | Stance | Cycle (30 fps) |
| --- | --- | --- | --- | --- |
| Quadruped walk | LH 0, LF 0.25, RH 0.5, RF 0.75 | 2-3 | 60-70% | dog 24-32, horse 30-36 |
| Quadruped trot | LH+RF 0, RH+LF 0.5 | 2 | 40-50% | 14-18 |
| Quadruped canter/gallop | Hind pair, then fore pair (split), airborne phase | 0-3 | 20-35% | 10-14 |
| Insect (6), tripod | L1+R2+L3 0, R1+L2+R3 0.5 | 3 | ~50% | 10-20 |
| Spider (8), tetrapod | L1+R2+L3+R4 0, R1+L2+R3+L4 0.5 | 4 | 65-70% | 10-20 |

- Animate one leg's full cycle (plant, push back, lift, swing forward, reach), copy to other legs shifted by phase, then break symmetry by `1-2` frames and slight lift variation.
- **Two bouncing balls (quadrupeds):** hips ride hind legs, chest rides front legs; offset by `0.25` in a walk so the spine rocks instead of bobbing stiffly.
- **Fold the swing leg:** flex knee/hock while swinging past vertical so the foot never clips through the floor.
- Tail lags hips by `2-4` frames; spiders fan legs outward on arcs rather than straight back.

## Engine Export Rules

Shared rules: one Action per clip, apply armature object scale/rotation before exporting, export only deform bones (keep control rigs in Blender), and re-import the export into a blank Blender scene to confirm.

- **Roblox:** NO bone scale animation (Motor6D ignores it; no squash & stretch). Units are studs (R6 ~`5` studs tall, R15 ~`5.2` studs tall). Looping and priority (`Core`, `Idle`, `Movement`, `Action`) are set in Studio, not Blender. Keys are stored in seconds (`30` or `60` fps matches editor snapping). For R15/skinned rigs export FBX; verify in Studio with `KeyframeSequenceProvider:RegisterKeyframeSequence` and an `Animator`.
- **Unreal:** Format FBX, centimetres (`Unit Scale 0.01` or FBX Units Scale). Name the armature object `root` (or `Armature` to drop extra root node). Keep one top bone at origin for Root Motion. Add Leaf Bones off, Bake Animation on, Only Deform Bones on. Bone scale works.
- **Unity:** Format FBX, `Apply Scalings: FBX Units Scale`, Forward `-Z`, Up `Y`, Add Leaf Bones off, Only Deform Bones on, Bake Animation on. Humanoid drops most bone scale/twist bones; Generic keeps all. Tick Loop Time with matching end/start frames.
- **Godot 4.x:** Format `.glb` (glTF 2.0 binary), Animation mode `Actions`, Sampling on, Export Deformation Bones Only on. Action names ending in `-loop` or `_loop` import as looping. Bone scale works.

## Audit Toolkit Part 1

Run in Blender on the active action before visual review (`audit("DuelistRig", engine="roblox", loop=False, feet=["LeftFoot", "RightFoot"])`). Copy Parts 1 and 2 together into one script.

```python
import bpy, re, statistics

NO_SCALE = {"roblox"}

def _fcurves(obj):
    ad = obj.animation_data
    act = ad.action
    try:
        from bpy_extras import anim_utils
        cb = anim_utils.action_get_channelbag_for_slot(act, ad.action_slot)
        return act, (list(cb.fcurves) if cb else [])
    except (ImportError, AttributeError):
        return act, list(act.fcurves)

def _bone(fc):
    m = re.match(r'pose\.bones\["(.+?)"\]', fc.data_path)
    return m.group(1) if m else None

def _mirror(name):
    for a, b in ((".L", ".R"), ("_L", "_R"), ("_l", "_r"), ("Left", "Right"), ("left", "right")):
        if a in name:
            return name.replace(a, b)
    return None

def audit(arm_name, engine="", loop=None, feet=None, in_place=None, eps=1e-3):
    obj = bpy.data.objects[arm_name]
    scene = bpy.context.scene
    if not (obj.animation_data and obj.animation_data.action):
        print(f"{arm_name}: no active action"); return []
    act, fcs = _fcurves(obj)
    f0, f1 = (int(f) for f in act.frame_range)
    engine = engine.lower()
    out = [f"Audit '{act.name}' on {arm_name}: frames {f0}-{f1} @ {scene.render.fps} fps, {len(fcs)} curves"]

    if loop:
        bad = set()
        for fc in fcs:
            kp = fc.keyframe_points
            hitch = False
            if (len(kp) > 1 and kp[0].co.x == f0 and kp[-1].co.x == f1 and kp[0].interpolation == "BEZIER"
                    and (f1 - f0) / (len(kp) - 1) > 2):
                a, z = kp[0], kp[-1]
                s0 = (a.handle_right.y - a.co.y) / max(1e-6, a.handle_right.x - a.co.x)
                s1 = (z.co.y - z.handle_left.y) / max(1e-6, z.co.x - z.handle_left.x)
                through = (kp[1].co.y - kp[-2].co.y) / (kp[1].co.x - kp[-2].co.x + f1 - f0)
                hitch = (abs(s0 - s1) > max(eps, 0.25 * max(abs(s0), abs(s1)))
                         or max(abs(s0), abs(s1)) < 0.25 * abs(through) - eps)
            if abs(fc.evaluate(f0) - fc.evaluate(f1)) > eps or hitch:
                bad.add(_bone(fc) or fc.data_path)
        if bad:
            out.append(f"LOOP SEAM: start/end mismatch on {', '.join(sorted(bad)[:8])}")

    lin = sum(1 for fc in fcs for k in fc.keyframe_points if k.interpolation in {"LINEAR", "CONSTANT"})
    if lin:
        out.append(f"INTERPOLATION: {lin} linear/constant keys (fine if blocking/baked/mechanical, otherwise ease them)")

    quats = {}
    for fc in fcs:
        if fc.data_path.endswith("rotation_quaternion"):
            quats.setdefault(fc.data_path, {})[fc.array_index] = fc
    flips = []
    for path, g in quats.items():
        if len(g) < 4:
            continue
        frames = sorted({k.co[0] for k in g[0].keyframe_points})
        qs = [[g[i].evaluate(f) for i in range(4)] for f in frames]
        if any(sum(a * b for a, b in zip(p, q)) < 0 for p, q in zip(qs, qs[1:])):
            flips.append(_bone(g[0]) or path)
    if flips:
        out.append(f"QUATERNION FLIP (limb swings long way; negate later key): {', '.join(flips[:8])}")

    scaled = sorted({_bone(fc) or fc.data_path for fc in fcs if fc.data_path.endswith("scale")
                     and len({round(k.co[1], 4) for k in fc.keyframe_points}) > 1})
    if scaled:
        tag = "WILL BE DROPPED" if engine in NO_SCALE else ("dropped by Unity Humanoid" if engine == "unity" else "ok")
        out.append(f"SCALE KEYS ({tag}): {', '.join(scaled[:8])}")

    keyset = {}
    for fc in fcs:
        b = _bone(fc)
        if b:
            keyset.setdefault(b, set()).update(round(k.co[0]) for k in fc.keyframe_points)
    multi = {b: s for b, s in keyset.items() if len(s) > 2}
    if multi and max(b - a for s in multi.values() for a, b in zip(sorted(s), sorted(s)[1:])) <= 2:
        out.append("OVERLAP/TWINNING not checked: keys every 1-2 frames (baked or scripted)")
        multi = {}
    if len(multi) > 2 and len({frozenset(s) for s in multi.values()}) == 1:
        out.append("NO OVERLAP: every animated bone keyed on identical frames; offset follow-through 1-3 frames")
    twins = [b for b in multi if _mirror(b) in multi and b < _mirror(b) and multi[b] == multi[_mirror(b)]]
    if twins:
        out.append(f"POSSIBLE TWINNING (L/R keyed on identical frames): {', '.join(twins[:8])}")

    cons = [pb.name for pb in obj.pose.bones if any(c.enabled and c.influence > 0 for c in pb.constraints)]
    if cons and engine:
        out.append(f"CONSTRAINTS on {len(cons)} bones: bake animation on export")
    return _audit_feet(obj, scene, f0, f1, feet, in_place, out)
```

## Audit Toolkit Part 2

Foot contact, floor clipping, and slide check evaluated on the actual skinned or bone-parented sole vertices (fallback to bone ends when no vertex groups exist).

```python
def _audit_feet(obj, scene, f0, f1, feet, in_place, out):
    if feet:
        mw = obj.matrix_world
        zs = [(mw @ v).z for b in obj.data.bones for v in (b.head_local, b.tail_local)]
        height = max(1e-6, max(zs) - min(zs))
        skins = [m for m in scene.objects if m.type == "MESH" and (m.find_armature() == obj or (m.parent == obj and m.parent_type == "BONE"))]
        soles = {}
        for n in feet:
            lst = []
            for m in skins:
                if m.parent == obj and m.parent_type == "BONE" and m.parent_bone == n:
                    lst.append((m, list(range(len(m.data.vertices)))))
                else:
                    idx = [v.index for v in m.data.vertices if v.groups and m.vertex_groups[max(v.groups, key=lambda g: g.weight).group].name == n]
                    if idx:
                        lst.append((m, idx))
            soles[n] = lst
        cur = scene.frame_current
        track = {n: [] for n in feet}
        low = {n: [] for n in feet}
        for f in range(f0, f1 + 1):
            scene.frame_set(f)
            dg = bpy.context.evaluated_depsgraph_get()
            vzs = {}
            for m in skins:
                ev = m.evaluated_get(dg)
                me = ev.to_mesh()
                vzs[m] = [(ev.matrix_world @ v.co).z for v in me.vertices]
                ev.to_mesh_clear()
            for n in feet:
                pb = obj.pose.bones[n]
                track[n].append((mw @ pb.head, mw @ pb.tail))
                sole = [vzs[m][i] for m, idx in soles[n] for i in idx]
                low[n].append(min(sole) if sole else min(q.z for q in track[n][-1]))
        scene.frame_set(cur)
        src = {n: "mesh" if any(idx for _, idx in soles[n]) else "bone ends" for n in feet}
        for n in feet:
            gap = min(low[n]) - mw.translation.z
            if gap > 0.03 * height:
                out.append(f"FOOT NOT ON FLOOR ({n}): lowest ({src[n]}) stays {gap:.3f} above floor")
                del track[n]
        if in_place is None and track:
            in_place = max((ps[-1][0] - ps[0][0]).to_2d().length for ps in track.values()) < 0.1 * height
        for n, ps in track.items():
            dip = mw.translation.z - min(low[n])
            if dip > 0.03 * height:
                out.append(f"FOOT BELOW FLOOR ({n}): {dip:.3f} under floor at frame {f0 + low[n].index(min(low[n]))}")
            floor = min(q.z for p in ps for q in p)
            speeds = []
            for a, b in zip(ps, ps[1:]):
                moves = [(b[i] - a[i]).to_2d().length for i in (0, 1) if max(a[i].z, b[i].z) - floor < 0.03 * height]
                if moves:
                    speeds.append(min(moves))
            if len(speeds) < 2:
                continue
            if in_place:
                mean = statistics.mean(speeds)
                if mean > 1e-3 * height and statistics.pstdev(speeds) / mean > 0.3:
                    out.append(f"FOOT SLIDE ({n}): uneven speed ({min(speeds):.3f}-{max(speeds):.3f}/frame)")
            elif sum(speeds) > 0.02 * height:
                out.append(f"FOOT SLIDE ({n}): planted foot drifts {sum(speeds):.3f} units during contact")
        out.append(f"FEET checked: {', '.join(track) or 'none'} ({'in-place' if in_place else 'root motion'})")
    else:
        out.append("FEET: not checked; pass feet=[lowest bone of every leg]")
    if len(out) == 1:
        out.append("No issues found.")
    print("\n".join(out))
    return out
```


## Cheap Contact Sheets and Wave Gait

- **Low-token review sheet (`ffmpeg`):** tile rendered frames into a single `<= 1024 px` image before visually auditing:
  `ffmpeg -i clip.mp4 -vf "scale=256:-1,tile=4x2" -frames:v 1 sheet.png`
- **Slow wave gait (insects/spiders):** step one leg at a time back-to-front per side when moving slowly, switching to tripod (6-leg) or tetrapod (8-leg) at higher speeds. Front legs pull; hind legs push.
