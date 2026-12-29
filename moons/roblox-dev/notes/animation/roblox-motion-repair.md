---
title: Roblox Motion Repair reference
---

<!-- tldr:start -->
A tested Blender toolkit that finds broken motion in a finished clip (twitches, joints past the human range, sliding feet, bad loops) and turns a finished R15 clip into an R6 clip that keeps elbows, knees, and planted feet. Includes timing budgets, gait phase tables, and the order in which to repair a pose.
<!-- tldr:end -->

## Repair Loop and Order

Run this on every clip before export, also on clips that look good in the viewport. A single bad frame is invisible while scrubbing and obvious in play.

1. **Sample, do not trust keys.** Evaluate the clip on whole and half frames. Handles can overshoot between two correct keys, and Roblox shows that at 60 fps.
2. **Run the four checks** from the toolkit: `twitches`, `human_limits`, `foot_faults`, `curve_faults`.
3. **Repair in this order**, because each step changes the ones after it: body position, hips and chest, planted feet, elbow and knee direction, hands, held object, head, fingers.
4. **Run all four checks again on the whole clip.** Curing a twitch in the hip moves the feet.
5. **Play it at full speed and at quarter speed** from the gameplay camera, then from the side.

| Finding | What it is | Cure |
| --- | --- | --- |
| `snap` | A joint travels in one frame and rests on both sides. Two keys on neighbouring frames, or a foot that switches from planted to free | Delete the duplicate key. Draw the lift as one curve from the last planted frame to the landing |
| `flick` | One frame leaves the path and returns | Delete that key, redraw from the last good frame to the next good frame. If it is an elbow or knee, the pole crossed the limb: move the pole, not the hand |
| `between` | Both frames are right, the half frame is not | Shorten the handles, or fit the thinned curve again against half frames |
| `quaternion flips sign` | Two neighbouring keys hold the same pose with opposite signs | Negate the second key and all later ones where the dot product is negative |
| `seam value`, `seam speed` | The loop jumps, or stops and starts | Copy the first pose to the last frame, then make the slope equal on both sides |
| `no overlap` | Every bone is keyed on the same frames, so the body moves as one block | Shift chest, arms, and head 1-3 frames after the hips; tails, hair, and cloth 2-4 frames after their parent |
| `slides` | A planted sole moves on the floor | Pin the foot in world space, solve the leg from it, let the knee and hip absorb the change |

**A fast blow is not a fault.** A strike is fast on one side only: it accelerates over 2-4 frames and stops hard. `snap` needs slow frames on both sides, so real strikes pass. When a strike is reported, read the frame numbers before you soften it.

**First-person clips need finer limits.** The arm fills the screen, so a 5 degree flick is visible. Use `twitches(rig, first, last, fine=4)`.

## Human Joint Limits

A pose can read well as a drawing and still be impossible. Players see it as "broken arm" and cannot say why. Values are degrees from a standing pose with arms hanging.

| Joint | Range |
| --- | --- |
| Shoulder | 60 straight back, 45 behind at shoulder height, 140 across the chest measured from straight out to the side |
| Elbow | 0 to 148, never backwards, never sideways |
| Forearm roll | 85 palm down, 92 palm up |
| Wrist | 75 palm-ward, 70 back-ward, 25 thumb side, 40 little-finger side |
| Hip | 130 forward, 30 back, 85 out, 30 across |
| Knee | 0 to 152, never backwards |
| Ankle | 38 toes up, 62 toes down |
| Chest over hips | 55 turn, 85 forward, 35 back, 40 side |
| Head over chest | 80 turn, 60 down, 65 up, 45 side |

`human_limits` reports `look at` from 8 degrees past the end and `BROKEN` from 20 degrees, or from 8 degrees for a backwards or over-folded elbow or knee. Anime poses may pass a limit for 1-2 frames in fast motion. A held pose may not.

### Repair order for one pose

1. Turn hips and chest toward the target. Most impossible arms are a chest that stayed still.
2. Move the elbow or knee pole.
3. Share the roll: the forearm takes most of it, the wrist takes the rest.
4. Tilt the held object 10-20 degrees so the wrist comes back inside its range.
5. Move the hand last.

Never clamp the reported joint alone. That moves the hand off the grip or the foot off the floor. Blend the repair over several frames on both sides of the bad pose, keep contacts fixed, and run the clip again.

### Poses that break often

