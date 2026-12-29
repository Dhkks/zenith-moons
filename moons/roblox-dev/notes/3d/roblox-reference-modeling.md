---
title: Roblox Reference Modeling reference
---

<!-- tldr:start -->
Method and Blender toolkit for modeling any detailed or unusual object (firearms, gadgets, machines, creatures, vehicles, furniture, relics) from images or a description: object brief, six-face anatomy sheet, construction choice per part, numeric silhouette and section checks, floating-part check, review sheet, and two worked examples. Needs only Blender (tested on 5.3); no extra Python packages.
<!-- tldr:end -->

## Method Loop and Failure Modes

An agent that models an unknown object fails in two steps. First it stacks boxes. Then, told to follow the outline, it extrudes the outline into a flat slab: right from the side, wrong from everywhere else. Both come from starting geometry before the object is understood, and from judging by eye alone.

Run this loop for every object that has no dedicated generator:

1. **Brief.** Write the object brief and the six-face anatomy sheet. No geometry yet.
2. **Choose.** Give every part one construction from the choice table.
3. **Build.** Write one script, parts in dependency order, every number either measured from the reference or marked inferred. Re-run the whole script after each change; never patch a live scene by hand.
4. **Measure.** Run `compare`, `sections` with `form_flags`, `contacts`, and `report`.
5. **Look.** Render `review_sheet` with one close-up per focal part, open the PNG, and compare it with the reference.
6. **List gaps.** Write at most five gaps as region, direction, amount: "guard tail ends 0.05 studs below the grip". Words such as "good", "accurate", or "close enough" are not findings.
7. **Fix the largest gap, then go back to step 3.** Order: camera or scale, silhouette, flat or boxy form, missing parts, part seating, materials, small detail.

Stop when all gates pass and a fresh look at the sheet yields no gap that shows at gameplay distance. Expect two to four passes. If one part fails three passes, its construction is wrong: pick another row of the table instead of tuning numbers.

The numbers and the eye catch different errors. In testing, `contacts` found parts that hovered by under 0.03 studs and that nobody would notice until close-up. The sheet found parts resting on top of their holder instead of inside it, which every number accepted. Never skip either one.

A stud-scale rule keeps numbers readable: `1 Blender unit = 1 stud`, front `-Y`, up `+Z`. One stud is about 0.28 m. Held objects read best 10-25% larger than life, with thin parts thickened to at least 0.03 studs. For weapons, keep `+Z` along the blade, `-Y` as the cutting edge, and `(0, 0, 0)` at the grip center. When a design sheet packs multiple views on one page, isolate each view with normalized `crop=(x0, y0, x1, y1)` before running `world_mask()` or `trace_contour()`.

## Object Brief and Anatomy Sheet

Write both in the project notes before any script. For an object you cannot describe from memory, search for "exploded view", "parts diagram", or "teardown" of the closest real object and name its parts.

**Brief**

- `OBJECT`: what it is, and which real objects it borrows from.
- `VIEWS`: each reference image, which axis it shows, and whether it is orthographic or perspective. Orthographic wins for sizes; perspective is only for look and depth order. When two images disagree, record which one wins.
- `SIZE`: length, height, thickness in studs, with the evidence (known real size, a hand, a door, an R15 avatar at about 5.2 studs).
- `RATIOS`: 8-15 measured ratios, such as grip width to total length.
- `SILHOUETTE`: the 3-5 features that identify it as a black shape at 128 px.
- `STYLE`: one choice per variable part (shape family, era, material, wear, ornament). Choosing here stops every object from converging on the same look.
- `MOVES`: parts that hinge, slide, or spin, with pivot and range.
- `INFERRED`: everything the images do not show. State it to the user when it matters.
- `BUDGET`: triangles, camera distance, textures or no textures.

**Six-face sheet.** One table per face: front, back, left, right, top, bottom.

| Part | Position (share of the face) | Size (studs) | Purpose and attachment | Detail | Must or optional |
| --- | --- | --- | --- | --- | --- |

- A part is a **must** when the object could not work or would not be recognised without it.
- **Pairs**: list what a part implies on another face. A side plate implies screws; a hinge implies a pin on both sides; a pipe has two ends; a lens has a housing; a strap has an anchor.
- **Attachment**: every part names what holds it and how deep it sits. "Sits on" is a warning sign: real parts are bedded, sleeved, screwed, or strapped.
- Empty faces are findings. A back face with one row is where a model looks unfinished.
- The sheet is the minimum. Add parts you discover while building.

Target 15-40 parts for a hero prop, 5-12 for a background prop.

## Construction Choice Per Part

Decide by the cross-section, not by the name of the part.

| The part is... | Use | Numbers that start well |
| --- | --- | --- |
| Round about one axis: barrel, knob, vase, wheel, lens | `lathe` with a stepped profile | 24 segments, 12-16 when small, 8 for an octagon |
| A bar whose width, height, or path changes: strap, horn, pipe, limb, hull, handle | `sweep` with stations | 4-12 stations, power 2 round, 3-4 boxy |
| A flat shape with real thickness: plate, gear, lever, blade blank | `plate` + `finish` bevel | bevel 10-20% of thickness |
| A hand-shaped solid with an irregular outline: stock, grip, saddle, shoe, guitar body, chair arm | `molded` | rounding 0.3-0.45 of local width, power 2.2-2.8 |
| Flesh, bone, root, rock, melted or grown shape | `blob` | blend 0.1-0.2, step 1/100 of the longest side |
| A shape repeated about a centre | one part + `radial` | build one, check one, then repeat |
| A thin skin between edges: wing, sail, cloth, leaf | grid between two resampled curves + Solidify | thickness 0.02-0.04 |
| A car, helmet, or shell with long clean reflections | sparse mirrored quad cage + Subdivision | see Vehicles Creatures and Architecture |
| Text, engraving under 0.03 studs, checkering, fabric, scales | texture, not geometry | |

**`molded`** replaces the flat slab. Its inputs are an outline and three fields over that outline: full width, rounding depth, and section power. Each can be a number or a function `(u, v) -> array`.

- Trace the outline with 15-25 control points and pass it through `resample`.
- Vary `width` along the part. A grip swells at the palm and narrows at the neck; a constant width is the slab again.
- Keep `rounding` below half the local height of the outline, or a crease appears along its middle.
- `recess` cuts grooves, pockets, and panel lines without booleans. A groove must span at least four grid steps; finer patterns turn to noise and leave bad edges, so paint them.
- `step` near 1/200 of the length gives a clean surface before decimation.

**`sweep`** rows are `(x, y, z, half_a, half_b, power, twist)`. `side` is the direction of `half_a`; make it perpendicular to the path. Add a station wherever the section changes, and set `steps` 3-6 to smooth between them.

**`blob`** takes chains of `(x, y, z, radius)`. Build the big masses first, then add short chains for brow, cheek, knuckle, and heel; `carve` cuts mouth, nostril, and eye socket. Chains with `x > 0` are mirrored. Hard growths (horns, claws, teeth, spines) stay separate `sweep` or `plate` parts, sunk into the body.

**Booleans** remain right for a clean hole in a hard part. Cut before the bevel, use the exact solver, cut the whole opening, and build what sits inside as its own part.

## Detail Tiers and Finish

Finish one tier over the whole object before starting the next.

1. **Silhouette.** All must-parts at correct size and place. Black shape recognisable at 128 px.
2. **Form breaks.** Steps, collars, lips, flanges, tapers, recesses, overlaps, and rims. This tier separates a crafted object from a toy. Give each large surface at least one break, and each joint a visible collar, plate, or shadow gap.
3. **Story detail.** Screws, pins, stitches, wraps, chips, engraving. Cluster it at joints and focal points; leave 60-70% of the surface quiet.

Rules that hold on Roblox:

- **Seat parts.** Sink a part 10-30% of its thickness into its holder. Keep visible faces apart by at least 0.01 studs so they do not flicker.
- **Bevel every hard part.** Edges without a bevel catch no light. Use `finish(obj, 0.004-0.012)` for held props and `0.02-0.06` for furniture. Bevel width stays under half the thinnest side.
- **Vary segment counts by size on screen.** A 0.05-stud screw needs 8-12 segments, a 1-stud wheel 32.
- **Thin parts need thickness.** Below 0.03 studs a part shimmers or vanishes at 30 studs of camera distance.
- **Split by material and budget.** Join parts with the same material into one mesh, keep each mesh under 20,000 triangles, and keep moving parts separate with the origin on the hinge or axle.
- **Remove what nobody sees**, such as the inside of a closed housing, but model the first 0.1 studs of every visible hole and paint the rest dark.
- **Colour zones first.** Two or three main materials plus one accent. Neighbouring materials differ in lightness by at least 15%.
- **Lower detail levels.** Collapse decimation shreds thin parts; for the far version, delete tier 3 and re-run `lathe` and `sweep` with fewer segments.

