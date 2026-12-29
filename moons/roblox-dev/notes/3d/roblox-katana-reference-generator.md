---
title: Roblox Katana Reference Generator
---

<!-- tldr:start -->
Complete, tested headless Blender 5.3 generator for a stylized hero katana with saya (verified 23 s, 19 parts, 32.8k tris total, every part under 20k): straight-first parts bent on one shared arc, 7-point shinogi blade with sharp loops and an asymmetric kissaki, woven habaki, 8-blade pinwheel tsuba with recessed panel, spokes and dome rivets, 3-zone tsuka with flat tape bands and crossing-ring diamond ito, FONT-to-mesh kanji, Python-painted 1K saya maps, Cycles EMIT + OpenGL NORMAL 1K bakes, procedural-to-scalar material sanitizing, and complete plus divided GLB export. The code is split into 15 parts.
<!-- tldr:end -->

## How to Use the Katana Reference Generator

- **Read every part in order** (`Code Part 1` to `Code Part 15`), concatenate the code blocks exactly into one `katana_reference.py`, and run `blender -b --factory-startup --python katana_reference.py -- <out_dir>`. Outputs: `katana.blend`, `katana_roblox_ready.blend`, `katana_complete.glb`, `katana_with_saya_complete.glb`, `parts/{Blade,Habaki,Tsuba,Tsuka,Saya}.glb`, `textures_1k/*.png`.
- **It is a reference, not a template to copy as is.** Adapt silhouette, colors, tsuba outline, wrap zones and kanji to the user's references. Keep the techniques: one shared arc (`apply_shared_arc_sori`), `UVMap_Straight` for hamon then deleted after bake, EMIT bake for color/roughness/metalness, `sanitize_procedural_mats_for_gltf` before export so no part turns white in Studio.
- **Headless only.** `clear_scene` calls `read_factory_settings`: never run it inside the user's open Blender. With the Blender MCP, use `execute_blender_code_for_cli` on a new file.
- **Kanji:** set `KANJI`; the script tries Windows (`YuGothB`, `msgothic`) then macOS (Hiragino, Arial Unicode) fonts and skips the kanji when none exists. Each kanji costs `~3k` tris per side: drop or decimate them for a `<= 6k` in-game weapon.
- **Known limits:** only `Blade`, `Habaki` and `Saya_Body` get baked maps; the other parts export scalar color without UVs. Add a UV map and bake those parts too before using SurfaceAppearance on them.

## Code Part 1 of 15

Functions: `clear_scene`, `make_collection`, `link_obj`, `set_smooth_with_sharp_edges`, `add_bevel_weighted`, `new_mesh_obj`.

```python
import math
import os
import bpy
import bmesh
from mathutils import Vector, Matrix

import sys
ARGV = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT_DIR = os.path.abspath(ARGV[0] if ARGV else os.getcwd())
TEX_DIR = os.path.join(OUT_DIR, "textures_1k")
os.makedirs(TEX_DIR, exist_ok=True)
BLEND_PATH = os.path.join(OUT_DIR, "katana.blend")
KANJI = ["疾", "風"]
FONT_CANDIDATES = [
    r"C:\Windows\Fonts\YuGothB.ttc",
    r"C:\Windows\Fonts\msgothic.ttc",
    "/System/Library/Fonts/ヒラギノ角ゴシック W6.ttc",
    "/System/Library/Fonts/Hiragino Sans GB.ttc",
    "/Library/Fonts/Arial Unicode.ttf",
]

def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)

def make_collection(name, parent=None):
    col = bpy.data.collections.new(name)
    if parent is None:
        bpy.context.scene.collection.children.link(col)
    else:
        parent.children.link(col)
    return col

def link_obj(obj, col):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)

def set_smooth_with_sharp_edges(obj, angle_deg=35.0):
    mesh = obj.data
    for p in mesh.polygons:
        p.use_smooth = True
    bm = bmesh.new()
    bm.from_mesh(mesh)
    thresh = math.radians(angle_deg)
    for e in bm.edges:
        if len(e.link_faces) == 2:
            if e.calc_face_angle(0.0) > thresh:
                e.smooth = False
        elif len(e.link_faces) == 1:
            e.smooth = False
    bm.to_mesh(mesh)
    bm.free()

def add_bevel_weighted(obj, width=0.004, segments=2, angle_deg=32.0):
    bev = obj.modifiers.new("Bevel", "BEVEL")
    bev.width = width
    bev.segments = segments
    bev.limit_method = "ANGLE"
    bev.angle_limit = math.radians(angle_deg)
    bev.harden_normals = False
    wn = obj.modifiers.new("WeightedNormal", "WEIGHTED_NORMAL")
    wn.keep_sharp = True

def new_mesh_obj(name, bm, col, mat, auto_sharp_deg=35.0):
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    link_obj(obj, col)
    if mat is not None:
        obj.data.materials.append(mat)
    if auto_sharp_deg is not None:
        set_smooth_with_sharp_edges(obj, auto_sharp_deg)
    else:
        for p in obj.data.polygons:
            p.use_smooth = True
    return obj

# ---------------------------------------------------------------------------
# Procedural Forged PBR Materials (built for Cycles EMIT + NORMAL 1K Baking)
# ---------------------------------------------------------------------------
```

## Code Part 2 of 15

Functions: `make_forged_metal_mat`, `make_woven_gold_habaki_mat`.

```python
def make_forged_metal_mat(name, base_col, edge_col, metallic=0.88, rough_lo=0.22, rough_hi=0.36, noise_scale=35.0, bump_strength=0.03):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*base_col, 1.0)
    mat["roblox_base_col"] = list(base_col)
    mat["roblox_rough"] = 0.5 * (rough_lo + rough_hi)
    mat["roblox_metal"] = metallic
    nt = mat.node_tree
    nodes = nt.nodes
    links = nt.links
    bsdf = next((n for n in nodes if n.type == "BSDF_PRINCIPLED"), None)

    geom = nodes.new("ShaderNodeNewGeometry")
    ramp_p = nodes.new("ShaderNodeValToRGB")
    ramp_p.color_ramp.elements[0].position = 0.48
    ramp_p.color_ramp.elements[0].color = (0, 0, 0, 1)
    ramp_p.color_ramp.elements[1].position = 0.56
    ramp_p.color_ramp.elements[1].color = (1, 1, 1, 1)
    links.new(geom.outputs["Pointiness"], ramp_p.inputs["Fac"])

    ao = nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.inputs["Distance"].default_value = 0.08
    ao.inputs["Color"].default_value = (*base_col, 1.0)

    mix_edge = nodes.new("ShaderNodeMix")
    mix_edge.data_type = "RGBA"
    links.new(ramp_p.outputs["Color"], mix_edge.inputs[0])
    links.new(ao.outputs["Color"], mix_edge.inputs[6])
    mix_edge.inputs[7].default_value = (*edge_col, 1.0)

    mix_ao = nodes.new("ShaderNodeMix")
    mix_ao.data_type = "RGBA"
    mix_ao.blend_type = "MULTIPLY"
    mix_ao.inputs[0].default_value = 0.45
    links.new(mix_edge.outputs[2], mix_ao.inputs[6])
    links.new(ao.outputs["AO"], mix_ao.inputs[7])
    links.new(mix_ao.outputs[2], bsdf.inputs["Base Color"])

    tex_coord = nodes.new("ShaderNodeTexCoord")
    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = noise_scale
    noise.inputs["Detail"].default_value = 8.0
    noise.inputs["Roughness"].default_value = 0.65
    links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])

    map_r = nodes.new("ShaderNodeMapRange")
    map_r.inputs["From Min"].default_value = 0.25
    map_r.inputs["From Max"].default_value = 0.75
    map_r.inputs["To Min"].default_value = rough_lo
    map_r.inputs["To Max"].default_value = rough_hi
    links.new(noise.outputs["Fac"], map_r.inputs["Value"])
    links.new(map_r.outputs["Result"], bsdf.inputs["Roughness"])

    bsdf.inputs["Metallic"].default_value = metallic

    if bump_strength > 0:
        bump = nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = bump_strength
        bump.inputs["Distance"].default_value = 0.004
        links.new(noise.outputs["Fac"], bump.inputs["Height"])
        links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    return mat

def make_woven_gold_habaki_mat():
    """woven/braided gold basket-weave Habaki."""
    mat = bpy.data.materials.new("Habaki_Woven_Gold")
    nt = mat.node_tree
    nodes = nt.nodes
    links = nt.links
    bsdf = next((n for n in nodes if n.type == "BSDF_PRINCIPLED"), None)

    tex = nodes.new("ShaderNodeTexCoord")
    # Two perpendicular Wave textures multiplied to create crisp woven metallic basket-weave
    w1 = nodes.new("ShaderNodeTexWave")
    w1.wave_type = "BANDS"
    w1.bands_direction = "Z"
    w1.inputs["Scale"].default_value = 62.0
    w1.inputs["Distortion"].default_value = 0.4
    links.new(tex.outputs["Object"], w1.inputs["Vector"])

    w2 = nodes.new("ShaderNodeTexWave")
    w2.wave_type = "BANDS"
    w2.bands_direction = "Y"
    w2.inputs["Scale"].default_value = 62.0
    w2.inputs["Distortion"].default_value = 0.4
    links.new(tex.outputs["Object"], w2.inputs["Vector"])

    mix_w = nodes.new("ShaderNodeMix")
    mix_w.data_type = "FLOAT"
    mix_w.blend_type = "MULTIPLY"
    mix_w.inputs[0].default_value = 0.85
    links.new(w1.outputs["Fac"], mix_w.inputs[2])
    links.new(w2.outputs["Fac"], mix_w.inputs[3])

    # Gold color darkened in weave valleys, bright antique gold on crests
    mix_col = nodes.new("ShaderNodeMix")
    mix_col.data_type = "RGBA"
    links.new(mix_w.outputs[0], mix_col.inputs[0])
    mix_col.inputs[6].default_value = (0.34, 0.24, 0.08, 1.0)
    mix_col.inputs[7].default_value = (0.82, 0.66, 0.28, 1.0)
    links.new(mix_col.outputs[2], bsdf.inputs["Base Color"])

    bsdf.inputs["Metallic"].default_value = 0.90

    map_r = nodes.new("ShaderNodeMapRange")
    map_r.inputs["To Min"].default_value = 0.36
    map_r.inputs["To Max"].default_value = 0.20
    links.new(mix_w.outputs[0], map_r.inputs["Value"])
    links.new(map_r.outputs["Result"], bsdf.inputs["Roughness"])

    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.42
    bump.inputs["Distance"].default_value = 0.006
    links.new(mix_w.outputs[0], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat
```

