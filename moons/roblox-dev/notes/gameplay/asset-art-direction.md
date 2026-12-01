---
title: Asset Art Direction reference
---

<!-- tldr:start -->
Roblox visual asset direction and QA reference: structured Studio MCP asset pipeline and invariant prompt-card blocks, 10 concrete visual-system axes, 3-distance review and style drift checklist, 3x3 seamless texture/9-slice UI/3D mesh topology/pivot/PBR/collision-proxy/LOD gates, and license provenance recordkeeping rules.
<!-- tldr:end -->

## Asset Pipeline and Prompt Structure

Choose the production path by asset class before calling generation or import tools:

| Asset Need | Recommended Roblox Pipeline |
|---|---|
| Tileable surface / `MaterialVariant` | Lock palette & texel density -> `generate_material` / `generate_texture` -> verify `3×3` tiling seams -> check lighting response in Studio |
| 3D prop / hero `MeshPart` | Lock silhouette, stud footprint & pivot -> `generate_mesh` or DCC (Blender) -> clean topology/UVs/normals -> set simplified collision proxy & `RenderFidelity` -> inspect in Studio |
| UI ornament, frame, or icon | Keep text & focus states code-native in `ScreenGui`; author 9-slice (`ScaleType.Slice` + `SliceCenter`) panels and consistent icon sets; upload via `upload_image` |
| Existing asset family edit | Reference the approved seed; explicitly lock what stays unchanged and vary one dimension per pass |

### Invariant Prompt Card for Coherent Families

When calling `generate_texture`, `generate_material`, or `generate_mesh`, keep shared direction blocks identical across a family and swap only `SUBJECT`:

```text
ROLE: production Roblox game asset for [gameplay role]
SUBJECT: [specific prop, surface, or icon]
VIEW/SCALE: [footprint in studs / tile scale / icon framing]
ART DIRECTION: [shape language], [semantic palette roles], [surface material], [edge treatment]
GAME-SCALE READ: [primary silhouette and focal details that must survive at camera distance]
LOCKS: preserve [proportions, palette swatches, texel density, neutral unbaked lighting]
EXCLUDE: baked text, labels, watermarks, UI chrome, cast shadows baked into albedo
```

## Visual System and Drift Control

Replace subjective adjectives ("cool", "cinematic", "high quality") and living-artist references with measurable constraints across 10 axes:

| Axis | Decision to Lock |
|---|---|
| **Shape** | Rounded/friendly vs angular/hostile vs chunky/stylized silhouettes |
| **Silhouette** | Key features that must stay readable at native camera distance |
| **Value** | Value contrast bands; playable foreground reads cleanly in grayscale against environments |
| **Color** | Distinct semantic roles for neutral world, interactive objects, hazards, rewards, and UI accents |
| **Edge** | Hard bevels, clean vector UI, crisp painted planes, or soft realistic falloff |
| **Material** | Clear roughness/metalness separation between wood, metal, stone, cloth, foliage, and VFX |
| **Light** | Consistent lighting mood and strict policy against baking directional shadows into albedo |
| **Detail** | Concentrated at focal points; keep low-contrast rest areas behind characters and projectiles |
| **Camera** | Viewing distance, FOV, and proportion scale (studs per character height) |
| **Motion** | Snappy vs weighty deformation limits in animation |

### Three-Distance Evaluation and Drift Signals

Approve assets only after checking all three views: (1) **Native game/thumbnail scale** (identity and gameplay role read instantly), (2) **Working close-up** (seams, alpha fringes, UVs, normals), and (3) **Real gameplay context** (under actual `Lighting`, effects, and HUD).

Watch for drift across a batch: shifting proportions/limb thickness, mismatched outline/bevel weights, conflicting baked highlight directions, muddy palette creep, escalating noise density on newer assets, or inconsistent icon styles (filled vs outlined). Whenever drift appears, discard the drifted derivative and branch again from the original approved seed.

## Textures UI Art and 3D Quality Gates