| Pose | What goes wrong | Do this |
| --- | --- | --- |
| End of a backhand cut | Wrist bent far back to hold the blade level | Palm forward, thumb up, blade up and back 35-45 degrees |
| Overhead wind-up | Forearm passes through or behind the neck | Raise the elbow beside the head, chest leans back |
| Punch past the shoulder line | Arm longer than its reach, shoulder left behind | Turn chest 30-50 degrees, step in |
| Two-hand guard | Both elbows point sideways | Elbows down and slightly out, hands closer to the chest |
| Spinning kick | Planted foot does not turn, knee wrings | Pivot the planted foot with the hips |
| Look behind | Head turns alone past 80 | Chest takes 30-40, head takes the rest |
| Wide lunge | Rear foot flat, ankle past its range | Rear heel up, weight on the ball of the foot |

**Weapons:** with a straight wrist the blade stands about 60 degrees from the forearm. The hand leads and the blade trails during the swing; the wrist catches up at contact.

## Timing Budgets and Gaits

Budgets at 30 fps. Double the frame count for a 60 fps scene. They are starting points; gameplay hit frames decide.

| Action | Frames |
| --- | --- |
| Walk cycle, run cycle | 30-36, 16-22 |
| Idle loop | 60-120 |
| Light attack | startup 2-5, active 2-4, recovery 8-15 |
| Heavy attack | startup 8-15, active 2-4, recovery 12-20 |
| Jump crouch, landing | 3-4, 4-8 |
| Player anticipation | 1-3: controls must feel instant |
| Enemy anticipation | 10-30: the player must be able to read it |
| Overlap delay per link | 1-3 |

| Style | Exaggeration | Holds and transitions |
| --- | --- | --- |
| Realistic | 10-20% past the reference | Few holds, long eases |
| Stylized | 30-60% | Clear poses, medium eases |
| Blocky R6 | Large silhouettes, few joints | Short transitions, readable holds |
| Anime | Extreme key poses | 1-3 frame transitions into long holds that still drift slightly |

### Beats of a big move

A finisher needs uneven beats. Equal spacing between poses is the most common reason a move looks generated. Plan about twelve moments before you pose anything: ready, notice, load, deepest load, release, first contact, hold on contact, follow-through, overshoot, settle, recover, ready. Give each a different length, about 13 to 64 frames at 60 fps for the slow ones and 2 to 6 for release and contact. Render the twelve poses on one 4 x 3 sheet and fix the poses there before you touch any curve.

### Gait phases

Phase is the fraction of the cycle at which each foot lands. Stance is the share of the cycle with the foot on the ground. L and R are sides, H and F are hind and front, numbers count legs from the front.

| Gait | Landing phases | Stance | Cycle at 30 fps |
| --- | --- | --- | --- |
| Biped walk | L 0, R .5 | 60% | 30-36 |
| Biped run | L 0, R .5 | 30-40%, both feet off between | 16-22 |
| Quadruped walk | LH 0, LF .25, RH .5, RF .75 | 60-70% | dog 24-32, horse 30-36 |
| Quadruped trot | LH and RF 0, RH and LF .5 | 40-50% | 14-18 |
| Quadruped gallop | LH 0, RH .1, LF .5, RF .6 | 20-35% | 10-14 |
| Insect, six legs | L1 R2 L3 0, R1 L2 R3 .5 | about 50% | 10-20 |
| Spider, eight legs | L1 R2 L3 R4 0, R1 L2 R3 L4 .5 | 65-70% | 10-20 |

- Animate one leg well, copy its curves to the others, and shift them by the phase. Then vary each copy by a frame or a few degrees.
- Speed on the ground must equal stride length divided by stance time. Otherwise the feet slide however good the leg looks.
- Treat hips and chest of a four-legged creature as two balls that bounce on their own pair of legs. In a gallop the spine folds and opens between them.
- The free leg folds while it passes under the body. A straight free leg looks like a wooden toy.
- Tail, ears, and jaw follow 2-4 frames after the body.

## R6 From a Finished R15 Clip

R6 has one block per limb. Copying the upper-arm rotation loses the elbow; copying shoulder to hand makes a stiff stick and pushes feet through the floor. The rule that keeps the pose readable: **the block shows the part of the limb that says the most, and its top slides off the joint to stand in for the bend.**

