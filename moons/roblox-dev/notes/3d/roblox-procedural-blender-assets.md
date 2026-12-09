---
title: Roblox Procedural Blender Assets reference
---

<!-- tldr:start -->
Headless Blender 5 Python procedural Roblox asset reference covering Blender 5.2 API breaks (compositor, Glare, Eevee, bmesh slot tagging, BSDF renames), procedural kit rules, SDF/QuadriFlow stylized creatures with Cycles EMIT painted gradients and rigs, flat-reference and concept-sheet creatures, chibi proportions, modular cabin/shop/tree/weapon recipes, reference-to-model manifest workflows, Blender-built mesh VFX packs translated to Roblox, layered-detail katanas (diamond tsuka wrap, rimmed tsuba, inlays), haori/kimono with real volume, Blender-painted patterns baked through Emission, and the R6/R15 rig reference file.
<!-- tldr:end -->

## Blender 5 Headless Python Gotchas and Kit Rules

### Blender 5.2 Headless API Traps (`blender -b --factory-startup --python build.py`)
- **Compositor & Glare:** `scene.node_tree` is removed -> create a `CompositorNodeTree` group, assign `scene.compositing_node_group`, and add `ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")`. Glare properties moved to node inputs (`gl.inputs["Type"] = "Bloom"`—defaults to `"Streaks"`, `Threshold`, `Strength`, `Size`, `Quality`; guard in `try`).
- **Engine, video, shadows, collections:** Pick `BLENDER_EEVEE` if in enum else `BLENDER_EEVEE_NEXT` (needs GPU; Cycles CPU on headless CI). For MP4 set `image_settings.media_type = "VIDEO"` before `file_format = "FFMPEG"`. Set `light.specular_factor = 0` on fill lights to prevent glossy floor blobs, and `obj.visible_shadow = False` on FX meshes. On opened `.blend` files, link orphan collections to `scene.collection` and recursively set `exclude = False` and `hide_viewport = False` on `view_layer.layer_collection`.
- **Geometry & bmesh:** `create_icosphere(subdivisions=1)` = 20 faces (use `2` for 80). Wrap `bm.faces.new` in `try/except ValueError`. Always flush `bm.to_mesh(mesh); bm.free()`. **Freed-slot trap:** after delete/dissolve, `bm.from_mesh()` reuses freed slots so `bm.faces[n0:]` is wrong—tag old faces (`f.tag = True`) before joining, then process `not f.tag`. Avoid `bpy.ops.uv.sphere_project` headless (compute UVs directly or use `temp_override`).
- **Shaders & process:** Principled BSDF renamed sockets: `Emission Color`, `Emission Strength`, `Coat Weight`, `Sheen Weight`, `Specular IOR Level`, `Transmission Weight` (guard `if name in bsdf.inputs`). Mix (`RGBA`): inputs `6, 7`, output `2`. Use `Light Path > Is Camera Ray` to keep HDRI lighting behind a solid backdrop. `--factory-startup` disables add-ons (`addon_utils.enable`). Seed RNG per asset/section; purge orphans on `200+` asset batches.

### Procedural Model Kit Lessons (Measured Over ~90 Blind Reviews)
- **Radial steps:** Never share one radial count across an object. Below `~18` radial steps (`~20 deg`/ring), close-ups fail shading; use `20–24` steps on hero curves/pommels, `16–18` on grips, `7`-pt domes on rivets—or deliberately facet (`6–8` sides + chamfer).
- **Stylized weapon proportions:** Avoid lanky realistic shafts; use haft radius `0.18–0.23` studs, head `~1/3` total length, shorter haft tapering toward head. Avoid 1-point razor-ribbon blades: use 2-point rounded edge `half_thick = max(0.012, 0.3 * t)` and order profile points strictly (fuller wider than flat folds and fails gate `A17`).
- **Bevel + weighted normals + triangulate:** On gems/vials/lathes, run angle-limited bevel (`0.025–0.03` studs) -> `Weighted Normal` -> `Triangulate` (`min_vertices = 5`, `keep_custom_normals = True` directly after bevel) so pole fans don't become n-gons. Offset coincident lathe poles by `~0.03` studs.
- **Vertex color & Blender 5.2 glTF bug:** Blender 5.2 exports ALL color attributes (`COLOR_0`, `COLOR_1`, ...), making colorway exports look identical—keep **exactly one** color attribute (`"Col"`) on the mesh during export. Warm neutral cream with `~30%` gold and preview in `Standard` view transform.