### Seamless Textures and UI Art

- **Tileable surfaces:** Test every repeating texture in a `3×3` grid at both full size and minified camera distance to spot seam lines or obvious repeating landmarks.
- **UI icons & 9-slice panels:** Keep dynamic text, badges, and interactive states in Roblox GUI code (`roblox-ui-systems`). Design resizable frames for `Enum.ScaleType.Slice` (`SliceCenter`) and verify stretched corners at narrow and wide widths; verify transparent alpha edges have no dark/white halo fringes.

### 3D Mesh, PBR, and Collision Gates

- **Geometry & pivots:** Zero non-manifold edges, internal unseen faces, or inverted normals. Set `PivotOffset` intentionally at the gameplay anchor (floor center for props, hinge edge for doors, grip point for weapons) and match Roblox stud scale and `-Z` forward / `+Y` up conventions.
- **Materials & PBR (`SurfaceAppearance`):** Keep texel density consistent across props; avoid baking lighting into `ColorMap`; check normal-map green-channel orientation (OpenGL vs DirectX) in Studio; size textures to on-screen coverage (`512–1024 px` typical for props, `2048 px` max for heroes/atlases).
- **Collision & LODs:** Never use `Enum.CollisionFidelity.PreciseConvexDecomposition` on decorative clutter—prefer `Box`, `Hull`, or invisible simplified collision parts (`CanCollide = true`, `Transparency = 1`) paired with `CanCollide = false` render meshes. Set `RenderFidelity = Enum.RenderFidelity.Automatic` and check silhouette preservation at distance.

## Asset Rights and Provenance

Maintain a lightweight provenance record in the project manifest for every shipped texture, mesh, sound, and icon (keep purchase receipts/private account data outside public repos):
- **Manifest fields:** Stable asset ID + Roblox asset ID, creator/vendor URL or generation tool/model/version, acquisition date, license name/version + saved terms link, required attribution text, commercial/modification/redistribution restrictions, derivative edits, and reviewer approval.
- **Verification rules:**
  1. Never treat "free", "royalty-free", search-engine results, or model output as an automatic commercial license—verify terms at the original source.
  2. Check whether marketplace licenses permit raw source redistribution separately from shipping inside a published Roblox experience.
  3. Preserve attribution through texture packing, renaming, and edits.
  4. Flag unclear or commercially sensitive licensing ambiguities for explicit human legal review before shipping.

## Blender Blockbench FBX Bevels and Environment APIs

### Blender, Blockbench, FBX, and Bevels

- **FBX export to Roblox:** FBX injects centimeter scale—in Blender set `Apply Scalings: FBX Unit Scale` (leave other scales at `1.0`; do not stack fixes) or export **GLB** instead. Turn **`Add Leaf Bones` OFF**, apply modifiers, and set **`FBX Smoothing: Normals Only`** to prevent smeared shading in Studio.
- **Blockbench & pixelated textures:** Never import Blockbench ASCII FBX into Blender—export **glTF/GLB or OBJ**. If pixel-art textures look blurry in Roblox due to bilinear filtering on `MeshPart.TextureID`, switch to a `SurfaceAppearance` `ColorMap` with **`ResampleMode = Enum.ResamplerMode.Pixelated`**.
- **Color space & headless Blender:** Never feed Roblox `Color3` sRGB numbers into Blender shaders as linear RGB (convert sRGB -> linear first). Move heavy Blender renders or modal operators to `blender -b` to avoid Blender MCP timeouts.
- **Bevels & shading:** Bevels thinner than `2 px` at play distance vanish—size bevels to `>= 2–3 px` at play distance (`1–6%` of form size, doubled on landmarks). Apply object scale before beveling, use a `1`-segment chamfer on flat-shaded faceted assets (`3` segments create stepped strips), and apply **Harden Normals** or a **Weighted Normal (Face Area)** modifier so smooth-shaded bevels do not look inflated/dark.

### Environment Lighting and Particle `Emit` APIs