## Code Part 3 of 15

Functions: `make_cloth_mat`.

```python
def make_cloth_mat(name, base_col, dark_col, rough=0.78, wave_scale=90.0, bump_strength=0.14):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*base_col, 1.0)
    mat["roblox_base_col"] = list(base_col)
    mat["roblox_rough"] = rough
    mat["roblox_metal"] = 0.0
    nt = mat.node_tree
    nodes = nt.nodes
    links = nt.links
    bsdf = next((n for n in nodes if n.type == "BSDF_PRINCIPLED"), None)

    tex_coord = nodes.new("ShaderNodeTexCoord")
    wave = nodes.new("ShaderNodeTexWave")
    wave.wave_type = "BANDS"
    wave.bands_direction = "DIAGONAL"
    wave.inputs["Scale"].default_value = wave_scale
    wave.inputs["Distortion"].default_value = 1.2
    links.new(tex_coord.outputs["Object"], wave.inputs["Vector"])

    ao = nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.inputs["Distance"].default_value = 0.05

    mix_col = nodes.new("ShaderNodeMix")
    mix_col.data_type = "RGBA"
    links.new(ao.outputs["AO"], mix_col.inputs[0])
    mix_col.inputs[6].default_value = (*dark_col, 1.0)
    mix_col.inputs[7].default_value = (*base_col, 1.0)
    links.new(mix_col.outputs[2], bsdf.inputs["Base Color"])

    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = rough
    if "Sheen Weight" in bsdf.inputs:
        bsdf.inputs["Sheen Weight"].default_value = 0.25

    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = bump_strength
    bump.inputs["Distance"].default_value = 0.003
    links.new(wave.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat
```

## Code Part 4 of 15

Functions: `make_wind_blade_mat`.

```python
def make_wind_blade_mat():
    """
    Wind-hamon blade:
    - Deep forged satin-black steel with subtle micro-scratch roughness breakup
    - Tight, razor-sharp emerald-green sawtooth wind-wave hamon along cutting edge (-Y)
    - Reads UVMap_Straight (pre-bend Y, Z) so waves hug the curved cutting edge perfectly
    """
    mat = bpy.data.materials.new("Blade_Wind_Hamon")
    nt = mat.node_tree
    nodes = nt.nodes
    links = nt.links
    bsdf = next((n for n in nodes if n.type == "BSDF_PRINCIPLED"), None)

    uv_node = nodes.new("ShaderNodeUVMap")
    uv_node.uv_map = "UVMap_Straight"
    sep = nodes.new("ShaderNodeSeparateXYZ")
    links.new(uv_node.outputs["UV"], sep.inputs["Vector"])

    # Tighter, sharper wind-gust sawtooth waves
    mul_z = nodes.new("ShaderNodeMath")
    mul_z.operation = "MULTIPLY"
    mul_z.inputs[1].default_value = 34.0
    links.new(sep.outputs["Y"], mul_z.inputs[0])

    sin1 = nodes.new("ShaderNodeMath")
    sin1.operation = "SINE"
    links.new(mul_z.outputs["Value"], sin1.inputs[0])

    mul_skew = nodes.new("ShaderNodeMath")
    mul_skew.operation = "MULTIPLY"
    mul_skew.inputs[1].default_value = 0.85
    links.new(sin1.outputs["Value"], mul_skew.inputs[0])

    add_phase = nodes.new("ShaderNodeMath")
    add_phase.operation = "ADD"
    links.new(mul_z.outputs["Value"], add_phase.inputs[0])
    links.new(mul_skew.outputs["Value"], add_phase.inputs[1])

    sin2 = nodes.new("ShaderNodeMath")
    sin2.operation = "SINE"
    links.new(add_phase.outputs["Value"], sin2.inputs[0])

    mul_amp = nodes.new("ShaderNodeMath")
    mul_amp.operation = "MULTIPLY"
    mul_amp.inputs[1].default_value = 0.032
    links.new(sin2.outputs["Value"], mul_amp.inputs[0])

    add_off = nodes.new("ShaderNodeMath")
    add_off.operation = "ADD"
    add_off.inputs[1].default_value = -0.028
    links.new(mul_amp.outputs["Value"], add_off.inputs[0])

    sub_y = nodes.new("ShaderNodeMath")
    sub_y.operation = "SUBTRACT"
    links.new(add_off.outputs["Value"], sub_y.inputs[0])
    links.new(sep.outputs["X"], sub_y.inputs[1])

    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0, 0, 0, 1)
    ramp.color_ramp.elements[1].position = 0.0025
    ramp.color_ramp.elements[1].color = (1, 1, 1, 1)
    links.new(sub_y.outputs["Value"], ramp.inputs["Fac"])

    tex_obj = nodes.new("ShaderNodeTexCoord")
    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 55.0
    noise.inputs["Detail"].default_value = 8.0
    links.new(tex_obj.outputs["Object"], noise.inputs["Vector"])

    mix_col = nodes.new("ShaderNodeMix")
    mix_col.data_type = "RGBA"
    links.new(ramp.outputs["Color"], mix_col.inputs[0])
    # Richer forged satin-black steel + deeper emerald wind green
    mix_col.inputs[6].default_value = (0.022, 0.026, 0.030, 1.0)
    mix_col.inputs[7].default_value = (0.06, 0.42, 0.12, 1.0)
    links.new(mix_col.outputs[2], bsdf.inputs["Base Color"])

    mix_met = nodes.new("ShaderNodeMix")
    mix_met.data_type = "FLOAT"
    links.new(ramp.outputs["Color"], mix_met.inputs[0])
    mix_met.inputs[2].default_value = 0.85
    mix_met.inputs[3].default_value = 0.62
    links.new(mix_met.outputs[0], bsdf.inputs["Metallic"])

    map_r = nodes.new("ShaderNodeMapRange")
    map_r.inputs["From Min"].default_value = 0.25
    map_r.inputs["From Max"].default_value = 0.75
    map_r.inputs["To Min"].default_value = 0.18
    map_r.inputs["To Max"].default_value = 0.30
    links.new(noise.outputs["Fac"], map_r.inputs["Value"])
    links.new(map_r.outputs["Result"], bsdf.inputs["Roughness"])

    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.025
    bump.inputs["Distance"].default_value = 0.003
    links.new(noise.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    return mat
```

## Code Part 5 of 15

Functions: `make_saya_mat`, `blade_bounds_straight`.