## Procedural Creatures SDF QuadriFlow and Painted Rigs

### Fused Shells vs Quad Cages and Decimate Trap
- **Method plateaus (measured on scripted creatures, pass bar `8.5/10`):** Voxel remesh + decimate (`4.7/10`, slivers); 22 separate lofted shells (`7.7/10`, seam creases); single fused SDF shell + decimate (`7.0/10`, Workbench cavity exposes decimation triangles and star poles at `4–5k` tris). **Rule:** Smooth creatures require a fused shell + **QuadriFlow / designed quad cage** (+ optional 1 Catmull-Clark subdiv), not triangle decimation.
- **CRITICAL Decimate vertex-group trap:** Blender edge cost scales as `~1 + (2 - w1 - w2) * factor`, and **weight `0` locks a vertex**. Inverting collapses heads to shards while leaving torsos at `53k` tris. Use weights **`0.4` (protect) to `1.0` (free)**, factor `2–5`, never `0`, never invert.

### Stylized SDF + QuadriFlow + Painted Cycles EMIT Recipe
- **Geometry pipeline (measured pet `3,650` tris, `12` bones, passed `8.67/10`):**
  1. Proportions (pass `64/96 px` black silhouette): body `60–70%` length, eyes `30–40%` body height, paired fins/limbs `35–50%` body width splayed forward/out, tail stalk tapered to `20–30%` height with broad fan, median fins low/swept back.
  2. Smooth-union SDF (`k = 0.06–0.14` studs, evaluated at `|x|`) -> surface nets (`0.025` stud grid) -> voxel remesh (`0.9x` step) -> **QuadriFlow** to `2–4k` tris (retry seeds `0–5` for `0` self-intersections). Keep fin half-thickness **`>= 0.6x` quad edge length** (`0.06–0.08` studs) or projection folds fins.
  3. Keep `+X` half -> Newton-project to SDF -> relax tangentially `2x` -> mirror (`0.0` symmetry error). Seat separate eye lens shells (`0.75x` radius depth, `40–45%` into head).
- **UVs & Cycles EMIT bake (`64` samples, `16 px` margin, `1024` Color + `1024` Roughness):** Triangulate before mirroring, unwrap `+X` half, copy UVs to mirror twins (`~210 px/stud`). Bake object-space gradients (top warmth + 3-step posterize blended `35%`, counter-shaded cream belly, cool rim, Voronoi spots, stretched brush noise `(7, 2.2, 7)` `+-12%`, warm AO `#C0603A` distance `0.2` studs—never grey). Fade AO within `1.9` eye radii (`1 - 0.9 * weight`) to avoid dark eye stains. Bake Roughness via EMIT: body `0.55`, fins `0.45`, lips `0.4`, eyes `0.06`.
- **Rig & swim lesson:** `Root` (non-deform) at origin -> `Body` (carries root motion) -> spine/fins (`.L = +X`, faces `-Y`), `8–16` bones, `<= 4` normalized weights. Visible tail stalk must extend **`>= 25%`** of length outside body so swim waves read (hidden bones fail as a rigid stick). Set `CanCollide = false`, `CollisionFidelity = Box`, separate hitboxes; drive loop via `AnimationController > Animator:LoadAnimation()`.
- **Chibi character rules:** Pear/egg body (`~4.2w x 4.5h`), **eyes below vertical midpoint** (`~0.5` height, `~0.45` body width tall) with lower iris crescent + 2 catchlights, curl plumes/ears back, feet `<= 0.15` body height, tilt face slightly up for `10–20` stud follow camera, preview in `Standard` view transform.

## Flat Reference and Concept-Sheet Creature Workflows