- **`Atmosphere` vs legacy Fog:** Parenting an `Atmosphere` (`Density`, `Offset`, `Color`, `Decay`, `Glare`, `Haze`) under `Lighting` hides and disables legacy `Lighting` Fog properties—use Atmosphere or Fog, never both.
- **`Clouds`:** Must be parented to **`Workspace.Terrain`** (not `Lighting`), moved by `Workspace.GlobalWind`, and tuned via `Cover`, `Density`, and `Color` (heavy cover flattens sun contrast). Layer weather transitions in order: clouds -> haze -> precipitation -> sound.
- **`ColorShift_Bottom` & `ColorCorrectionEffect`:** `Lighting.ColorShift_Bottom` adds ground-bounce tint to downward-facing and away-from-sun faces (combining with `Ambient`/`OutdoorAmbient` in shadow). `ColorCorrectionEffect` runs last in the post-process stack: avoid multiple scripts tweening the same instance, and set `Saturation = -1` in Studio for a quick greyscale value/accessibility pass.
- **`ParticleEmitter:Emit(count)` (and `ParticleEmitter2D`):** Defaults to **`16` particles** when called with no argument. Use `Emit` for bursts routed through a client quality-scale helper (preventing stutter on low graphics) and `Rate` for sustained streams (engine cap `400/s`, `100/s` mobile).

## MaterialService PBR Normal Maps and 3D Asset Formats

### `MaterialService` and `MaterialVariant`

- **Live location and shared library:** Keep active `MaterialVariant` instances directly under `MaterialService` with stable names (park alternate theme packs outside `MaterialService`). Share a focused library of `15–30` variants, trim sheets, and `SurfaceAppearance` templates across the whole game.
- **Set both properties in code:** Scripts changing a part's `MaterialVariant` must set **both** `part.Material` and `part.MaterialVariant` (via a central registry `apply` helper).
- **Base `Enum.Material` still matters:** Both `RaycastResult.Material` and `Humanoid.FloorMaterial` return the underlying `Enum.Material`, never the `MaterialVariant` name—keep base materials semantically accurate so footstep sounds and hit sparks react properly.
- **Terrain and walkable precision:** A `MaterialVariant` can hold `TerrainDetail` children for top, side, and bottom faces (`StudsPerTile`, pattern), and a place supports up to **`62`** paintable terrain materials. For surfaces needing crisp collision edges (obby platforms, race tracks, tower-defense lanes), build with `BasePart`s painted with `MaterialVariant`s instead of terrain.

### `Part`, `MeshPart`, `Model`, and `PrimaryPart`

- **`Part` vs `MeshPart`:** A `Part` is the cheapest primitive in Roblox, and avoid Unions for repeated props (model once, import, clone). Where sharp-edged `Part`s sit next to bevelled meshes, use bevelled mesh primitives for visible architecture, and greedy-merge voxel blocks per color instead of one `Part` per cell.
- **`MeshPart` limits and gotchas:**
  - Hard import ceiling: **`20,000` triangles** per `MeshPart`, **one texture set** per `MeshPart`.
  - **`TextureID` overrides `Material`:** A `MeshPart` with a non-empty `TextureID` ignores `Material` changes until `TextureID` is cleared. For vertex-colored meshes, keep vertex colors active and `MeshPart.Color` pure white.
  - A `MeshPart`'s default pivot is its bounding-box center unless `PivotOffset` is set. Never rely on `MeshPart` collision for animated limbs—attach hitbox parts to bones or use data-driven hit checks.
- **`Model` and `PrimaryPart`:**
  - `PrimaryPart` defaults to `nil` (Roblox characters set it to `HumanoidRootPart`). Set `PrimaryPart` (or `WorldPivot`) deliberately on every movable model and on every `Model` hosting a `ProximityPrompt` (avoid `MoveTo` or prompts on a `Model` without a `PrimaryPart`).
  - Tween **`CFrame`** on a welded root—tweening `.Position` tears welded parts apart. `Model.LevelOfDetail` applies only when `StreamingEnabled` is on; animation translation offsets scale with `Model:GetScale()`; wrap single objects in a `Model` before converting to a Package. Judge scale through a matched `70°` vertical-FOV camera at play distance.

