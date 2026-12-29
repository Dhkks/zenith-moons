---
name: roblox-niagara-port
description: Optional Windows + Unreal Engine 5.8 + Visual Studio C++ pipeline to capture a Niagara VFX system layer by layer, rebuild it as 3D meshes and pooled sprites for Roblox Studio, compare both visually, and publish only with approval.
---

# Roblox Niagara Port (Optional UE 5.8 Trail)

Use only when porting an existing Unreal Engine 5.8 Niagara system into Roblox Studio. For native Roblox VFX without Unreal, use `roblox-vfx-combat-and-recipes`.

## Companion bundle (`$ZENITH_MOON_ROBLOX_DEV/scripts/niagara/`)

- `scripts/n2r.py` — main CLI (`setup`, `systems`, `look`, `bake`, `build`, `film`, `push`, `grab`, `compare`, `watch`).
- `scripts/build.py`, `look.py`, `studio_tone.json`, `rbxmesh.py`, `studio.py`, `compare.py`, `take.py`, `engine.py`, `in_unreal.py`.
- `studio/` — `Boot.luau`, `Kit.luau`, `Player.luau`, `Publish.luau`, `Stage.luau`.
- `engine/NiagaraToRoblox/` — Unreal Editor C++ plugin (`NiagaraToRoblox.uplugin`, `Build.cs`, `N2RLibrary.h/.cpp`).

## Hard rules

- Name unsupported layers upfront (ribbons, lights, decals, volumes, stateless/GPU emitters, distortion/scene-color/depth-fade).
- Always run a local Studio preview (`push` + `grab` + `compare`) and open `look.png` and `compare_*.png` before offering to upload.
- Never call `shared.N2R.Publish({ Yes = true })` without explicit user confirmation naming account and asset count.

## Reference notes

- Requirements, setup, and capture loop: notes title="Roblox Niagara VFX Porting reference" section="Requirements Setup and Capture Loop"
- Supported layers, honest limits, and fixes: notes title="Roblox Niagara VFX Porting reference" section="Supported Layers Honest Limits and Fixes"
