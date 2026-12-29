---
title: Roblox 3D Modeling reference
---

<!-- tldr:start -->
Roblox 3D modeling reference covering engine mesh mechanics, Blender setup/modifier order/export presets, multi-tool normalization (Maya, 3ds Max, ZBrush, MagicaVoxel, Blockbench), topology/retopology/decimation-to-budget and LOD swappers, hard-surface bevels and booleans, Bezier/B-spline/RMF curve sweeps, organic/creature and measured R15 character/armor modeling, weapon axis contracts and Tool.Grip math, and modular environment kits.
<!-- tldr:end -->

## Fundamentals Blender Workflow and Multi-Tool Intake

### Engine Mesh Mechanics and Limits
- GPUs render triangles only (`quad = 2` tris, `n-gon = n - 2`). A GPU vertex is a unique `(position, normal, UV, color)` tuple: a hard-edged cube (`8` Blender verts) exports as **`24` GPU verts**; flat shading costs `~3` GPU verts/tri. Put hard edges on UV seams to pay vertex splits once.
- Hard caps: **`20,000` tris/mesh** (per `MeshPart`, not per `Model`), `10,742` across 15 R15 avatar parts (`Head 4,000`, `Torso 1,750`, each limb `1,248`), `4,000` for accessories, `4` bone influences/vertex, frozen bones (scale `1`, rot `0`, root at `(0,0,0)`), watertight closed geometry, `1` UV set in `[0,1]`, `1` material/mesh, BasePart axis cap `2,048` studs.
- Pivot/facing conventions: Characters/creatures = ground center between feet, front **`-Y`**; Ground props = bottom center, front `-Y`; Hinged = hinge on world axis; Weapons = grip center, blade **`+Z`**; Kit pieces = grid corner or bottom center.

### Blender Setup, Modifier Order, and Baking Down
- Scene setup: `unit_settings.system = 'NONE'` (1 unit = 1 stud; never change unit scale mid-project), `DEGREES`, 1-stud grid + `INCREMENT` + `use_snap_grid_absolute = True`, clip `0.01–10000`, R15 proxy (`5.2` stored / `~5.5` jointed; `1.6x = ~9` studs) in non-export collection.
- **Modifier order (top -> bottom):** `Mirror` (Clipping + Merge) -> `Array`/`Curve` (watch silent tri explosion) -> `Boolean` (`Exact` overlap, `Float` fast/no-overlap, `Manifold` closed only) -> `Bevel` (apply scale first) -> `Subdivision` (4x/level; bake only or lv1 organics) -> `Solidify` -> `Smooth by Angle` (Blender 4.1+ replacement for removed Auto Smooth, default `30 deg`) / `Weighted Normal` -> `Triangulate` (last, locks normal-bake diagonals).
- Duplicate live asset to hidden `Source` collection before collapsing. **Gotcha:** `Convert > Mesh` can drop custom normals in some versions; apply modifiers individually if needed. Then `Ctrl+A` Rotation & Scale -> Merge by Distance (`0.0005`) -> Recalculate Outside -> verify `<= 20,000` tris.
- Export presets (Windows headless paths `< 260` chars; `blender -b file.blend -P script.py -- --out ...`):
```python
bpy.ops.export_scene.gltf(filepath="//export/Crate.glb", export_format='GLB',
    use_selection=True, export_yup=True, export_apply=True, export_animations=False)
bpy.ops.export_scene.fbx(filepath="//export/Crate.fbx", use_selection=True,
    apply_scale_options='FBX_SCALE_UNITS', axis_forward='Z', axis_up='Y',
    add_leaf_bones=False, bake_anim=False, path_mode='COPY', embed_textures=True)
```
- Note: `export_apply=True` skips `Armature` (skinning survives) but drops shape keys. Reserved suffixes: `_Att` (`Attachment`), `_InnerCage`/`_OuterCage` (layered clothing cages). Avoid dots in object names.