### `glTF`/`GLB`, Low-Poly PBR, `Normal Maps`, `MagicaVoxel`, and `Modular Kits`

- **Export formats (`glTF`/`GLB` vs `FBX`):** Default to **GLB** for static and hinged assets; keep **FBX** for skinned animated characters. On GLB export, turn **Apply Modifiers ON** (Blender's glTF default is OFF; turning it on skips `Armature` so skinning survives while modifiers bake). For FBX, use **one** scale fix only (`Apply Scalings: FBX Unit Scale`, all other scales `1.0`). From Blockbench into Blender, export **glTF/GLB or OBJ**, never ASCII FBX.
- **Low-Poly, PBR, and Normal Maps:** Commit explicitly to flat, stylized PBR, or realistic PBR. Export normal maps in **OpenGL** (`+Y`) with mesh tangents; uniform `[127, 127, 255]` is a flat normal. Place UV seams on hard edges, triangulate low-poly meshes before baking, use Weighted Normal / Harden Normals on smooth low-poly surfaces, and project floating bolts/vents into the bake. Omit empty maps (no normal map on flat stylized props; set metalness `0` on hand-painted metal rather than fake metallic reflections; avoid linear texture filtering on flat color palettes).
- **`MagicaVoxel`:** OBJ export maps 1 voxel = 1 unit onto a cheap color-palette UV atlas. Because `Emit` materials do not export, separate glow voxels into their own color group and assign `Neon` or an emissive material in Studio. Use a watertight greedy-meshing importer in Blender to eliminate T-junctions.
- **`Modular Kits`:** Snap walls, corners, floors, stairs, and trims to a consistent grid (e.g., a `2`-stud grid with `8 x 2 x 12` walls). Apply transforms before export and set consistent origins: **bottom** for floor props, **back** for wall props, and **corner** for modular architecture pieces.

## Surfaces ResampleMode TextureID Trim Sheets and Vertex Colours

### `ResampleMode` (`Default` vs `Pixelated`)

- `ResampleMode` exists on `Decal`, `ImageLabel`, `ImageButton`, and `SurfaceAppearance` (`Default` = bilinear filtering; `Pixelated` = nearest-neighbor filtering to keep crisp pixel edges).
- **UI sprites:** Set `ResampleMode = Enum.ResampleMode.Pixelated` and `ScaleType = Enum.ScaleType.Stretch` directly on each `ImageLabel` itself (it does **not** inherit from a parent `Frame`).
- **Blockbench / palette-textured meshes:** `MeshPart.TextureID` always uses bilinear filtering and blurs pixel art. Put the texture in `SurfaceAppearance.ColorMap` with `ResampleMode = Pixelated` instead; this also enables `Color` tinting (`TintMask`) or base-color reveal (`Overlay` with alpha).

### `SurfaceAppearance`, `TextureID`, `Texture`, and `StudsPerTile`

- **`SurfaceAppearance`:** Requires a `MeshPart` (does nothing on `Part` or `Union`). Its PBR maps (`ColorMap`, `NormalMap`, `RoughnessMap`, `MetalnessMap`, `EmissiveMaskContent`) **cannot be swapped at runtime**—implement runtime texture variants by cloning a prepared `MeshPart` or `SurfaceAppearance` from storage, and audit imports to confirm every `SurfaceAppearance` has its expected maps.
- **`MeshPart.TextureID`:** **Can** change at runtime, but a non-empty `TextureID` overrides `MeshPart.Material` until `TextureID` is cleared (this also blocks material changes on palette-textured `MeshPart`s).
- **`Texture` (inherits `Decal`):** A solid colored slab indicates an unloaded or invalid image ID—preload textures and allow ~1 minute for brand-new uploads to propagate. To get the true image asset ID (not the decal wrapper ID), insert the decal in Studio and read `.Texture`, or copy the image ID from the Creator Dashboard.
- **`StudsPerTile` (`MaterialVariant` / `TerrainDetail`):** Set from real-world texel density checked beside an avatar, inspect `16` tile repeats on a large flat part from distance and a grazing angle, and raise `StudsPerTile` **`1.5–2x`** so surface features still read on phone screens.

### `Trim Sheets` and `Vertex Colours`

- **Trim sheets:** Pack reusable strips (beveled metal edge, rivets, panel inset, stone course, rune band) onto one horizontally/vertically tiling texture shared across a kit, varying props with color tints rather than unique textures per prop. Keep shared sheets at **`<= 512`** where possible to avoid phone OOM crashes and texture blur.
- **Vertex colours:** Store per-face-corner RGB(A) directly on mesh geometry; keep `MeshPart.Color` pure white (`255, 255, 255`) whenever vertex colors are active.
  - **Plain grey import from Blender:** The glTF exporter omitted the color attribute—enable vertex color attribute export.
  - **Patchy triangle streaks immune to `Color`/`Material` changes:** Unwanted generator vertex colors are multiplying against material color—enable **Ignore Vertex Colors** on import or overwrite vertex colors to white.
  - **Blotchy baked AO on voxel/greedy meshes:** Vertex-color AO interpolates badly across long greedy-merged rectangles—bake AO to a texture or keep per-cell quads near occluders. Choose one color route (palette texture, per-color meshes, vertex colors, or painted texture) before choosing your modeling tool.

## Topology Voxels Silhouette Weighted Normals Terrain and WorldPivot

### `Retopology`, `Topology`, and `Weighted Normals`

- **Retopology & decimation:** Never ship raw ZBrush sculpts, 3D scans, or rig raw AI-generated meshes without retopologizing or decimating to budget. Respect Roblox's **`20,000`-triangle** single-`MeshPart` limit (split by material or decimate). Automatic decimation preserves UVs mostly intact but creates triangle soup—fine for static props, bad for deforming characters.
- **Topology focus:** Do not obsess over quad flow on rigid static props (shading and triangle count matter there). On animated characters and creatures, reserve clean edge loops for joints and facial deformation—especially a clean mouth/lip loop so jaws open without tearing.
- **Weighted Normals (Blender):** Smooth shading across beveled low-poly faces causes dark "inflated" gradients on flat surfaces. Fix with **Harden Normals** or a **`Weighted Normal`** modifier **last in the stack** (`Face Area`, `Keep Sharp`, `Threshold = 0.01`). For faceted gems, combine angle-limited bevel + weighted normals + triangulate.

### `Voxels` (Terrain and Voxel Art)

- **Terrain voxels:** Fixed **`4 x 4 x 4` studs**; every `Terrain` voxel API `resolution` parameter must be exactly `4`.
- **Voxel art export rules:**
  - Rounded/dark edges -> **Shade Flat**, export normals, remove smoothing modifiers.
  - Distance color shift -> mipmaps bleeding across `1`-pixel palette swatches -> expand swatches to **`8 x 8` blocks** or split meshes by color.
  - Dull MagicaVoxel glow -> `Emit` does not export -> separate glow voxels into their own mesh group and assign `Neon` or an emissive material in Studio.
  - Half-cell tile offsets -> use **even cell counts** matching terrain/environment voxel grain and keep decoration inside the tile footprint.
  - Chibi voxel hero proportions: head `40–45%` of height, face plate `8–10` voxels wide, eyes `2x2` to `2x3` voxels with a white highlight pixel.

### `Silhouette` and 8-Level Model Critique

- Silhouette is the cheapest axis of variation (re-scaling/reshaping kit props), while lighting is the highest impact per hour.
- Break silhouettes into primary, secondary, and tertiary forms with **tertiaries under `10–15%`** of the outline. Spend triangles on the top silhouette and one focal feature rather than evenly everywhere, and pose weapons **outside** the character's body outline.
- Critique models in strict order and **stop at the first failing level**: `1. Purpose -> 2. Silhouette -> 3. Proportion -> 4. Value -> 5. Color -> 6. Edges -> 7. Detail -> 8. Technical`.

### `Terrain` Safety and `Model.WorldPivot`

- **`Terrain` (`BasePart` singleton, not creatable via `Instance.new`):** Cheapest layer for large ground, cliffs, caves, and swimmable water (use Terrain water only where players swim; parent `Clouds` under `Terrain` driven by `GlobalWind`), but global and risky because Studio undo is shared in Team Create. Decide Terrain vs meshes per area in writing, take a terrain snapshot before bulk writes, get owner approval before regenerating areas, and never recolor/override a base material for one zone (pick a different material or Expanded Terrain slot).
- **`Model.WorldPivot` vs `PrimaryPart`:** `WorldPivot` is `NotReplicated`. Set `PrimaryPart` (or `WorldPivot`) deliberately on every movable model. **Critical gotcha:** When a `Model` has a `PrimaryPart`, **writes to `Model.WorldPivot` are silently ignored** because `PrimaryPart` owns the pivot—modify `PrimaryPart.PivotOffset` instead.

## Concept Sheets Voxel Pets Texel Density and Skinning

### Character Concept Sheets and Voxel Boss/Pet Readability

- **Concept sheets:** Author orthographic front, side, and back views at identical scale plus one three-quarter view. Annotate dimensions in **studs** against a `5`-stud Roblox character, list exact Studio bone/part names so scripters and animators share identifiers, and use one flat color per blockout part to show joint splits.
- **Voxel boss & pet readability checklist:**
  - Use **one base color** + **one glowing accent hue** placed where the eye should land (eyes, mouths, horn tips, chest emblem, thick crack lines, ankle bands); never introduce off-palette secondary glowing accents.
  - Keep **crack lines and veins thick** enough to survive at real in-game camera distance (hairline accents vanish).
  - Give multi-headed creatures **spaced heads with distinct glowing eyes and mouths** so dark silhouettes do not merge into one mass from the front.
  - Overlap or sleeve neck and tail voxel segments so top-down views do not show floating block gaps; avoid high-contrast stripes that read as hazard tape.
  - Make eyes large and bright enough to read from front and high three-quarter views, and test against the actual **zone floor and lighting** (white pets vanish on snow/white baseplates).

### Texel Density, Triangle Budgets, and Skinning Weights

- **Texel density:** Maintain consistent texels-per-stud per asset class (higher density for held hero weapons than background props). Tile large surfaces (`MaterialVariant`, tiling textures, trim sheets). **Scaling a `MeshPart` `3x` in Studio cuts texel density to `1/3` per axis** — author kits at final stud scale. Note Roblox docs cite `4096 x 4096` max textures alongside `1024 x 1024` map spaces, and mobile downscales under low VRAM.
- **Triangle budget:** Roblox hard import limit is **`20,000` triangles per `MeshPart`** (UGC lower). Mobile-first rules of thumb: visible scene `< 300,000` tris; hero weapon `1,000–3,000` (`1–10` copies); common enemy `2,000–5,000` (`5–20`); small prop `100–800` (`50–200`); tree/bush `300–1,500` (`100–400`). Set `CollisionFidelity` to `Box`/`Hull` on props (disable collision on pure decor) and check draw calls before decimation.
- **Skinning weights (`Bone` instances):** Roblox enforces a hard cap of **`4` bone influences per vertex** summing to `1.0`. Blender allows `6–8` influences; Roblox silently drops extras and renormalizes the top 4 on import, causing mesh pops — always limit to `4` and normalize in Blender before export. Use `2–3` edge loops around bending joints (up to `5` blended loops on elbows for smooth `120 deg` bends), add twist bones or distributed loops to stop forearm "candy wrapper" collapse, bind rigid armor/weapons `100%` to a single bone, and test extreme poses in Studio.
