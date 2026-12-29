"""Clean renders for the owner's video (main session, Dec 2; asked for by the Starter pack video session).
One figure of a saved take, alone, on a transparent background: PNG frames with alpha, square, every STEP-th scene
frame (60 fps scenes at 30), no labels. The reels' palette (teal R15; slate and orange R6); weapons keep their paint.

  blender -b <take.blend> -P video_render.py -- --rig R15|R6 --out <dir> [--size 1080] [--step 2]
      [--view three-quarter|chapter|look:x,y,z] [--yaw 40] [--pitch 8] [--follow] [--range a,b]
      [--cam-json <path>] [--margin 1.15] [--floor 0.07] [--measure <json>] [--bg r,g,b]

--view  three-quarter: YAW degrees off the figure's own mean facing (toward its left, as the reels' camera), PITCH up.
        chapter: the reels' camera (Ropilot's chapter camera). look:x,y,z: looks along that direction, held level.
--cam-json  if the file exists, its direction and scale are used (so R15 and R6, or a before and an after, match);
        otherwise this render's are written there. Each render centres its own figure.
--scale  a fixed orthographic scale (one shared by many takes); --anchor-floor then puts the figure's lowest point
        FLOOR (--floor, 0.07) of the frame above its bottom, so feet stand at one height in every take.
--measure  write the figure's extent from this camera and stop (for one scale shared by many takes).
--bg  an opaque background instead of transparency (comparison panels).
--look  classic (the default, Dec 2: the starter pack video's parkour renders use them, so these cut together): yellow
        head, arms and hands, blue torso, green legs and feet, Workbench studio light with drop shadows and cavity, no
        outline. reels: the earlier reels' teal R15 and slate and orange R6, with a dark outline.
"""
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector, Matrix

argv = sys.argv[sys.argv.index("--") + 1:]


