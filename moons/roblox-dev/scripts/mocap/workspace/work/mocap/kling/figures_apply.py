"""A finished take without a weapon on three figures: Roblox R15, Roblox R6 and the Unreal mannequin (main session, Dec 2).

    blender -b --factory-startup "<take>.blend" -P figures_apply.py -- <Manny fbx> <out dir> [test|full]

- Manny is RGB MoCap's own retarget of the take (its UE5 Manny export with the mesh), laid over the take's frames.
- Seen from Ropilot's chapter camera (the angle of its comparisons); Manny's FBX lives in RGB MoCap's world, turned
  differently, so his camera is the same view carried over by the rotation that best maps the R15's torso onto his,
  frame by frame. Each 960 x 540 panel goes to frames_R15, frames_R6, frames_MANNY for compose_weapon.py.
"""
import bpy, sys, os, json, math, shutil
import numpy as np
from mathutils import Vector, Matrix
from bpy_extras import anim_utils

argv = sys.argv[sys.argv.index("--") + 1:]
FBX, OUT = argv[0], argv[1]
MODE = argv[2] if len(argv) > 2 and not argv[2].startswith("--") else "test"
FOLLOW = "--follow" in argv  # the camera follows each figure (the source camera tracked it)
os.makedirs(OUT, exist_ok=True)
s = bpy.context.scene
vl = bpy.context.view_layer
R15, R6 = bpy.data.objects["R15"], bpy.data.objects["R6"]
RW, RH = 960, 540
_cap = os.path.join(os.path.dirname(bpy.data.filepath), "capture.json")
cap = json.load(open(_cap, encoding="utf-8-sig")) if os.path.exists(_cap) else {}
OFFSET = float(cap.get("offset", 0.0))
SRC_FPS = float(cap.get("srcinfo", {}).get("fps", 24.0))
NV = int(cap.get("srcinfo", {}).get("frames", 241))


def wmat(arm, bone):
    return arm.matrix_world @ arm.pose.bones[bone].matrix


def torso(arm, l, r, neck, hl, hr):
    L, R = wmat(arm, l).translation, wmat(arm, r).translation
    N = wmat(arm, neck).translation
    H = 0.5 * (wmat(arm, hl).translation + wmat(arm, hr).translation)
    x = (L - R).normalized()
    up = N - H
    y = (up - x * up.dot(x)).normalized()
    return np.array([x[:], y[:], x.cross(y)[:]])


# ---------- Manny ----------
before = set(bpy.data.objects)
fps0, fs0, fe0 = s.render.fps, s.frame_start, s.frame_end
bpy.ops.import_scene.fbx(filepath=FBX)
s.render.fps, s.frame_start, s.frame_end = fps0, fs0, fe0
new = [o for o in bpy.data.objects if o not in before]
MAN = next(o for o in new if o.type == "ARMATURE")
MAN.name = "Manny"
for o in new:
    if o.type == "MESH":
        o.name = "Manny_" + o.name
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
sys.path.insert(0, os.path.dirname(os.path.abspath(sys.argv[sys.argv.index("-P") + 1])))
import anim_polish
PLANT = {"R15": anim_polish.plant_feet(R15, [("two", ("LeftUpperLeg", "LeftLowerLeg", "LeftFoot"), "R15_LeftFoot"),
                                             ("two", ("RightUpperLeg", "RightLowerLeg", "RightFoot"), "R15_RightFoot")],
                                        speed=2.5, min_frames=6)}  # held whenever down, sliding or not (R6 keeps its own locks)
print("PLANT frames held", json.dumps(PLANT), flush=True)
POLISH = {"R15": anim_polish.polish(R15, roots=("HumanoidRootPart", "LowerTorso")),
          "R6": anim_polish.polish(R6, roots=("HumanoidRootPart", "Torso")),
          "Manny": anim_polish.polish(MAN, spike_loc=6.0, roots=("root", "pelvis"))}