| Limb state | What the block does |
| --- | --- |
| Straight, elbow under 35 or knee under 45 degrees | Runs from the joint toward the hand or foot, no offset |
| Bending | Top moves smoothly from the joint toward the elbow or knee point |
| Fully bent, elbow near 110 or knee near 115 | Block lies along the forearm or shin at about 80% of the travel (`much=0.8`) |

- **A planted foot wins.** The sole stays exactly where the R15 sole is. The body rises until slightly bent legs are straight, because a 2-stud block cannot shorten, and sinks when a leg would leave the floor.
- **The far end may go up to 0.55 studs past a free hand or foot** (`reach`), so a short R15 reach still reads as a reach on a longer block.
- **The block must not spin about its own long axis.** `spin=10` limits it to 10 degrees per frame. The front of the block faces where the elbow or knee points.
- **The torso takes 60% of the turn between hips and chest**, because R6 has one torso.
- **Offsets are normal.** In a deep guard the top of an arm block sits about 1.1-1.3 studs from the shoulder. It reads as a raised elbow. If a gap to the torso shows from the gameplay camera, lower `much` to 0.6.
- **Fights use `much=0.8`; walks, idles, and dances look calmer at 0.5-0.6.**

After the bake, run `twitches` on the R6 rig, render R15 and R6 side by side at the key poses, and check hit reach again: the R6 arm ends at another place than the R15 hand, so the hitbox and the held weapon must follow the R6 rig.

Slid limb tops need position keys on `Motor6D.Transform`. A rotation-only exporter or `Pose` data without position drops the bend without any error.

## Toolkit How to Run

Needs Blender 4.4 or later. Copy Parts 1-3 in order into one file `motionkit.py`, then call it from a script in the same folder. Runs with a window or headless with `blender -b clip.blend -P run.py`.

```python
import bpy, sys, pathlib
sys.path.insert(0, str(pathlib.Path(bpy.data.filepath).parent))
from motionkit import *

rig = bpy.data.objects["R15"]
first, last = map(int, rig.animation_data.action.frame_range)
frames = sample(rig, first, last)
print("twitches", twitches(rig, first, last))
print("limits", human_limits(rig, frames))
print("feet", foot_faults(rig, frames))
print("curves", curve_faults(rig, first, last, loop=False))

rows = r6_follow(rig, sample(rig, first, last, halves=False))
target = bpy.data.objects["R6"]
key_r6(target, rows)
print("r6 twitches", twitches(target, first, last))
```

### What the kit assumes

- One Blender unit is one stud, the floor is `z = 0`, the character faces `-Y`, `+Z` is up, and the character's left side is `+X`.
- The rest pose stands with arms hanging. For a T-pose rig, apply an arms-down pose as rest first, otherwise every shoulder and elbow value is wrong.
- R15 bones have the Roblox names without spaces (`LeftUpperArm`). R6 bones are `Torso`, `Head`, `Left Arm`, `Right Arm`, `Left Leg`, `Right Leg`. Rename a prefixed rig or change the names in the kit.
- The R6 rest has its limb tops where `R6_TOPS` says, with feet on the floor and `Torso` as the parent of the others.
- The armature object has no scale, rotation, or offset. Apply transforms first.
- `human_limits`, `foot_faults`, and `r6_follow` are for R15 humanoids. `twitches` and `curve_faults` work on any armature, also creatures. For creatures pass the names of the feet to `foot_faults`. `grip_check(rig, weapon, hand="RightHand", first=1, last=None)` detects held weapons or props that slip or twist relative to the hand bone across whole and half frames.

### How to read the result

- An empty list is a pass for that check, not proof that the motion is good. Weight, rhythm, and appeal need eyes.
- A foot that sweeps forward at less than 0.06 studs above the floor is reported as a slide. That is a real toe scrape: lift the foot before it travels.
- `seam speed` matters only for loops. Pass `loop=True` for walks, runs, and idles, never for attacks.

## Toolkit Part 1 Twitches and Curves