def arg(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default


RIG = arg("--rig", "R15")
OUT = arg("--out")
SIZE = int(arg("--size", "1080"))
STEP = int(arg("--step", "2"))
VIEW = arg("--view", "three-quarter")
YAW, PITCH = float(arg("--yaw", "40")), float(arg("--pitch", "8"))
FOLLOW = "--follow" in argv
CAM_JSON = arg("--cam-json")
MARGIN = float(arg("--margin", "1.15"))
FLOOR = float(arg("--floor", "0.07"))
FIXED = float(arg("--scale")) if arg("--scale") else None
ANCHOR = "--anchor-floor" in argv
MEASURE = arg("--measure")
BG = arg("--bg")
LOOK = arg("--look", "classic")  # classic: Roblox's classic body colours, as the starter pack video's parkour renders
s = bpy.context.scene
vl = bpy.context.view_layer
a, b = (int(v) for v in arg("--range").split(",")) if arg("--range") else (s.frame_start, s.frame_end)
FRAMES = list(range(a, b + 1, STEP))
PREFIX = {"R15": "R15_", "R6": "R6_", "MANNY": "Manny_"}[RIG]
shown = [o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith(PREFIX)]
for o in bpy.data.objects:
    if o.type in ("MESH", "CURVE", "SURFACE", "META", "FONT", "GPENCIL", "GREASEPENCIL", "POINTCLOUD", "VOLUME"):
        o.hide_render = o not in shown
assert shown, f"no {PREFIX} meshes in {bpy.data.filepath}"


def wmat(arm, bone):
    return arm.matrix_world @ arm.pose.bones[bone].matrix


# ---------- the camera's direction ----------
def facing():
    """The figure's mean facing over the take, level: from its shoulder line (R15's, which every take has)."""
    arm = bpy.data.objects.get("R15")
    sm = Vector()
    for f in FRAMES[::3]:
        s.frame_set(f)
        L, R = wmat(arm, "LeftUpperArm").translation, wmat(arm, "RightUpperArm").translation
        fw = (L - R).cross(Vector((0, 0, 1)))
        fw.z = 0
        if fw.length > 1e-6:
            sm += fw.normalized()
    return sm.normalized()


cam_saved = json.load(open(CAM_JSON)) if CAM_JSON and os.path.exists(CAM_JSON) else None
if cam_saved:
    f_dir, right, upv = (Vector(cam_saved[k]) for k in ("f", "r", "up"))
elif VIEW == "chapter":
    DR = Vector((0.49207461561882443, -0.863288799331271, 0.11222754391306523)).normalized()
    f_dir = -DR
    right = f_dir.cross(Vector((0, 0, 1))).normalized()
    upv = right.cross(f_dir).normalized()
elif VIEW.startswith("look:"):
    f_dir = Vector([float(v) for v in VIEW[5:].split(",")])
    f_dir.z = 0
    f_dir.normalize()
    upv = Vector((0, 0, 1))
    right = f_dir.cross(upv).normalized()
else:  # three-quarter
    F = facing()
    left = Vector((0, 0, 1)).cross(F)
    C = math.cos(math.radians(YAW)) * F + math.sin(math.radians(YAW)) * left
    C = math.cos(math.radians(PITCH)) * C + math.sin(math.radians(PITCH)) * Vector((0, 0, 1))
    f_dir = -C.normalized()
    right = f_dir.cross(Vector((0, 0, 1))).normalized()
    upv = right.cross(f_dir).normalized()

# ---------- where the figure is, seen from there ----------
P = np.array([right[:], upv[:], f_dir[:]])
per = []
for f in FRAMES:
    s.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    lo, hi, dep = np.full(2, 1e9), np.full(2, -1e9), []
    for o in shown:
        ev = o.evaluated_get(dg)
        n = len(ev.data.vertices)
        if n == 0:
            continue
        mw = np.array(ev.matrix_world)
        if abs(np.linalg.det(mw[:3, :3])) < 1e-9:  # put away (scaled to nothing)
            continue
        co = np.empty(n * 3)
        ev.data.vertices.foreach_get("co", co)
        sp = (co.reshape(n, 3) @ mw[:3, :3].T + mw[:3, 3]) @ P.T
        lo, hi = np.minimum(lo, sp[:, :2].min(0)), np.maximum(hi, sp[:, :2].max(0))
        dep.append(sp[:, 2].mean())
    per.append((lo, hi, float(np.mean(dep))))
LO = np.min([p[0] for p in per], 0)
HI = np.max([p[1] for p in per], 0)
DEPTH = float(np.mean([p[2] for p in per]))
if FOLLOW:  # the camera follows the figure, smoothed over about half a second
    cen = np.array([(p[0] + p[1]) / 2 for p in per])
    k = np.exp(-0.5 * (np.arange(-8, 9) / 4.0) ** 2)
    k /= k.sum()
    cen = np.array([np.convolve(np.pad(cen[:, i], 8, mode="edge"), k, mode="valid") for i in range(2)]).T
    half = np.max([np.max(np.abs(np.r_[p[0] - c, p[1] - c])) for p, c in zip(per, cen)])
    need = 2 * half
else:
    cen = None
    need = float(np.max(HI - LO))
if MEASURE:
    os.makedirs(os.path.dirname(os.path.abspath(MEASURE)), exist_ok=True)
    json.dump(dict(extent=float(need), lo=LO.tolist(), hi=HI.tolist()), open(MEASURE, "w"))
    print("MEASURED", RIG, round(need, 3), flush=True)
    sys.exit(0)
if FIXED:
    scale = FIXED
elif cam_saved and cam_saved.get("scale"):
    scale = float(cam_saved["scale"])
else:
    scale = need * MARGIN
if CAM_JSON and not cam_saved:
    os.makedirs(os.path.dirname(os.path.abspath(CAM_JSON)), exist_ok=True)
    json.dump(dict(f=list(f_dir), r=list(right), up=list(upv), scale=scale), open(CAM_JSON, "w"))
if cen is None:
    cx = float((LO[0] + HI[0]) / 2)
    # a shared scale: feet at the same height in every take; else the figure centred
    cy = float(LO[1] + scale * (0.5 - FLOOR)) if ANCHOR else float((LO[1] + HI[1]) / 2)
    if cy - scale / 2 > LO[1] or cy + scale / 2 < HI[1]:  # taller than the shared frame allows: centre it
        cy = float((LO[1] + HI[1]) / 2)

# ---------- the look: the reels' Workbench, transparent ----------
s.render.engine = "BLENDER_WORKBENCH"
sh = s.display.shading
sh.light = "STUDIO"
sh.color_type = "TEXTURE"
sh.show_shadows = True
sh.shadow_intensity = 0.35 if LOOK == "classic" else 0.3
sh.show_cavity = True
sh.cavity_type = "WORLD"
sh.show_object_outline = LOOK != "classic"
sh.object_outline_color = (0.04, 0.06, 0.08)
s.display.render_aa = "8"
s.view_settings.view_transform = "Standard"
s.view_settings.look = "None"
s.render.resolution_x = s.render.resolution_y = SIZE
s.render.resolution_percentage = 100
s.render.image_settings.file_format = "PNG"
s.render.image_settings.compression = 15


def lin(c):
    return tuple(((x / 255) ** 2.2) for x in c)


if s.world is None:
    s.world = bpy.data.worlds.new("W")
if BG:
    s.render.film_transparent = False
    s.world.color = lin(tuple(int(v) for v in BG.split(",")))
    s.render.image_settings.color_mode = "RGB"
else:
    s.render.film_transparent = True
    s.render.image_settings.color_mode = "RGBA"


def colour(name):  # the reels' palette
    if "Head" in name:
        return (220, 229, 228)
    if name.startswith("R6_"):
        return (146, 163, 180) if "Torso" in name else (244, 165, 99) if "Left" in name else (115, 184, 207)
    if name.startswith("Manny_"):
        return (206, 208, 212)
    return (53, 158, 166) if "Torso" in name else (109, 204, 204) if ("Lower" in name or "Foot" in name or "Hand" in name) else (74, 179, 183)


# Roblox's classic colours, the very values of the parkour scene's materials (chain-parkour.blend: Plain 0, 1, 2)
YELLOW, BLUE, GREEN = (0.96, 0.80, 0.19), (0.05, 0.41, 0.67), (0.29, 0.59, 0.29)


def classic(name):
    part = name.split("_", 1)[1] if "_" in name else name
    if any(k in part for k in ("Head", "Arm", "Hand")):
        return YELLOW
    if any(k in part for k in ("Leg", "Foot")):
        return GREEN
    return BLUE  # torso


for o in shown:
    if "Weapon" in o.name or "Mag" in o.name:  # weapons (and magazines) keep their paint
        continue
    m = bpy.data.materials.new("vid_" + o.name)
    if LOOK == "classic" and not o.name.startswith("Manny_"):
        m.diffuse_color = (*classic(o.name), 1)
    else:
        m.diffuse_color = (*lin(colour(o.name)), 1)
    m.roughness = 1.0
    o.data.materials.clear()
    o.data.materials.append(m)

cam_data = bpy.data.cameras.new("VideoCam")
cam_data.type = "ORTHO"
cam_data.sensor_fit = "VERTICAL"
cam_data.ortho_scale = scale
cam_data.clip_start, cam_data.clip_end = 0.01, scale * 40
cam = bpy.data.objects.new("VideoCam", cam_data)
s.collection.objects.link(cam)
s.camera = cam
cam.rotation_euler = Matrix((right, upv, -f_dir)).transposed().to_euler()
os.makedirs(OUT, exist_ok=True)
for i, f in enumerate(FRAMES):
    s.frame_set(f)
    x, y = (cen[i] if cen is not None else (cx, cy))
    cam.location = right * float(x) + upv * float(y) + f_dir * DEPTH - f_dir * scale * 8
    s.render.filepath = os.path.join(OUT, f"{i:04d}.png")
    bpy.ops.render.render(write_still=True)
json.dump(dict(rig=RIG, frames=len(FRAMES), scene_frames=[a, b], step=STEP, fps=s.render.fps / STEP, size=SIZE,
               view=VIEW if not cam_saved else "from " + os.path.basename(CAM_JSON), scale=scale, follow=FOLLOW,
               transparent=not BG), open(os.path.join(OUT, "render.json"), "w"))
print("RENDERED", RIG, len(FRAMES), "frames into", OUT, flush=True)
