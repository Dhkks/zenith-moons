---
title: Roblox Niagara VFX Porting reference
tags: [vfx, niagara, unreal, roblox, port, capture, studio, publish]
---

<!-- tldr:start -->
Optional Windows + Unreal Engine 5.8 + Visual Studio C++ pipeline (`n2r.py`) that records every layer of a Niagara system via a C++ editor plugin, rebuilds it as 3D meshes and pooled sprite sequences for Roblox Studio, compares both side-by-side (SSIM/MAE), and publishes assets only after explicit approval.
<!-- tldr:end -->

## Requirements Setup and Capture Loop

Use this optional trail (`$ZENITH_MOON_ROBLOX_DEV/scripts/niagara/scripts/n2r.py`) only when porting an existing Unreal Engine Niagara system into Roblox Studio. For native Roblox VFX (zero Unreal needed), use `roblox-vfx-combat-and-recipes`.

- **Requirements:** Windows 11, Unreal Engine 5.8 (with `Niagara`, `PythonScriptPlugin`, `EditorScriptingUtilities`), Visual Studio C++ ("Game development with C++"), Roblox Studio, and Python packages `numpy`, `scipy`, `pillow`, `opencv-python`, `windows-capture` (plus optional `ffmpeg`).
- **One-time setup:** `python n2r.py setup --project path/to/Game.uproject` locates the UE installation and compiles the bundled plugin (`scripts/niagara/engine/NiagaraToRoblox/`).
- **Exact CLI loop:**
  1. `systems` — lists Niagara systems in the Unreal project.
  2. `look /Game/Path/NS_Effect --seconds 5 [--without Floor,Sky]` — measures lifetime, bounds (4-camera visual-hull voxel carving), and renders a contact sheet.
  3. `bake <name> [--first N --frames N --fps 60 --detail 2]` — captures every layer and frame into paint + vertex-place sheets (handles WPO vertex deformation).
  4. `build <name> [--skip A,B --scale 3.5714]` — converts Unreal `(x,y,z)` cm to Roblox `(y,z,-x) * scale` studs, shelf-packs `1024x1024` PNG pages with 2px gutter bleed, deduplicates sprites perceptually, splits meshes at `19,900` tris, and calibrates sqrt-light blending/tones (`studio_tone.json`).
  5. `film <name>` — renders Niagara reference films from matching `cast` and `circle` cameras.
  6. `push <name>` — writes the kit under `<Studio>/content/n2r` (`rbxasset://n2r/...`) for zero-upload preview.
  7. `grab <name> cast` — films Studio's window (even occluded) while `shared.N2R.Film("cast")` runs.
  8. `compare <name>` — outputs side-by-side MP4, 6-frame contact sheet, MAE/255, `% > 24`, and grayscale SSIM (`compare.json`).
  9. **Stop and ask before upload:** inspect the pages and comparison sheet, explain account + asset count, and call `shared.N2R.Publish({ Yes = true })` only after explicit confirmation.

## Supported Layers Honest Limits and Fixes

- **Ports faithfully:** sprite emitters (camera-facing `BillboardGui` or velocity-aligned `SurfaceGui`), mesh emitters (including WPO vertex deformation baked per frame), loop closures detected automatically from thumbnail L1 distance, and translucent unlit brightness calibrated to Studio 0.751 (`Brightness = 2.56`, enabled `BloomEffect(Intensity=0)`).
- **Cannot port faithfully (state upfront, never overpromise):**
  - **Ribbon renderers** (no arbitrary ribbon bake; substitute static/animated slash meshes in Roblox).
  - **Lights, decals, volumetric/fog emitters, stateless/GPU-only emitters.**
  - **Scene-color refraction, depth-fade, and live camera-vector shaders** (only baked toward the review camera).
  - **Arbitrary runtime transparency sorting** (Studio sorts by midpoint).
- **Sanity checks & troubleshooting:**
  - Always test that your comparison check can fail (skip one layer on purpose with `--skip` and verify SSIM/MAE degrades).
  - If flat white textures get rejected during `Publish`, confirm `pale()` (64x64 noisy RGB 250–255) is used.
  - Keep `ExposureCompensation` inversion (`2 ^ -ExposureCompensation`) active when placing the finished kit into a bright or dark game place.