Budgets that worked: held hero prop 8,000-18,000 triangles, boss creature 20,000-40,000 over several meshes, background prop 300-1,500.

## Measure Compare and Critique

**Window.** `(u0, v0, u1, v1)` in studs, the rectangle the picture covers. `view` is `"front"` (X, Z), `"side"` (Y, Z), or `"top"` (X, Y). In the side view, Y grows to the right and the front of the object points left; use `flip=True` for a picture that faces the other way.

- `world_mask(path, window, studs_per_px=None, origin_px=None, crop=None, flip=False)` turns a reference picture into a mask without stretching X and Y independently. Pass `crop=(x0, y0, x1, y1)` (normalized `[0, 1]`, top-left origin) for multi-view sheets, and pass `studs_per_px` plus `origin_px` to lock exact world alignment. Otherwise it fits the foreground bbox uniformly inside `window`. Check the mask once by eye; parts matching the background colour drop out.
- `trace_contour(mask, window, simplify=0.008, min_area=20)` extracts outer and interior-hole 2D contours in world units with pure numpy, ready for `plate()` or `molded()`.
- `mesh_mask(objs, view, window)` draws the real mesh, modifiers included, without rendering.
- `compare(ref, got, window)` returns overlap from 0 to 1, the worst outer edges with exact moves in studs, and interior cutout/hole mismatches. Apply those moves to the control points.
- `overlay_sheet(ref_mask, got_mask, path)` writes a 3-panel PNG (`Ref | Mesh | Overlay`: green=match, red=missing in mesh, blue=extra in mesh).
- `compare_look(ref_path, render_path, crop=None)` checks mean luma, HSV saturation, and saturation-weighted hue shift against the reference image.
- `sections([obj], axis)` returns rows of `(position, size 1, size 2, fill)`. Fill is 1.00 for a rectangle, 0.79 for an ellipse, 0.50 for a diamond.
- `form_flags(rows)` names slabs and boxes.
- `contacts(objs)` names each part that is not connected to the main body, and the move that closes the gap.
- `report(obj)` gives triangles, bad edges, volume, and size.

| Gate | Blockout | Final |
| --- | --- | --- |
| Main sizes against the brief | 5% | 2% |
| Silhouette overlap, each orthographic view | 0.85 | 0.93 |
| `form_flags` on hand-shaped parts | - | empty |
| `contacts` | - | empty, or the gap is intended |
| Bad edges and loose vertices | - | 0 |
| Triangles per mesh | - | under 20,000 |

Reading the results:

- High overlap with a poor look means missing inner detail, wrong depth, or bad seating. Overlap knows nothing about those.
- A thin part barely moves the overlap. Check guards, straps, and antennae through the edge list and a close-up.
- Never raise one view by breaking another: re-run every view after each change.
- Perspective pictures cap the overlap at about 0.9. Record the cap and move on to the close-ups.
- Without any reference picture, trace your own outline from the brief first. The check then protects the plan from drift, but it does not prove likeness; say so.
- Bad edges on a `molded` or `blob` part mean a groove or gap narrower than the grid. Widen it, or lower `step`.

**Fresh look.** Judge the sheet as if someone else made it. For each tile ask: what part would a specialist say is missing, what floats, what is one flat surface, what is the same size as its neighbour and should not be. Then look at one close-up per focal part. A model that passed all numbers and was never viewed is not finished.

## Vehicles Creatures and Architecture

**Vehicles and shells**
- Fix the size box, wheel centres, and wheel size before any shape. Typical studs: car 16 x 6.5 x 5, wheel 2.4 across, truck 22 x 8 x 9. Match the seat to an R15 avatar.
- Use one mirrored, all-quad cage. Start hood and roof halves with 6-8 faces. Let edge loops follow the design lines, and keep neighbouring edges within 1.5:1 in length.
- Put poles on flat or hidden areas. Give a round opening at least 8 cage edges, better 12.
- Apply the subdivision, then cut doors, lights, and grilles on the dense shell. Never cut the cage.
- Keep panel gaps equal, about 0.02-0.03 studs, with a dark face behind.
- Check the surface with a reflective MatCap: stripes must flow without kinks. Plain shading hides dents.
- Wheels, doors, and steering wheel are separate, with the origin on the axle or hinge.

**Creatures**
- Place joints first: shoulder, elbow, wrist, hip, knee, ankle. Four-legged animals walk on toes, so the hind leg bends forward at the knee and backward at the raised ankle.
- Vary limb radius: thick at the muscle, thin just above the joint, wider at the joint.
- Wings: an arm chain, 3-5 fingers from the wrist, and a skin that sags between fingers. Wingspan 2-2.5 times the body length.
- The head carries the character. Spend a third of the detail there: brow ridge, sunken eyes, jaw line, nostrils, teeth in two sizes.
- For animation, model in a relaxed pose with limbs clear of the body, and keep hard growths as rigid parts on one bone.

**Characters and costume**
- Build the body, then clothes as separate thick layers from the inside out. Armour plates overlap like tiles, with visible edge thickness.
- Proportion sets the style: 7.5-8 heads tall for realistic, 3-6 for stylised.

**Architecture and furniture**
- Studs at Roblox scale: door 4.5 x 8, storey 12-14, step 1 high by 1.5 deep, seat height 2, table 3.2, railing 3.8, wall 1.
- Show how it stands up: posts, beams, lintels, footings. Openings have frames with depth, roofs overhang, walls meet the ground on a plinth.

## Scenes and Kits From a Reference

Use this for a room, street, or landmark picture. Placement and streaming follow the world-building skills; this part covers matching the look.

1. **Read the picture in words.** Silhouette of the space, proportions, camera height and field of view, light direction and colour, 5-8 palette colours, materials, the 3 unique features, mood.
2. **Match the camera first.** Place a camera with the same height, tilt, and field of view, and block the space with plain boxes until the horizon, the main edges, and the vanishing lines agree. Every later comparison uses this camera.
3. **Split into a kit.** Corners 2-4, straight lengths 2-3, fills 3-5, doors and windows 2-4, trims shared by all, and one hero piece per view. Pivot on the grid corner.
4. **Test the kit** in a 2 x 2 assembly for gaps, flicker, and visible repetition before making more pieces.
5. **Compose.** One hero per view, lines that lead to it, dark-middle-light grouping, foreground frame, middle play space, background silhouette. Leave quiet areas.
6. **Break the surfaces.** Walls need ribs, recesses, stepped forms, and a base and top trim before they need props.
7. **Dress with causes.** Each prop group answers who used it and what happened. Rotate, scale, and swap within the group; 200 equal copies look like a mistake.
8. **Light last**, then compare again from the matched camera.

Judge gaps in this order: camera, silhouette, flat or boxy surfaces, materials too uniform, light, missing hero features, small detail. Keep walk paths at least 5 studs wide and prove them with an R15 avatar.

## Toolkit How to Load

Join Toolkit Parts 1, 1b, 2, 3, 3b, 4, 5, and 6, in order, into one file `refkit.py` next to the build script. They need only Blender and its bundled numpy.

- **Headless:** `blender -b --factory-startup -P build.py`, where `build.py` starts with `exec(compile(open(kit_path).read(), kit_path, "exec"), globals())`. Pass absolute paths.
- **Blender MCP:** run the same `exec` line first, then the build code. Names stay available inside one call only, so load the kit in each call.
- Save the `.blend` and the sheet in the project's art folder.
- `emit` replaces an object of the same name, so a script can run again without duplicates. Give each part a unique name.
- Call `bpy.context.view_layer.update()` before measuring.
- `review_sheet(objs, folder, closeups=[((x, y, z), yaw, pitch, width)], engine="BLENDER_WORKBENCH", color_type="MATERIAL")` writes `sheet.png`: front, side, top, two three-quarter views, one low view, then the close-ups. Yaw 0 looks at the front, 90 at the `+X` side. Use `engine="CYCLES"` on headless hosts without a GPU; `overlay_sheet` and `compare_look` run with numpy only.