### Multi-Tool Normalization (Calibrate with a `4x4x4` Stud Cube + Front Arrow)
- **Maya** (cm, Y-up): Freeze transforms, Delete History, Bake Pivot; FBX: Smooth Mesh ON, Referenced Asset Content ON, Embed Media ON, Units Automatic, Up Axis Y.
- **3ds Max** (Z-up): Reset XForm, collapse stack, smoothing groups; `ProOptimizer` for static reduction.
- **ZBrush** (unitless): DynaMesh -> ZRemesher / Decimation Master -> always retopo/decimate and normalize scale in Blender.
- **MagicaVoxel** (`256^3` max, `256`-color palette): exports `1 voxel = 1 unit` OBJ -> scale by cell size (e.g. `0.5`) in Blender, rotate Z-up/`-Y` front, Planar Decimate only if not using per-cell stud UVs, export GLB.
- **Blockbench** (`16 units/block`): export **glTF/GLB** or OBJ—**never Blockbench FBX to Blender** (ASCII FBX fails Blender import). Upscale tiny pixel textures `4x` nearest-neighbor or use `ResampleMode = Pixelated`.

## Topology Retopology Decimation and LOD

### Deformation Topology and Audit
- **Joint loop minimums (skinned, `<= 4` influences):** Hinges (elbow/knee/knuckle) **`>= 3` loops** wedged closer on inside bend; ball joints (shoulder/hip) **`>= 5` loops** around deltoid ring in A-pose (`~45 deg`) with diagonal hip loops; twist joints (forearm/neck/spine) spread across multiple loops + twist bones to avoid candy-wrapper collapse. Faces: `2–3` concentric rings around eyes and mouth, nasolabial smile loop.
- **Poles & slivers:** Place `3`-poles and `5`-poles on flat rigid areas (mid-cheek, skull top), never on creases or mouth/eyelid corners; avoid `6+`-poles. Keep curved-surface sliver aspect ratio **`<= 8:1`**. N-gons allowed only on flat non-deforming non-subdiv panels.
- **Topology audit (Blender Python):**
```python
import bpy, bmesh
obj = bpy.context.active_object
bm = bmesh.new(); bm.from_mesh(obj.data)
ngons = sum(1 for f in bm.faces if len(f.verts) > 4)
non_manifold = sum(1 for e in bm.edges if not e.is_manifold)
slivers = sum(1 for f in bm.faces if (ls := [e.calc_length() for e in f.edges]) and min(ls) > 0 and max(ls)/min(ls) > 8)
print({"tris": sum(len(f.verts)-2 for f in bm.faces), "ngons": ngons, "non_manifold": non_manifold, "slivers": slivers})
bm.free()
```

### Retopology, Decimation, and Landmark LODs
- **Method choice:** Deforming characters/creatures -> **manual retopo** (high-res unselectable, Retopology overlay, Face Project snap, Mirror X + Clipping, optional Shrinkwrap; major loops first -> bridge -> grid fill -> pose-test before UVs). Static sculpts -> `Decimate Collapse` (`Symmetry ON`, protect thin tips via vertex group). Booleans -> `Decimate Planar` (`1–5 deg` hard-surface, `5–15 deg` rocks). Over-subdivided grids -> `Un-Subdivide`. Always decimate **before** baking (remesh/decimate destroys UVs).
- **Binary-search Decimate to exact tri budget (Blender Python):**
```python
import bpy
def tri_count(obj):
    ev = obj.evaluated_get(bpy.context.evaluated_depsgraph_get()); m = ev.to_mesh()
    n = sum(len(p.vertices) - 2 for p in m.polygons); ev.to_mesh_clear(); return n
def decimate_to(obj, target, axis='X', tol=0.02):
    mod = obj.modifiers.new("DecimateBudget", 'DECIMATE'); mod.decimate_type = 'COLLAPSE'
    mod.use_symmetry = axis is not None
    if axis: mod.symmetry_axis = axis
    lo, hi = 0.0, 1.0
    for _ in range(20):
        mod.ratio = (lo + hi) / 2; n = tri_count(obj)
        if abs(n - target) <= target * tol: break
        if n > target: hi = mod.ratio else: lo = mod.ratio
    return mod.ratio, tri_count(obj)
```
- **Splitting `> 20,000` tris:** Split by material/color -> split by functional/body part -> decimate remainder (reference 31k boss = 32 parts, max `6.5k`).
- **Landmark LODs:** `RenderFidelity = Automatic` simplifies at `< 250 / 250–500 / > 500` studs (and newer Mesh Streaming is phasing out `RenderFidelity`). Only swap manual LOD models on giant landmarks (`<= 10k` tris; LOD0 `100%`, LOD1 `40–60%`, identical pivots, hysteresis e.g. far `320` / near `280`, checked every `0.25 s` in one client loop—never per-prop scripts).