print("POLISH", json.dumps(POLISH), flush=True)
json.dump(POLISH, open(os.path.join(OUT, "polish-report.json"), "w"), indent=1)
if MODE == "full":  # the scene with Manny, before the render's flat colours
    s.frame_set(fs0)
    _name = os.path.splitext(os.path.basename(bpy.data.filepath))[0] + " - with Unreal mannequin.blend"
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, _name), copy=True)
    print("SAVED", os.path.join(OUT, _name), flush=True)

# ---------- views ----------
VFR = []
for i in range(NV):
    f = int(round((i / SRC_FPS - OFFSET) * fps0))
    VFR.append(f if fs0 <= f <= fe0 else None)
inside = [i for i in range(NV) if VFR[i] is not None]
DR = Vector((0.49207461561882443, -0.863288799331271, 0.11222754391306523)).normalized()  # Ropilot's chapter camera
f15 = -DR
Msum = np.zeros((3, 3))
for i in inside[::3]:
    s.frame_set(VFR[i])
    T15 = torso(R15, "LeftUpperArm", "RightUpperArm", "Head", "LeftUpperLeg", "RightUpperLeg")
    Tm = torso(MAN, "upperarm_l", "upperarm_r", "neck_01", "thigh_l", "thigh_r")
    Msum += Tm.T @ T15  # an R15-world vector -> torso coordinates -> Manny's world
U, _, Vt = np.linalg.svd(Msum)
Rm = Matrix((U @ np.diag([1, 1, np.sign(np.linalg.det(U @ Vt))]) @ Vt).tolist())
fm = Rm @ f15
fm = Vector((fm.x, fm.y, 0)).normalized()


def view(f, level):
    if level:
        up = Vector((0, 0, 1))
        return f, f.cross(up).normalized(), up
    r = f.cross(Vector((0, 0, 1))).normalized()
    return f, r, r.cross(f).normalized()


views = {"roblox": view(f15, False), "manny": view(fm, True)}

# ---------- render ----------
s.render.engine = "BLENDER_WORKBENCH"
sh = s.display.shading
sh.light, sh.color_type = "STUDIO", "MATERIAL"
sh.show_shadows, sh.shadow_intensity = True, 0.3
sh.show_cavity, sh.cavity_type = True, "WORLD"
sh.show_object_outline, sh.object_outline_color = True, (0.04, 0.06, 0.08)
s.display.render_aa = "16"
if s.world is None:
    s.world = bpy.data.worlds.new("W")
lin = lambda c: tuple(((x / 255) ** 2.2) for x in c)
s.world.color = lin((31, 43, 58))
s.view_settings.view_transform, s.view_settings.look = "Standard", "None"
s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = RW, RH, 100
s.render.image_settings.file_format = "PNG"


def colour(name):  # Ropilot's reel palette; Manny light grey
    if name.startswith("Manny_"):
        return (206, 208, 212)
    if "Head" in name:
        return (220, 229, 228)
    if name.startswith("R6_"):
        return (146, 163, 180) if "Torso" in name else (244, 165, 99) if "Left" in name else (115, 184, 207)
    return (53, 158, 166) if "Torso" in name else (109, 204, 204) if ("Lower" in name or "Foot" in name or "Hand" in name) else (74, 179, 183)


for o in bpy.data.objects:
    if o.type != "MESH":
        continue
    if o.name == "Floor":
        col = (58, 72, 88)
        o.scale = (o.scale[0] * 30, o.scale[1] * 30, o.scale[2])
    elif o.name.startswith(("R15_", "R6_", "Manny_")):
        col = colour(o.name)
    else:
        continue
    m = bpy.data.materials.new("flat_" + o.name)
    m.diffuse_color = (*lin(col), 1)
    o.data.materials.clear()
    o.data.materials.append(m)