```python
def make_saya_mat():
    """satin-black lacquer Saya with organic irregular white cloud/wind blotches."""
    mat = bpy.data.materials.new("Saya_Cloud_Lacquer")
    nt = mat.node_tree
    nodes = nt.nodes
    links = nt.links
    bsdf = next((n for n in nodes if n.type == "BSDF_PRINCIPLED"), None)

    tex = nodes.new("ShaderNodeTexCoord")
    # Combine stretched Voronoi/Noise + Wave so white blotches have organic jagged cloud edges like the photo
    mapping = nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (2.2, 2.2, 1.15)
    links.new(tex.outputs["Object"], mapping.inputs["Vector"])

    noise_w = nodes.new("ShaderNodeTexNoise")
    noise_w.inputs["Scale"].default_value = 3.2
    noise_w.inputs["Detail"].default_value = 5.0
    noise_w.inputs["Roughness"].default_value = 0.55
    links.new(mapping.outputs["Vector"], noise_w.inputs["Vector"])

    wave = nodes.new("ShaderNodeTexWave")
    wave.wave_type = "BANDS"
    wave.bands_direction = "Z"
    wave.inputs["Scale"].default_value = 0.68
    wave.inputs["Distortion"].default_value = 6.2
    wave.inputs["Detail"].default_value = 3.5
    wave.inputs["Detail Roughness"].default_value = 0.6
    links.new(mapping.outputs["Vector"], wave.inputs["Vector"])

    mix_mask = nodes.new("ShaderNodeMix")
    mix_mask.data_type = "FLOAT"
    mix_mask.blend_type = "MULTIPLY"
    mix_mask.inputs[0].default_value = 0.75
    links.new(wave.outputs["Fac"], mix_mask.inputs[2])
    links.new(noise_w.outputs["Fac"], mix_mask.inputs[3])

    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.54
    ramp.color_ramp.elements[0].color = (0, 0, 0, 1)
    ramp.color_ramp.elements[1].position = 0.57
    ramp.color_ramp.elements[1].color = (1, 1, 1, 1)
    links.new(mix_mask.outputs[0], ramp.inputs["Fac"])

    mix_col = nodes.new("ShaderNodeMix")
    mix_col.data_type = "RGBA"
    links.new(ramp.outputs["Color"], mix_col.inputs[0])
    mix_col.inputs[6].default_value = (0.022, 0.024, 0.028, 1.0)
    mix_col.inputs[7].default_value = (0.88, 0.90, 0.92, 1.0)
    links.new(mix_col.outputs[2], bsdf.inputs["Base Color"])

    bsdf.inputs["Metallic"].default_value = 0.08
    bsdf.inputs["Roughness"].default_value = 0.24
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.45
    return mat

# ---------------------------------------------------------------------------
# Dimensions (1 unit = 1 stud, straight-first -> exact world-space arc bend)
# ---------------------------------------------------------------------------
TSUKA_LEN = 1.18
TSUKA_Z0 = -TSUKA_LEN * 0.5
TSUKA_Z1 = TSUKA_LEN * 0.5
TSUKA_RX = 0.078
TSUKA_RY = 0.104

FUCHI_H = 0.068
KASHIRA_H = 0.075
SEPPA_H = 0.015
TSUBA_H = 0.048
HABAKI_H = 0.155

TSUBA_Z = TSUKA_Z1 + SEPPA_H + TSUBA_H * 0.5
BLADE_Z0 = TSUBA_Z + TSUBA_H * 0.5 + SEPPA_H
BLADE_LEN = 3.35
BLADE_W = 0.195
BLADE_T = 0.052

def blade_bounds_straight(f):
    w = BLADE_W * (1.0 - 0.16 * f)
    y_mune = w * 0.50
    y_ha = -w * 0.50
    if f < 0.045:
        y_ha += 0.012
        y_mune -= 0.008
    if f > 0.88:
        t = (f - 0.88) / 0.12
        y_mune -= w * 0.04 * (t ** 2)
        y_ha = y_ha + (y_mune - y_ha) * (t ** 1.65)
    return y_mune, y_ha
```

## Code Part 6 of 15

Functions: `build_blade_straight`, `build_blade_kanji_straight`.

```python
def build_blade_straight(col, mat):
    bm = bmesh.new()
    fs = [0.0, 0.043, 0.046] + [0.046 + (1.0 - 0.046) * (k / 56) for k in range(1, 57)]
    rings = []
    for f in fs:
        z = BLADE_Z0 + BLADE_LEN * f
        y_mune, y_ha = blade_bounds_straight(f)
        w = max(0.006, y_mune - y_ha)
        ht = BLADE_T * 0.5 * (1.0 - 0.28 * f)
        if f > 0.88:
            t = (f - 0.88) / 0.12
            ht *= max(0.10, 1.0 - 0.90 * (t ** 1.4))
        edge_ht = max(0.0025, 0.12 * ht)
        y_mune_s = y_mune - w * 0.07
        y_shinogi = y_mune - w * 0.34
        pts = [
            Vector((0.0, y_mune, z)),
            Vector((ht * 0.72, y_mune_s, z)),
            Vector((ht, y_shinogi, z)),
            Vector((edge_ht, y_ha, z)),
            Vector((-edge_ht, y_ha, z)),
            Vector((-ht, y_shinogi, z)),
            Vector((-ht * 0.72, y_mune_s, z)),
        ]
        rings.append([bm.verts.new(p) for p in pts])

    n = len(rings[0])
    for r0, r1 in zip(rings, rings[1:]):
        for i in range(n):
            bm.faces.new((r0[i], r0[(i + 1) % n], r1[(i + 1) % n], r1[i]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])

    bm.edges.ensure_lookup_table()
    sharp_indices = {0, 2, 3, 4, 5}
    for r0, r1 in zip(rings, rings[1:]):
        for idx in sharp_indices:
            e = bm.edges.get((r0[idx], r1[idx]))
            if e is not None:
                e.smooth = False

    obj = new_mesh_obj("Blade", bm, col, mat, auto_sharp_deg=None)

    # 1. UVMap_Straight: exact (Y, Z) pre-bend for procedural wind-wave hamon
    uv_str = obj.data.uv_layers.new(name="UVMap_Straight")
    # 2. UVMap (active bake UV): clean axis-aligned non-overlapping [0, 1] layout (front half left, back half right)
    uv_bake = obj.data.uv_layers.new(name="UVMap")
    obj.data.uv_layers.active = uv_bake

    for poly in obj.data.polygons:
        is_pos_x = poly.normal.x >= 0.0
        for li in poly.loop_indices:
            vi = obj.data.loops[li].vertex_index
            co = obj.data.vertices[vi].co
            uv_str.data[li].uv = (co.y, co.z)
            # Clean straight UV island in [0.02..0.48] (+X side) and [0.52..0.98] (-X side)
            u_norm = (co.y + BLADE_W * 0.55) / (BLADE_W * 1.10)
            u_norm = max(0.0, min(1.0, u_norm))
            v_norm = (co.z - BLADE_Z0) / BLADE_LEN
            v_norm = max(0.0, min(1.0, v_norm))
            u_packed = (0.03 + 0.44 * u_norm) if is_pos_x else (0.53 + 0.44 * u_norm)
            v_packed = 0.02 + 0.96 * v_norm
            uv_bake.data[li].uv = (u_packed, v_packed)

    wn = obj.modifiers.new("WeightedNormal", "WEIGHTED_NORMAL")
    wn.keep_sharp = True
    return obj

def build_blade_kanji_straight(col, mat_kanji):
    """Crisp 3D engraved metallic-silver kanji (KANJI) on both sides of the blade above the Habaki."""
    font_path = next((p for p in FONT_CANDIDATES if os.path.exists(p)), None)
    if font_path is None:
        print("No CJK font found, skipping kanji", flush=True)
        return []
    fnt = bpy.data.fonts.load(font_path)
    objs = []
    # Vertical stack of 4 kanji characters right above habaki
    chars = KANJI
    z_start = BLADE_Z0 + HABAKI_H + 0.34
    z_step = -0.095
    for side in (1.0, -1.0):
        side_objs = []
        for idx, ch in enumerate(chars):
            cd = bpy.data.curves.new(f"Kanji_{idx}", "FONT")
            cd.body = ch
            cd.font = fnt
            cd.size = 0.088
            cd.extrude = 0.0022
            cd.align_x = "CENTER"
            cd.align_y = "CENTER"
            co = bpy.data.objects.new(f"Kanji_{idx}", cd)
            link_obj(co, col)
            # Orient flat against +X or -X blade face, reading down from tip toward habaki
            co.location = (side * (BLADE_T * 0.46), 0.015, z_start + idx * z_step)
            if side > 0:
                co.rotation_euler = (math.radians(90), 0.0, math.radians(90))
            else:
                co.rotation_euler = (math.radians(90), 0.0, math.radians(-90))
            side_objs.append(co)

        bpy.ops.object.select_all(action="DESELECT")
        for co in side_objs:
            co.select_set(True)
        bpy.context.view_layer.objects.active = side_objs[0]
        bpy.ops.object.convert(target="MESH")
        if len(side_objs) > 1:
            bpy.ops.object.join()
        k_obj = bpy.context.view_layer.objects.active
        k_obj.name = "Blade_Kanji_Right" if side > 0 else "Blade_Kanji_Left"
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        k_obj.data.materials.clear()
        k_obj.data.materials.append(mat_kanji)
        objs.append(k_obj)
    return objs
```