### Low-Poly Quadruped From a Flat Reference Sheet
- **Single coordinate transform:** Design in unit space (`+X` forward, `+Y` left) and map to Roblox studs (`-Y` forward, `+Z` up) via one scale factor (`S = 5.6` -> `~8` stud head top): `T(x, y, z) = Vector((S*y, -S*x, S*z))`. Trust side view over front view when flat art conflicts.
- **Remesh + carve pipeline (`~5,000` tris):** Build overlapping superellipse lofts (`e = 2.0–2.2`) -> `REMESH` (`VOXEL`, `voxel_size = 0.009` ~ `0.05` studs; thin features `< 2` voxels melt) -> `SMOOTH` (`factor = 0.6`, `iterations = 8`) -> symmetric `DECIMATE` (`ratio = 2600 / len(polys)`, `symmetry_axis = 'Y'`) -> carve: `triangulate -> dissolve_limit(radians(5)) -> triangulate`, `use_smooth = False`.
- **Palette & UVs:** Assign tilted ellipsoid color regions (broad first, accents last) -> 2-pass neighbor majority filter -> map each face to a tiny non-degenerate triangle (`du = 0.2 / len(PAL)`) inside a `16 px`/swatch sRGB atlas with **`Closest`** interpolation (degenerate point UVs break tangents). Add detail geometry via face-tag `from_mesh` helper.
- **Reach-normalized skinning & treadmill walk:** Score bones by `seg_d / (REACH[bone] * S)` (excluding `Root`, L/R side dead-band `+-0.03`), keep top 2 influences (`1.0` if `d2 > 1.6 * d1`, else `1 / max(d, 1e-4)^4` normalized). 24-frame rotations-only 4-beat walk (`HL 0, FL 0.25, HR 0.5, FR 0.75`; upper swing `+-20 deg`, lower fold `max(0, sin)`, 3-bone tail `7 deg` lagging `0.6 rad`).

### Concept-Sheet Boss Creature Case Study (`~2,000` Tris, `19` Bones)
- **What fails vs what works:** Building creatures from separate primitives looks assembled; **box-model one continuous body+head mass** (subdivided cube pushed to sphere + height profiles -> `triangulate -> dissolve_limit(~4 deg) -> triangulate`), extrude ear tufts out of head, build wings as 3 layered tier plates (coverts, secondaries, primaries) with span UVs, and **paint glowing markings as numpy UV masks** (using `-Y` normal factor to keep chest runes off back)—never model markings as geometry.
- **Rig & Studio gameplay rules:** Reuse standard family bone names (`RootPart`, `Body`, `Neck`, `Head`, `Tail1..2`, `Left/RightWing1..3`, `Upper/LowerLeg`, `Foot`; `Left = +X`, `-Y` front). Rigid 100% weights on beaks/talons/legs; height blend on spine; leading-edge 50/50 blend at wing joints. Recheck head/chest from `30–80` stud low arena camera; attach invisible hitbox parts to bones (skinned collision stays in rest pose); split targetable breakable parts before rigging; replicate state from server and play clips on clients.

## Procedural Architecture Props Trees and Weapons

### Modular Log Cabin (`~13.4k` Evaluated Tris, `8` Shared-Origin Modules)
- **Scale & modules:** Door `3.6 x 7.5` studs (`5`-stud R15), walls `18 x 22`, eaves `12.4`, peak `26`, `50 deg` roof pitch. Export 8 modules sharing origin `(0, 0, 0)`: `Walls` (`4,960`, Box/Hull), `Roof` (`1,572`), `Chimney` (`704`), `Porch` (`3,310`, walkable), `Trim` (`2,052`, non-colliding), `Glow` (`60`, `Neon` + real `PointLight`/`SurfaceLight` in Studio), `Smoke` (`378`, alpha/ParticleEmitter), `Base` (`384`).
- **Gable & snow math:** `T = tan(50 deg)`; underside `zb(x) = Z_EAVE + (XW - |x|) * T`; gable half-width `hw = XW - (z + R - Z_EAVE) / T + 0.15` (stop when `< 2` studs). Seat `5`-sided icicles `0.45` studs into `zb(x)`. Shade snow drifts smooth (not soft-bevel). Run a **whole-cabin BVH shell-connectivity scan** (join evaluated modules -> union-find edges -> `BVHTree.overlap` -> flood-fill from `Base` -> `0` floating shells).

### Stylized Shop Stand, Low-Poly Tree Set, and Forged Weapons
- **Shop stand:** Counter `8.8 x 3.6 x 0.5` at `Z = 3.9` (chest height), min thickness `~0.2` studs, tilts `1–3 deg` (touching parts within `1 deg`), crossed brace length `L = (opening - margin - h * sin(a)) / cos(a)` (`a = 16 deg`), awning slope from anchor vectors `atan2(back.z - front.z, back.y - front.y)` (prevents `+X` sign flip), sine sag `-0.12`, 3D sign text converted `FONT -> MESH`. Always count **evaluated** post-bevel tris (`2`-seg bevel multiplies cubes `~9x`); join by material and use a palette atlas for repeated stalls; Box collider on counter/posts only.
- **Low-poly tree set (origin at trunk base):** Oak `578` tris (`7`-sided flared trunk + 2 branches + 5 displaced `subdiv=2` icospheres), Pine `126` tris (`6`-sided trunk + 5 twisted `8`-sided cones), Birch `506` tris. Fake height lighting subtly (bottom `1/3` dark, top light); Box/Hull collider on trunk only, canopy non-colliding; scatter 5 variants (`scale 0.6–1.5`, random yaw, tilt `<= 4 deg`).
- **Forged concept weapons:** Build blades with a 7-vertex cross-section loop (spine chamfer, flats, edge) and clip tips via `edge_z(s)`/`spine_z(s)` curves; extrude/bevel 2D guard/pommel silhouettes (never tubes/balls); keep moulded grips `<= 60` rings (stays well under `20k` limit). Bake Blender vertex glow attributes to a mask and separate `Neon` glow geometry; widen thin edge glow or add a swing trail so it reads on mobile; place `Handle` root from actual grip geometry.

