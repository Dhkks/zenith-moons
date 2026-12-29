---
name: roblox-pipelines
description: Build repeatable Roblox production pipelines for 3D art, headless Blender automation, characters/creatures/R15 armor/VoxKits, environments/terrain/batch Studio tools, Open Cloud asset uploads, CSV-to-Luau configs, Blender icon/thumbnail rendering, UI baking and phone audits, audio loudness probing, localization CSVs, live-ops configs, and staged releases. Use for production pipelines, Open Cloud batch upload, Blender GLB export, UI/phone QA audits, and live-ops rollouts.
---

# Roblox Asset, Content, and Release Pipelines

Automate art, character, environment, config, icon, UI, audio, localization, and live-ops pipelines with hard budgets, idempotent installs, and verifiable gates.

## When to use

- Exporting and validating static props, weapons, creatures, pets/eggs, or R15 armor/VoxKits from headless Blender into Roblox Studio.
- Running sliced Studio batch passes, terrain snapshots, collision walk-box probes, or reversible `Pre<Pass>_<Prop>` transforms.
- Automating Open Cloud asset uploads (`assets/v1`) or deterministic CSV-to-Luau config codegen.
- Rendering consistent inventory icons via headless Blender + `upload_image`, baking `StarterGui` UI with desktop/phone/HUD audits, probing audio loudness (`GetWaveformAsync`), managing Localization CSVs, or wiring live-ops flags and releases.

## Rules

- **Enforce hard asset budgets offline before upload.** Every single mesh must be `< 20,000` tris, `^[A-Za-z0-9_]+$` named, scale `1` / rot `0`, 1 material/mesh, `<= 4` bone influences/vertex, and GLB (`export_apply=True`, `export_yup=True`) for static/hinged or FBX for skinned.
- **Swap meshes cleanly without breaking refs.** `MeshPart.MeshId` is not script-writable — create via `AssetService:CreateMeshPartAsync` and call `existing:ApplyMesh(fresh); fresh:Destroy()`. Never modify `Motor6D`/`AnimationConstraint`/Humanoid scale when fitting R15 armor.
- **Slice Studio batch tools under 1.5s and make passes reversible.** Use `0.9s` `_G.BatchJob` slices, `Terrain:CopyRegion` snapshots, `Pre<Pass>_<Prop>` attributes, and dry-run defaults; never store backups inside the place or rely on Team Create Undo.
- **Make uploads and config edits idempotent.** Hash files (SHA-256) before Open Cloud uploads, persist `ids.json` after every item, upload under `groupId` for group games, retry `429`/`>=500` and `20–60s` `PreloadAsync` lag, and keep generated Luau `< 200,000` chars.
- **Bake UI static and audit all target viewports.** Run desktop (`1920x1080`), phone (`844x390`, `667x375`: text `>= 12px`, taps `>= 44px`, gaps `>= 8px`, 0 round-trip diffs), and 5-viewport HUD overlap audits before shipping.
- **Probe audio with `>= 200` samples and keep live-ops server-authoritative.** Avoid 60-sample waveform aliasing (`±48%`), never delete cloud localization rows by omitting CSV rows alone, and clamp/version every `LiveConfig` document server-side.

## Workflow

1. **Validate and export art offline.** Run headless Blender (`blender -b --factory-startup --python ...`, wrapping `main()` with `sys.exit(1)` on error, paths `< 260` chars, `OMP_NUM_THREADS=1`, max 2–4 jobs) to verify tri/name/scale/UV rules and export GLB/FBX + JSON sidecars (or source CC0 bases from Poly Haven, ambientCG, Kenney, Quaternius, KayKit, Poly Pizza).
2. **Upload assets and persist ID maps.** Run Open Cloud Assets v1 (`assets/v1/assets`) with SHA-256 skip or serve rendered PNG icons over loopback HTTP to Studio MCP `upload_image`, writing returned IDs immediately to `ids.json`.
3. **Install into Studio in sliced passes.** Run idempotent `execute_luau` installers (`< 1.5s` slices, `ApplyMesh`, manifest-driven creature/prop seating, `Pre*` backups, `Terrain:CopyRegion`) and `multi_edit` for deterministic config modules (`< 200k` chars + SaveGate).
4. **Run automated Studio audits.** Execute `execute_luau` walk-box collision probes, R15 armor 0-intrusion tests, desktop/phone/HUD UI checks, `AudioPlayer:GetWaveformAsync` (`>= 200` samples) loudness audits, and static `< 195k` + `loadstring` script sweeps; visually spot-check via `screen_capture`.
5. **Stage, test, and release.** Push `versionType=Saved` to a separate TEST place (publish from Studio if `EditableImage`/`EditableMesh`/`PartOperation`/`SurfaceAppearance`/`BaseWrap` changed), run Open Cloud Luau Execution tests and live private-server checks, roll out `LiveConfig` features via deterministic `inRollout` hashing, and choose Drain, Migrate, or Shut Down All for servers.

## References

- Static art budgets, headless Blender Python, creatures/pets/R15 armor/VoxKits, and CC0 libraries: notes title="Roblox Pipelines reference" section="Art Character and Blender Automation Pipelines"
- 7-layer level pipeline, terrain snapshots, walk-box probes, and Studio batch/Pass tools: notes title="Roblox Pipelines reference" section="Environment Level and Studio Batch Pipelines"
- Open Cloud Assets/Place APIs, retry/hash uploaders, and CSV-to-Luau config codegen: notes title="Roblox Pipelines reference" section="Open Cloud Uploads and Spreadsheet Config Pipelines"
- Blender 2-pass EXR icon rendering, sprite sheets, store art, UI baking, and phone audits: notes title="Roblox Pipelines reference" section="Icon Rendering UI Baking and Phone Audits"
- Audio waveform leveling, Localization CSV traps, LiveConfig/MessagingService, and release gates: notes title="Roblox Pipelines reference" section="Audio Loudness Localization and Live Release Pipelines"

- Zero-upload `rbxasset://` Edit preview, `CreatePlatformContentAsync` batch uploader (`pale()` fix), and occluded-window SSIM capture: notes title="Roblox Pipelines reference" section="Zero-Upload Preview Batch Uploader and Occluded Capture"