## Code Part 7 of 15

Functions: `build_habaki_straight`, `build_seppa_straight`, `pinwheel_outline_points`, `build_pinwheel_tsuba`.

```python
def build_habaki_straight(col, mat_brass):
    bm = bmesh.new()
    z0 = BLADE_Z0 - 0.004
    z_mid = BLADE_Z0 + HABAKI_H * 0.34
    z1 = BLADE_Z0 + HABAKI_H
    profile = [
        (z0, 1.14, 1.50),
        (z_mid - 0.004, 1.12, 1.44),
        (z_mid, 1.09, 1.36),
        (z_mid + 0.006, 1.11, 1.40),
        (z1, 1.03, 1.16),
    ]
    rings = []
    for z, sw, st in profile:
        w = BLADE_W * sw
        ht = BLADE_T * 0.5 * st
        y_mune = w * 0.50
        y_side = w * 0.42
        y_shin = w * 0.16
        y_ha = -w * 0.50
        pts = [
            Vector((0.0, y_mune, z)),
            Vector((ht * 0.85, y_side, z)),
            Vector((ht, y_shin, z)),
            Vector((ht * 0.38, y_ha, z)),
            Vector((-ht * 0.38, y_ha, z)),
            Vector((-ht, y_shin, z)),
            Vector((-ht * 0.85, y_side, z)),
        ]
        rings.append([bm.verts.new(p) for p in pts])
    n = len(rings[0])
    for r0, r1 in zip(rings, rings[1:]):
        for i in range(n):
            bm.faces.new((r0[i], r0[(i + 1) % n], r1[(i + 1) % n], r1[i]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    obj = new_mesh_obj("Habaki", bm, col, mat_brass, auto_sharp_deg=30.0)
    # Cylindrical UV map in [0,1] for 1K woven-gold PBR bake
    uv = obj.data.uv_layers.new(name="UVMap")
    for poly in obj.data.polygons:
        for li in poly.loop_indices:
            co = obj.data.vertices[obj.data.loops[li].vertex_index].co
            ang = (math.atan2(co.y, co.x) + math.pi) / (2.0 * math.pi)
            v_z = max(0.0, min(1.0, (co.z - z0) / max(1e-5, (z1 - z0))))
            uv.data[li].uv = (0.04 + 0.92 * ang, 0.04 + 0.92 * v_z)
    add_bevel_weighted(obj, width=0.0035, segments=2, angle_deg=32.0)
    return obj

def build_seppa_straight(name, z_center, col, mat):
    bm = bmesh.new()
    segs = 28
    rx = TSUKA_RX * 1.30
    ry = TSUKA_RY * 1.34
    h = SEPPA_H * 0.5
    bot = [bm.verts.new(Vector((rx * math.cos(2 * math.pi * i / segs), ry * math.sin(2 * math.pi * i / segs), z_center - h))) for i in range(segs)]
    top = [bm.verts.new(Vector((rx * math.cos(2 * math.pi * i / segs), ry * math.sin(2 * math.pi * i / segs), z_center + h))) for i in range(segs)]
    for i in range(segs):
        bm.faces.new((bot[i], bot[(i + 1) % segs], top[(i + 1) % segs], top[i]))
    bm.faces.new(list(reversed(bot)))
    bm.faces.new(top)
    obj = new_mesh_obj(name, bm, col, mat, auto_sharp_deg=30.0)
    add_bevel_weighted(obj, width=0.0025, segments=1)
    return obj

def pinwheel_outline_points(n_blades=8, r_outer=0.39, r_inner=0.225, skew_rad=0.26):
    pts = []
    step = 2.0 * math.pi / n_blades
    for i in range(n_blades):
        a_valley = i * step
        a_tip = a_valley + step * 0.5 + skew_rad
        pts.append(Vector((r_inner * math.cos(a_valley), r_inner * math.sin(a_valley))))
        pts.append(Vector((r_outer * math.cos(a_tip), r_outer * math.sin(a_tip))))
    return pts

def build_pinwheel_tsuba(col, mat_silver, mat_green, mat_gold_rivet, mat_socket):
    n_blades = 8
    outline = pinwheel_outline_points(n_blades=n_blades, r_outer=0.39, r_inner=0.23, skew_rad=0.24)
    n = len(outline)
    h_rim = TSUBA_H * 0.5
    h_face = h_rim * 0.50

    rim_w = 0.032
    inset_pts = []
    for i in range(n):
        p_prev = outline[(i - 1) % n]
        p_curr = outline[i]
        p_next = outline[(i + 1) % n]
        e1 = (p_curr - p_prev).normalized()
        e2 = (p_next - p_curr).normalized()
        n1 = Vector((-e1.y, e1.x))
        n2 = Vector((-e2.y, e2.x))
        bis = (n1 + n2)
        bis = n1 if bis.length < 1e-5 else bis.normalized()
        denom = max(0.38, bis.dot(n1))
        inset_pts.append(p_curr + bis * (rim_w / denom))

    bm = bmesh.new()
    def make_ring(pts2d, z, scale=1.0):
        return [bm.verts.new(Vector((p.x * scale, p.y * scale, TSUBA_Z + z))) for p in pts2d]

    r_top_in = make_ring(outline, h_face, scale=0.22)
    r_top_mid_in = make_ring(inset_pts, h_face)
    r_top_mid_out = make_ring(inset_pts, h_rim)
    r_top_out = make_ring(outline, h_rim)
    r_bot_out = make_ring(outline, -h_rim)
    r_bot_mid_out = make_ring(inset_pts, -h_rim)
    r_bot_mid_in = make_ring(inset_pts, -h_face)
    r_bot_in = make_ring(outline, -h_face, scale=0.22)

    loft = [r_top_in, r_top_mid_in, r_top_mid_out, r_top_out, r_bot_out, r_bot_mid_out, r_bot_mid_in, r_bot_in]
    for r0, r1 in zip(loft, loft[1:]):
        for i in range(n):
            bm.faces.new((r0[i], r0[(i + 1) % n], r1[(i + 1) % n], r1[i]))
    bm.faces.new(r_top_in)
    bm.faces.new(list(reversed(r_bot_in)))

    tsuba_rim = new_mesh_obj("Tsuba_Silver_Rim", bm, col, mat_silver, auto_sharp_deg=28.0)
    add_bevel_weighted(tsuba_rim, width=0.0035, segments=2, angle_deg=30.0)

    # Deep forest-emerald recessed panel
    bm_g = bmesh.new()
    for side in (-1.0, 1.0):
        z_g = TSUBA_Z + side * (h_face + 0.0025)
        outer = [bm_g.verts.new(Vector((p.x, p.y, z_g))) for p in inset_pts]
        inner = [bm_g.verts.new(Vector((p.x * 0.16, p.y * 0.16, z_g))) for p in outline]
        for i in range(n):
            if side > 0:
```

## Code Part 8 of 15

Functions: `tsuka_radii`, `build_tsuka_core_straight`.