```python
import bpy, math
from mathutils import Matrix, Quaternion, Vector

def curves(rig):
    data = rig.animation_data
    if not data or not data.action:
        return []
    try:
        from bpy_extras import anim_utils
        bag = anim_utils.action_get_channelbag_for_slot(data.action, data.action_slot)
        return list(bag.fcurves) if bag else []
    except (ImportError, AttributeError):
        return list(data.action.fcurves)

def sample(rig, first, last, halves=True):
    scene, keep = bpy.context.scene, bpy.context.scene.frame_current
    out, steps = [], (0.0, 0.5) if halves else (0.0,)
    for f in range(first, last + 1):
        for s in steps:
            if f == last and s:
                continue
            scene.frame_set(f, subframe=s)
            out.append((f + s, {b.name: b.matrix.copy() for b in rig.pose.bones}))
    scene.frame_set(keep)
    return out

def local_turns(rig, frames, name):
    parent = rig.data.bones[name].parent
    turns = []
    for f, pose in frames:
        q = pose[name].to_quaternion()
        turns.append((f, pose[parent.name].to_quaternion().inverted() @ q if parent else q))
    return turns

def gap_deg(a, b):
    return math.degrees(2 * math.acos(min(1.0, abs(a.dot(b)))))

def twitches(rig, first, last, floor=12.0, ratio=3.0, fine=1.0):
    frames, floor, found = sample(rig, first, last), floor / fine, []
    for bone in rig.data.bones:
        turns = local_turns(rig, frames, bone.name)
        whole, half = turns[::2], turns[1::2]
        step = [gap_deg(a[1], b[1]) for a, b in zip(whole, whole[1:])]
        for i, s in enumerate(step):
            f = int(whole[i][0])
            before, after = step[i - 1] if i else s, step[i + 1] if i + 1 < len(step) else s
            if s > floor and s > ratio * max(before, after):
                found.append(("snap", f, f + 1, bone.name, round(s)))
            if i and min(before, s) > floor * 0.8 and gap_deg(whole[i - 1][1], whole[i + 1][1]) < 0.35 * min(before, s):
                found.append(("flick", f, f, bone.name, round(min(before, s))))
            detour = gap_deg(whole[i][1], half[i][1]) + gap_deg(half[i][1], whole[i + 1][1])
            if detour - s > floor * 0.6:
                found.append(("between", f, f + 1, bone.name, round(detour - s)))
    return sorted(found, key=lambda r: -r[4])

def curve_faults(rig, first, last, loop=False, tol=1e-3):
    found, quats, timing = [], {}, {}
    for c in curves(rig):
        name = c.data_path.split('"')[1] if '"' in c.data_path else c.data_path
        keys = c.keyframe_points
        timing.setdefault(name, set()).update(round(k.co.x) for k in keys)
        if any(k.interpolation == "LINEAR" for k in keys):
            found.append(("linear", name))
        if loop:
            slope = lambda f: (c.evaluate(f + 0.05) - c.evaluate(f - 0.05)) * 10
            inside = abs(slope(first + 0.05) - slope(last - 0.05))
            if abs(c.evaluate(first) - c.evaluate(last)) > tol:
                found.append(("seam value", name))
            elif inside > 0.25 * max(abs(slope(first + 0.05)), abs(slope(last - 0.05)), 0.01):
                found.append(("seam speed", name))
        if c.data_path.endswith("scale") and len({round(k.co.y, 4) for k in keys}) > 1:
            found.append(("scale is dropped by Roblox", name))
        if c.data_path.endswith("rotation_quaternion"):
            quats.setdefault(name, {})[c.array_index] = c
    for name, q in quats.items():
        if len(q) == 4:
            at = sorted({k.co.x for k in q[0].keyframe_points})
            rows = [[q[i].evaluate(f) for i in range(4)] for f in at]
            if any(sum(a * b for a, b in zip(r, s)) < 0 for r, s in zip(rows, rows[1:])):
                found.append(("quaternion flips sign", name))
    if len(timing) > 3 and len({frozenset(t) for t in timing.values()}) == 1 and len(next(iter(timing.values()))) < (last - first) / 2:
        found.append(("no overlap: every bone is keyed on the same frames", "all"))
    return sorted(set(found))
```

## Toolkit Part 2 Human Limits and Feet