## Reference-to-Model Pipelines and Luau Manifests

### Reference-Image-to-Static-Model Loop (Original Summary)
- **Workflow:** Inspect a clean front/3/4 reference image (`>= 1000 px`) to lock height (`3.8–4.4` studs), footprint (`3.2–3.6` studs), head-to-body ratio, palette hexes, and inferred back view before writing a single Python build script (`1 unit = 1 stud`, grounded at `z = 0`, facing `-Y`, `+X` character left). Run `5–10` iterative render-and-compare passes checking horizontal silhouette band widths (head/neck/body/legs/feet) across front, 3/4, and back renders; cap parallel Blender jobs at `2–3` workers.
- **Sculpting & baking rules:** Read vertex normals before push-sculpting to avoid surface ripples; keep carved grooves `>= 0.06` studs wide; limit vertex-mask shader layers to `<= 8` (high layer counts break shader compilation); call `view_layer.update()` before reading `matrix_world` on new objects; avoid dots in metaball names (Blender auto-merges shared prefixes). Keep skin/fur roughness `0.7–0.85` and reserve clearcoat for eyes/shoes; force baked metallic to `0` (raw metallic bakes black) and simulate sheen via coat + low roughness. Join repeated tiny parts before decimation so per-part floors don't exhaust the `~16k` target (`20k` hard cap), and convert floating FX (flames/sparkles) into attached solid geometry.
- **Studio delivery & runtime helpers:** Upload baked `1024` Color/Normal/Roughness PNGs via `upload_image` (recording Image IDs under the **owning group** for group games; expect brief moderation delay) and import the single-mesh FBX/GLB. Assemble each model via `execute_luau` with an invisible `Root` `PrimaryPart` whose `PrimaryPart.PivotOffset` sits at the soles (`WorldPivot` is ignored when `PrimaryPart` exists), body facing `-Z`, and back up replaced models cleanly. For pedestals, measure world-up top faces (cylinder pads have sideways local Y) and honor an explicit `Facing` attribute; position `ViewportFrame` portrait cameras in front of `-Z`; apply rarity variants by tinting **`SurfaceAppearance.Color`** (never recoloring `MeshPart.Color` on a textured mesh).

### Code-Driven Art Manifest Pattern (Original Summary)
- Register headless Blender prop/icon builders by name with metadata (`texture` size, `collide = Box | Hull | Default`, baked procedural paint + AO vs untextured `Neon`/`Glass` solid parts, origin at ground center). Track file hashes alongside uploaded Roblox asset IDs in a manifest JSON so changed assets are flagged for re-upload, and generate deterministic Luau lookup tables (`Art.luau`, `UiAssets.luau` with 9-slice margins) consumed by a runtime factory that builds and caches `MeshPart`s via `AssetService:CreateMeshPartAsync`. Pack multi-prop batches into one FBX/GLB for Studio Import 3D when Studio mesh-upload APIs are unavailable, then harvest `MeshId`s via `execute_luau`.

## Procedural Mesh VFX Packs and Presentation Translation

### Blender-Built Mesh VFX Packs (`Merge Meshes = Off`)
- **Procedural alpha textures:** Generate 2D fractal/domain-warped noise in numpy (horizontally tiled for rings) and write PNGs via `bpy.data.images` + `pixels.foreach_set`, then upload via `upload_image`.
- **Four reusable VFX archetypes:**
  - *Crescent slash:* dark + glow + core arc ribbons (`U` along arc, `V` across) + wisps + afterimages + shards + streaks.
  - *Impact burst:* scorch disc + 3 radial shock rings (`V` radial) + 2 shard tiers + light pillar + smoke + crossed flash cards.
  - *Fire aura:* rune circle + ground burn + `3–4` nested flame shells (`V` height-warped) + core column + swirl ribbons + embers.
  - *Lightning strike:* 2 perpendicular crossed ribbons + branches + ghost bolt + sigil ring + pillar + cracks + sparks.