```python
                bm_g.faces.new((inner[i], outer[i], outer[(i + 1) % n], inner[(i + 1) % n]))
            else:
                bm_g.faces.new((inner[i], inner[(i + 1) % n], outer[(i + 1) % n], outer[i]))
    tsuba_green = new_mesh_obj("Tsuba_Green_Panel", bm_g, col, mat_green, auto_sharp_deg=30.0)
    sol_g = tsuba_green.modifiers.new("Solidify", "SOLIDIFY")
    sol_g.thickness = 0.004

    # 8 radial silver spokes + 8 dark sockets + 8 gleaming GOLD dome rivets
    bm_spokes = bmesh.new()
    bm_sockets = bmesh.new()
    bm_rivets = bmesh.new()
    step = 2.0 * math.pi / n_blades
    for i in range(n_blades):
        a_valley = i * step
        p_in = Vector((0.08 * math.cos(a_valley), 0.08 * math.sin(a_valley)))
        p_out = outline[2 * i] * 0.96
        d_dir = (p_out - p_in).normalized()
        perp = Vector((-d_dir.y, d_dir.x)) * 0.006
        for side in (-1.0, 1.0):
            z0 = TSUBA_Z + side * (h_face + 0.002)
            z1 = TSUBA_Z + side * (h_rim - 0.002)
            quad_b = [p_in - perp, p_out - perp, p_out + perp, p_in + perp]
            vb = [bm_spokes.verts.new(Vector((q.x, q.y, z0))) for q in quad_b]
            vt = [bm_spokes.verts.new(Vector((q.x, q.y, z1))) for q in quad_b]
            for j in range(4):
                bm_spokes.faces.new((vb[j], vb[(j + 1) % 4], vt[(j + 1) % 4], vt[j]))
            bm_spokes.faces.new(vt if side > 0 else list(reversed(vt)))

        # Gold stud rivet inside dark socket on each pinwheel blade
        a_mid = a_valley + step * 0.5 + 0.14
        hc = Vector((0.235 * math.cos(a_mid), 0.235 * math.sin(a_mid)))
        r_sock = 0.025
        r_riv = 0.017
        h_segs = 14
        for side in (-1.0, 1.0):
            z_b = TSUBA_Z + side * (h_face + 0.004)
            # Dark socket ring
            sd = [bm_sockets.verts.new(Vector((hc.x + r_sock * math.cos(2 * math.pi * k / h_segs), hc.y + r_sock * math.sin(2 * math.pi * k / h_segs), z_b + side * 0.0015))) for k in range(h_segs)]
            bm_sockets.faces.new(sd if side > 0 else list(reversed(sd)))
            # Raised gold dome rivet
            r_base = [bm_rivets.verts.new(Vector((hc.x + r_riv * math.cos(2 * math.pi * k / h_segs), hc.y + r_riv * math.sin(2 * math.pi * k / h_segs), z_b + side * 0.002))) for k in range(h_segs)]
            r_mid = [bm_rivets.verts.new(Vector((hc.x + r_riv * 0.65 * math.cos(2 * math.pi * k / h_segs), hc.y + r_riv * 0.65 * math.sin(2 * math.pi * k / h_segs), z_b + side * 0.011))) for k in range(h_segs)]
            apex = bm_rivets.verts.new(Vector((hc.x, hc.y, z_b + side * 0.015)))
            for k in range(h_segs):
                k1 = (k + 1) % h_segs
                bm_rivets.faces.new((r_base[k], r_base[k1], r_mid[k1], r_mid[k]))
                bm_rivets.faces.new((r_mid[k], r_mid[k1], apex))

    spokes = new_mesh_obj("Tsuba_Spokes", bm_spokes, col, mat_silver, auto_sharp_deg=30.0)
    sockets = new_mesh_obj("Tsuba_Sockets", bm_sockets, col, mat_socket, auto_sharp_deg=None)
    rivets = new_mesh_obj("Tsuba_Gold_Rivets", bm_rivets, col, mat_gold_rivet, auto_sharp_deg=None)
    return [tsuba_rim, tsuba_green, spokes, sockets, rivets]

def tsuka_radii(f):
    waist = 1.0 - 0.045 * math.sin(math.pi * f)
    return TSUKA_RX * waist, TSUKA_RY * waist

def build_tsuka_core_straight(col, mat_black):
    bm = bmesh.new()
    z_steps = 20
    a_steps = 24
    rings = []
    for k in range(z_steps + 1):
        f = k / z_steps
        z = TSUKA_Z0 + TSUKA_LEN * f
        rx, ry = tsuka_radii(f)
        rings.append([bm.verts.new(Vector((rx * math.cos(2 * math.pi * i / a_steps), ry * math.sin(2 * math.pi * i / a_steps), z))) for i in range(a_steps)])
    for r0, r1 in zip(rings, rings[1:]):
        for i in range(a_steps):
            bm.faces.new((r0[i], r0[(i + 1) % a_steps], r1[(i + 1) % a_steps], r1[i]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    return new_mesh_obj("Tsuka_Core", bm, col, mat_black, auto_sharp_deg=45.0)
```

## Code Part 9 of 15

Functions: `build_fuchi_kashira_straight`.

```python
def build_fuchi_kashira_straight(col, mat_dark_green):
    # BOTH Fuchi and Kashira are deep glossy forest-green
    bm_f = bmesh.new()
    a_steps = 28
    z0 = TSUKA_Z1 - FUCHI_H
    z1 = TSUKA_Z1 + 0.004
    rings = []
    for z, rm in [(z0, 1.05), (z0 + 0.010, 1.13), (z1 - 0.010, 1.13), (z1, 1.09)]:
        rx, ry = tsuka_radii(1.0)
        rings.append([bm_f.verts.new(Vector((rx * rm * math.cos(2 * math.pi * i / a_steps), ry * rm * math.sin(2 * math.pi * i / a_steps), z))) for i in range(a_steps)])
    for r0, r1 in zip(rings, rings[1:]):
        for i in range(a_steps):
            bm_f.faces.new((r0[i], r0[(i + 1) % a_steps], r1[(i + 1) % a_steps], r1[i]))
    bm_f.faces.new(list(reversed(rings[0])))
    bm_f.faces.new(rings[-1])
    fuchi = new_mesh_obj("Fuchi", bm_f, col, mat_dark_green, auto_sharp_deg=32.0)
    add_bevel_weighted(fuchi, width=0.003, segments=2)

    bm_k = bmesh.new()
    z_top = TSUKA_Z0 + KASHIRA_H
    z_bot = TSUKA_Z0 - 0.028
    rings = []
    for z, rm in [(z_top, 1.10), (z_top - 0.015, 1.13), (TSUKA_Z0 + 0.012, 1.11), (TSUKA_Z0 - 0.006, 0.96), (z_bot + 0.006, 0.72), (z_bot, 0.30)]:
        rx, ry = tsuka_radii(0.0)
        rings.append([bm_k.verts.new(Vector((rx * rm * math.cos(2 * math.pi * i / a_steps), ry * rm * math.sin(2 * math.pi * i / a_steps), z))) for i in range(a_steps)])
    for r0, r1 in zip(rings, rings[1:]):
        for i in range(a_steps):
            bm_k.faces.new((r0[i], r0[(i + 1) % a_steps], r1[(i + 1) % a_steps], r1[i]))
    bm_k.faces.new(rings[0])
    bm_k.faces.new(list(reversed(rings[-1])))
    kashira = new_mesh_obj("Kashira", bm_k, col, mat_dark_green, auto_sharp_deg=35.0)
    add_bevel_weighted(kashira, width=0.003, segments=1)
    return [fuchi, kashira]
```

## Code Part 10 of 15

Functions: `build_3zone_tsuka_wraps`.

```python
def build_3zone_tsuka_wraps(col, mat_white_wrap, mat_green_ito):
    z_bot = TSUKA_Z0 + KASHIRA_H - 0.004
    z_top = TSUKA_Z1 - FUCHI_H + 0.004
    span = z_top - z_bot
    z_mid0 = z_bot + span * 0.30
    z_mid1 = z_bot + span * 0.70

    bm_w = bmesh.new()
    a_steps = 28
    for (za, zb) in [(z_bot, z_mid0 + 0.006), (z_mid1 - 0.006, z_top)]:
        n_bands = 14
        band_h = (zb - za) / n_bands
        for b in range(n_bands):
            z0 = za + b * band_h
            z1 = z0 + band_h * 1.03
            f_m = ((0.5 * (z0 + z1)) - TSUKA_Z0) / TSUKA_LEN
            rx, ry = tsuka_radii(f_m)
            prof = [
                (z0, 0.0065),
                (z0 + band_h * 0.15, 0.0092),
                (z0 + band_h * 0.85, 0.0096),
                (z1, 0.0072),
            ]
            rings = []
            for zp, off in prof:
                ring = []
                for i in range(a_steps):
                    ang = 2.0 * math.pi * i / a_steps
                    ca, sa = math.cos(ang), math.sin(ang)
                    n = Vector((ca / rx, sa / ry, 0.0)).normalized()
                    ring.append(bm_w.verts.new(Vector((rx * ca, ry * sa, zp + 0.0035 * sa)) + n * off))
                rings.append(ring)
            for r0, r1 in zip(rings, rings[1:]):
                for i in range(a_steps):
                    bm_w.faces.new((r0[i], r0[(i + 1) % a_steps], r1[(i + 1) % a_steps], r1[i]))
    white_wraps = new_mesh_obj("Tsuka_White_Wraps", bm_w, col, mat_white_wrap, auto_sharp_deg=42.0)

    bm_g = bmesh.new()
    n_diamonds = 5
    unit_h = (z_mid1 - z_mid0) / n_diamonds
    a_segs = 32
    u_prof = (-0.50, -0.33, -0.16, 0.0, 0.16, 0.33, 0.50)

    def pleat_t(u, thickness=0.0155):
        env = math.sqrt(max(0.0, 1.0 - (2.0 * u) ** 4))
        pleats = 0.68 + 0.32 * math.cos(6.0 * math.pi * u)
        return thickness * env * pleats

    for d in range(n_diamonds + 1):
        zc = z_mid0 + d * unit_h
        f_c = max(0.0, min(1.0, (zc - TSUKA_Z0) / TSUKA_LEN))
        rx, ry = tsuka_radii(f_c)
        for v_sign, lift in ((1.0, 0.0), (-1.0, 0.004)):
            rings = []
            band_w = unit_h * 0.56
            slope_amp = unit_h * 0.48
            for i in range(a_segs):
                a = 2.0 * math.pi * i / a_segs
                ca, sa = math.cos(a), math.sin(a)
                n = Vector((ca / rx, sa / ry, 0.0)).normalized()
                z_path = max(z_mid0 - 0.002, min(z_mid1 + 0.002, zc + v_sign * slope_amp * sa))
                a_next = 2.0 * math.pi * ((i + 1) % a_segs) / a_segs
                a_prev = 2.0 * math.pi * ((i - 1) % a_segs) / a_segs
                p_curr = Vector((rx * ca, ry * sa, z_path))
                p_next = Vector((rx * math.cos(a_next), ry * math.sin(a_next), max(z_mid0 - 0.002, min(z_mid1 + 0.002, zc + v_sign * slope_amp * math.sin(a_next)))))
                p_prev = Vector((rx * math.cos(a_prev), ry * math.sin(a_prev), max(z_mid0 - 0.002, min(z_mid1 + 0.002, zc + v_sign * slope_amp * math.sin(a_prev)))))
                tang = (p_next - p_prev).normalized()
                side = tang.cross(n).normalized()
                if side.z < 0:
                    side = -side
                base = p_curr + n * (0.004 + lift)
                loop = [base + side * (u * band_w) + n * pleat_t(u) for u in u_prof]
                loop.append(base - n * 0.003)
                rings.append([bm_g.verts.new(q) for q in loop])
            m = len(rings[0])
            for i in range(a_segs):
                r0 = rings[i]
                r1 = rings[(i + 1) % a_segs]
                for j in range(m):
                    bm_g.faces.new((r0[j], r0[(j + 1) % m], r1[(j + 1) % m], r1[j]))
    green_ito = new_mesh_obj("Tsuka_Green_Diamond_Ito", bm_g, col, mat_green_ito, auto_sharp_deg=45.0)
    return [white_wraps, green_ito]
```