```python
import math
from mathutils import Quaternion, Vector

FRONT, RIGHT, DOWN = Vector((0, -1, 0)), Vector((-1, 0, 0)), Vector((0, 0, -1))

def relative(rig, pose, parent, child):
    rest = rig.data.bones
    def moved(n):
        return pose[n].to_quaternion() @ rest[n].matrix_local.to_quaternion().inverted()
    return moved(parent).inverted() @ moved(child)

def about(q, axis):
    part = Vector((q.x, q.y, q.z)).dot(axis)
    a = math.degrees(2 * math.atan2(part, q.w))
    return (a + 180) % 360 - 180

def sine(v):
    return math.degrees(math.asin(max(-1.0, min(1.0, v))))

def joints(rig, pose):
    for side, out in (("Left", -1), ("Right", 1)):
        arm = relative(rig, pose, "UpperTorso", side + "UpperArm") @ DOWN
        yield side + " shoulder behind", sine(-arm.dot(FRONT)), 60 if arm.z < -0.5 else 45, 20
        yield side + " shoulder across", sine(-out * arm.dot(RIGHT)), 70, 20
        elbow = relative(rig, pose, side + "UpperArm", side + "LowerArm")
        d = elbow @ DOWN
        bend = math.degrees(math.atan2(d.dot(FRONT), -d.z))
        yield side + " elbow backwards", 360 - bend if bend > 180 else -bend if bend > -100 else 0, 0, 8
        yield side + " elbow folded", bend % 360 if bend < -100 else bend, 148, 8
        yield side + " elbow sideways", abs(sine(d.dot(RIGHT))), 0, 20
        hand = relative(rig, pose, side + "LowerArm", side + "Hand")
        yield side + " forearm rolled", abs(about(elbow, DOWN) + about(hand, DOWN)), 92, 20
        yield side + " wrist", math.degrees((hand @ DOWN).angle(DOWN)), 72, 20
        thigh = relative(rig, pose, "LowerTorso", side + "UpperLeg") @ DOWN
        ahead = math.degrees(math.atan2(thigh.dot(FRONT), -thigh.z))
        yield side + " hip back", -ahead if abs(thigh.dot(RIGHT)) < 0.7 else 0, 30, 20
        yield side + " hip forward", ahead if abs(thigh.dot(RIGHT)) < 0.7 else 0, 130, 20
        yield side + " hip out", sine(out * thigh.dot(RIGHT)), 85, 20
        yield side + " hip across", sine(-out * thigh.dot(RIGHT)), 30, 20
        d = relative(rig, pose, side + "UpperLeg", side + "LowerLeg") @ DOWN
        bend = math.degrees(math.atan2(-d.dot(FRONT), -d.z))
        yield side + " knee backwards", -bend if bend > -100 else 0, 0, 8
        yield side + " knee folded", bend % 360 if bend < -100 else bend, 152, 8
        yield side + " knee sideways", abs(sine(d.dot(RIGHT))), 0, 20
    for name, parent, child, turn, fwd, back, tip in (("chest", "LowerTorso", "UpperTorso", 55, 85, 35, 40), ("head", "UpperTorso", "Head", 80, 60, 65, 45)):
        q = relative(rig, pose, parent, child)
        up = q @ -DOWN
        lean = math.degrees(math.atan2(up.dot(FRONT), up.z))
        yield name + " turned", abs(about(q, DOWN)), turn, 20
        yield name + " bent forward", lean, fwd, 20
        yield name + " bent back", -lean, back, 20
        yield name + " bent sideways", abs(sine(up.dot(RIGHT))), tip, 20

def human_limits(rig, frames):
    worst = {}
    for f, pose in frames:
        for name, value, end, broken in joints(rig, pose):
            over = value - end
            if over > 8:
                w = worst.setdefault(name, [0, f, f, f, broken])
                w[0], w[1], w[3] = (over, f, f) if over > w[0] else (w[0], w[1], f)
    return [("BROKEN" if w[0] > w[4] else "look at", n, f"{w[0]:.0f} deg past the end at {w[1]}", (w[2], w[3])) for n, w in sorted(worst.items(), key=lambda k: -k[1][0])]

def foot_faults(rig, frames, feet=("LeftFoot", "RightFoot"), floor=0.0, near=0.06, slide=0.02):
    found = []
    for name in feet:
        bone = rig.data.bones[name]
        head = bone.head_local
        sole = bone.matrix_local.inverted() @ Vector((head.x, head.y, floor))
        path = [(f, pose[name] @ sole) for f, pose in frames]
        low = min(p.z for _, p in path)
        if low < floor - 0.03:
            found.append((name, "under the floor", round(floor - low, 3)))
        start = None
        for f, p in path + [(None, Vector((0, 0, 99)))]:
            down = p.z < floor + near
            if down and start is None:
                start, far = (f, p), 0.0
            elif down:
                far = max(far, (p - start[1]).to_2d().length)
            elif start:
                if far > slide:
                    found.append((name, f"slides from frame {start[0]:g}", round(far, 3)))
                start = None
    return found

def grip_check(rig, weapon, hand="RightHand", first=1, last=None, pos_tol=0.05, rot_tol=8.0):
    scene, keep = bpy.context.scene, bpy.context.scene.frame_current
    if last is None:
        last = int(rig.animation_data.action.frame_range[1])
    rel0, found = None, []
    for f in range(first, last + 1):
        for s in ((0.0,) if f == last else (0.0, 0.5)):
            scene.frame_set(f, subframe=s)
            rel = (rig.matrix_world @ rig.pose.bones[hand].matrix).inverted() @ weapon.matrix_world
            if rel0 is None:
                rel0 = rel.copy()
            dp = (rel.translation - rel0.translation).length
            da = gap_deg(rel.to_quaternion(), rel0.to_quaternion())
            if dp > pos_tol or da > rot_tol:
                found.append((f + s, round(dp, 3), round(da, 1)))
    scene.frame_set(keep)
    return found
```