A `blob` with a 200-cell longest side takes about 5 seconds; the other builders take well under one.

## Toolkit Part 1 Forms

```python
import bpy, bmesh, math
import numpy as np
from mathutils import Vector, Matrix

def emit(name, verts, faces):
    old = bpy.data.objects.get(name)
    if old:
        bpy.data.objects.remove(old, do_unlink=True)
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([tuple(map(float, v)) for v in verts], [], [tuple(map(int, f)) for f in faces])
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj

def resample(rows, steps):
    rows = np.asarray(rows, float)
    if steps < 2 or len(rows) < 3:
        return rows
    ext = np.vstack([2 * rows[0] - rows[1], rows, 2 * rows[-1] - rows[-2]])
    out = []
    for i in range(1, len(ext) - 2):
        a, b, c, d = ext[i - 1:i + 3]
        for t in np.linspace(0, 1, steps, endpoint=False):
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    out.append(rows[-1])
    return np.array(out)

def sweep(name, stations, segs=16, steps=1, side=(1, 0, 0), caps=True):
    rows = resample(stations, steps)
    path, half_a, half_b = rows[:, :3], np.maximum(rows[:, 3], 1e-4), np.maximum(rows[:, 4], 1e-4)
    power = rows[:, 5] if rows.shape[1] > 5 else np.full(len(rows), 2.0)
    twist = np.radians(rows[:, 6]) if rows.shape[1] > 6 else np.zeros(len(rows))
    tangent = np.gradient(path, axis=0)
    tangent /= np.linalg.norm(tangent, axis=1)[:, None]
    ref = np.array(side, float)
    ring = np.linspace(0, 2 * math.pi, segs, endpoint=False) + math.pi / segs
    verts, faces = [], []
    for i in range(len(rows)):
        ref = ref - tangent[i] * ref.dot(tangent[i])
        ref /= np.linalg.norm(ref)
        up = np.cross(tangent[i], ref)
        c, s = np.cos(ring), np.sin(ring)
        x = np.sign(c) * np.abs(c) ** (2 / power[i]) * half_a[i]
        y = np.sign(s) * np.abs(s) ** (2 / power[i]) * half_b[i]
        ct, st = math.cos(twist[i]), math.sin(twist[i])
        verts.extend(path[i] + ref * (px * ct - py * st) + up * (px * st + py * ct) for px, py in zip(x, y))
    for i in range(len(rows) - 1):
        for k in range(segs):
            n = (k + 1) % segs
            faces.append((i * segs + k, i * segs + n, (i + 1) * segs + n, (i + 1) * segs + k))
    if caps:
        faces.append(tuple(range(segs))[::-1])
        faces.append(tuple(range((len(rows) - 1) * segs, len(rows) * segs)))
    return emit(name, verts, faces)

def lathe(name, profile, segs=24, origin=(0, 0, 0), axis=(0, 0, 1)):
    turn = Vector((0, 0, 1)).rotation_difference(Vector(axis)).to_matrix()
    verts, faces, n = [], [], len(profile)
    for k in range(segs):
        a = 2 * math.pi * k / segs
        verts.extend(Vector(origin) + turn @ Vector((r * math.cos(a), r * math.sin(a), h)) for r, h in profile)
    for k in range(segs):
        m = (k + 1) % segs
        faces.extend((k * n + i, m * n + i, m * n + i + 1, k * n + i + 1) for i in range(n - 1))
    if profile[0][0] > 1e-5:
        faces.append(tuple(k * n for k in range(segs)))
    if profile[-1][0] > 1e-5:
        faces.append(tuple(k * n + n - 1 for k in range(segs)))
    obj = emit(name, verts, faces)
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-5)
    bm.to_mesh(obj.data)
    bm.free()
    return obj

PLANES = {"XZ": (0, 2, 1), "YZ": (1, 2, 0), "XY": (0, 1, 2)}

def lift(u, v, t, plane):
    iu, iv, it = PLANES[plane]
    out = np.zeros((len(u), 3))
    out[:, iu], out[:, iv], out[:, it] = u, v, t
    return out

```

## Toolkit Part 1b Plate and Finish

```python
def plate(name, outline, thickness, plane="YZ", center=0.0):
    loops = outline if isinstance(outline[0][0], (list, tuple, np.ndarray)) else [outline]
    cu = bpy.data.curves.new(name + "_cu", "CURVE")
    cu.dimensions, cu.fill_mode, cu.extrude = "2D", "BOTH", thickness * 0.5
    for loop in loops:
        sp = cu.splines.new("POLY")
        pts = np.asarray(loop, float)
        sp.points.add(len(pts) - 1)
        for p, (u, v) in zip(sp.points, pts):
            p.co = (float(u), float(v), 0.0, 1.0)
        sp.use_cyclic_u = True
    tmp = bpy.data.objects.new(name + "_cu", cu)
    bpy.context.scene.collection.objects.link(tmp)
    bpy.context.view_layer.update()
    ev = tmp.evaluated_get(bpy.context.evaluated_depsgraph_get())
    tm = ev.to_mesh()
    bm = bmesh.new()
    bm.from_mesh(tm)
    ev.to_mesh_clear()
    bpy.data.objects.remove(tmp, do_unlink=True)
    bpy.data.curves.remove(cu)
    ngons = [f for f in bm.faces if len(f.verts) > 4]
    if ngons:
        bmesh.ops.triangulate(bm, faces=ngons, quad_method="BEAUTY", ngon_method="EAR_CLIP")
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    iu, iv, it = PLANES[plane]
    co = np.array([tuple(v.co) for v in bm.verts], float)
    w = np.zeros_like(co)
    w[:, iu], w[:, iv], w[:, it] = co[:, 0], co[:, 1], co[:, 2] + center
    faces = [tuple(v.index for v in f.verts) for f in bm.faces]
    bm.free()
    return emit(name, w, faces)

def radial(obj, count, origin=(0, 0, 0), axis="Z"):
    out = [obj]
    for k in range(1, count):
        dup = obj.copy()
        dup.data = obj.data.copy()
        spin = Matrix.Translation(origin) @ Matrix.Rotation(2 * math.pi * k / count, 4, axis) @ Matrix.Translation(-Vector(origin))
        dup.data.transform(spin)
        bpy.context.scene.collection.objects.link(dup)
        out.append(dup)
    return out

def finish(obj, bevel=0.0, segments=2, angle=35):
    for poly in obj.data.polygons:
        poly.use_smooth = True
    if bevel > 0:
        mod = obj.modifiers.new("Bevel", "BEVEL")
        mod.width, mod.segments, mod.limit_method, mod.angle_limit = bevel, segments, "ANGLE", math.radians(angle)
        mod.use_clamp_overlap = True
    else:
        obj.data.set_sharp_from_angle(angle=math.radians(angle))
    mod = obj.modifiers.new("Weighted", "WEIGHTED_NORMAL")
    mod.keep_sharp = True
    if bevel > 0:
        tri = obj.modifiers.new("Tri", "TRIANGULATE")
        tri.min_vertices, tri.keep_custom_normals = 5, True
    return obj

def finalize(obj, color=None, roughness=0.4, metallic=0.0):
    bpy.context.view_layer.update()
    if obj.modifiers:
        ev = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
        nm, old = bpy.data.meshes.new_from_object(ev), obj.data
        obj.data = nm
        obj.modifiers.clear()
        if old.users == 0:
            bpy.data.meshes.remove(old)
    if obj.modifiers or not obj.data.has_custom_normals:
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        ngons = [f for f in bm.faces if len(f.verts) > 4]
        if ngons:
            bmesh.ops.triangulate(bm, faces=ngons, quad_method="BEAUTY", ngon_method="EAR_CLIP")
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(obj.data)
        bm.free()
    if color is not None:
        rgb = tuple(float(c) for c in color[:3])
        obj.color = (*rgb, 1.0)
        mat = bpy.data.materials.new(obj.name + "_mat")
        if bpy.app.version < (5, 0, 0):
            mat.use_nodes = True
        bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        bsdf.inputs["Base Color"].default_value = (*(c ** 2.2 for c in rgb), 1.0)
        bsdf.inputs["Roughness"].default_value = float(roughness)
        bsdf.inputs["Metallic"].default_value = float(metallic)
        obj.data.materials.clear()
        obj.data.materials.append(mat)
    return obj
```