## Hard-Surface Modeling Bevels and Booleans

### Three Workflows and When to Use Each
1. **Mid-poly bevel + weighted normals (Roblox default):** Zero normal-map texture memory, catches real directional light, survives distance simplification. Reference: 156 armor meshes, `0.035`-stud bevel, max `3,140` tris/mesh (`15–20.3k` per 13-piece set), shared `TintMask` trim sheet.
2. **High-to-low normal bake (`_LP` / `_HP`):** Worth it for close-up hero detail (first-person weapons, anime katanas `200k -> 2–3.5k` tris, armor `50k -> <10k` tris). Duplicate clean base cages *before* applying `Subsurf` to keep `_LP` aligned to `_HP`; name pairs `<part>_LP` / `<part>_HP` for **"Match: By Mesh Name"** baking (prevents guard/blade/wrap bleed); assign distinct Vertex Colors on `_HP` for instant ID Map masks; fill all open caps (`F`) and run `Merge by Distance` before baking (open holes corrupt `AO` and `Curvature`). Support loops at Subdiv Lv2: `25%` face width = very soft, `10%` = soft industrial, `2–3%` = crisp machined; or control sharpness with `Shift+E` **Edge Crease (`1.0` razor, `0.4` stylized curve, `0.0` smooth)** + explicit `Mark Sharp` on a plane-first `Mirror (Clipping ON) -> Subsurf` stack (`Mirror` *above* `Solidify`). Always `Mark Seam` and UV-unwrap **before** triangulating (`Ctrl+T` breaks `Alt`-loop selection); keep `Mirror` active during unwrap to double texel density, align UV islands straight (horizontal/vertical) with `>= 0.01` margin, and split hero weapons into 2 material sets (`Blade` + `Handle/Guard`) since Roblox downscales `2K` uploads to `1K`. Export OpenGL normals (`+Y`), never DirectX.
3. **Non-destructive booleans and mirrored cutouts:** Put cutters in non-export `Cutters` collection (Wire/Bounds). Stack: `Boolean` (`Exact` final, `Float` blocking, `Manifold` closed) -> `Bevel (Angle)` -> `Weighted Normal`. Inset base face before boolean cuts to isolate n-gon shading; knife-route stray vertices to corners. For mirrored recessed cutouts (guards/plates), apply `Ctrl+A` Scale -> `Inset` with **`Boundary` unchecked** (preserves mirror seam) -> `Extrude` with **`Individual Origins`**. **Never use booleans on deforming or subdivided meshes.**