## Code Part 11 of 15

Functions: `build_saya_straight`.

```python
def build_saya_straight(col, mat_saya, mat_dark_green):
    """Sleek oval Saya with crisp stepped Koiguchi, tapered Kojiri, and Kurikata knob."""
    bm = bmesh.new()
    z0 = BLADE_Z0 + 0.085
    z1 = BLADE_Z0 + BLADE_LEN + 0.09
    z_steps = 40
    a_steps = 28
    rx0, ry0 = 0.056, 0.116
    rings = []
    for k in range(z_steps + 1):
        f = k / z_steps
        z = z0 + (z1 - z0) * f
        rx = rx0 * (1.0 - 0.09 * f)
        ry = ry0 * (1.0 - 0.09 * f)
        rings.append([bm.verts.new(Vector((rx * math.cos(2 * math.pi * i / a_steps), ry * math.sin(2 * math.pi * i / a_steps), z))) for i in range(a_steps)])
    for r0, r1 in zip(rings, rings[1:]):
        for i in range(a_steps):
            bm.faces.new((r0[i], r0[(i + 1) % a_steps], r1[(i + 1) % a_steps], r1[i]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    saya = new_mesh_obj("Saya_Body", bm, col, mat_saya, auto_sharp_deg=42.0)

    # Clean cylindrical UVMap in [0, 1] (u = circumference, v = length from mouth to tip)
    uv = saya.data.uv_layers.new(name="UVMap")
    for poly in saya.data.polygons:
        for li in poly.loop_indices:
            co = saya.data.vertices[saya.data.loops[li].vertex_index].co
            ang = (math.atan2(co.y, co.x) + math.pi) / (2.0 * math.pi)
            v_z = max(0.0, min(1.0, (co.z - z0) / max(1e-5, (z1 - z0))))
            uv.data[li].uv = (ang, v_z)

    # Sleek dark forest-green Koiguchi mouth collar with crisp beveled lip
    bm_m = bmesh.new()
    rings_m = []
    for z, rm in [(BLADE_Z0 - 0.015, 1.00), (BLADE_Z0 - 0.005, 1.055), (z0 + 0.004, 1.055), (z0 + 0.012, 1.01)]:
        rings_m.append([bm_m.verts.new(Vector((rx0 * rm * math.cos(2 * math.pi * i / a_steps), ry0 * rm * math.sin(2 * math.pi * i / a_steps), z))) for i in range(a_steps)])
    for r0, r1 in zip(rings_m, rings_m[1:]):
        for i in range(a_steps):
            bm_m.faces.new((r0[i], r0[(i + 1) % a_steps], r1[(i + 1) % a_steps], r1[i]))
    bm_m.faces.new(list(reversed(rings_m[0])))
    bm_m.faces.new(rings_m[-1])
    koiguchi = new_mesh_obj("Saya_Koiguchi", bm_m, col, mat_dark_green, auto_sharp_deg=32.0)
    add_bevel_weighted(koiguchi, width=0.0025, segments=1)

    # Sleek flush-tapered dark forest-green Kojiri tip cap
    bm_c = bmesh.new()
    rings_c = []
    for z, rm in [(z1 - 0.12, 1.025), (z1 - 0.01, 1.025), (z1 + 0.025, 0.92), (z1 + 0.048, 0.64), (z1 + 0.058, 0.22)]:
        rx = rx0 * 0.91 * rm
        ry = ry0 * 0.91 * rm
        rings_c.append([bm_c.verts.new(Vector((rx * math.cos(2 * math.pi * i / a_steps), ry * math.sin(2 * math.pi * i / a_steps), z))) for i in range(a_steps)])
    for r0, r1 in zip(rings_c, rings_c[1:]):
        for i in range(a_steps):
            bm_c.faces.new((r0[i], r0[(i + 1) % a_steps], r1[(i + 1) % a_steps], r1[i]))
    bm_c.faces.new(list(reversed(rings_c[0])))
    bm_c.faces.new(rings_c[-1])
    kojiri = new_mesh_obj("Saya_Kojiri", bm_c, col, mat_dark_green, auto_sharp_deg=35.0)
    return [saya, koiguchi, kojiri]
```

## Code Part 12 of 15

Functions: `build_saya_painted_1k_pbr`, `apply_shared_arc_sori`.