## Toolkit Part 2 Molded Solids

```python
def signed_distance(outline, gu, gv):
    pts = np.asarray(outline, float)
    dist, inside = np.full(gu.shape, 1e9), np.zeros(gu.shape, bool)
    for a, b in zip(pts, np.roll(pts, -1, axis=0)):
        e = b - a
        if e.dot(e) < 1e-12:
            continue
        t = np.clip(((gu - a[0]) * e[0] + (gv - a[1]) * e[1]) / e.dot(e), 0, 1)
        dist = np.minimum(dist, np.hypot(gu - a[0] - t * e[0], gv - a[1] - t * e[1]))
        if a[1] != b[1]:
            inside ^= ((a[1] > gv) != (b[1] > gv)) & (gu < e[0] * (gv - a[1]) / e[1] + a[0])
    return np.where(inside, dist, -dist)

def blur(field, cells):
    if cells < 0.3:
        return field
    k = np.arange(-int(3 * cells) - 1, int(3 * cells) + 2)
    w = np.exp(-0.5 * (k / cells) ** 2)
    w /= w.sum()
    for axis in (0, 1):
        pad = [(0, 0), (0, 0)]
        pad[axis] = (len(k) // 2, len(k) // 2)
        field = np.apply_along_axis(lambda m: np.convolve(m, w, "valid"), axis, np.pad(field, pad, mode="edge"))
    return field

def settle(f):
    f = f.copy()
    for _ in range(8):
        before = (f < 0).sum()
        for b, c in ((0, 1), (1, 2), (0, 2)):
            s = np.moveaxis(f, (b, c), (0, 1))
            q = [[s[i:s.shape[0] - 1 + i, j:s.shape[1] - 1 + j] for j in (0, 1)] for i in (0, 1)]
            for i in (0, 1):
                bad = (q[0][i] < 0) & (q[1][1 - i] < 0) & (q[0][1 - i] >= 0) & (q[1][i] >= 0)
                for gap in (q[0][1 - i], q[1][i]):
                    gap[bad] = -np.abs(gap[bad]) - 1e-9
        if (f < 0).sum() == before:
            break
    return f

def surface_nets(f, low, step):
    f = settle(f)
    solid = f < 0
    n = np.array(f.shape) - 1
    total, count = np.zeros((*n, 3)), np.zeros(tuple(n))
    corner = lambda a, o: a[o[0]:o[0] + n[0], o[1]:o[1] + n[1], o[2]:o[2] + n[2]]
    for axis in range(3):
        for i in (0, 1):
            for j in (0, 1):
                o = np.insert(np.array([i, j]), axis, 0)
                p = o.copy()
                p[axis] = 1
                fa, fb = corner(f, o), corner(f, p)
                hit = (fa < 0) != (fb < 0)
                t = np.where(hit, fa / np.where(hit, fa - fb, 1), 0)
                for c in range(3):
                    total[..., c] += hit * (t if c == axis else o[c])
                count += hit
    live = count > 0
    index = np.full(tuple(n), -1)
    index[live] = np.arange(live.sum())
    cells = np.argwhere(live)
    verts = np.asarray(low) + (cells + total[live] / count[live][:, None]) * np.asarray(step)
    faces = []
    for axis in range(3):
        b, c = (axis + 1) % 3, (axis + 2) % 3
        head = [slice(None)] * 3
        tail = [slice(None)] * 3
        head[axis], tail[axis] = slice(0, -1), slice(1, None)
        edges = np.argwhere(solid[tuple(head)] != solid[tuple(tail)])
        edges = edges[(edges[:, b] > 0) & (edges[:, c] > 0) & (edges[:, b] < n[b]) & (edges[:, c] < n[c])]
        ring = []
        for db, dc in ((1, 1), (0, 1), (0, 0), (1, 0)):
            q = edges.copy()
            q[:, b] -= db
            q[:, c] -= dc
            ring.append(index[q[:, 0], q[:, 1], q[:, 2]])
        quad = np.stack(ring, 1)
        flip = ~solid[tuple(edges.T)]
        quad[flip] = quad[flip][:, ::-1]
        faces.append(quad)
    return verts, np.vstack(faces)

def molded(name, outline, width, rounding, power=2.4, recess=None, plane="YZ", center=0.0, step=0.02, soften=0.05, tris=4000):
    pts = np.asarray(outline, float)
    lo, hi = pts.min(0) - 3 * step, pts.max(0) + 3 * step
    u, v = np.arange(lo[0], hi[0] + step, step), np.arange(lo[1], hi[1] + step, step)
    gu, gv = np.meshgrid(u, v, indexing="ij")
    pick = lambda x: blur(np.broadcast_to(np.asarray(x(gu, gv) if callable(x) else x, float), gu.shape), soften / step)
    w, r, p = pick(width), pick(rounding), pick(power)
    d = blur(signed_distance(pts, gu, gv), 0.8)
    half = w / 2 - (blur(np.asarray(recess(gu, gv), float), 0.6) if recess else 0)
    half = np.maximum(half, step)
    t = np.arange(-half.max() - 3 * step, half.max() + 4 * step, step)
    edge = np.maximum(r - d, 0) / r
    f = (np.abs(t)[None, None, :] / half[..., None]) ** p[..., None] + (edge ** p)[..., None] - 1
    verts, faces = surface_nets(np.clip(f, -4, 4), (lo[0], lo[1], t[0]), (step,) * 3)
    obj = emit(name, lift(verts[:, 0], verts[:, 1], verts[:, 2] + center, plane), faces)
    mod = obj.modifiers.new("Budget", "DECIMATE")
    mod.ratio = min(1.0, tris / (2 * len(faces)))
    mod.use_symmetry, mod.symmetry_axis = True, "XYZ"[PLANES[plane][2]]
    return obj
```

## Toolkit Part 3 Silhouette