### Bevel Sizing, Segments, and Shading Rules
- **Width vs smallest large dimension:** `< 0.5%` invisible waste; `1–2%` crisp manufactured; `3–6%` soft chunky stylized (`0.035` on `1–2` stud armor = `2–3%`); `> 8%` pillowy toy look.
- **Segment cost:** `~2s` tris per edge span + `~s^2` faces per 3-edge corner. Use **`1` seg** (chamfer) for small/distant props, **`2` segs** for hero props, **`3` segs** only on silhouette curves.
- **Weighted normals conflict:** Use **either** `Bevel > Harden Normals` **or** `Weighted Normal` (`Keep Sharp = On`, `Weight > 50` favors larger faces)—do not let both fight.
- **Procedural superellipse armor band (Blender Python):**
```python
import bpy, bmesh, math
def superellipse(a, b, n, segs):
    return [(a * math.copysign(abs(math.cos(t))**(2/n), math.cos(t)),
             b * math.copysign(abs(math.sin(t))**(2/n), math.sin(t)))
            for t in (2*math.pi*i/segs for i in range(segs))]
def plate_band(name, a, b, n=4.0, h=0.6, thick=0.08, segs=32):
    bm = bmesh.new()
    rings = [[bm.verts.new((x, y, z)) for x, y in superellipse(a, b, n, segs)] for z in (0.0, h)]
    for i in range(segs):
        j = (i + 1) % segs; bm.faces.new((rings[0][i], rings[0][j], rings[1][j], rings[1][i]))
    m = bpy.data.meshes.new(name); bm.to_mesh(m); bm.free()
    o = bpy.data.objects.new(name, m); bpy.context.collection.objects.link(o)
    s = o.modifiers.new("Solid", 'SOLIDIFY'); s.thickness, s.offset, s.use_even_offset = thick, 1.0, True
    bv = o.modifiers.new("Bevel", 'BEVEL'); bv.width, bv.segments, bv.limit_method, bv.harden_normals = 0.02, 2, 'ANGLE', True
    return o
```
- Production budgets (mid-poly): singletons `7–10k` (altar `7.3k`, spinner `7.2k`, daily chest `8k`), repeated/worn `<= 3.5k/mesh` (canyon wall `~3.5k`), hero swords `26.8–29.5k` across 32 parts.

## Bezier Splines and Curve-Based Modeling

### Spline Selection, Continuity, and Corner Rounding
- **Cubic Bezier:** `B(t) = (1-t)^3 P0 + 3(1-t)^2 t P1 + 3(1-t) t^2 P2 + t^3 P3`. Quarter-circle handle length = `(4/3) * tan(a/4) * r` (`~0.5523 * r` for `90 deg`; also sizes Roblox `Beam.CurveSize`). Tight bbox: solve `B'(t) = 0` per axis. Always reparameterize by arc length (`Resample Curve`) to stop ring bunching at short handles.
- **Spline choice:** **Centripetal Catmull-Rom (`alpha = 0.5`)** passes through every point with proven zero cusps/loops per segment (uniform `alpha = 0` loops). **Uniform cubic B-spline** approximates inner points (`C2` everywhere; repeat endpoints 3x to pin) for zero curvature jumps on horns, blades, and silhouettes. **F-curves:** use `Auto Clamped` handles by default to prevent overshoot.
- **Continuity & G2 corners:** Hard-surface bevels stay `G1`; spend `G2` on hero silhouettes (guards, blades, emblems). On a `90 deg` corner (`r = 1`), circular arc fillet = `G1` (2 curvature jumps), cubic `(A,C,C,B)` = `G2` but pinches (`r = 0.27`), **quintic** (inner points at `1/3` & `2/3` of legs) = `G2`, zero jumps, tightest `r = 0.94` at **`1.35x` setback** (use arcs for pipes, quintic G2 for blades/logos).
- Plan inflections (`0` or `1` per prop, one S-curve gesture; avoid W/M wobbles) and pair every curve with a straight.

### Curve Sweeps, Rotation-Minimizing Frames, and Budgets
- **Blender Curve tri cost:** Round profile points = `4 + 2 * bevel_resolution`; rings = `segments * resolution_u + 1`; tris = `2 * profile * (rings - 1) + caps`. Raising `bevel_resolution` `0 -> 4` triples tris (`68 -> 212` at res_u 4; `196 -> 596` at res_u 12).
- **Twist method:** Use **`Minimum`** (rotation-minimizing frames / RMF); avoid Frenet or Z-Up on 3D curves (flips at inflections/verticals). Spread residual twist evenly on closed loops. Always triangulate `Fill Caps` n-gons after converting to mesh.
- **Geometry Nodes sweep:** `Curve` -> `Fillet Curve` (`Limit Radius`) -> `Resample Curve` -> `Set Curve Radius` -> `Set Curve Tilt` -> `Curve to Mesh` (`Fill Caps`) -> `Realize Instances` -> `Triangulate`.
- **Profile point budgets:** `6` (cables, VFX ribbons, flat lens leaves), `8` (small stems/tubes), `12` (pipes, horns, grips), `16–18` (lathed hero pickups).
- **Adaptive stations & tips:** Place rings only where turning angle, radius, twist, or section changes; straights need 1 ring per end (cut a pipe run from `3,376` to `888` tris across `37` rings). End pointed tips on a single pole vertex (`radius = 0`), tapering thickness with width so tips don't turn into needles; bracket sharp collars/lips with tight extra rings immediately before and after.