- **Roblox runtime rules:** Import with **`Merge Meshes = Off`** so layers animate independently; set `Anchored = true` and `CanCollide/CanTouch/CanQuery = false` on all VFX meshes. Spawn client-side from one lightweight remote/attribute event, pool and reuse instances, drive all layers in **one `RunService` loop** (not 30 `Tween`s/swing), provide `2–3` layer mobile variants, share/recolor textures, offset stacked transparent shells slightly to prevent depth-sort flicker, and honor reduced-flash toggles.

### Dash Presentation and Showcase-to-Roblox Translation
- **R15 dash timing & Roblox mapping:** `48` frames @ `24 fps` (`~12` frames @ `60 fps` dash travel of `17` studs cubic ease-out, `0.35`-stud hop, `+22 deg` torso lean / `-22 deg` head counter-rotation). Map Blender layers to Roblox: depsgraph-baked afterimages (offset by `y - bake_y`) -> anchored tinted/`Highlight` clones; ribbons (`u^1.6` fade) -> `Beam`/`Trail`; speed lines (`1f` flash + `9f` fade) -> stretched particles; burst ring/shards/dust -> tweened mesh ring + `ParticleEmitter`s; dash light -> root `PointLight`; camera shake (`<= 0.18` studs) -> dashing player's client only.
- **Showcase render caveats:** Blender `Object` coordinates are mesh-space pre-rotation (a disk rotated `90 deg` still has `Z = 0`). Volumetrics, polar vortex shaders, and `48k`-tri showcase gates do not transfer—rebuild mood with `Lighting` `Atmosphere`/`Bloom`/`DepthOfField`/`ColorCorrectionEffect`/`Neon`/`Beam`. Verify thumbnails at **`150 px` width**, lift darkest navy + subtle grain to prevent mobile compression banding, and never ship misleading Eevee renders that misrepresent live Roblox gameplay.

## Layered-Detail Katanas and Weapon Hardware

### Stacked Geometry, Straight-First Arc, and Blade Anatomy
- **Rule:** every silhouette detail is raised/inset geometry (wraps, rims, collars, rivets, inlays); sub-`0.03`-stud relief (micro-scratches, woven habaki, flat hamon) bakes to `1K` PBR (`ColorMap`, `RoughnessMap`, `MetalnessMap`, OpenGL `NormalMap`). Never use photos/downloads as textures: author via node math, Python `foreach_set` pixel masks (sharp anime stripes/saya clouds), or `FONT`-to-mesh kanji (`0.002` studs), then bake.
- **Straight-first + ONE shared world-space arc:** build ALL parts straight along `+Z` (blade, habaki, seppa, tsuba, fuchi, tsuka, wraps, kashira, saya), then bend every vertex together on one circular arc centered at `TSUBA_Z`: `R = 1/(2*k)`, `theta = (z - TSUBA_Z)/R`, `y' = R - (R - y)*cos(theta)`, `z' = TSUBA_Z + (R - y)*sin(theta)`. **Measured trap:** never use per-object `SimpleDeform (BEND)` across separate parts—Blender normalizes angle per object bounding box and parts drift apart. Never leave the handle straight while bending only the blade.
- **Blade (`1 unit = 1 stud`, `+Z` blade, `-Y` cutting edge, origin at grip center):** sweep 7-pt shinogi-zukuri profile (`mune`, upper flats, `shinogi`, `ha`), add a **`ha-machi`/`mune-machi` shoulder step** at the habaki seat (`f ~ 0.045`), taper width `16–22%`, and form an **asymmetric `kissaki`** (last `12%`: `mune` continues smoothly, `ha` sweeps up via `t^1.65`—never a symmetric spear tip). Set **`e.smooth = False` (`Mark Sharp`)** on `mune`, `shinogi`, and `ha` loops + `WeightedNormal(keep_sharp=True)`.
- **Pre-bend UV trap:** store straight `(Y, Z)` in auxiliary `UVMap_Straight` so procedural wave hamons follow the curved edge, bake `1K` onto `[0, 1]` `UVMap`, then **delete `UVMap_Straight`** before export so only 1 UV set remains.
- **Stylized R6 scale (`5`-stud avatar):** total `~4.6` studs, blade `3.35`, width `0.195–0.205`, thickness `0.052–0.06` (slight X/Y boost for blocky R6 arms), `k = 0.019`; tsuka `1.16–1.18`, oval `rx = 0.078–0.088`, `ry = 0.104–0.112`, `4.5–6%` waist; tsuba `R = 0.39–0.42`, thickness `0.048–0.068`.