```python
VIEWS = {"front": (0, 2), "side": (1, 2), "top": (0, 1)}

def triangles(objs):
    deps, out = bpy.context.evaluated_depsgraph_get(), []
    for obj in objs:
        ev = obj.evaluated_get(deps)
        mesh = ev.to_mesh()
        mesh.calc_loop_triangles()
        co = np.empty(len(mesh.vertices) * 3)
        mesh.vertices.foreach_get("co", co)
        world = np.array(obj.matrix_world)
        co = co.reshape(-1, 3) @ world[:3, :3].T + world[:3, 3]
        idx = np.empty(len(mesh.loop_triangles) * 3, int)
        mesh.loop_triangles.foreach_get("vertices", idx)
        out.append(co[idx.reshape(-1, 3)])
        ev.to_mesh_clear()
    return np.vstack(out)

def grid(window, px):
    u0, v0, u1, v1 = window
    s = (u1 - u0) / px
    rows = max(1, round((v1 - v0) / s))
    return s, np.zeros((rows, px), bool)

def mesh_mask(objs, view, window, px=512):
    s, mask = grid(window, px)
    iu, iv = VIEWS[view]
    tri = triangles(objs)
    tri = np.stack([(tri[..., iu] - window[0]) / s - 0.5, (tri[..., iv] - window[1]) / s - 0.5], -1)
    for a, b, c in tri:
        lo = np.maximum(np.ceil(np.minimum(np.minimum(a, b), c) - 1e-6), 0).astype(int)
        hi = np.minimum(np.floor(np.maximum(np.maximum(a, b), c) + 1e-6), (mask.shape[1] - 1, mask.shape[0] - 1)).astype(int)
        area = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        if hi[0] < lo[0] or hi[1] < lo[1] or abs(area) < 1e-9:
            continue
        x, y = np.meshgrid(np.arange(lo[0], hi[0] + 1), np.arange(lo[1], hi[1] + 1))
        side = lambda p, q: ((q[0] - p[0]) * (y - p[1]) - (q[1] - p[1]) * (x - p[0])) * np.sign(area) >= -1e-6
        mask[lo[1]:hi[1] + 1, lo[0]:hi[0] + 1] |= side(a, b) & side(b, c) & side(c, a)
    return mask

def outline_mask(outline, window, px=512):
    s, mask = grid(window, px)
    x, y = np.meshgrid(window[0] + (np.arange(px) + 0.5) * s, window[1] + (np.arange(mask.shape[0]) + 0.5) * s)
    return signed_distance(outline, x, y) > 0

def _load_rgba(path, crop=None):
    img = bpy.data.images.load(path, check_existing=True)
    w, h = img.size
    a = np.empty(w * h * 4, np.float32)
    img.pixels.foreach_get(a)
    a = a.reshape(h, w, 4)
    if img.users == 0:
        bpy.data.images.remove(img)
    if crop:
        x0, y0, x1, y1 = crop
        a = a[max(0, int((1 - y1) * h)):min(h, int((1 - y0) * h)), max(0, int(x0 * w)):min(w, int(x1 * w))]
    return a

def _fg_mask(rgba, tol=None):
    if (rgba[..., 3] <= 0.5).any():
        return rgba[..., 3] > 0.5
    bd = np.vstack([rgba[0], rgba[-1], rgba[:, 0], rgba[:, -1]])[:, :3]
    bg = np.median(bd, axis=0)
    nz = float(np.percentile(np.abs(bd - bg).max(-1), 75))
    thr = tol if tol is not None else min(0.25, max(0.03, 2 * nz))
    return np.abs(rgba[..., :3] - bg).max(-1) > thr

def world_mask(path, window, studs_per_px=None, origin_px=None, px=512, crop=None, flip=False, tolerance=None):
    solid = _fg_mask(_load_rgba(path, crop), tolerance)
    if flip:
        solid = solid[:, ::-1]
    sh, sw = solid.shape
    s, mask = grid(window, px)
    mh, mw = mask.shape
    u = window[0] + (np.arange(mw) + 0.5) * s
    v = window[1] + (np.arange(mh) + 0.5) * s
    if studs_per_px:
        ox, oy = origin_px if origin_px else (sw * 0.5, sh * 0.5)
        xi = np.floor(ox + u / studs_per_px).astype(int)
        yi = np.floor(oy + v / studs_per_px).astype(int)
    else:
        rs, cs = np.flatnonzero(solid.any(1)), np.flatnonzero(solid.any(0))
        if not len(rs):
            return mask
        r0, r1, c0, c1 = rs[0], rs[-1] + 1, cs[0], cs[-1] + 1
        k = max((c1 - c0) / (window[2] - window[0]), (r1 - r0) / (window[3] - window[1]))
        cx, cy = 0.5 * (c0 + c1), 0.5 * (r0 + r1)
        wx, wy = 0.5 * (window[0] + window[2]), 0.5 * (window[1] + window[3])
        xi = np.floor(cx + (u - wx) * k).astype(int)
        yi = np.floor(cy + (v - wy) * k).astype(int)
    okx, oky = (xi >= 0) & (xi < sw), (yi >= 0) & (yi < sh)
    out = np.zeros((mh, mw), bool)
    out[np.ix_(oky, okx)] = solid[np.ix_(yi[oky], xi[okx])]
    return out

```

## Toolkit Part 3b Contour and Compare

```python
def _dp(pts, tol):
    if len(pts) < 3:
        return pts
    a, b = pts[0], pts[-1]
    d = b - a
    n = np.linalg.norm(d)
    dist = np.abs(d[0] * (a[1] - pts[1:-1, 1]) - (a[0] - pts[1:-1, 0]) * d[1]) / n if n > 1e-9 else np.linalg.norm(pts[1:-1] - a, axis=1)
    i = int(np.argmax(dist)) + 1
    if dist[i - 1] > tol:
        return np.vstack([_dp(pts[:i + 1], tol)[:-1], _dp(pts[i:], tol)])
    return np.vstack([a, b])

def trace_contour(mask, window, simplify=0.008, min_area=20):
    h, w = mask.shape
    pad = np.pad(mask, 1)
    adj = {}
    def add(p, q):
        adj.setdefault(p, []).append(q)
    for y, x in zip(*np.nonzero(pad[1:-1, 1:-1] & ~pad[:-2, 1:-1])):
        add((x, y), (x + 1, y))
    for y, x in zip(*np.nonzero(pad[1:-1, 1:-1] & ~pad[1:-1, 2:])):
        add((x + 1, y), (x + 1, y + 1))
    for y, x in zip(*np.nonzero(pad[1:-1, 1:-1] & ~pad[2:, 1:-1])):
        add((x + 1, y + 1), (x, y + 1))
    for y, x in zip(*np.nonzero(pad[1:-1, 1:-1] & ~pad[1:-1, :-2])):
        add((x, y + 1), (x, y))
    loops, s = [], (window[2] - window[0]) / w
    while adj:
        start = next(iter(adj))
        cur, pts = start, [start]
        while True:
            nxts = adj.get(cur)
            if not nxts:
                break
            nxt = nxts.pop()
            if not nxts:
                del adj[cur]
            if nxt == start:
                break
            pts.append(nxt)
            cur = nxt
        if len(pts) < 4:
            continue
        p = np.asarray(pts, float)
        area = 0.5 * float(np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1]))
        if abs(area) < min_area:
            continue
        uv = np.column_stack([window[0] + p[:, 0] * s, window[1] + p[:, 1] * s])
        mid = len(uv) // 2
        simp = np.vstack([_dp(uv[:mid + 1], simplify)[:-1], _dp(np.vstack([uv[mid:], uv[:1]]), simplify)[:-1]])
        if len(simp) >= 3:
            loops.append((abs(area), simp))
    loops.sort(key=lambda t: -t[0])
    return [lp for _, lp in loops]

def compare(ref, got, window, bands=16, worst=6):
    iou = (ref & got).sum() / max(1, (ref | got).sum())
    s = (window[2] - window[0]) / ref.shape[1]
    rows = []
    for axis, label in ((1, "u"), (0, "v")):
        a, b = (ref.T, got.T) if axis else (ref, got)
        base, other = (window[0], window[1]) if axis else (window[1], window[0])
        for k in np.linspace(0, len(a) - 1, bands).astype(int):
            ra, rb = np.flatnonzero(a[k]), np.flatnonzero(b[k])
            if len(ra) and len(rb):
                for end, i in (("low", 0), ("high", -1)):
                    rows.append((abs(rb[i] - ra[i]) * s, f"{label}={base + k * s:+.2f} {end} edge: move {(ra[i] - rb[i]) * s:+.3f} (to {other + ra[i] * s:+.2f})"))
                ga = float((~a[k, ra[0]:ra[-1] + 1]).sum() * s)
                gb = float((~b[k, rb[0]:rb[-1] + 1]).sum() * s)
                if abs(ga - gb) > 0.02:
                    rows.append((abs(ga - gb), f"{label}={base + k * s:+.2f} interior cutout mismatch: ref_gap={ga:.3f} vs mesh_gap={gb:.3f}"))
            elif len(ra) or len(rb):
                rows.append((max(len(ra), len(rb)) * s, f"{label}={base + k * s:+.2f}: {'missing in mesh' if len(ra) else 'extra in mesh'}"))
    rows.sort(key=lambda r: -r[0])
    return round(float(iou), 4), [text for _, text in rows[:worst]]
```

## Toolkit Part 4 Sections and Contacts