## Organic Creature and Character Rig Modeling

### Skinned vs Segmented Creatures and Build Workflows
- **Segmented (`MeshPart` + `Motor6D`/`AnimationConstraint`):** Cut **at** joints (not between), origin on joint center, overlap via ball-and-socket or sleeves (flat cuts gap at `30 deg`), watertight per piece, hide seams under belts/fur. Exaggerate limbs around pivots without moving joints (e.g. fists `1.4x`, forearms `1.25x` kept `0.000` clip drift).
- **Skinned (`Bone`s, `<= 4` influences/vert):** Neutral A-pose (`~45 deg`, elbows/knees slightly bent, fingers spread), `>= 3` loops on hinges, `>= 5` on shoulders/hips; split along natural seams if nearing `20k` tris (bound to one armature).
- **Three organic workflows:** (1) Box model + X-Mirror + Proportional Editing + Subsurf lv1; (2) Skin modifier edge skeleton (`use_root = True` on hip, per-vertex radii) + Subsurf lv1; (3) Voxel-remesh sculpt (`0.05–0.1` studs on a `10`-stud creature) -> manual retopo.
- **Faces (5-step order):** Quad sphere -> push muzzle/brow/cheekbones & sink eye sockets -> raycast-seat eyes + tilted lids -> teeth on curved arch -> separate jaw on real hinge below/front of ear. Eyes = brightest pixels.
- **Scale & walk rate:** Model at final stud height facing `-Y`, root at origin (reference enemies `~13` studs vs `9`-stud players); pendulum walk playback speed = **`0.85 / sqrt(scale)`**. Budgets: regulars `3–6k`, bosses `10–15k`, single `1K` atlas.

### Measured R15 Dimensions, Pivots, and Runtime-Scaled Armor
- **Three character routes:** (A) Marketplace R15 Avatar Body (`15` capped `<Part>_Geo` meshes, `Root > HumanoidRootNode > LowerTorso > ...`, total `<= 10,742` tris, bounds `1x4x0.5` to `8x10x4` studs, `_Att` + cages); (B) R15-compatible NPC/character (`15` exact R15 names + `RigAttachment`s + `Humanoid:BuildRigFromAttachments()`, never insert an extra `Neck` bone between `UpperTorso` and `Head`); (C) Custom rig (`AnimationController > Animator`, root motion on body bone, bone roll local `+X = creature right`).
- **Blocky R15 baseline (studs relative to `HumanoidRootPart` `2x2x1` at `(0,0,0)`, `+X` right, `+Y` up, `-Z` forward; `~5.2` stored / `~5.5` jointed, `HipHeight = 2.19`):**
  - `Head`: size `(1.159, 1.182, 1.161)`, pos `(0, 1.586, 0)` | `UpperTorso`: `(1.943, 1.698, 1.004)`, `(0, 0.200, 0)` | `LowerTorso`: `(1.991, 0.401, 1.004)`, `(0, -0.800, 0)`
  - `L/R UpperArm`: `(1.001, 1.242, 1.002)`, `(±1.500, 0.369, 0)` | `LowerArm`: `(1.001, 1.118, 1.002)`, `(±1.500, -0.224, 0)` | `Hand`: `(0.984, 0.316, 1.028)`, `(±1.500, -0.850, 0)`
  - `L/R UpperLeg`: `(0.993, 1.363, 0.973)`, `(±0.500, -1.421, 0)` | `LowerLeg`: `(0.993, 1.301, 0.973)`, `(±0.500, -2.201, 0)` | `Foot`: `(1.009, 0.312, 1.001)`, `(±0.500, -2.850, 0)`