```python
def build_saya_painted_1k_pbr(saya_obj, res=1024):
    """
    Generate razor-sharp, 1K Saya PBR maps (ColorMap + RoughnessMap):
    ~86% satin pitch-black lacquer with 8 spaced-out organic torn-cloud white wind bands
    (pinched waists, rounded organic lobes, crisp anti-aliased edges).
    """
    # 8 organic torn-cloud white bands: (v_center, half_width, slant, seed_phase, pinch_amp, lobe_amp)
    bands = [
        (0.065, 0.017,  0.008, 0.4, 0.55, 0.35),
        (0.185, 0.020, -0.012, 1.9, 0.62, 0.40),
        (0.310, 0.018,  0.010, 3.2, 0.50, 0.38),
        (0.445, 0.024, -0.009, 4.7, 0.68, 0.45),
        (0.565, 0.019,  0.014, 0.9, 0.58, 0.36),
        (0.695, 0.022, -0.011, 2.5, 0.65, 0.42),
        (0.820, 0.018,  0.009, 5.1, 0.52, 0.34),
        (0.935, 0.016, -0.008, 3.8, 0.48, 0.32),
    ]

    img_col = bpy.data.images.new("Saya_ColorMap", width=res, height=res, alpha=False)
    img_col.colorspace_settings.name = "sRGB"
    img_rgh = bpy.data.images.new("Saya_RoughnessMap", width=res, height=res, alpha=False)
    img_rgh.colorspace_settings.name = "Non-Color"

    # Precompute band boundaries per column u (fast: O(res * 8) instead of O(res^2 * 8))
    band_bounds = []
    for x in range(res):
        u = x / res
        a = 2.0 * math.pi * u
        col_b = []
        for (vc, hw, slant, ph, pa, la) in bands:
            # Organic waviness of band centerline + pinched waist & cloud lobes (periodic in 2*pi*u so seam-free)
            center = vc + slant * math.sin(a + ph) + 0.006 * math.sin(2.0 * a - ph * 1.3)
            # Width pinches narrow in some spots and bulges into rounded cloud lobes in others
            w_mod = 1.0 - pa * (0.5 + 0.5 * math.cos(2.0 * a + ph)) + la * math.sin(3.0 * a - ph)
            w_local = max(0.0025, hw * max(0.18, w_mod))
            # Asymmetric torn-cloud indentation on top & bottom edges
            top_bulge = 0.005 * math.sin(4.0 * a + ph * 2.1)
            bot_bulge = 0.005 * math.cos(3.0 * a - ph * 1.7)
            col_b.append((center - w_local + bot_bulge, center + w_local + top_bulge))
        band_bounds.append(col_b)

    col_px = [0.0] * (res * res * 4)
    rgh_px = [0.0] * (res * res * 4)
    aa = 2.0 / res  # 2-pixel crisp anti-aliasing

    for y in range(res):
        v = y / res
        row_off = y * res * 4
        for x in range(res):
            # Check max coverage across the 8 bands
            m = 0.0
            for (v_lo, v_hi) in band_bounds[x]:
                if v >= v_lo - aa and v <= v_hi + aa:
                    c_lo = max(0.0, min(1.0, (v - (v_lo - aa)) / (2.0 * aa)))
                    c_hi = max(0.0, min(1.0, ((v_hi + aa) - v) / (2.0 * aa)))
                    cov = c_lo * c_hi
                    if cov > m:
                        m = cov
            idx = row_off + x * 4
            # Satin black lacquer (0.022, 0.024, 0.028) -> crisp white cloud stripe (0.91, 0.92, 0.93)
            col_px[idx] = 0.022 + (0.91 - 0.022) * m
            col_px[idx + 1] = 0.024 + (0.92 - 0.024) * m
            col_px[idx + 2] = 0.028 + (0.93 - 0.028) * m
            col_px[idx + 3] = 1.0
            r = 0.21 + 0.13 * m
            rgh_px[idx] = r
            rgh_px[idx + 1] = r
            rgh_px[idx + 2] = r
            rgh_px[idx + 3] = 1.0

    img_col.pixels.foreach_set(col_px)
    img_rgh.pixels.foreach_set(rgh_px)
    col_path = os.path.join(TEX_DIR, "Saya_ColorMap.png")
    rgh_path = os.path.join(TEX_DIR, "Saya_RoughnessMap.png")
    img_col.filepath_raw = col_path
    img_col.file_format = "PNG"
    img_col.save()
    img_col.pack()
    img_rgh.filepath_raw = rgh_path
    img_rgh.file_format = "PNG"
    img_rgh.save()
    img_rgh.pack()

    # Wire directly into Saya_Body's material
    mat = saya_obj.data.materials[0]
    nt = mat.node_tree
    nodes = nt.nodes
    links = nt.links
    nodes.clear()
    out_n = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    links.new(bsdf.outputs["BSDF"], out_n.inputs["Surface"])
    bsdf.inputs["Metallic"].default_value = 0.06
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.55

    tc = nodes.new("ShaderNodeTexImage")
    tc.image = img_col
    links.new(tc.outputs["Color"], bsdf.inputs["Base Color"])

    tr = nodes.new("ShaderNodeTexImage")
    tr.image = img_rgh
    links.new(tr.outputs["Color"], bsdf.inputs["Roughness"])

def apply_shared_arc_sori(objs, k_bend=0.019):
    R = 1.0 / (2.0 * k_bend)
    for obj in objs:
        if obj.type != "MESH":
            continue
        mesh = obj.data
        for v in mesh.vertices:
            dz = v.co.z - TSUBA_Z
            theta = dz / R
            r_eff = R - v.co.y
            v.co.y = R - r_eff * math.cos(theta)
            v.co.z = TSUBA_Z + r_eff * math.sin(theta)
        mesh.update()

# ---------------------------------------------------------------------------
# Cycles 1K PBR Baker (EMIT for Color/Roughness/Metalness + NORMAL OpenGL)
# Follows roblox-dev rule: NEVER bake DIFFUSE on metallic materials
# ---------------------------------------------------------------------------
```

## Code Part 13 of 15

Functions: `bake_pbr_1k_and_rewire`.

```python
def bake_pbr_1k_and_rewire(obj, prefix, res=1024):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 16
    scene.render.bake.margin = 12
    scene.render.bake.use_clear = True

    mat = obj.data.materials[0]
    nt = mat.node_tree
    nodes = nt.nodes
    links = nt.links
    bsdf = next((n for n in nodes if n.type == "BSDF_PRINCIPLED"), None)
    out_node = next(n for n in nodes if n.type == "OUTPUT_MATERIAL")

    # Select only this object
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj

    emit = nodes.new("ShaderNodeEmission")
    img_node = nodes.new("ShaderNodeTexImage")
    nodes.active = img_node

    baked_paths = {}

    def bake_channel(chan_name, bsdf_input_name, colorspace="sRGB"):
        img = bpy.data.images.new(f"{prefix}_{chan_name}", width=res, height=res, alpha=False)
        img.colorspace_settings.name = colorspace
        img_node.image = img

        inp = bsdf.inputs[bsdf_input_name]
        # Connect source socket (or constant value) into Emission
        for l in list(emit.inputs["Color"].links):
            links.remove(l)
        if inp.is_linked:
            links.new(inp.links[0].from_socket, emit.inputs["Color"])
        else:
            val = inp.default_value
            if isinstance(val, (int, float)):
                emit.inputs["Color"].default_value = (val, val, val, 1.0)
            else:
                emit.inputs["Color"].default_value = tuple(val)

        links.new(emit.outputs["Emission"], out_node.inputs["Surface"])
        bpy.ops.object.bake(type="EMIT")
        out_path = os.path.join(TEX_DIR, f"{prefix}_{chan_name}.png")
        img.filepath_raw = out_path
        img.file_format = "PNG"
        img.save()
        baked_paths[chan_name] = out_path
        return img

    img_col = bake_channel("ColorMap", "Base Color", "sRGB")
    img_rgh = bake_channel("RoughnessMap", "Roughness", "Non-Color")
    img_met = bake_channel("MetalnessMap", "Metallic", "Non-Color")

    # Restore BSDF -> Output for Normal bake (OpenGL +Y, matching Roblox SurfaceAppearance)
    links.new(bsdf.outputs["BSDF"], out_node.inputs["Surface"])
    img_nrm = bpy.data.images.new(f"{prefix}_NormalMap", width=res, height=res, alpha=False)
    img_nrm.colorspace_settings.name = "Non-Color"
    img_node.image = img_nrm
    scene.render.bake.normal_space = "TANGENT"
    scene.render.bake.normal_r = "POS_X"
    scene.render.bake.normal_g = "POS_Y"
    scene.render.bake.normal_b = "POS_Z"
    bpy.ops.object.bake(type="NORMAL")
    nrm_path = os.path.join(TEX_DIR, f"{prefix}_NormalMap.png")
    img_nrm.filepath_raw = nrm_path
    img_nrm.file_format = "PNG"
    img_nrm.save()
    baked_paths["NormalMap"] = nrm_path

    # Rewire clean Roblox-compatible baked material (1 Principled BSDF + 4 baked 1K PNGs)
    nodes.clear()
    out_new = nodes.new("ShaderNodeOutputMaterial")
    bsdf_new = nodes.new("ShaderNodeBsdfPrincipled")
    links.new(bsdf_new.outputs["BSDF"], out_new.inputs["Surface"])

    def wire_tex(img, colorspace, target_input, is_normal=False):
        img.colorspace_settings.name = colorspace
        img.pack()
        tn = nodes.new("ShaderNodeTexImage")
        tn.image = img
        if is_normal:
            nm = nodes.new("ShaderNodeNormalMap")
            links.new(tn.outputs["Color"], nm.inputs["Color"])
            links.new(nm.outputs["Normal"], target_input)
        else:
            links.new(tn.outputs["Color"], target_input)

    # Remove any auxiliary pre-bake UV layer (e.g. UVMap_Straight) so the mesh has EXACTLY 1 UVMap in [0,1] for Roblox
    for uvl in list(obj.data.uv_layers):
        if uvl.name != "UVMap":
            obj.data.uv_layers.remove(uvl)
    obj.data.uv_layers.active = obj.data.uv_layers["UVMap"]
    obj.data.uv_layers["UVMap"].active_render = True

    wire_tex(img_col, "sRGB", bsdf_new.inputs["Base Color"])
    wire_tex(img_rgh, "Non-Color", bsdf_new.inputs["Roughness"])
    wire_tex(img_met, "Non-Color", bsdf_new.inputs["Metallic"])
    wire_tex(img_nrm, "Non-Color", bsdf_new.inputs["Normal"], is_normal=True)
    return baked_paths
```

## Code Part 14 of 15

Functions: `setup_studio`, `main`.