```python
def sections(objs, axis, count=12):
    tri = triangles(objs)
    o1, o2 = [i for i in range(3) if i != axis]
    low, high = tri[..., axis].min(), tri[..., axis].max()
    out = []
    for h in low + (high - low) * (np.arange(count) + 0.5) / count + 1e-6:
        above = tri[..., axis] > h
        cut, up = tri[above.any(1) & ~above.all(1)], above[above.any(1) & ~above.all(1)]
        ends = [[], []]
        for i in range(3):
            j = (i + 1) % 3
            t = (h - cut[:, i, axis]) / np.where(cut[:, j, axis] == cut[:, i, axis], 1, cut[:, j, axis] - cut[:, i, axis])
            p = cut[:, i] + (cut[:, j] - cut[:, i]) * t[:, None]
            for slot, hit in ((0, up[:, i] & ~up[:, j]), (1, ~up[:, i] & up[:, j])):
                ends[slot].append(np.where(hit[:, None], p, 0))
        a, b = (sum(e)[:, [o1, o2]] for e in ends)
        both = np.vstack([a, b])
        size = np.ptp(both, axis=0)
        area = abs((a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]).sum()) / 2
        out.append((round(float(h), 3), round(float(size[0]), 3), round(float(size[1]), 3), round(float(area / max(1e-9, size[0] * size[1])), 2)))
    return out

def form_flags(rows):
    a, b, fill = (np.array([r[i] for r in rows]) for i in (1, 2, 3))
    flags = [f"slab: size {n} varies only {np.std(x) / np.mean(x):.0%}" for n, x in (("1", a), ("2", b)) if np.std(x) / np.mean(x) < 0.05]
    if (fill > 0.93).mean() > 0.6:
        flags.append("box: most sections fill their bounding rectangle")
    return flags

def report(obj):
    ev = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    bm = bmesh.new()
    bm.from_mesh(ev.to_mesh())
    out = {"name": obj.name, "tris": sum(len(f.verts) - 2 for f in bm.faces),
           "open_or_bad_edges": sum(not e.is_manifold for e in bm.edges),
           "loose_verts": sum(not v.link_faces for v in bm.verts),
           "volume": round(bm.calc_volume(signed=True), 4), "size": [round(x, 3) for x in ev.dimensions]}
    bm.free()
    ev.to_mesh_clear()
    return out

from mathutils.bvhtree import BVHTree

def contacts(objs, reach=0.25):
    soups = [triangles([o]) for o in objs]
    trees = [BVHTree.FromPolygons([tuple(p) for p in t.reshape(-1, 3)], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(t))]) for t in soups]
    boxes = [(t.reshape(-1, 3).min(0), t.reshape(-1, 3).max(0)) for t in soups]
    group = list(range(len(objs)))
    def root(i):
        while group[i] != i:
            i = group[i]
        return i
    for i in range(len(objs)):
        for j in range(i):
            if (boxes[i][0] <= boxes[j][1]).all() and (boxes[j][0] <= boxes[i][1]).all() and trees[i].overlap(trees[j]):
                group[root(i)] = root(j)
    main = max(range(len(objs)), key=lambda i: float(np.prod(boxes[i][1] - boxes[i][0])))
    out = []
    for i in range(len(objs)):
        if root(i) != root(main):
            best = min(((trees[j].find_nearest(Vector(p), reach), p, j) for j in range(len(objs)) if root(j) != root(i)
                        for p in soups[i].reshape(-1, 3)[::3]), key=lambda h: h[0][3] if h[0][0] else 1e9)
            hit, point, j = best
            move = [round(float(a - b), 3) for a, b in zip(hit[0], point)] if hit[0] else None
            out.append(f"{objs[i].name} floats: nearest {objs[j].name}, move {move}" if move else f"{objs[i].name} floats: nothing within {reach}")
    return out
```

## Toolkit Part 5 Review Sheet

```python
def _cycles_studio(scene):
    scene.cycles.device, scene.cycles.samples, scene.cycles.use_denoising = "CPU", 24, False
    scene.view_settings.view_transform = "Standard"
    w = scene.world or bpy.data.worlds.new("ReviewWorld")
    scene.world = w
    if bpy.app.version < (5, 0, 0):
        w.use_nodes = True
    bg = next((n for n in w.node_tree.nodes if n.type == "BACKGROUND"), None)
    if bg:
        bg.inputs["Color"].default_value = (0.70, 0.74, 0.80, 1.0)
        bg.inputs["Strength"].default_value = 0.85
    for name, energy, rot in (("ReviewKey", 3.2, (45, 15, -35)), ("ReviewFill", 1.1, (60, 0, 145))):
        if name not in bpy.data.objects:
            ld = bpy.data.lights.new(name, "SUN")
            ld.energy = energy
            lo = bpy.data.objects.new(name, ld)
            lo.rotation_euler = tuple(math.radians(a) for a in rot)
            scene.collection.objects.link(lo)

def shoot(path, target, distance, yaw, pitch, scale, size=512, engine="BLENDER_WORKBENCH", color_type="MATERIAL"):
    scene = bpy.context.scene
    cam = bpy.data.objects.get("ReviewCam") or bpy.data.objects.new("ReviewCam", bpy.data.cameras.new("ReviewCam"))
    if cam.name not in scene.collection.objects:
        scene.collection.objects.link(cam)
    y, p = math.radians(yaw), math.radians(pitch)
    away = Vector((math.sin(y) * math.cos(p), -math.cos(y) * math.cos(p), math.sin(p)))
    cam.location = Vector(target) + away * distance
    cam.rotation_euler = away.to_track_quat("Z", "Y").to_euler()
    cam.data.type, cam.data.ortho_scale, cam.data.clip_end = "ORTHO", scale, distance * 4
    scene.camera = cam
    scene.render.engine = engine
    if engine == "CYCLES":
        _cycles_studio(scene)
    else:
        shade = scene.display.shading
        shade.light, shade.color_type, shade.show_cavity, shade.cavity_type = "STUDIO", color_type, True, "BOTH"
    scene.render.resolution_x = scene.render.resolution_y = size
    scene.render.resolution_percentage = 100
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)

def overlay_sheet(ref_mask, got_mask, path):
    h, w = ref_mask.shape
    def panel(m):
        return np.where(m[..., None], (0.95, 0.95, 0.95, 1.0), (0.08, 0.08, 0.1, 1.0))
    ov = np.full((h, w, 4), (0.08, 0.08, 0.1, 1.0), np.float32)
    ov[ref_mask & got_mask] = (0.15, 0.85, 0.25, 1.0)
    ov[ref_mask & ~got_mask] = (0.95, 0.2, 0.2, 1.0)
    ov[~ref_mask & got_mask] = (0.2, 0.5, 0.95, 1.0)
    strip = np.hstack([panel(ref_mask), panel(got_mask), ov]).astype(np.float32)
    out = bpy.data.images.new("Overlay", strip.shape[1], strip.shape[0], alpha=True)
    out.pixels.foreach_set(strip.ravel())
    out.filepath_raw, out.file_format = path, "PNG"
    out.save()
    bpy.data.images.remove(out)
    return path

def _rgb_lsh(rgb):
    luma = rgb @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    cmax, cmin = rgb.max(-1), rgb.min(-1)
    d = cmax - cmin
    sat = np.where(cmax > 1e-6, d / np.maximum(cmax, 1e-6), 0.0)
    hue = np.zeros_like(d)
    m = d > 1e-6
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    hue[m & (cmax == r)] = ((g - b)[m & (cmax == r)] / d[m & (cmax == r)]) % 6.0
    hue[m & (cmax == g)] = (b - r)[m & (cmax == g)] / d[m & (cmax == g)] + 2.0
    hue[m & (cmax == b)] = (r - g)[m & (cmax == b)] / d[m & (cmax == b)] + 4.0
    return luma, sat, hue * (math.pi / 3.0)

def compare_look(ref_path, render_path, crop=None):
    ref_rgba, got_rgba = _load_rgba(ref_path, crop), _load_rgba(render_path)
    def stats(rgba):
        px = rgba[..., :3][_fg_mask(rgba)]
        if not len(px):
            px = rgba[..., :3].reshape(-1, 3)
        l, s, h = _rgb_lsh(px)
        w = np.maximum(s, 1e-4)
        ang = math.atan2(float(np.sum(np.sin(h) * w)), float(np.sum(np.cos(h) * w)))
        return float(l.mean()), float(s.mean()), ang
    rl, rs, rh = stats(ref_rgba)
    gl, gs, gh = stats(got_rgba)
    hd = abs(math.degrees((gh - rh + math.pi) % (2 * math.pi) - math.pi))
    ld, sd = gl - rl, gs - rs
    return {"luma_diff": round(ld, 3), "sat_diff": round(sd, 3), "hue_deg": round(hd, 1),
            "pass": bool(abs(ld) <= 0.15 and abs(sd) <= 0.20 and hd <= 25.0)}

def review_sheet(objs, folder, size=512, closeups=(), engine="BLENDER_WORKBENCH", color_type="MATERIAL"):
    tri = triangles(objs).reshape(-1, 3)
    mid, span = (tri.min(0) + tri.max(0)) / 2, float(np.ptp(tri, axis=0).max())
    shots = [(mid, 0, 0, 1.05 * span), (mid, 90, 0, 1.05 * span), (mid, 0, 89.9, 1.05 * span),
             (mid, 35, 25, span), (mid, 215, 25, span), (mid, 60, -30, span)]
    shots += [(c, yaw, pitch, s) for c, yaw, pitch, s in closeups]
    tiles = []
    for i, (target, yaw, pitch, scale) in enumerate(shots):
        path = f"{folder}/view{i}.png"
        shoot(path, target, 4 * span, yaw, pitch, scale, size, engine, color_type)
        img = bpy.data.images.load(path)
        data = np.empty(size * size * 4, np.float32)
        img.pixels.foreach_get(data)
        tiles.append(data.reshape(size, size, 4))
        bpy.data.images.remove(img)
    while len(tiles) % 3:
        tiles.append(np.ones_like(tiles[0]))
    rows = [np.hstack(tiles[i:i + 3]) for i in range(0, len(tiles), 3)][::-1]
    sheet = np.vstack(rows)
    out = bpy.data.images.new("Sheet", sheet.shape[1], sheet.shape[0])
    out.pixels.foreach_set(sheet.ravel())
    out.filepath_raw, out.file_format = f"{folder}/sheet.png", "PNG"
    out.save()
    bpy.data.images.remove(out)
    return f"{folder}/sheet.png"
```