- **Key joint pivots:** Shoulder sits at UpperArm inner-top edge (`0.501` inward, `0.419` up—not arm center; cap rounded deltoid there); Elbow `-0.355` in UpperArm; Knee `-0.449` in UpperLeg; Neck `+0.849` in UpperTorso. Map Roblox `(X,Y,Z)` -> Blender `(-X, Z, Y + 3.01)` for a `-Y`-facing R15 proxy.
- **R15 armor rules:** Author in each part's local space at scale `1`, leave inner limb sides open, keep `0` intrusions against neighbor part boxes, stay out of joint bends (bracers `y = -0.45..-0.03` of LowerArm), scale per-axis at runtime by `wearerPartSize / refSize`, weld (`Massless = true`, non-colliding), and never modify `Motor6D`/`AnimationConstraint`.

## Weapons Props and Modular Environment Kits

### Weapon Axis Contract, `Tool.Grip`, and Interactive Props
- **Blender layout:** Origin at grip center `(0,0,0)`, blade/shaft **`+Z`** (imports Roblox `+Y`), pommel `-Z`, cutting edge **`-Y`** (imports Roblox `-Z`), flats `±X`, scale applied. In-game hand space: blade along hand **`-Z`** (`LookVector`), edge along hand **`-X`**, default grip `28%` from pommel, pommel `<= 20%` blade length (avoids hip clipping). Blade width `12–20%` of length (`4.6–7.1` studs for `9`-stud avatar), Neon `5–8%`.
- **`Tool.Grip` solver (Luau):**
```lua
--!strict
-- Maps handle +Y (blade) -> hand -Z, handle -Z (edge) -> hand -X
local function gripFor(gripAttachment: Attachment, offsetAlongBlade: number?): CFrame
	local handleInHand = CFrame.fromMatrix(
		gripAttachment.Position, Vector3.new(0, -1, 0), Vector3.new(0, 0, -1)
	) * CFrame.new(0, -(offsetAlongBlade or 0), 0)
	return handleInHand:Inverse() * gripAttachment.CFrame
end
```
- **Weapon Studio rules & QA:** Verify `hand.CFrame:VectorToObjectSpace(handle.CFrame.UpVector) ~= (0, 0, -1)` and grip distance `< 0.5` studs. Name root `Handle` or `Grip` (avoid substring-search collisions like `"bit"` in `Orbit_*`). Add `TrailTop_Att`/`TrailBottom_Att` (or `Muzzle_Att`), split `EdgeGlow` `Neon` mesh, and keep all held weapon parts **unanchored, `Massless = true`, `CanCollide/CanTouch/CanQuery = false`**.
- **Interactive/hinged props:** One object per moving piece with origin on hinge/axle (`PrimaryPart = Base`, `Lid` on X hinge `OpenAngle = 105 deg`; hub props use `Anim_<name>` + `AnimPivot` + `AnimAxis`). Use invisible primitive box colliders with non-colliding visual meshes.

