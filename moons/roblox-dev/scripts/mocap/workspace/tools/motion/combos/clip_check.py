"""Does the body go through an obstacle? Every frame, every piece of R15 and of R6 against every prop, as boxes
(obb.py: a block's edge through a piece's face counts, not only a piece's corner inside a block).

    blender -b --factory-startup <move>.blend -P tools/motion/combos/clip_check.py

Prints, per rig, prop and piece, the deepest overlap (studs) and its frame; touching (0.02 studs or less) is not
a clip. combos.py pushes the bodies out (the prop clamp); this checks that nothing is left. A gripping hand and
its wrist round a bar (a prop thin two ways) are its grip, counted apart: the ranges come from the scene's
"grips", written by combos.py.
"""
import json
import sys
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import obb  # noqa: E402

scene = bpy.context.scene
props = [o for o in scene.objects if o.name.startswith("Prop")]
grips = json.loads(scene.get("grips", "[]"))
H = 5.2


def is_bar(p):
    return sorted(p.scale)[1] < 0.1 * H


bad = 0
for rig_name in ("R15", "R6"):
    rig = bpy.data.objects[rig_name]
    shift = Vector(rig.get("offset", (0, 0, 0))) + rig.location if rig_name == "R6" else Vector()
    body = [o for o in scene.objects if o.type == "MESH"
            and any(m.type == "ARMATURE" and m.object == rig for m in o.modifiers)]
    worst, held = {}, 0
    for f in range(scene.frame_start, scene.frame_end + 1):
        scene.frame_set(f)
        for name, c, axes, half in obb.piece_boxes(rig, body, shift):
            for p in props:
                r = obb.sat((c, axes, half), obb.prop_box(p))
                if not r:
                    continue
                if rig_name == "R15" and is_bar(p) and any(a <= f <= b and name in (s + "Hand", s + "LowerArm")
                                                           for s, a, b in grips):      # R6's rigid hand can't close round it
                    held += 1
                    continue
                key = (p.name, name)
                if r[0] > worst.get(key, (0, 0))[0]:
                    worst[key] = (r[0], f)
    if not worst:
        print(f"CLIP {rig_name} none: the body never enters a prop"
              + (f" ({held} hand and wrist frames round a bar while gripping it)" if held else ""))
    for (prop, part), (depth, f) in sorted(worst.items(), key=lambda kv: -kv[1][0])[:12]:
        print(f"CLIP {rig_name} {prop} {part}: {depth:.2f} studs deep at frame {f}")
        bad += 1
print("CLIP RESULT", "clean" if not bad else f"{bad} pieces go in")