### Tsuba Contrast and Modular Crossing-Ring Tsuka-Ito (Verified Blender 5.3)
- **Tsuba:** thick beveled metallic rim (`Pointiness` highlight + `AO` crevices) around a **dark matte/satin recessed panel** reads hand-crafted even in low-poly. Loft 8 rings from a polar outline (mokko notched box, quatrefoil `r = R*(0.62 + 0.38*|cos 2a|^0.6)`, or 8-blade wind-pinwheel alternating `r_inner` valleys and skewed `r_outer` tips); face height `0.50–0.55x` rim height; tuck inner panel `<= 0.16 * R` under `Seppa`. Add `Bevel` (`0.0035–0.006`, 2 segs) + `Weighted Normal`, plus radial spokes or dark sockets + gold dome rivets.
- **Modular crossing-ring tsuka-ito (replaces loose double helix):** a 2–3 turn helix leaves wide gaps. Sweep tight interlocking diagonal pleated rings `z(a) = zc +- 0.48 * unit_h * sin(a)` (or array 1 mirrored/subsurfed diamond unit at `Relative Offset 0.90–0.98`, `Mirror` above `Solidify`, hidden inner faces deleted). For 3-zone handles (e.g. white tape ends + central diamonds), use `12–14` flat cloth-tape bands (`0.0065 -> 0.0095`, not puffy rings) on the ends and `5` crossing-ring units in the middle.

```python
def modular_diamond_ito(bm, z0, z1, n_diamonds, radii_fn, t=0.0155, a_segs=32):
    uh = (z1 - z0) / n_diamonds
    up = (-0.50, -0.33, -0.16, 0.0, 0.16, 0.33, 0.50)
    pleat = lambda u: t * math.sqrt(max(0.0, 1.0 - (2*u)**4)) * (0.68 + 0.32*math.cos(6*math.pi*u))
    for d in range(n_diamonds + 1):
        zc = z0 + d * uh; rx, ry = radii_fn(zc)
        for vs, lift in ((1.0, 0.0), (-1.0, 0.004)):
            rings, bw, sl = [], uh * 0.56, uh * 0.48
            for i in range(a_segs):
                a = 2*math.pi*i/a_segs; ca, sa = math.cos(a), math.sin(a)
                n = Vector((ca/rx, sa/ry, 0)).normalized()
                zp = max(z0-0.002, min(z1+0.002, zc + vs*sl*sa))
                an, ap = 2*math.pi*((i+1)%a_segs)/a_segs, 2*math.pi*((i-1)%a_segs)/a_segs
                pn = Vector((rx*math.cos(an), ry*math.sin(an), max(z0-0.002, min(z1+0.002, zc+vs*sl*math.sin(an)))))
                pp = Vector((rx*math.cos(ap), ry*math.sin(ap), max(z0-0.002, min(z1+0.002, zc+vs*sl*math.sin(ap)))))
                side = (pn - pp).normalized().cross(n).normalized()
                if side.z < 0: side = -side
                b = Vector((rx*ca, ry*sa, zp)) + n*(0.004 + lift)
                rings.append([bm.verts.new(q) for q in [b + side*(u*bw) + n*pleat(u) for u in up] + [b - n*0.003]])
            m = len(rings[0])
            for i in range(a_segs):
                r0, r1 = rings[i], rings[(i+1)%a_segs]
                for j in range(m): bm.faces.new((r0[j], r0[(j+1)%m], r1[(j+1)%m], r1[j]))
```

### Forged Weapon PBR, 1K Baking, and Studio Delivery
- **Forged metal:** `Pointiness` (`ColorRamp 0.48 -> 0.56`) edge tint + `AO` (`Distance 0.08`, multiply `0.45`) + `Noise` roughness (`0.18–0.36`, never mirror `0.0` or pure black `0,0,0`—use `0.022–0.04`). Woven `Habaki`: multiply `Wave (Z)` x `Wave (Y)` (`Scale ~60`) -> `Bump (0.40)` -> OpenGL Normal.
- **1K split & bake:** Roblox downscales `2K` to `1K`; split hero weapons into 2 UV/material sets (`Blade` + `Handle/Guard`). Bake `Color`/`Roughness`/`Metalness` via **`Emission` (`EMIT`)** and `Normal` via **`NORMAL` Tangent OpenGL `+X/+Y/+Z`**, then pack, rewire, and remove auxiliary UV maps before GLB/FBX export.
- **Studio delivery:** deliver complete (`<weapon>_complete.glb`) + divided (`parts/*.glb`) exports (see QA/Baking section for the white-mesh procedural trap); weld non-colliding `Massless` parts to grip-origin `Handle` (`RightGripAttachment` at Right Arm `(0, -1, 0)`) + one Box hitbox for the blade.