### Modular Environment Kits and Seeded Placement
- **Grid sizes:** `1` stud (voxels/small), `2` studs (`5.2`-stud interiors), **`4` studs** (default buildings/dungeons, doors `8w x 12h`), `8` studs (`9`-stud avatars, doors `12–14` studs), `16–60` studs (cliffs; `76`-stud walls on `60`-stud pitch overlap seams).
- **Rules:** Keep outer contact faces flat on grid (**no bevels on contact edges**); hide seams with pillars/trims/`0.5`-stud overlap; provide `>= 3` wall variants; never rely on `PivotTo` with a mirrored `CFrame` (author true L/R pieces in Blender); set `PrimaryPart.PivotOffset` (writes to `Model.WorldPivot` are ignored when `PrimaryPart` exists). Note: `MeshPart` with `TextureID`/`TextureContent` ignores `Material` swaps until cleared.
- **Seeded raycast wall-line placer (Luau):**
```lua
--!strict
local Workspace = game:GetService("Workspace")
local function placeWallLine(from: Vector3, to: Vector3, opts: { pitch: number, variants: { Model }, faceToward: Vector3, yawJitterDeg: number?, seed: number? }, parent: Instance): number
	local rng = Random.new(opts.seed or 1)
	local params = RaycastParams.new(); params.FilterType = Enum.RaycastFilterType.Exclude; params.FilterDescendantsInstances = { parent }
	local delta = Vector3.new(to.X - from.X, 0, to.Z - from.Z)
	local count = math.max(1, math.floor(delta.Magnitude / opts.pitch + 0.5))
	local dir, placed = delta.Unit, 0
	for i = 0, count - 1 do
		local p = from + dir * (opts.pitch * (i + 0.5))
		local hit = Workspace:Raycast(Vector3.new(p.X, 2000, p.Z), Vector3.new(0, -4000, 0), params)
		if not hit then continue end
		local base = Vector3.new(p.X, hit.Position.Y, p.Z)
		local side = dir:Cross(Vector3.yAxis)
		if side:Dot(Vector3.new(opts.faceToward.X - base.X, 0, opts.faceToward.Z - base.Z)) < 0 then side = -side end
		local piece = opts.variants[rng:NextInteger(1, #opts.variants)]:Clone()
		piece:PivotTo(CFrame.lookAt(base, base + side) * CFrame.Angles(0, math.rad(rng:NextNumber(-1, 1) * (opts.yawJitterDeg or 0)), 0))
		piece.Parent = parent; placed += 1
	end
	return placed
end
```


## Sculpting Anatomy Creature Cloth and Retopo Craft

Tool-agnostic sculpting and topology rules usable directly in **Blender Sculpt Mode** (free, macOS and Windows) or headless `bpy`:

- **Head & eye anatomy:** block cranial mass and facial mass separately first ("Pacman" profile, never stick features on an undivided egg). Canon: crown-to-hairline `1/6 H`, three equal thirds, eyes at `1/2 H`. Seat eyeballs **high in the orbit** and rotate each eye **`3–7°` outward (~5° kappa angle)**—straight-ahead `90°` eyes look cross-eyed. Upper lid wraps eyeball; upper lip overhangs lower; chin slopes back.
- **Body force chains & landmarks:** only active load-bearing muscles tense; antagonists stay soft. Bony landmarks (sternum, clavicle, acromion, scapula spine, C7, iliac crest) read as *depressions* on muscular builds and *protrusions* on lean ones. Scapula rotates `~30°` at `90°` arm raise. Hand length ≈ chin-to-hairline; middle finger ≈ half the hand.
- **Creature design pyramid:** **Story -> Biology/habitat -> Appeal** (cut spikes that break function). Anchor broad silhouette in a familiar animal metaphor, save alien features for close-up detail, resolve both open and closed mouth articulation, and detail horns straight with odd radial symmetry (`8, 5, 3`) before bending. Break symmetry on **big forms** (skull mass, one orbit, jaw corner, horn angle)—not just surface scars.
- **4 cloth-fold rules:** every fold originates at a **tension point**, **never terminates alone** (must resolve into another fold, seam, hem, or edge), compresses heavily near tension and relaxes outward, and uses 4 tightness types: **drop/curtain**, **diaper/zigzag**, **X compressed**, and **Y split**.
- **Deformation retopology:** always retopologize a **neutral** face (`3–4` concentric eye/mouth loops for games, outer mouth loop climbing the nasolabial fold). Keep limb rings closed with zero spirals. Mask/explode bake danger zones (eyes, mouth, armpits, between fingers, crotch) before Cycles baking so rays never hit opposing surfaces.
- **AI-mesh sculptural cleanup rubric:** treat raw AI/scan meshes as *form reference*, not finished topology. Thicken thin shells before remeshing so hole-fillers do not bridge across; separate fused parts; replace uniform AI noise/balloon surfaces with stated planes, clear tuck/overlap edges (brow over eye, lip over teeth), and quiet rest zones.
- **Headless Blender connected cages:** start custom humanoids from `$ZENITH_MOON_ROBLOX_DEV/scripts/mesh/build_hand.py` (palm + 5 staggered webbed digits + `bridge_wrist_loops()`) and `build_upper_body.py` (open neck/waist/wrist loops, zero booleans).