## Toolkit Part 6 Organic Blend

```python
def blob(name, chains, carve=(), blend=0.12, step=0.04, tris=6000, mirror=True, bumps=None, steps=2):
    def flip(sets):
        both = [resample(c, steps) for c in sets]
        return both + ([c * np.array([-1, 1, 1, 1]) for c in both if np.abs(c[:, 0]).max() > 1e-6] if mirror else [])
    solid, cuts = flip(chains), flip(carve)
    nodes = np.vstack(solid)
    lo = (nodes[:, :3] - nodes[:, 3:]).min(0) - blend - 3 * step
    hi = (nodes[:, :3] + nodes[:, 3:]).max(0) + blend + 3 * step
    axes = [np.arange(a, b + step, step) for a, b in zip(lo, hi)]
    if mirror:
        half = np.arange(step / 2, hi[0] + step, step)
        axes[0] = np.concatenate([-half[::-1], half])
        lo[0] = axes[0][0]
    p = np.stack(np.meshgrid(*axes, indexing="ij"), -1)
    def merge(f, d, k):
        h = np.maximum(k - np.abs(f - d), 0) / k
        return np.minimum(f, d) - h * h * k / 4
    def field(chain, start, k):
        rows = chain if len(chain) > 1 else np.vstack([chain, chain + 1e-6])
        own = np.full(p.shape[:3], 1e3)
        for a, b in zip(rows[:-1], rows[1:]):
            e = b[:3] - a[:3]
            t = np.clip(((p - a[:3]) @ e) / max(e @ e, 1e-12), 0, 1)
            own = np.minimum(own, np.linalg.norm(p - a[:3] - t[..., None] * e, axis=-1) - a[3] - t * (b[3] - a[3]))
        return merge(start, own, k)
    f = np.full(p.shape[:3], 1e3)
    for chain in solid:
        f = field(chain, f, blend)
    for chain in cuts:
        f = -merge(-f, field(chain, np.full(p.shape[:3], 1e3), 1e-6), blend * 0.4)
    if bumps:
        f = f - bumps(p[..., 0], p[..., 1], p[..., 2])
    verts, faces = surface_nets(f, lo, (step,) * 3)
    obj = emit(name, verts, faces)
    mod = obj.modifiers.new("Budget", "DECIMATE")
    mod.ratio, mod.use_symmetry, mod.symmetry_axis = min(1.0, tris / (2 * len(faces))), mirror, "X"
    return obj
```

## Worked Example Runic Broadsword

An original relic broadsword on the weapon contract (`+Z` blade, `-Y` cutting edge, `(0, 0, 0)` grip center, `~4.8` studs). Combines a sculpted `molded` grip, pierced `plate` crossguard with twin cutout windows, `sweep` quillons and diamond blade, `lathe` pommel/gem, `radial` bezel studs, and real `Principled BSDF` materials via `finalize`.

```python
STEEL = (0.72, 0.76, 0.82)
OBSIDIAN = (0.14, 0.16, 0.20)
GOLD = (0.86, 0.66, 0.26)
LEATHER = (0.24, 0.12, 0.08)
CRIMSON = (0.84, 0.12, 0.18)

parts = []
def add(obj, col, rough=0.32, metal=0.85, bev=0.0, seg=2, ang=35):
    if bev >= 0:
        finish(obj, bev, seg, ang)
    finalize(obj, col, rough, metal)
    parts.append(obj)
    return obj

# Contoured leather grip centered at (0, 0, 0) with oblique binding grooves
grip_ol = resample([(-.10, -.58), (.10, -.58), (.125, -.36), (.11, -.14), (.13, .12),
                    (.105, .36), (.11, .56), (-.11, .56), (-.105, .36), (-.13, .12),
                    (-.11, -.14), (-.125, -.36), (-.10, -.58)], 4)[:-1, :2]
def grip_w(y, z):
    return 0.13 + 0.045 * np.exp(-((z + 0.05) / 0.30) ** 2)
def grip_groove(y, z):
    band = (z > -0.46) & (z < 0.44)
    wrap = np.abs(((z + y * 0.45) / 0.11) % 1.0 - 0.5) < 0.18
    return 0.011 * (band & wrap)
add(molded("Grip", grip_ol, grip_w, 0.04, 2.4, grip_groove, plane="YZ", step=0.018, soften=0.02, tris=1800), LEATHER, 0.72, 0.0, bev=-1)

# Stepped pommel, grip collars, and center medallion studs
add(lathe("Pommel", [(0, -.86), (.10, -.84), (.165, -.76), (.17, -.66), (.135, -.60), (.14, -.53), (0, -.52)], 20, (0, 0, 0), (0, 0, 1)), GOLD, 0.24, 0.94, 0.005)
add(lathe("PommelRing", [(.12, -.59), (.148, -.58), (.148, -.55), (.12, -.54)], 20, (0, 0, 0), (0, 0, 1)), OBSIDIAN, 0.35, 0.72)
add(lathe("GuardCollar", [(0, .48), (.15, .49), (.165, .54), (.15, .60), (0, .61)], 20, (0, 0, 0), (0, 0, 1)), GOLD, 0.24, 0.94, 0.004)
stud = finish(lathe("Stud0", [(0, 0), (.024, 0), (.022, .016), (0, .024)], 10, (.085, 0, .66), (1, 0, 0)), 0.0)
for s in radial(stud, 6, (0, 0, .66), "X"):
    add(s, GOLD, 0.20, 0.96, bev=-1)

# Pierced gothic crossguard with two real interior cutout windows (zero n-gons)
g_outer = resample([(-.78, .68), (-.62, .77), (-.38, .73), (-.19, .86), (0, .93),
                    (.19, .86), (.38, .73), (.62, .77), (.78, .68), (.68, .56),
                    (.42, .57), (.17, .49), (0, .47), (-.17, .49), (-.42, .57), (-.68, .56), (-.78, .68)], 3)[:-1, :2]
h_left = [(-.54, .65), (-.46, .70), (-.31, .69), (-.27, .64), (-.32, .59), (-.46, .60)]
h_right = [(-y, z) for y, z in reversed(h_left)]
guard = add(plate("Crossguard", [g_outer, h_left, h_right], 0.14, plane="YZ", center=0.0), OBSIDIAN, 0.34, 0.75, 0.008, 2, 32)
add(plate("GuardTrim", g_outer, 0.09, plane="YZ", center=0.0), GOLD, 0.22, 0.95, 0.006, 2, 35)
add(lathe("CenterGem", [(0, -.095), (.068, -.072), (.085, 0), (.068, .072), (0, .095)], 16, (0, 0, .66), (1, 0, 0)), CRIMSON, 0.08, 0.05)

# Twin swept quillon fins framing the guard wings
for side in (-1, 1):
    q = [(0, side * .62, .65, .048, .055, 2.4), (0, side * .84, .71, .038, .048, 2.2),
         (0, side * 1.00, .82, .024, .032, 2.0), (0, side * 1.09, .92, .008, .012, 2.0)]
    add(sweep(f"Quillon{'R' if side > 0 else 'L'}", q, 12, 4, side=(1, 0, 0)), GOLD, 0.22, 0.95, 0.003)

# Double-edged diamond broadsword blade with obsidian fuller core (+Z)
blade_pts = [(0, 0, .74, .052, .22, 1.3), (0, 0, 1.18, .048, .20, 1.3), (0, 0, 2.10, .040, .175, 1.3),
             (0, 0, 3.05, .031, .148, 1.3), (0, 0, 3.58, .020, .095, 1.3), (0, 0, 3.92, .006, .012, 1.3)]
add(sweep("Blade", blade_pts, 12, 3, side=(1, 0, 0)), STEEL, 0.18, 0.94, 0.002, 1, 28)
fuller_pts = [(0, 0, .74, .060, .072, 2.0), (0, 0, 1.45, .053, .060, 2.0),
              (0, 0, 2.55, .044, .042, 2.0), (0, 0, 3.12, .018, .014, 2.0)]
add(sweep("Fuller", fuller_pts, 10, 3, side=(1, 0, 0)), OBSIDIAN, 0.28, 0.78)

bpy.context.view_layer.update()
gw = (-0.95, 0.35, 0.95, 1.05)
ref_g = outline_mask(g_outer, gw, 256)
for hp in (h_left, h_right):
    ref_g &= ~outline_mask(hp, gw, 256)
print("contacts:", contacts(parts))
print("guard compare:", compare(ref_g, mesh_mask([guard], "side", gw, 256), gw))
print("grip flags:", form_flags(sections([bpy.data.objects["Grip"]], 2)))
print("total tris:", sum(report(p)["tris"] for p in parts))
```