## Blender-Painted Garments and the Roblox Rig Reference

### Rig Reference File (R6/R15 Male and Female `.blend`)
- The user supplies the rig file; ask for its path and never copy it into a pack or a repo. Append it next to the work, never open it over the user's scene: `with bpy.data.libraries.load(path, link=False) as (src, dst): dst.collections = ["R6 Male"]` (also `R6 Female`, `R15 Male`, `R15 Female`), then link the collection, set `hide_select = True` and `display_type = "WIRE"` on its objects. Skip the author's leftover collections (`ND.*`, `ND._Utils`, `Text DELETE ME`).
- What the common community file holds (measured): static meshes only, no armature and no weights; `1 unit = 1 stud`; all four rigs overlap at the origin, so show one at a time. Origin is the R6 torso area: torso `2 x 1 x 2` centered at `z = 0.45` (spans `-0.55` to `1.45`), head center `z = 1.95`, feet at `z = -2.55`. **Only the right arm and right leg exist** (at `-X`); add a Mirror modifier on X about the world origin for the left side. R15 parts are named `R15M_*` / `R15F_*` (`Up_Torso`, `Low_Torso`, `RArm_Top/Mid/Low`, `Leg_Top/Mid/Low`, `Head`). Render a front view once to confirm which side faces `-Y` before fitting anything.
- Use it as a scale and fit mannequin: weapon grip at the R6 hand (`x = -1.5`, `z = -0.55`), garment shells offset from the torso and arms, collision checks against limbs. It has no cages, so it cannot validate R15 layered clothing; use the official Roblox cage templates for that (notes title="Roblox Avatars and UGC reference" section="Layered Clothing Pipeline Cages and WrapLayer").

### Haori and Kimono With Real Volume
- **R6 cannot wear layered clothing.** On R6 the garment is rigid accessories: a torso shell welded to `Torso` and one sleeve per arm welded to each arm (`Right/LeftShoulderAttachment` moves with the arm), so sleeves follow the swing. On R15 either the same rigid split or a caged layered garment.
- **Build in layers, each its own mesh or material:** body shell (torso box offset `0.08` studs, open front gap `0.3`, length to mid-thigh), wide hanging sleeves (`1.3 x 1.1 x 1.6` boxes hanging from the shoulder line, mouth opening inset), collar band `eri` (`0.12` wide, `0.04` proud, running down both front edges and around the neck), hem band and sleeve cuffs (`0.03` proud), optional `himo` cord with two knot tassels, optional sash. Solidify the shell `0.04`, bevel open edges `0.01`.
- **Folds are geometry:** add vertical and diagonal edge loops and push `4–8` **marked diagonal/triangular fold creases** running from the shoulder/underarm down to the hem (`0.03–0.06` studs, deeper toward the hem—not just gentle sine ripples), then Subdivision level 1 and Weighted Normal. Split left/right torso halves by UV/material for asymmetric anime haori (e.g. repeating brocade/pattern on one half, large emissive crest or dragon on the other). For a softer drape, pin the shoulder vertex group and run a short Cloth simulation (`20–40` frames) against the rig mesh as a collision object, then apply. Keep each rigid piece `<= 4,000` tris.
- **Emblems in relief:** draw a crest or dragon as a Curve, convert to mesh, extrude `0.01–0.02`, Shrinkwrap it onto the shell (`Project`, offset `0.005`), and give it its own material. Glow is a separate `Neon` part or a bright emissive material on that relief, not a painted glow.

