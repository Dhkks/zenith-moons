"""R6 limbs for bodies that are not upright: dives, lying prone, cartwheels (main session, Dec 2).

The R6 standard (leg tops slide 60% toward the R15 knee, arm tops 50% toward the elbow, feet locked in their contacts)
was made for standing bodies. With the torso tipped over, the slide and the floor locks pull the blocks off the hips
and shoulders (owner, Dec 2: "the r6 body legs are messed up with prone jumping"). Wherever the torso tips more than
TILT0 degrees from upright, each limb blends (fully by TILT1) to plain Roblox R6: its top on the joint of the torso,
the block aimed at the R15's ankle or wrist. Upright frames are left exactly as they were.

    blender -b --factory-startup "<take>.blend" -P r6_lying_fix.py -- [--arms] [--tilt0 35] [--tilt1 60]

Saves the take over itself, after keeping the original as "<take> - before lying fix.blend".
"""
import bpy, sys, os, math
from mathutils import Vector, Matrix

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ARMS = "--arms" in argv
T0 = float(argv[argv.index("--tilt0") + 1]) if "--tilt0" in argv else 35.0
T1 = float(argv[argv.index("--tilt1") + 1]) if "--tilt1" in argv else 60.0
s = bpy.context.scene
R15, R6 = bpy.data.objects["R15"], bpy.data.objects["R6"]
src = bpy.data.filepath
backup = src[:-6] + " - before lying fix.blend"
if not os.path.exists(backup):
    bpy.ops.wm.save_as_mainfile(filepath=backup, copy=True)
STAGE = R6.data.bones["Torso"].head_local - R15.data.bones["LowerTorso"].head_local  # the R6 stands to the side
STAGE.z = 0.0


def wm(arm, bone):
    return arm.matrix_world @ arm.pose.bones[bone].matrix


def deform(arm, bone):
    pb = arm.pose.bones[bone]
    return arm.matrix_world @ pb.matrix @ pb.bone.matrix_local.inverted() @ arm.matrix_world.inverted()


LIMBS = [("Left Leg", "LeftFoot"), ("Right Leg", "RightFoot")]
if ARMS:
    LIMBS += [("Left Arm", "LeftHand"), ("Right Arm", "RightHand")]
for name, _ in LIMBS:
    R6.pose.bones[name].rotation_mode = "QUATERNION"
changed, worst = 0, 0.0
for f in range(s.frame_start, s.frame_end + 1):
    s.frame_set(f)
    up = (deform(R6, "Torso").to_3x3() @ Vector((0, 0, 1))).normalized()
    tilt = math.degrees(math.acos(max(-1.0, min(1.0, up.z))))
    w = min(1.0, max(0.0, (tilt - T0) / (T1 - T0)))
    w = w * w * (3 - 2 * w)
    worst = max(worst, tilt)
    if w <= 0:
        continue
    changed += 1
    Dt = deform(R6, "Torso")
    for name, end in LIMBS:
        pb = R6.pose.bones[name]
        M = wm(R6, name)
        head, tail_dir = M.translation.copy(), (M.to_3x3() @ Vector((0, 1, 0))).normalized()
        joint = Dt @ (R6.matrix_world @ pb.bone.head_local)          # where the limb meets the torso, unslid
        target = wm(R15, end).translation + STAGE                     # the R15's ankle or wrist, beside it
        want_dir = (target - joint).normalized()
        new_head = head.lerp(joint, w)
        new_dir = tail_dir.slerp(want_dir, w) if tail_dir.dot(want_dir) > -0.999 else want_dir
        R = tail_dir.rotation_difference(new_dir).to_matrix() @ M.to_3x3()
        N = R.to_4x4()
        N.translation = new_head
        pb.matrix = R6.matrix_world.inverted() @ N
        pb.keyframe_insert("location", frame=f)
        pb.keyframe_insert("rotation_quaternion", frame=f)
        bpy.context.view_layer.update()
print(f"LYING FIX {changed} frames changed (torso tipped past {T0:.0f} deg; most {worst:.0f}), limbs: {[n for n, _ in LIMBS]}",
      flush=True)
s.frame_set(s.frame_start)
bpy.ops.wm.save_as_mainfile(filepath=src)
print("SAVED", src, flush=True)