## Toolkit Part 3 R6 Follow

```python
import math
from mathutils import Matrix, Quaternion, Vector

R6_TOPS = {"Left Arm": (1.5, 0, 4), "Right Arm": (-1.5, 0, 4), "Left Leg": (0.5, 0, 2), "Right Leg": (-0.5, 0, 2)}
SEGMENTS = {"Arm": ("UpperArm", "LowerArm", "Hand"), "Leg": ("UpperLeg", "LowerLeg", "Foot")}

def ease(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)

def blocks(rig, pose, much=0.8, near=0.06):
    rest = rig.data.bones
    moved = {n: pose[n] @ rest[n].matrix_local.inverted() for n in pose}
    turn = moved["LowerTorso"].to_quaternion().slerp(moved["UpperTorso"].to_quaternion(), 0.6)
    def middle(posed):
        names = ("LeftUpperArm", "RightUpperArm", "LeftUpperLeg", "RightUpperLeg")
        return sum((pose[n].translation if posed else rest[n].head_local for n in names), Vector()) / 4
    centre = Vector((0, 0, 3)) + middle(True) - middle(False)
    limbs = {}
    for name, top in R6_TOPS.items():
        side, kind = name.split()
        a, b, c = (side + s for s in SEGMENTS[kind])
        A, B = pose[a].translation, pose[b].translation
        end_rest = rest[c].head_local.copy()
        end_rest.z = 0.0 if kind == "Leg" else end_rest.z - 0.15
        C = moved[c] @ end_rest
        bend = math.degrees((B - A).angle(C - B, 0.0))
        start, full = (35, 110) if kind == "Arm" else (45, 115)
        scale = 2.0 / (end_rest - rest[a].head_local).length
        limbs[name] = dict(anchor=Vector(top) - Vector((0, 0, 3)), knee=(B - A) * scale, reach=(C - A) * scale, end=C,
                           fold=much * ease((bend - start) / (full - start)), down=kind == "Leg" and C.z < near,
                           front=moved[a].to_quaternion() @ Vector((0, -1, 0)))
    return dict(turn=turn, centre=centre, limbs=limbs, head=moved["Head"].to_quaternion())

def body_height(state):
    want = []
    for limb in state["limbs"].values():
        if limb["down"]:
            hip = state["centre"] + state["turn"] @ limb["anchor"]
            flat = (hip - limb["end"]).to_2d().length
            rise = limb["end"].z + math.sqrt(max(0.0, 4 - flat * flat)) - hip.z
            want.append(rise * (1 - limb["fold"]) if rise > 0 else rise)
    return max(-0.6, min(0.9, min(want))) if want else 0.0

def smooth(row, width=2):
    out = []
    for i in range(len(row)):
        part = row[max(0, i - width):i + width + 1]
        out.append(sum(part) / len(part))
    return out

def place(top_rest, top, down, front):
    z = -down.normalized()
    y = -(front - z * front.dot(z)).normalized()
    turn = Matrix((y.cross(z), y, z)).transposed().to_4x4()
    return Matrix.Translation(top) @ turn @ Matrix.Translation(-Vector(top_rest))

def r6_follow(rig, frames, much=0.8, reach=0.55, spin=10.0):
    states = [blocks(rig, pose, much) for _, pose in frames]
    lift, fronts, out = smooth([body_height(s) for s in states]), {}, []
    for (f, _), s, dz in zip(frames, states, lift):
        centre = s["centre"] + Vector((0, 0, dz))
        body = Matrix.Translation(centre) @ s["turn"].to_matrix().to_4x4()
        rest_body = Matrix.Translation((0, 0, -3))
        row = {"Torso": body @ rest_body}
        neck = body @ Vector((0, 0, 1))
        row["Head"] = Matrix.Translation(neck) @ s["head"].to_matrix().to_4x4() @ Matrix.Translation((0, 0, -4))
        for name, limb in s["limbs"].items():
            hip = body @ limb["anchor"]
            joint = hip + limb["knee"]
            end = limb["end"].copy() if limb["down"] else hip + limb["reach"]
            along = (end - joint).normalized()
            top = hip.lerp(end - along * 2, limb["fold"])
            down = (end - top).normalized()
            if limb["down"]:
                tilt = math.sqrt(max(0.0, 1 - down.z * down.z))
                end.z = 0.5 * tilt
                top = end - down * 2
            else:
                past = 2 - (end - top).length
                top = top - down * max(0.0, past - reach)
            aim = limb["front"]
            if name in fronts:
                old_down, old = fronts[name]
                carried = old_down.rotation_difference(down) @ old
                flat = (aim - down * aim.dot(down)).normalized()
                angle = math.degrees(carried.angle(flat, 0.0))
                aim = carried.lerp(flat, min(1.0, spin / angle)) if angle > 1e-3 else flat
            aim = (aim - down * aim.dot(down)).normalized()
            fronts[name] = (down, aim)
            row[name] = place(R6_TOPS[name], top, down, aim)
            x, y, z = R6_TOPS[name]
            low = min((row[name] @ Vector((x + i, y + j, z - 2))).z for i in (-.5, .5) for j in (-.5, .5))
            if name.endswith("Leg") and low < 0:
                row[name] = Matrix.Translation((0, 0, -low)) @ row[name]
        out.append((f, row))
    return out

def key_r6(target, rows, origin=(0, 0, 0)):
    base, view = Matrix.Translation(origin), bpy.context.view_layer
    order = ["Torso", "Head", *R6_TOPS]
    last = {}
    for f, row in rows:
        for name in order:
            bone = target.pose.bones[name]
            bone.rotation_mode = "QUATERNION"
            bone.matrix = base @ row[name] @ base.inverted() @ bone.bone.matrix_local
            view.update()
            if name in last and last[name].dot(bone.rotation_quaternion) < 0:
                bone.rotation_quaternion.negate()
            last[name] = bone.rotation_quaternion.copy()
            bone.keyframe_insert("location", frame=f)
            bone.keyframe_insert("rotation_quaternion", frame=f)
```