### Painting and Baking in Blender (No Image Prints)
- Patterns come from node math on the UVs: checker `ichimatsu` = Checker Texture on scaled UVs; wave scales `seigaiha` = tile the UVs (`fract(uv * n)` with row offset `0.5` on odd rows), ring stripes from the distance to the tile's bottom-center, clipped by the circle; hemp leaf `asanoha` = mirrored triangle tiling via `fract` and `abs`; clouds and flames = Noise / Voronoi masks posterized with Color Ramp (Constant). Hand touches go in Texture Paint mode on the baked map.
- Wear and depth: `Geometry > Pointiness` through a Color Ramp (`0.45 -> 0.6`) for edge highlight and cavity dirt, plus AO; fabric weave as a Wave/Noise Bump baked to a normal map.
- **Bake through Emission.** Smart UV Project (`66 deg`, margin `0.02`) or seams, one image node active, Cycles `16–64` samples, margin `16 px`. Route the final color into an Emission shader and bake `EMIT` (Base Color, Roughness as grey, masks); bake `NORMAL` for the bump. **Measured trap:** baking `DIFFUSE` color on a metallic material returns an all-black map; the Emission route bakes correctly. Restore the Principled link after baking. Typical maps: `1024` Color, Normal, Roughness, Metalness into `SurfaceAppearance`, `MeshPart.Color` white.

## Blender 5.3 Asset QA Gate and Cycles Baking

### Mandatory Pre-Export QA Gate (Numbers + Visual Inspection)
- Never assume a generated or edited mesh is correct—run automated checks AND visually inspect renders (side ortho, 3/4 hero, close-ups of joints/wraps, and exploded or per-object-color views) before delivering. Fix every error before export.
- **Automated mesh checks & fixes:**
  - `zfighting` / `back_to_back`: offset overlapping shells `>= 0.002–0.005` studs along normal or delete hidden touching faces (avoids bake artifacts and wasted tris).
  - `floating` shells: BVH connectivity check (`0` unintended detached islands).
  - `inside_out_islands` / negative scale: run `transform_apply(rotation=True, scale=True)` (negative scale flips normals on export) and `bmesh.ops.recalc_face_normals`.
  - `nonmanifold_edges` / `wire_edges` / `boundary_edges`: `delete_loose`, fill/cap open holes before baking (open holes corrupt `AO` and `Curvature`).
  - `degenerate_faces` / `duplicate_verts`: `dissolve_degenerate(dist=1e-4)` and `remove_doubles(dist=1e-4)`.
  - `uv_maps`: verify `>= 1` UVMap in `[0, 1]`, delete auxiliary pre-bake UVs (e.g. `UVMap_Straight`), and verify evaluated post-modifier tris `<= 20,000`/mesh.

### High-to-Low and Procedural Cycles Baking Rules
- **UV & triangulation rules:** every hard edge on a baked low-poly mesh must be a UV seam (never put a sharp edge inside a UV island). Offset mirrored/stacked UV islands by **`+1.0` in U** during baking so they don't overwrite each other (they still sample `[0, 1]` at runtime). Pad UV islands `>= 8–12 px` at target resolution. Triangulate the low-poly identically to export before baking normals.
- **Exploded bake & rays:** for multi-part assemblies (katana blade/habaki/tsuba/tsuka), either bake per `_LP`/`_HP` pair or temporarily **explode matching pairs** along an axis so neighboring parts never project onto each other. Set ray `extrusion = ~2%` of the low-poly diagonal and `max_ray_distance = 2 * extrusion`; on thin blades or sharp concave corners where uniform extrusion misses or ghosts, bake with an inflated **Cage** copy of the low-poly mesh.
- **Color spaces & sample counts:**
  - `ColorMap` / `ID`: `sRGB`, baked via `EMIT` override (`16` samples).
  - `RoughnessMap` / `MetalnessMap`: `Non-Color`, baked via `EMIT` override (`16` samples).
  - `NormalMap`: `Non-Color`, Tangent space, **OpenGL `+X/+Y/+Z`** (`16` samples).
  - `AO`: `Non-Color`, `64–128` samples (high-poly only, no ground unless contact AO is wanted).
  - `Curvature`: `Non-Color`, `0.5` = flat (white convex, dark concave; drives forged edge wear).
- **White-mesh glTF/FBX export trap & dual delivery:** Blender's glTF/FBX exporter **drops unbaked procedural nodes** (`Noise`, `Wave`, `Pointiness`, `AO`, `Mix`) linked to `Principled BSDF`, turning those parts **plain white `(1,1,1)`** in Roblox Studio. Before exporting, every material MUST use either baked `TEX_IMAGE` maps OR clean scalar `Base Color`/`Roughness`/`Metallic` with zero procedural links. Deliver **both** a complete assembled GLB (`<asset>_complete.glb`, ready for one-click Studio `Import 3D` -> `Model` with `MeshPart` + `SurfaceAppearance` children) **and** divided modular GLBs (`parts/*.glb`) + `textures_1k/*.png` for reference and reuse.
