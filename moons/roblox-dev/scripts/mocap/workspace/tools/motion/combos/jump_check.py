"""Teleports and pops: every frame, every piece of R15 and of R6, how far it jumps against its own motion.

    blender -b --factory-startup <move>.blend -P tools/motion/combos/jump_check.py

The owner, Dec 1: "when climbing the beam theres a teleport, make sure to check those jumps and fix them before
sending to me". A piece moving smoothly changes its step a little from one frame to the next; a teleport changes
it all at once. For each piece's centre p, the jolt at frame f is |p(f+1) - 2 p(f) + p(f-1)| (studs): how far
p(f) sits off the straight line through its neighbours, twice over. A jolt above LIMIT is sharp, printed
with the step before and after (a foot striking the floor is sharp, and real). A teleport is a step over FAST,
or a step over POP that is more than twice the steps either side of it: `JUMP RESULT no teleports` when none.
"""
import sys
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import obb  # noqa: E402

LIMIT = 0.35      # studs: a hand reversing on a swing or a body stopping on a landing stays under it
FAST = 1.2        # studs a frame (72 a second): faster than any limb of this body moves
POP = 0.4         # studs: a step this long and over twice the steps either side of it is a pop
scene = bpy.context.scene
bad = 0
for rig_name in ("R15", "R6"):
    rig = bpy.data.objects[rig_name]
    body = [o for o in scene.objects if o.type == "MESH"
            and any(m.type == "ARMATURE" and m.object == rig for m in o.modifiers)]
    track = {}
    for f in range(scene.frame_start, scene.frame_end + 1):
        scene.frame_set(f)
        for name, c, axes, half in obb.piece_boxes(rig, body):
            track.setdefault(name, {})[f] = c.copy()
    found, tele = [], []
    for name, ps in track.items():
        for f in range(scene.frame_start + 1, scene.frame_end):
            jolt = (ps[f + 1] - 2 * ps[f] + ps[f - 1]).length
            if jolt > LIMIT:
                found.append((jolt, f, name, (ps[f] - ps[f - 1]).length, (ps[f + 1] - ps[f]).length))
        steps = {f: (ps[f] - ps[f - 1]).length for f in range(scene.frame_start + 1, scene.frame_end + 1)}
        for f, s in steps.items():
            around = [steps.get(f - 1), steps.get(f + 1)]
            around = [x for x in around if x is not None]
            if s > FAST or (s > POP and around and s > 2 * max(around)):
                tele.append((s, f, name, around))
    for s, f, name, around in sorted(tele, reverse=True)[:12]:
        print(f"JUMP {rig_name} TELEPORT frame {f - 1}->{f}: {name} moves {s:.2f} studs "
              f"(steps beside it {', '.join(f'{x:.2f}' for x in around)})")
    bad += len(tele)
    found.sort(reverse=True)
    frames = sorted({f for _, f, _, _, _ in found})
    print(f"JUMP {rig_name}: {len(tele)} teleports; {len(found)} sharp piece-frames (jolt over {LIMIT} studs)"
          + (f", at frames {frames}" if frames else ""))
    seen = set()
    for jolt, f, name, before, after in found:
        if f in seen:
            continue                       # the worst piece of each frame
        seen.add(f)
        print(f"JUMP {rig_name} sharp frame {f}: {name} jolts {jolt:.2f} studs (step {before:.2f} in, {after:.2f} out)")
print("JUMP RESULT", "no teleports" if not bad else f"{bad} teleports")
