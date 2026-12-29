---
name: roblox-modeling-readability
description: Design and critique readable Roblox 3D models for real camera distances, phone pixel budgets, and player scale. Covers studs-to-pixels math, 5 gameplay distance bands, proportion exaggeration, 4-view silhouette and roster testing, 12 art-direction perception principles, untextured bevels/chamfers, sagitta segment counts, camera-driven triangle spend, style bibles, paintovers, and Studio audit scripts. Use when models look noisy on mobile, lose silhouette at gameplay distance, drift off style, or need a structured critique/bevel/triangle-spend pass.
---

# Roblox Modeling Readability

Author and critique Roblox 3D assets that read cleanly at actual gameplay distances and phone resolutions (`720 px`), spending bevels, silhouettes, and triangles strictly where the player camera looks.

## When to use

- Sizing doors, corridors, props, trims, and character exaggerations against Roblox's `5-stud` / `6.5-stud` avatar scale and `70 deg` vertical FOV camera.
- Testing silhouettes (4-view, roster, `Highlight` Studio check) or diagnosing art-direction critiques (pareidolia, uniform taper, weak focal value, missing joint collars).
- Picking bevel/chamfer widths (`1-seg` vs `2-seg`), non-bevel edge highlights, sagitta cylinder segment counts, and directional triangle culls (`RenderFidelity` `250/500`-stud LODs).
- Writing a `4–8` page modeling style bible, auditing palette/material drift in Studio, or running an 8-level critique and paintover loop.

## Rules

- **Size every detail to the phone pixel floor.** At `70 deg` vertical FOV and `720 px` conservative phone height, `1 px ≈ d / 520` studs (`3 px ≈ d / 170`). Anything under `2 px` at its gameplay distance band aliases away; drop or exaggerate it.
- **Read order is Silhouette -> Big Value Groups -> Colour -> Surface Detail.** Allocate mass **`60–70%`** primary, **`20–30%`** secondary (`2–5` masses, `2–3x` smaller per step), and **`< 10%`** tertiary; test silhouettes in 4 views (side, front 3/4, high 3/4 `30–40 deg` down, top-down `70–90 deg`) down to the `30–40 px` identification floor.
- **Exaggerate in pairs and respect gameplay bounds.** Scale focal features up and neighboring waists/necks down (`0.7–0.9x`); boost untextured trims `~1.5x` over painted styles. Never exaggerate obby/parkour walkable tops, modular snap bounds, UGC bounds, or VR scale, and decouple weapon hitboxes from oversized visual meshes.
- **Bevel to screen width, never uniformly.** Use `max(1–3% object size, 2-px distance width)` and stay under the **`6–8%`** inflated-toy threshold unless making a toy simulator. Flat-shaded styles use `1-seg` chamfer; smooth styles use `2-seg` + `Weighted Normal` (never `Harden Normals` + `Weighted Normal` together).
- **Spend triangles on silhouette curvature, joints, and top/back views.** Follow sagitta `s = r * (1 - cos(pi / n)) <= d / 520` (halve for soft low-poly, third for faceted). Delete grounded bottoms (`> 10%` bottom tris on grounded props = waste) and hidden backs, but keep avatar backs high-detail and pair open-bottom meshes with simple box colliders.
- **Critique strictly in 8-level order and lock approved versions.** Stop at the first failing level (Purpose -> Silhouette -> Proportions -> Value -> Colour -> Edges -> Detail -> Technical), limit to `3–5` must-fix notes per round (`what / where / why / how much`), and lock user-approved versions against redesign.

## Workflow

1. **Lock distance band, scale, and style bible.** Place `5-stud` and `6.5-stud` avatar proxies in Blender (`70 deg` vertical FOV, `1560x720` phone + `1920x1080` PC cameras at `12.5, 25, 40, 80` studs) or Studio, and verify against the project's `3–5` golden assets.
2. **Import grey blockout into Studio early.** Bring blockout meshes into Studio (or prototype shapes with `generate_mesh`) and run the `execute_luau` pixel-height script, `Highlight` silhouette toggle, and `ColorCorrectionEffect` (`Saturation = -1`) greyscale check while inspecting at real phone aspect (`2.17`) via `screen_capture` and `start_stop_play`.
3. **Refine geometry, bevels, and directional triangle spend.** Apply distance-sized chamfers/bevels, joint collars/flares, and sagitta segment counts; run the Blender world-direction triangle-spend script to prune hidden bottom/back faces and verify `RenderFidelity` silhouettes at `250` and `500` studs.
4. **Run Studio style audits and structured critique.** Audit palette hexes (`TOLERANCE = 0.04`) and allowed `Material`/`MaterialVariant` values via `execute_luau`, remove temporary `SilhouetteCheck` `Highlight`s (max `255` active) and `ValueCheck` `ColorCorrectionEffect` before shipping, and compare revisions from identical camera/lighting via `screen_capture` and `video_capture`.

## References

- Roblox camera/FOV/aspect pixel math, avatar scale table, distance exaggeration, and Studio pixel-height script: notes title="Roblox Modeling Readability reference" section="Roblox Camera Scale and Distance Exaggeration"
- Shape hierarchy, 4-view/roster silhouette testing, Studio Highlight check, and 12 perception principles: notes title="Roblox Modeling Readability reference" section="Shape Language Silhouettes and Art-Direction Principles"
- Distance bevel widths, chamfer vs smooth vertex cost, lighting/material gotchas, and untextured rock recipe: notes title="Roblox Modeling Readability reference" section="Bevels Chamfers and Untextured Edge Highlights"
- Sagitta segment table, camera visibility priorities, RenderFidelity LODs, and Blender direction-spend script: notes title="Roblox Modeling Readability reference" section="Camera-Driven Triangle Spend and LOD Allocation"
- 12-part style bible spec, Studio palette/material audit script, 8-level critique, paintovers, and greyscale check: notes title="Roblox Modeling Readability reference" section="Style Bibles Structured Critique and Paintovers"

- 70/30 split, wear physics, frequency hierarchy, multi-look critique, numeric gates, and camera frame audit: notes title="Roblox Modeling Readability reference" section="Frequency Discipline Wear Physics and Quantitative Framing Gates"