```python
def setup_studio(col_rig):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 48
    scene.cycles.use_denoising = True
    scene.view_settings.view_transform = "Standard"
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.image_settings.file_format = "PNG"

    world = bpy.data.worlds.new("StudioWorld")
    scene.world = world
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.032, 0.035, 0.042, 1.0)
    bg.inputs["Strength"].default_value = 0.85

    def add_area(name, loc, rot_deg, energy, size, color, spec=1.0):
        ld = bpy.data.lights.new(name, "AREA")
        ld.energy = energy
        ld.size = size
        ld.color = color
        ld.specular_factor = spec
        lo = bpy.data.objects.new(name, ld)
        lo.location = loc
        lo.rotation_euler = tuple(math.radians(a) for a in rot_deg)
        link_obj(lo, col_rig)
        return lo

    add_area("Key", (3.2, -2.4, 2.8), (55, 0, 50), 300, 2.4, (1.0, 0.98, 0.95))
    add_area("Rim", (-3.0, 2.6, 2.2), (65, 0, -135), 250, 2.6, (0.88, 0.96, 1.0))
    add_area("Fill", (2.8, 2.6, 0.9), (80, 0, 140), 110, 3.0, (0.94, 0.98, 1.0), spec=0.0)

    cam_data = bpy.data.cameras.new("Cam")
    cam = bpy.data.objects.new("Cam", cam_data)
    link_obj(cam, col_rig)
    scene.camera = cam
    return cam

def main():
    clear_scene()
    col_katana = make_collection("Katana")
    col_saya = make_collection("Saya")
    col_rig = make_collection("Studio_Rig")

    # materials
    mat_blade = make_wind_blade_mat()
    mat_habaki = make_woven_gold_habaki_mat()
    mat_silver = make_forged_metal_mat("Hardware_Silver", (0.76, 0.80, 0.84), (0.96, 0.98, 1.0), metallic=0.92, rough_lo=0.18, rough_hi=0.32, noise_scale=55.0, bump_strength=0.025)
    mat_kanji = make_forged_metal_mat("Blade_Kanji_Silver", (0.58, 0.62, 0.65), (0.82, 0.86, 0.90), metallic=0.88, rough_lo=0.28, rough_hi=0.40, noise_scale=80.0, bump_strength=0.02)
    mat_gold_rivet = make_forged_metal_mat("Tsuba_Gold_Rivet", (0.78, 0.56, 0.16), (0.96, 0.78, 0.34), metallic=0.94, rough_lo=0.16, rough_hi=0.26, noise_scale=60.0, bump_strength=0.015)
    mat_tsuba_green = make_forged_metal_mat("Tsuba_ForestEmerald", (0.018, 0.11, 0.045), (0.05, 0.22, 0.10), metallic=0.22, rough_lo=0.32, rough_hi=0.44, noise_scale=45.0, bump_strength=0.02)
    mat_dark_green = make_forged_metal_mat("Hardware_ForestGreen", (0.022, 0.095, 0.055), (0.06, 0.18, 0.11), metallic=0.28, rough_lo=0.22, rough_hi=0.34, noise_scale=35.0, bump_strength=0.015)
    mat_socket = make_cloth_mat("Tsuba_Socket_Dark", (0.015, 0.018, 0.020), (0.008, 0.010, 0.012), rough=0.88, bump_strength=0.0)
    mat_core_black = make_cloth_mat("Samegawa_Black", (0.042, 0.045, 0.050), (0.015, 0.018, 0.022), rough=0.72, wave_scale=160.0, bump_strength=0.22)
    mat_white_wrap = make_cloth_mat("Tsuka_White_Cloth", (0.88, 0.89, 0.90), (0.68, 0.70, 0.72), rough=0.76, wave_scale=140.0, bump_strength=0.14)
    mat_green_ito = make_cloth_mat("Tsuka_Green_Ito", (0.045, 0.17, 0.12), (0.018, 0.08, 0.05), rough=0.74, wave_scale=120.0, bump_strength=0.16)
    mat_saya = make_saya_mat()

    # Build straight-first Katana parts
    blade_obj = build_blade_straight(col_katana, mat_blade)
    kanji_objs = build_blade_kanji_straight(col_katana, mat_kanji)
    habaki_obj = build_habaki_straight(col_katana, mat_habaki)
    seppa_f = build_seppa_straight("Seppa_Front", TSUBA_Z + TSUBA_H * 0.5 + SEPPA_H * 0.5, col_katana, mat_silver)
    seppa_b = build_seppa_straight("Seppa_Back", TSUBA_Z - TSUBA_H * 0.5 - SEPPA_H * 0.5, col_katana, mat_silver)
    tsuba_parts = build_pinwheel_tsuba(col_katana, mat_silver, mat_tsuba_green, mat_gold_rivet, mat_socket)
    tsuka_core = build_tsuka_core_straight(col_katana, mat_core_black)
    fuchi_kashira = build_fuchi_kashira_straight(col_katana, mat_dark_green)
    wraps = build_3zone_tsuka_wraps(col_katana, mat_white_wrap, mat_green_ito)

    katana_objs = [blade_obj, habaki_obj, seppa_f, seppa_b, tsuka_core] + kanji_objs + tsuba_parts + fuchi_kashira + wraps
    saya_objs = build_saya_straight(col_saya, mat_saya, mat_dark_green)
    saya_body = saya_objs[0]

    # Bend ALL parts along one shared world-space circular arc
    apply_shared_arc_sori(katana_objs + saya_objs, k_bend=0.019)

    # Bake 1K Roblox SurfaceAppearance PBR maps (ColorMap, RoughnessMap, MetalnessMap, NormalMap)
    # and rewire them directly onto Blade, Habaki, and Saya_Body
    print("Baking 1K PBR maps for Blade...", flush=True)
    bake_pbr_1k_and_rewire(blade_obj, "Blade", res=1024)
    print("Baking 1K PBR maps for Habaki...", flush=True)
    bake_pbr_1k_and_rewire(habaki_obj, "Habaki", res=1024)
    print("Generating crisp 1K painted PBR maps for Saya...", flush=True)
    build_saya_painted_1k_pbr(saya_body, res=1024)
    print("1K PBR baking complete", flush=True)

    # Offset Saya cleanly alongside katana
    for so in saya_objs:
        so.location.y = -0.58

    # Export GLB helper (sanitizes unbaked procedural links so ZERO meshes turn white in Roblox Studio)
    def export_glb(path, objs):
```

## Code Part 15 of 15

Functions: continued.

```python
        bpy.ops.object.select_all(action="DESELECT")
        for obj in objs:
            obj.select_set(True)
        bpy.ops.export_scene.gltf(
            filepath=path,
            export_format="GLB",
            use_selection=True,
            export_apply=True,
            export_yup=True,
        )

    def sanitize_procedural_mats_for_gltf():
        for mat in bpy.data.materials:
            if not mat.node_tree or "roblox_base_col" not in mat:
                continue
            nt = mat.node_tree
            nodes = nt.nodes
            links = nt.links
            # Skip materials already wired to baked TEX_IMAGE
            if any(n.type == "TEX_IMAGE" for n in nodes):
                continue
            bc = tuple(mat["roblox_base_col"])
            rg = float(mat["roblox_rough"])
            mt = float(mat["roblox_metal"])
            nodes.clear()
            out_n = nodes.new("ShaderNodeOutputMaterial")
            bsdf = nodes.new("ShaderNodeBsdfPrincipled")
            bsdf.inputs["Base Color"].default_value = (*bc, 1.0)
            bsdf.inputs["Roughness"].default_value = rg
            bsdf.inputs["Metallic"].default_value = mt
            links.new(bsdf.outputs["BSDF"], out_n.inputs["Surface"])

    # Set clean Solid-mode viewport colors for baked materials too
    mat_blade.diffuse_color = (0.08, 0.35, 0.14, 1.0)
    mat_habaki.diffuse_color = (0.78, 0.62, 0.24, 1.0)
    mat_saya.diffuse_color = (0.04, 0.04, 0.05, 1.0)

    # Save full procedural+baked .blend first (with Solid viewport colors intact)
    cam = setup_studio(col_rig)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)

    # Sanitize unbaked procedural materials so Roblox Import 3D gets 100% real colors + baked 1K SurfaceAppearance
    sanitize_procedural_mats_for_gltf()
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT_DIR, "katana_roblox_ready.blend"))

    # 1. Complete exports (Katana only + Katana with Saya)
    export_glb(os.path.join(OUT_DIR, "katana_complete.glb"), katana_objs)
    export_glb(os.path.join(OUT_DIR, "katana_with_saya_complete.glb"), katana_objs + saya_objs)

    # 2. Divided modular part exports (for kitbashing & reference)
    parts_dir = os.path.join(OUT_DIR, "parts")
    os.makedirs(parts_dir, exist_ok=True)
    export_glb(os.path.join(parts_dir, "Blade.glb"), [blade_obj] + kanji_objs)
    export_glb(os.path.join(parts_dir, "Habaki.glb"), [habaki_obj])
    export_glb(os.path.join(parts_dir, "Tsuba.glb"), [seppa_f, seppa_b] + tsuba_parts)
    export_glb(os.path.join(parts_dir, "Tsuka.glb"), [tsuka_core] + fuchi_kashira + wraps)
    export_glb(os.path.join(parts_dir, "Saya.glb"), saya_objs)
    print("Exported complete + 5 divided modular GLBs", flush=True)

if __name__ == "__main__":
    main()
```
