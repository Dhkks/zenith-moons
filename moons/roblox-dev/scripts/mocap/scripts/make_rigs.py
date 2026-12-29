"""Build the plain Roblox R15 and R6 rigs the pipeline keys takes on, from numbers alone (assets/rig_spec.json):
each bone's rest matrix and rotation mode, each body part's box, how it hangs on its armature, the floor, the three
cameras the keyer renders from, and the scene's rate. The parts are plain rounded boxes made here, so nothing in the
file comes from another model.

    blender -b --factory-startup --python make_rigs.py -- <rig_spec.json> <out plain-rigs.blend>

R15: 15 parts on 16 bones (HumanoidRootPart, LowerTorso, UpperTorso, Head, and upper, lower and hand or foot for each
limb), facing -Y, 5.2 units tall (1 unit = 1 Roblox stud). R6: 7 bones, standing 4.5 units to +X, with the same 15
parts bound to its 6 limbs (the R6 bake later swaps its limbs for Roblox's square 1x2x1 blocks).
"""
import bpy, bmesh, sys, json
from mathutils import Matrix, Vector

argv = sys.argv[sys.argv.index("--") + 1:]
spec = json.load(open(argv[0], encoding="utf-8"))
out = argv[1]
M = lambda rows: Matrix([list(r) for r in rows])

bpy.ops.wm.read_factory_settings(use_empty=True)
s = bpy.context.scene
s.render.fps = spec["scene"]["fps"]
s.frame_start, s.frame_end = spec["scene"]["frame_start"], spec["scene"]["frame_end"]
s.unit_settings.system = spec["scene"]["unit_system"]
s.unit_settings.scale_length = spec["scene"]["scale_length"]
vl = bpy.context.view_layer

# ---------- armatures ----------
arms = {}
for name, a in spec["armatures"].items():
    data = bpy.data.armatures.new(name)
    ob = bpy.data.objects.new(name, data)
    s.collection.objects.link(ob)
    ob.matrix_world = M(a["matrix_world"])
    vl.objects.active = ob
    ob.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    eb = {}
    for bn in a["order"]:
        b = a["bones"][bn]
        e = data.edit_bones.new(bn)
        e.head, e.tail = Vector(b["head"]), Vector(b["tail"])
        e.matrix = M(b["matrix_local"])  # sets the roll too, keeps the length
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

# the bones must be exactly the spec's: the keyer's rotations mean the same on Roblox only then
worst = 0.0
for name, a in spec["armatures"].items():
    for bn, b in a["bones"].items():
        got = arms[name].data.bones[bn].matrix_local
        want = M(b["matrix_local"])
        worst = max(worst, max(abs(got[i][j] - want[i][j]) for i in range(4) for j in range(4)))
assert worst < 1e-3, f"bones off by {worst}"  # float noise from the roll is about 1e-4

# ---------- parts: rounded boxes ----------
PALETTE = {"Head": (0.96, 0.80, 0.19), "Arm": (0.96, 0.80, 0.19), "Hand": (0.96, 0.80, 0.19),
           "Torso": (0.05, 0.41, 0.67), "Leg": (0.29, 0.59, 0.29), "Foot": (0.29, 0.59, 0.29)}  # Roblox's classic
mats = {}


def material(part):
    col = next((c for k, c in PALETTE.items() if k in part), PALETTE["Torso"])
    if col not in mats:
        m = bpy.data.materials.new(f"Plain {len(mats)}")
        m.diffuse_color = (*col, 1)
        mats[col] = m
    return mats[col]


def rounded_box(name, lo, hi):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    size = [hi[i] - lo[i] for i in range(3)]
    centre = [(hi[i] + lo[i]) / 2 for i in range(3)]
    for v in bm.verts:
        v.co = Vector((centre[0] + v.co.x * size[0], centre[1] + v.co.y * size[1], centre[2] + v.co.z * size[2]))
    r = 0.12 * min(size)
    bmesh.ops.bevel(bm, geom=list(bm.verts) + list(bm.edges), offset=r, segments=3, affect="EDGES", profile=0.5)
    bm.to_mesh(me)
    bm.free()
    return me


for name, p in spec["parts"].items():
    me = rounded_box(name, p["box_min"], p["box_max"])
    o = bpy.data.objects.new(name, me)
    s.collection.objects.link(o)
    me.materials.append(material(name.split("_", 1)[1]))
    if p["parent"]:
        o.parent = arms[p["parent"]]
        o.parent_type = p["parent_type"]
        if p["parent_type"] == "BONE":
            o.parent_bone = p["parent_bone"]
        o.matrix_parent_inverse = M(p["matrix_parent_inverse"])
    o.matrix_basis = M(p["matrix_basis"])
    for g in p["vertex_groups"]:
        vg = o.vertex_groups.new(name=g)
        vg.add(list(range(len(me.vertices))), 1.0, "REPLACE")
    if p["armature"]:
        mod = o.modifiers.new("Armature", "ARMATURE")
        mod.object = arms[p["armature"]]

# ---------- floor, aims, cameras ----------
fl = spec["floor"]
me = bpy.data.meshes.new("Floor")
me.from_pydata([tuple(v) for v in fl["verts"]], [], [(0, 1, 3, 2)])
uv = me.uv_layers.new(name="UVMap")  # the keyer lays a checker on the floor through it
xs = [v[0] for v in fl["verts"]]
ys = [v[1] for v in fl["verts"]]
for loop in me.loops:
    x, y = fl["verts"][loop.vertex_index][:2]
    uv.data[loop.index].uv = ((x - min(xs)) / (max(xs) - min(xs)), (y - min(ys)) / (max(ys) - min(ys)))
floor = bpy.data.objects.new("Floor", me)
s.collection.objects.link(floor)
floor.matrix_basis = M(fl["matrix_basis"])
empties = {}
for name, e in spec["empties"].items():
    o = bpy.data.objects.new(name, None)
    s.collection.objects.link(o)
    o.matrix_basis = M(e["matrix_basis"])
    empties[name] = o
for name, c in spec["cameras"].items():
    cd = bpy.data.cameras.new(name)
    cd.type, cd.lens, cd.ortho_scale = c["type"], c["lens"], c["ortho_scale"]
    cd.sensor_width, cd.clip_start, cd.clip_end = c["sensor_width"], c["clip_start"], c["clip_end"]
    o = bpy.data.objects.new(name, cd)
    s.collection.objects.link(o)
    o.matrix_basis = M(c["matrix_basis"])
    for k in c["constraints"]:
        con = o.constraints.new(k["type"])
        if k["target"]:
            con.target = empties.get(k["target"]) or bpy.data.objects.get(k["target"])
        if k.get("track_axis"):
            con.track_axis = k["track_axis"]
        if k.get("up_axis"):
            con.up_axis = k["up_axis"]
if spec.get("active_camera"):
    s.camera = bpy.data.objects[spec["active_camera"]]
# custom properties the keyer reads: R6's "offset" (where its bones stand off R15's; without it the keyer assumes 0.7
# studs and puts the R6 in the wrong place) and each part's "R15 segment"
for name, props in spec.get("properties", {}).items():
    o = bpy.data.objects.get(name)
    for k, v in props.items():
        if o is not None and v is not None:
            o[k] = v
bpy.ops.wm.save_as_mainfile(filepath=out)
print("RIGS", out, "bones exact to", f"{worst:.1e}", "parts", len(spec["parts"]), flush=True)