cam_data = bpy.data.cameras.new("CompareCam")
cam_data.type, cam_data.sensor_fit = "ORTHO", "VERTICAL"
cam = bpy.data.objects.new("CompareCam", cam_data)
s.collection.objects.link(cam)
s.camera = cam
STAGE = Vector((4.5, 0, 0))
rigs = {"R15": [o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith("R15_")],
        "R6": [o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith("R6_")],
        "MANNY": [o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith("Manny_")]}
group = {"R15": "roblox", "R6": "roblox", "MANNY": "manny"}
frame_of = {}
for g in ("roblox", "manny"):
    f, r, u = views[g]
    Pm = np.array([r[:], u[:], f[:]])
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
                sp = (co.reshape(n, 3) @ mw[:3, :3].T + mw[:3, 3] - shift) @ Pm.T
                lo, hi = np.minimum(lo, sp[:, :2].min(0)), np.maximum(hi, sp[:, :2].max(0))
                depth.append(sp[:, 2].mean())
    ext = (hi - lo) * 1.12
    frame_of[g] = (max(ext[1], ext[0] * RH / RW), (lo + hi) / 2, float(np.mean(depth)), float(max(ext)))
follow = {}
if FOLLOW:  # each figure's own centre on screen, frame by frame, smoothed; one zoom that fits its biggest frame
    for key, objs in rigs.items():
        f, r, u = views[group[key]]
        Pm = np.array([r[:], u[:], f[:]])
        cen, ext_k, dep = {}, 0.0, []
        for i in inside:
            s.frame_set(VFR[i])
            dg = bpy.context.evaluated_depsgraph_get()
            pts = []
            for o in objs:
                ev = o.evaluated_get(dg)
                n = len(ev.data.vertices)
                co = np.empty(n * 3)
                ev.data.vertices.foreach_get("co", co)
                mw = np.array(ev.matrix_world)
                pts.append((co.reshape(n, 3) @ mw[:3, :3].T + mw[:3, 3]) @ Pm.T)
            pts = np.concatenate(pts)
            lo_, hi_ = pts[:, :2].min(0), pts[:, :2].max(0)
            cen[i] = (lo_ + hi_) / 2
            ext_k = max(ext_k, hi_[1] - lo_[1], (hi_[0] - lo_[0]) * RH / RW)
            dep.append(pts[:, 2].mean())
        ks_ = sorted(cen)
        arr = np.array([cen[i] for i in ks_])
        sm = np.array([arr[max(0, j - 8):j + 9].mean(0) for j in range(len(arr))])
        follow[key] = (dict(zip(ks_, sm)), ext_k * 1.3, float(np.mean(dep)))
todo = [24, 72, 120, 168, 216] if MODE == "test" else list(range(NV))
todo = [i for i in todo if i < NV]
for key, objs in rigs.items():
    for kk, v in rigs.items():
        for o in v:
            o.hide_render = kk != key
    f, r, u = views[group[key]]
    scale, (cx, cy), cd, size = frame_of[group[key]]
    cam.rotation_euler = Matrix((r, u, -f)).transposed().to_euler()
    cam_data.ortho_scale = scale
    shift = STAGE if key == "R6" else Vector()
    cam.location = r * cx + u * cy + f * cd + shift - f * size * 4
    cam_data.clip_start, cam_data.clip_end = 0.01, size * 12
    fd = os.path.join(OUT, f"frames_{key}")
    os.makedirs(fd, exist_ok=True)
    blank = None
    for idx in todo:
        path = os.path.join(fd, f"{idx:04d}.png")
        if VFR[idx] is None:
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
        if key in follow:
            cmap, zoom, dd = follow[key]
            ccx, ccy = cmap[idx]
            cam_data.ortho_scale = zoom
            cam.location = r * ccx + u * ccy + f * dd - f * size * 4
        s.render.filepath = path
        bpy.ops.render.render(write_still=True)
    print("RENDERED", key, len(todo), flush=True)
print("DONE", flush=True)
