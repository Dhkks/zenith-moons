---
name: roblox-procedural-blender-assets
description: Build procedural Roblox 3D assets in headless Blender 5 Python including kits, stylized creatures (SDF/QuadriFlow/painted gradients/rigs), flat-reference and concept-sheet creatures, chibi characters, modular buildings, props, trees, forged weapons, layered-detail katanas, haori/kimono garments painted in Blender, reference-image-to-model pipelines, and Blender-built mesh VFX packs. Use when writing headless Blender 5 bpy scripts, debugging Blender 5 API breaks, generating procedural Roblox models, or translating Blender VFX/renders to Studio.
---

# Roblox Procedural Blender Assets

Generate repeatable, gate-tested Roblox props, creatures, buildings, weapons, and mesh VFX in headless Blender 5 Python (`blender -b --factory-startup --python build.py`), then translate shaders, rigs, pivots, and effects cleanly into Roblox Studio.

## When to use

- Writing headless Blender 5.x Python build scripts (avoiding Blender 5 compositor, Glare, Eevee, bmesh freed-slot, and Principled BSDF API gotchas).
- Building procedural stylized creatures via SDF + surface nets + QuadriFlow + mirror + Cycles EMIT painted gradients, or voxel-remeshed low-poly creatures from flat reference/concept sheets.
- Scripting parametric modular buildings (gable roof math, zero floating shells), stylized shop stands, tree sets, forged weapons, or iterative reference-image-to-Roblox-model loops.
- Modeling katanas, swords, guards, wrapped grips, haori, kimono or other anime gear with stacked 3D detail on the R6/R15 rig reference.
- Authoring procedural mesh VFX packs (slashes, bursts, fire auras, lightning, dash presentations) in Blender and porting them to client-side Roblox instances.

## Rules

- **Detail is stacked geometry, color is baked `1K` PBR from Blender.** Wraps, rims, collars, inlays, rivets, folds, and emblems are separate raised or inset parts over the base, never a smooth mesh with a pattern on it. For katanas, model ALL parts straight first and curve them together with one shared world-space arc (never per-object `SimpleDeform`), use modular crossing-ring wraps instead of loose helices, mark `shinogi`/`ha` sharp, and build forged metal via `Pointiness` + `AO` + `Noise` roughness. Never put photos, screenshots or downloaded images on a model as textures: build patterns from node math, crisp pixel masks, or Texture Paint, then bake `1K` `ColorMap`/`RoughnessMap`/`MetalnessMap` through `Emission` + OpenGL `NormalMap`, deleting any auxiliary pre-bake UV layers so every exported mesh keeps exactly 1 `UVMap` in `[0, 1]`.
- **Never destroy a live Blender session and always use headless Blender 5 APIs.** Run `blender -b --factory-startup --python <script>.py`, seed RNG per asset/section, never call `read_factory_settings` on an open user scene, use `scene.compositing_node_group` (not removed `scene.node_tree`), and tag existing bmesh faces (`f.tag = True`) before `bm.from_mesh()` so freed-slot reuse never miscolors joined geometry.
- **Avoid Blender 5.2 glTF multi-attribute and decimation traps.** Keep **exactly one** color attribute (`"Col"`) on a mesh during glTF colorway export (Blender 5.2 exports all `COLOR_0/1/...` slots). For Decimate vertex groups, use weights **`0.4–1.0`** (factor `2–5`), never `0` (weight `0` locks vertices!) and never invert.
- **Keep procedural geometry smooth where required.** Smooth stylized creatures need a designed quad cage or QuadriFlow + Newton-projection + mirror (`0.0` symmetry error), not decimated triangle soup. Ensure thin fins/limbs have half-thickness **`>= 0.6x` quad edge length** (`~0.06–0.08` studs at `3–4k` tris on a `4`-stud body) or projection folds them.
- **Translate Blender shaders, rigs, and renders explicitly to Roblox.** Blender procedural shaders, vertex attributes, HDRIs, and Eevee volumetrics do not transfer: bake to `ColorMap` + `RoughnessMap` (or grayscale masks) + separate `Neon` parts, import VFX with **`Merge Meshes = Off`**, and never use misleading high-poly Eevee showcase renders as Roblox game thumbnails.
- **Validate whole assemblies, not only individual pieces.** Run a whole-model BVH shell-connectivity scan (`0` floating shells), count **evaluated** post-bevel triangles (`<= 20,000`/mesh), render `Standard` view transform previews for pastels, and verify black silhouettes against concept sheets before exporting.

## Workflow