## Worked Example Spirit Kitsune

An original stylized three-tailed spirit fox (`~4.5` studs tall, grounded at `z = 0`, facing `-Y`). Uses `blob` for the fused body/head/ears/limbs, `sweep` for three flared tails and claws, `plate` with a cutout for the shoulder crest, `lathe` for the collar ring, and real `Principled BSDF` materials on every mesh.

```python
FUR = (0.92, 0.93, 0.96)
TEAL = (0.14, 0.62, 0.68)
GOLD = (0.88, 0.68, 0.24)
AMBER = (0.96, 0.58, 0.08)
CLAW = (0.10, 0.11, 0.14)

parts = []
def add(obj, col, rough=0.55, metal=0.0, ang=45):
    finish(obj, 0.0, 2, ang)
    finalize(obj, col, rough, metal)
    parts.append(obj)
    return obj

body = blob("Body", [
    [(0, .82, 1.25, .44), (0, .28, 1.38, .48), (0, -.36, 1.50, .52), (0, -.78, 1.92, .38), (0, -.92, 2.48, .30), (0, -1.04, 2.86, .34)],
    [(0, -1.06, 2.88, .35), (0, -1.42, 2.78, .25), (0, -1.78, 2.68, .14), (0, -1.96, 2.65, .09)],
    [(.16, -1.02, 3.12, .16), (.22, -.92, 3.55, .13), (.26, -.80, 3.96, .08), (.29, -.74, 4.18, .03)],
    [(.26, -.54, 1.48, .26), (.38, -.58, .98, .18), (.40, -.44, .48, .12), (.40, -.58, .16, .11), (.40, -.74, .11, .09)],
    [(.28, .72, 1.28, .34), (.42, .48, .88, .22), (.44, .82, .44, .12), (.44, .64, .16, .11), (.44, .46, .11, .09)],
], carve=[[(0, -1.46, 2.62, .05), (0, -1.94, 2.58, .06)], [(.23, -1.28, 2.94, .085)]], blend=0.14, step=0.045, tris=7200)
add(body, FUR, 0.78, 0.0, 50)

# Three sweeping stylized tails (center raised + twin flared side tails)
tail_specs = [
    ("TailC", [(0, .92, 1.25, .18, .18, 2), (0, 1.55, 1.52, .30, .34, 2), (0, 2.05, 2.18, .34, .38, 2), (0, 1.98, 2.92, .22, .24, 2), (0, 1.72, 3.38, .05, .06, 2)]),
    ("TailL", [(.18, .90, 1.22, .15, .15, 2), (.68, 1.45, 1.42, .24, .28, 2), (1.12, 1.95, 1.96, .27, .30, 2), (1.28, 1.98, 2.60, .18, .20, 2), (1.18, 1.76, 3.00, .04, .05, 2)]),
    ("TailR", [(-.18, .90, 1.22, .15, .15, 2), (-.68, 1.45, 1.42, .24, .28, 2), (-1.12, 1.95, 1.96, .27, .30, 2), (-1.28, 1.98, 2.60, .18, .20, 2), (-1.18, 1.76, 3.00, .04, .05, 2)]),
]
for nm, pts in tail_specs:
    add(sweep(nm, pts, 14, 5, side=(1, 0, 0)), TEAL if nm != "TailC" else FUR, 0.70, 0.0, 48)

# Collar ring, pierced crescent chest crest, amber eyes, and obsidian claws
add(lathe("Collar", [(.34, 0), (.43, .03), (.45, .09), (.43, .15), (.34, .18), (.31, .09)], 20, (0, -.76, 1.98), (0, -.25, 1)), GOLD, 0.24, 0.94)
crest_out = resample([(-.26, 1.62), (-.18, 1.42), (0, 1.32), (.18, 1.42), (.26, 1.62), (.12, 1.56), (0, 1.52), (-.12, 1.56), (-.26, 1.62)], 3)[:-1, :2]
crest_hole = [(-.06, 1.47), (0, 1.51), (.06, 1.47), (0, 1.41)]
crest = plate("ChestCrest", [crest_out, crest_hole], 0.09, plane="XZ", center=-1.01)
add(crest, TEAL, 0.28, 0.35, 35)
for s in (1, -1):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=14, ring_count=10, radius=0.075, location=(s * .19, -1.27, 2.94))
    add(bpy.context.object, AMBER, 0.08, 0.0)
    for k, (cx, cy) in enumerate(((.40, -.80), (.44, .40))):
        for dx in (-.07, 0.0, .07):
            add(sweep(f"Claw_{s}_{k}_{dx:+.2f}", [(s * (cx + dx), cy + .04, .09, .026, .026, 2), (s * (cx + dx * 1.1), cy - .10, .03, .006, .006, 2)], 8, 2), CLAW, 0.25, 0.2)

bpy.context.view_layer.update()
print("contacts:", contacts(parts))
print("body:", report(body), "total tris:", sum(report(p)["tris"] for p in parts))
```


## Surgical Precision Helpers Turnaround Calibrator and Object Gotchas

- **Extra silhouette/SDF techniques:**
  - **Flat-cap SDF mating faces (`round_mask`):** intersect `F = np.maximum(G, cap)` inside `molded()` when a part needs crisp flat seams (slide, collar, magwell) instead of rounding every outline edge.
  - **`fix_selftouch` + `dissolve_limit` dry run:** collapse 1px contour pinches that create 4-face non-manifold fins after booleans; always test `dissolve_limit` on `bm.copy()` first.
  - **`silhouette_symmetry >= 0.95` & `landmark_delta`:** verify silhouette symmetry numerically before committing to Mirror modifiers, and gate interior 3D centroids (hinge pins, axles, recessed bosses) invisible to silhouettes.
  - **`convex_opening`, `smooth_mask`, `shear_z`:** swallow inner triggers/mullions into one clean cutter (model inserts separately), clean stipple noise per region, and shear slanted grips/A-pillars keeping top/bottom horizontal.
- **Standalone 2D turnaround calibrator (`$ZENITH_MOON_ROBLOX_DEV/scripts/mesh/read_character_ref.py`):** Blender-free (`numpy` + `pillow`) script that auto-splits front/side turnaround panels, normalizes to `--height 5.0` studs (R15), extracts 11 anatomical width/depth landmarks, and emits `calibration.json`, `guide.png`, and a quantized 8-color 3-step ramp `atlas_template.png`.
- **Heuristic proportion calculator (`$ZENITH_MOON_ROBLOX_DEV/scripts/mesh/proportions_lib.py`):** pure-Python calculator defaulting to `unit="studs"` (or `unit="m"`) covering `car_proportions`, `human_proportions` (realistic/chibi), `ergonomic_reference`, `furniture_proportions`, `stair_proportions` (Blondel `2R + T = 0.63 m`), `door_window_proportions`, and `container_proportions`.
- **Object anatomy gotchas:** wheels need 5 sub-parts (spokes, center cap, valve stem, brake caliper, lug nuts); keep intentional single-side asymmetry (e.g. one fuel door); fold vessel inner+outer rims `1.5–3x` wall thickness; put fan U-yoke pivots outside cage radius; lower glass specular (`0.15–0.25`) over dials/gauges so Fresnel never whites them out; declare upfront style-variation axes so generated props do not converge.