## Full Companion Repair and Collision Scripts

When simplified inline checks miss subtle defects, run the full companion scripts from `$ZENITH_MOON_ROBLOX_DEV/scripts/anim/` (Blender 5.x + NumPy):

- **`r6_follow.py` (full R15 -> R6 solver):** adds 3D box collision separation (`clear()` keeps R6 blocks out of the torso and each other), shoulder/hip gap tether (`attached()`), fast-swing easing (`eased()`), ground-locking (`feet_down()` with `--hip-gap` and `--sink`), sideways-shoe detection (`turned()`), 1-frame reversal check (`flicks()`), and saved-file round-trip verification (`saved()`).
- **`r6_lying_fix.py` (prone/dive/roll rescue):** smoothly blends R6 limb-top slide back to native torso joints whenever torso tilt hits `35°–60°` from upright, preventing detached limbs during dives, rolls, prone crawls, and cartwheels.
- **`twitch_check.py`:** adds `aside()` geometric midpoint curve-bulge detection (catches interpolation overshoot and motion-blur double-image arcs between frames), `flicks()` 1-frame reversal detection, and `--held` weapon world-tip jitter checks.
- **`human_limits.py`:** full spherical `Fence` ROM envelopes, `swing_twist`, `off_hinge`, `turned_too_far`, `carried`, `spine_joint`, and auto-mapping across R15/R6/Mixamo with `LOOK` vs `BROKEN` severities (`--allow`).
- **`obb.py` + `clip_check.py` + `jump_check.py`:** 15-axis Separating Axis Theorem (SAT) OBB penetration checks against `Prop*` obstacles (shin `0.2` / forearm `0.15` trim so squats do not falsely lift feet) and 2nd-difference teleport/pop detection (jolt `> 0.35` studs, teleport `> 1.2` studs/frame, or pop `> 0.4` and `> 2x` neighbors).