0. **Use the open Blender when the Orbit has the Blender MCP.** `search_tools "blender"`, then `call` server `Blender`: `get_objects_summary` to read the scene, `execute_blender_code` to create and edit objects in the user's open Blender (assign a JSON dict to `result` to return data), `get_screenshot_of_window_as_image` to review. Before exporting, run the cost check (notes title="Roblox Asset Import and Optimization reference" section="Mobile Mesh Optimization Instancing and Budgets") through `execute_blender_code` and fix any mesh over budget. Run long generators headless with `execute_blender_code_for_cli` on a saved `.blend`, and never wipe the user's scene.
1. **Author, render, and self-critique the headless Blender generator.** Structure the build in studs (`1 unit = 1 stud`, `-Y` forward, `+Z` up, grip/bottom-center origin), generate geometry with deterministic per-section seeds, bake `1K` Cycles `EMIT` + OpenGL `NORMAL` textures (`16–64` samples, `12–16 px` margin), and render multi-angle + close-up + exploded review sheets. **Always inspect the rendered PNGs** against the user's reference image and iterate at least once to fix silhouette, proportion, wrap/seam, or UV-bake defects before delivering.
2. **Gate and export clean assets.** Run the Asset QA gate (`zfighting`, floating shells, normals, `remove_doubles`, single `UVMap` in `[0, 1]`, evaluated tris `<= 20,000`/mesh) and export GLB (`export_apply=True`, `export_yup=True`, `export_vertex_color='ACTIVE'`) or FBX (`FBX_SCALE_UNITS`), splitting glow/emissive parts and VFX layers so Studio can animate and light them independently.
3. **Upload and assemble in Studio via MCP.** Upload baked textures and icons with `upload_image`, import/insert meshes (`insert_asset` or Studio 3D Importer; or prototype natively with `generate_mesh` / `generate_procedural_model` / `generate_texture`), and run `execute_luau` to set `PrimaryPart.PivotOffset` at feet/base, `MeshPart.Color = white`, `SurfaceAppearance` maps, and non-colliding VFX flags.
4. **Wire runtime VFX, animations, and manifest tables.** Use `script_read` and `multi_edit` to build Luau asset registries, client-side pooled VFX loops (`RunService`), `SurfaceAppearance.Color` rarity tints, and `AnimationController > Animator` loops, then verify in-game lighting, silhouettes, and framing with `start_stop_play`, `screen_capture`, and `video_capture`.

## References

- Layered-detail katanas, rimmed tsuba, diamond tsuka wrap generator, and weapon delivery: notes title="Roblox Procedural Blender Assets reference" section="Layered-Detail Katanas and Weapon Hardware"
- Complete tested katana + saya generator to adapt (shared arc, pinwheel tsuba, crossing-ring ito, 1K bakes, complete and divided GLB export); read every code part in order: notes title="Roblox Katana Reference Generator" section="How to Use the Katana Reference Generator"
- Automated Asset QA gate, exploded baking, ray extrusion/cage, and PBR map color spaces: notes title="Roblox Procedural Blender Assets reference" section="Blender 5.3 Asset QA Gate and Cycles Baking"
- R6/R15 rig reference file, haori/kimono with real volume, procedural patterns, and Emission baking: notes title="Roblox Procedural Blender Assets reference" section="Blender-Painted Garments and the Roblox Rig Reference"
- Blender 5 headless Python API gotchas and procedural model kit lessons: notes title="Roblox Procedural Blender Assets reference" section="Blender 5 Headless Python Gotchas and Kit Rules"
- SDF/QuadriFlow stylized creatures, Cycles EMIT painted gradients, light rigs, and chibi rules: notes title="Roblox Procedural Blender Assets reference" section="Procedural Creatures SDF QuadriFlow and Painted Rigs"
- Flat-reference low-poly quadruped and concept-sheet boss creature workflows: notes title="Roblox Procedural Blender Assets reference" section="Flat Reference and Concept-Sheet Creature Workflows"
- Modular log cabin, shop stand, low-poly tree set, and forged weapon recipes: notes title="Roblox Procedural Blender Assets reference" section="Procedural Architecture Props Trees and Weapons"
- Reference-image-to-model iterative pipelines and Luau asset manifest patterns: notes title="Roblox Procedural Blender Assets reference" section="Reference-to-Model Pipelines and Luau Manifests"
- Procedural Blender mesh VFX packs, R15 dash presentation, and Eevee-to-Roblox translation: notes title="Roblox Procedural Blender Assets reference" section="Procedural Mesh VFX Packs and Presentation Translation"
