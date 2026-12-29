---
title: Roblox Pipelines reference
---

<!-- tldr:start -->
End-to-end Roblox production pipeline reference: 3D art budgets and headless Blender automation, manifest-driven character/creature/pet/R15 armor/VoxKit pipelines, CC0 libraries, 7-layer environments and sliced Studio batch tools, Open Cloud Assets/Place uploaders and CSV-to-Luau codegen, 2-pass EXR icon rendering and UI baking/phone audits, audio waveform leveling, localization CSV workflows, and LiveConfig/staged releases.
<!-- tldr:end -->

## Art Character and Blender Automation Pipelines

**Static 3D budgets & export rules:**
- Hard single-mesh limit: **`< 20,000` tris**. Budgets: crowd prop `50–500` tris (1 mesh), hero prop `5k–10k` (5–10 meshes), held weapon `5k–30k` (10–35 meshes), shop kiosk + NPC up to `~45k` (~20 meshes).
- Pre-export checks: `tris > 0` and `<= 20,000`, names `^[A-Za-z0-9_]+$` (no dots/spaces — rename `.001` to `_001`), scale `1` / rot `0`, 1 Blender unit = 1 stud, 1 material/mesh, white vertex colors unless intended, UVs present if textured, outward normals, max 4 bone influences/vertex.
- Format: **GLB** (`bpy.ops.export_scene.gltf(..., export_format="GLB", use_selection=True, export_apply=True, export_yup=True)`) from `UPLOAD` collection only + sorted JSON sidecar for static/hinged; **FBX** for skinned/animated. 3D Importer for hinged weapons: Merge Meshes OFF, Rig None.
- **Idempotent Studio mesh swap (`MeshPart.MeshId` is read-only):**
```lua
local fresh = AssetService:CreateMeshPartAsync(
	Content.fromUri("rbxassetid://" .. meshId),
	{ CollisionFidelity = Enum.CollisionFidelity.Box }
)
existingMeshPart:ApplyMesh(fresh)
fresh:Destroy()
```
- Decor defaults: `Anchored = true`, `CanTouch = false`, `CastShadow = part.Size.Magnitude > 4`, `CanCollide = false` + invisible box colliders. Look-pass traps: luminance `< 0.06` hides textures; `TextureID` overrides `Material`; Neon `EmissiveStrength = 2`; voxel stud `SurfaceAppearance` UV at `8 studs/tile` (modeled studs cost ~20 tris/face); FX sleep at `520 studs`.

**Headless Blender Python gotchas:**
- Run `blender -b --factory-startup --python script.py -- <args>`. Wrap `main()` in `try/except` calling `sys.exit(1)` (Blender exits 0 on uncaught Python errors otherwise).
- Windows `MAX_PATH` (**260 chars**) breaks Blender -> pass 8.3 short paths; PowerShell needs `$ErrorActionPreference = "Continue"` because Blender writes warnings to stderr. `read_factory_settings(use_empty=True)` resets units -> restore `METRIC`, `scale_length = 1.0`. Pin Blender version (`Emission` 3.x -> `Emission Color` 4.0; Blender 5 compositor node groups). Cap parallel workers at `2–4` with `OMP_NUM_THREADS=1`. Never open another `.blend` inside an interactive session holding upload login.

**Characters, creatures, pets, and R15 armor / VoxKits:**
- **Separate Look, Skeleton, Behaviour:** Export skeleton manifest (`root`, `joints`, `attach`), upload 1 model package per creature, review 320px 3/4 contact sheets, rebuild onto manifest (`Anchored=false, Massless=true, CanCollide=false`), re-measure `RootHeight` from `lowestPointY(model)`, and couple scale + hitbox in one data source.
- **Pets & eggs:** Clear `PivotOffset` on install (Blender uploader adds rotated pivot offsets so pets face sideways under `PivotTo`). Role names drive auto-painting (`EG__<Egg>__<Bottom|Top|Ring>_<Main|Accent|Dark|Glow>`).
- **R15 armor:** Never touch joints, `Motor6D`, `AnimationConstraint`, `Humanoid`, or scale values. Author against scale-1 R15, scale per axis by `wearerPartSize / refSize`, weld (`Massless=true`, no collide/query/touch) under `Character.Armor`, refit on resize, hide head accessories via stored Transparency. Budget: `3.1k–3.3k` tris/piece, `15k–20k`/set, **0 intrusion** box check at rest. **VoxKit pattern:** pack sets into `VoxKit_1..N` + single trim atlas `TextureID` (palette swap = re-upload atlas only) and verify **axis drift == 0**.
- **Curated CC0 asset libraries (verify per-file license):** Textures/HDRIs: `polyhaven.com` (textures/hdris/models), `ambientcg.com`, `cgbookcase.com`, `sharetextures.com`, `3dtextures.me`. Low-poly/props/UI/icons: `kenney.nl/assets` (UI packs, game icons, fonts), `quaternius.com`, `kaylousberg.itch.io`, `poly.pizza`, `3d.si.edu/cc0`.

## Environment Level and Studio Batch Pipelines

**7 separated environment layers:** (1) Layout formulas/table, (2) Collision (invisible floors/walls/ramps/kill planes built first), (3) Terrain, (4) Kit geometry, (5) Props (placement manifest JSON in stable index order), (6) Gameplay markers (data module), (7) FX & Audio. Group in numbered pass folders (`05_Levels`, `51_CanyonWalls`) with pass/date attributes.
- **Collision & walk-box probe:** Keep art `CanCollide = false` and decor `CanQuery = CanTouch = false`; tag real floors for AI nav. Probe every walkable path with downward `workspace:Raycast` against `{collisionFolder, workspace.Terrain}` plus `workspace:GetPartBoundsInBox(cf, Vector3.new(4, 9, 4))` checking `b.CanCollide`. Use shadow shells / `GapFill` for 0 sight-line leaks.
- **Terrain snapshots & traps:** Align `Region3int16` to 4-stud voxel coords (`math.floor(min/4)` to `math.ceil(max/4)`), call `Terrain:CopyRegion(region)` into `ServerStorage` with `Corner` attribute before every write, and restore via `Terrain:PasteRegion(copy, corner, true)`. Rendered terrain sits **~2 studs above** voxel math; never fill huge seas (5000x1900 stalled joins) with terrain water — use a textured flat Part. Rebuild noisy vertex-colored meshes in headless Blender with white vertex colors + box-projected UVs (`10 studs/tile`). Always disable Edit lighting/`Atmosphere` previews after inspection.

**Studio batch processing & `Pass` reversibility:**
- Structure tools under `ServerStorage.DevTools` exposing `Status()`, `Run(opts)` (`dryRun = true` default), `Verify()`, `Restore(opts)` and returning structured data for MCP `execute_luau`. Always `require(mod:Clone())` in Edit.
- **Sliced `_G.BatchJob` cursor:** Keep every Edit call **`< 1.5s`** (`0.9s` loop budget), one call at a time, zero `task.spawn` background loops in Edit, `pcall` per item, skipping `item.Parent == nil`.
- **Reversible `Pass` helper:**
```lua
local function passSet(inst: Instance, pass: string, prop: string, val: any)
	local key = ("Pre%s_%s"):format(pass, prop)
	if inst:GetAttribute(key) == nil then
		local old = (inst :: any)[prop]
		inst:SetAttribute(key, if typeof(old) == "EnumItem" then "Enum:" .. old.Name else old)
	end
	(inst :: any)[prop] = val
end
```
For `> 100k` instances (or Instance/table refs), dump JSON over loopback HTTP (`127.0.0.1`, `MAX_BODY = 50 MB`, `.resolve()` path check, `HttpService` **500 req/min** cap, `?x=` + `nocache=true`). Never enable `LoadStringEnabled` in live games.
- **Safe 5-step deletion:** Inventory (include dynamic lookups like `FindFirstChild(name .. "Kit")`) -> Classify -> Archive `.rbxm`/JSON to disk -> Dry-run + sliced delete -> Verify compile. (Cleaned places dropped from 2.36M -> 599k instances; >1.07M cut Studio to 15 fps.)
- **Automation maturity:** 1x document steps; 2x checklist + helpers; 3+x chained driver + gates + dry-run; 10+x resumable batch queue.

## Open Cloud Uploads and Spreadsheet Config Pipelines

**Open Cloud Assets API v1 (Beta, Oct 2026):**
- Create: `POST https://apis.roblox.com/assets/v1/assets` (`x-api-key` or OAuth `asset:write`), multipart `request` JSON (`{ assetType, displayName, description, creationContext: { creator: { userId | groupId } } }`, trim `displayName` <= 50 chars) + `fileContent`. Returns `{"path": "operations/{operationId}"}`.
- Poll: `GET https://apis.roblox.com/assets/v1/operations/{operationId}` (up to 120 x 2s = ~4 min) until `done: true` -> `response.{ assetId, revisionId, moderationResult.moderationState }`.
- Manage: `GET`/`PATCH /assets/v1/assets/{assetId}`, `.../versions`, `.../versions:rollback`, `...:archive`, `...:restore`.
- **Type quotas & limits:** Audio (`.mp3/.ogg/.wav/.flac`, `<= 7 min`, 100/mo ID-verified, 10/mo unverified, not updatable); Decal/image (`< 8000x8000`, not updatable); Model (`.fbx/.gltf/.glb/.rbxm/.rbxmx`; **`PATCH` content update supports `.fbx` only**); Video (`<= 5 min`, `4096x2160`, 20/day ID-verified); general create/update cap **20 MB**.
- **Idempotent uploader rules:** Skip unchanged files via SHA-256 (`[:16]`); write `ids.json` **after every single item**; retry 8 times on HTTP `429`/`>= 500` honoring `Retry-After` or `min(60, 2^attempt) + jitter`; always upload under `groupId` for group games; scope separate IP-restricted expiring keys per task (upload / test publish / live publish). Remember fresh image uploads fail `ContentProvider:PreloadAsync` for **20–60s** (retry with backoff) and moderation can reverse post-upload.
- **Place Publishing API v1:** `POST https://apis.roblox.com/universes/v1/{universeId}/places/{placeId}/versions?versionType=Saved|Published` (`application/octet-stream` `.rbxl`). Does **not** update `EditableImage`, `EditableMesh`, `PartOperation`, `SurfaceAppearance`, or `BaseWrap`.

**Data and Config Pipeline (Spreadsheets/CSV to Luau):**
- Author UTF-8 CSVs in Git with stable lowercase `[a-z0-9_]+` `id` keys (never display names), typed column headers (`power:int`, `odds:num`, `rarity:enum(...)`, `icon:asset`, `tags:list`, `#comment` stripped), and an explicit `enabled` column (never hidden spreadsheet rows).
- Offline validator checks: strict types/enums, cross-table asset IDs against `ids.json`, unique IDs, float odds sum tolerances, whitespace trimming, explicit booleans (prevents `"FALSE"` evaluating truthy in Luau), and locale decimal commas (`0,5`).
- Stat derivation: least-squares linear fit on `log10(odds)` of top-6 same-rarity neighbors (default `1.14x` top item) with explicit `override` column.
- **Deterministic codegen:** Emit `--!strict` Luau with sorted keys, `round(v, 6)`, `export type`, and `return table.freeze(Items)` (shallow freeze). Split tables before approaching the **200,000-char** `Script.Source` limit into child modules (`GameConfig.Relics`).
- **Sync & read-back:** In Rojo repos, CI regenerates CSVs and fails on git diff. In Studio-first places, use the One-Insert Protocol (re-read -> insert at marker -> `< 200k` + `loadstring` + use-before-def + clone-require -> write via `multi_edit` or `UpdateSourceAsync`) and verify by serializing clone-required tables back to JSON and diffing against the CSV.

## Icon Rendering UI Baking and Phone Audits

**Headless Blender 2-pass EXR icon pipeline (~20s/item):**
- Use live `ViewportFrame` only for single rotating hero previews (60 inventory ViewportFrames = 60 scene renders). Render static inventory icons offline.
- **Stage 1 (Studio look export):** Export live part colors, materials, transparency, and visibility over loopback HTTP onto the GLB. Hide `Transparency >= 0.85`, render Neon `0 < Transparency < 0.85` translucent, include rigid parts within `0.05 studs` of the weapon chain, exclude orbiting/floating extras.
- **Stage 2–3 (Blender Eevee):** `BLENDER_EEVEE_NEXT` (fallback `BLENDER_EEVEE`), orthographic camera, **82% frame fill** (`ortho_scale = extent / 0.82`), **45 deg diagonal**, `film_transparent = True`, render **2x final resolution** (1024 for 512px), 3-point SUN rig (Key 3.0, Fill 1.0, Rim 2.0), compositor outputs 16-bit `OPEN_EXR` `<id>_beauty` + `<id>_emit`.
- **Stage 4 (post-process & upload):** Dark ink outline (`[0.04, 0.05, 0.09]`, dilate `6 * W/512` px) -> hue-preserving bloom (3x box blur `10 * W/512` px, `hue = glow / max(lum, 1e-6)`, soft knee `1 - exp(-1.6 * lum)`, screen blend — prevents white blowout) -> deterministic 4-point sparkles on >99.5th percentile emit pixels seeded by `zlib.crc32(item_id)` -> 2x box-downsample to PNG -> review 96px contact sheet -> upload via loopback HTTP to Studio MCP `upload_image` (or Open Cloud Decal) -> retry `PreloadAsync` 20–60s -> write `up_<batch>.json`.
- **Sprite sheets & store art (Oct 2026):** Fixed cell (e.g. 128px) + **2–4px transparent gutter**, keep `<= 1024x1024` rule of thumb (up to 4096 supported), apply with `ImageRectSize`/`ImageRectOffset`. Experience icon: square **`>= 512x512`**; store thumbnails: **`1920x1080` (16:9)**, **`< 3 MB`** (`>= 2` active thumbnails enable personalization, 2–5 recommended).

**UI token/baking architecture and automated audits:**
- Centralize colors, fonts, sizes (`headerH=60, closeBtn=52, minTap=44, minText=12, gap=8, radius=10, stroke=3`), and `Theme.Images` IDs in one `Theme` module. Bake static `StarterGui` hierarchies in Edit with idempotent painters (`ThemeCorner`, `ThemeStroke`, `AutoButtonColor = false`) and a layout version attribute; runtime controllers only bind data/input.
- **Phone layout math:** Detect phones with `TouchEnabled and shortSide < 520`. Scale 430-unit panels by `s = 0.97 * H / 430` (`0.880` at `844x390`, `0.846` at `667x375`), targeting 54u taps / 10u gaps. Save and restore desktop properties so desktop round-trip diff is `0`.
- **Automated audits (run via `execute_luau` on off-screen copy at `x = -20000`, destroyed after):**
  - **Desktop (`1920x1080`):** Flag `pocket` (`ClipsDescendants` does not clip `UICorner` -> use `CanvasGroup` or matching inner corner), stacked strokes (`stroke2`), inner vs outer radius mismatch, bleed, uneven rows.
  - **Phone (`844x390`, `667x375`):** Drawn text `>= 12px` (`UITextSizeConstraint`), taps `>= 44px`, gaps `>= 8px`, `0` overlaps, `0` out-of-bounds, `0` desktop round-trip diffs.
  - **HUD overlap check:** Check `AbsolutePosition`/`AbsoluteSize` intersections (`w * h >= 16`, honoring `OverlapIgnore`) across game states and 5 viewports.
- **UI images & motion:** 9-slice (`ScaleType = Slice` + `SliceCenter`), `UIGradient` over uploaded gradients, single tinted radial glow texture, shared motion module (hover 1.06x / 3px lift, press 0.9x 0.08s, `ReducedMotion` fades only, single on-demand `RenderStepped` disconnecting when idle).

## Audio Loudness Localization and Live Release Pipelines

**Audio loudness probing & leveling (`AudioPlayer:GetWaveformAsync`):**
- Prep offline: trim head silence, 2–5ms fades, mono for 3D one-shots, stereo for music/2D UI/ambience, peak/LUFS normalize.
- **Aliasing trap in Studio probing:** Reading `AudioPlayer:GetWaveformAsync(NumberRange.new(0, len), samples)` with 60 samples aliased levels by **`±48%`**. Always use **`>= 200` samples**, read twice with a small offset (resample if `> 15%` disagreement), and compute `rms`, `peak`, `onset` (first bucket `>= 0.1 * peak`), and `len` into generated `AudioLoudness.luau`.
- **Leveling formulas & targets:** Beds/loops `Volume = targetRMS / rms`; one-shots `Volume = targetPeak / peak` (clamp `0..10`; avoid assets needing `Volume > 3`); start `TimePosition = math.max(onset - 0.015, 0)`. Reference RMS targets: swing `0.267`, hit `0.173`, combat `0.165`, enemy `0.11`, uiClick `0.025`, uiReward `0.07`, stinger `0.25`, music `0.017`, ambience `0.008`. Route through `SoundGroup` buses, cap **24 live voices**, apply per-key cooldowns and `0.7x` onlooker gain, and scan all `LuaSourceContainer.Source` against clone-required `AudioLoudness` for unlevelled, banned, unloadable, or duplicate IDs.

**Localization pipeline (Oct 2026):**
- Server sends key + args; client formats via `LocalizationService:GetTranslatorForPlayerAsync(player)` -> `translator:FormatByKey(key, args)` with named `{placeholders}`.
- Scripted `LocalizationTable`: use `SetEntries`, `SetEntryValue`, `SetEntryContext`, `SetEntryExample`. **Deprecated:** `SetContents`, `SetEntry`, `GetString`, `RemoveKey`.
- Commit UTF-8 CSV (`Key, Source, Context, Example, <locales>`). **Cloud deletion trap:** omitting a row from CSV does **not** delete it from Roblox's cloud table — clear and re-upload or use Studio Replace (use Studio tools if large CSV uploads fail on web UI).
- Offline checks: `{placeholder}` parity, `<= 1.6x` text growth (DE/PT expand 20–35%), pseudo-localization (`+40%` `~` padding in `[...]`), `AutoLocalize = false` on player names/numbers/timers/filtered UGC, and run case transforms on source strings only.

**Live Content (`LiveConfig`) and Build-Test-Release:**
- Ship code/models/VFX dormant in the build; toggle via JSON `LiveConfig` in DataStore (`schema`, `revision`, `flags`, `events`, `shop`, `boosts`) fanned out over `MessagingService` (`task.wait(math.random() * 5)` jitter) + **120s polling** fallback. Validate server-side: ignore unknown keys, clamp numbers, enforce **forward-only `doc.revision > current.revision`**, compute event schedules from UTC (`DateTime.fromIsoDate`), and pass `UseCache = false` when verifying DataStore writes.
- **Open Cloud Live-Ops v2:** DataStore entries `GET/PATCH https://apis.roblox.com/cloud/v2/universes/{u}/data-stores/{ds}/entries/{entry}` (restrict key to config DataStore only); Messaging `POST .../cloud/v2/universes/{u}:publishMessage` (**topic `<= 80` chars**, **message `<= 1,024` chars**, topic defined in Studio first).
- **Deterministic staged rollout:**
```lua
local function inRollout(userId: number, percent: number, salt: string): boolean
	local h = 0
	for i = 1, #salt do h = (h * 31 + string.byte(salt, i)) % 2147483648 end
	return ((h * 31 + userId) % 1000) < (percent * 10)
end
```
- **Release gates & rollback:** Isolate staging data (`TestProfileKey` never set before Play), clear previews/debug flags, sweep all scripts (`loadstring` + `< 195,000` chars), pass UI/audio/kit (`<= 2,500` instances) gates, choose **Drain** (cosmetic) vs **Migrate** (standard) vs **Shut Down All** (security/breaking schema; make readers forward-tolerant), and roll back in order: **Kill switch (seconds) -> Revert place version (minutes) -> Hotfix**.


## Zero-Upload Preview Batch Uploader and Occluded Capture

Companion scripts in `$ZENITH_MOON_ROBLOX_DEV/scripts/vfx/` provide a complete local-preview, upload, and visual-regression loop (100% Unreal-free):

- **Zero-upload Edit preview (`Kit.luau`):** write assets under `<RobloxStudio>/content/<dir>` and load them with `rbxasset://<dir>/...` via `AssetService:CreateEditableImageAsync` and `AssetService:CreateMeshPartAsync`. To pass UTF-8 Luau/JSON scripts into Studio without HTTP or file access, encode text into RGB pixels of a PNG and decode with `ReadPixelsBuffer`.
- **Resumable in-Studio batch uploader (`Publish.luau`):** uploads via `AssetService:CreatePlatformContentAsync` (no Open Cloud API key needed). Guards behind explicit `{ Yes = true }`, checkpoints progress in `ReplicatedStorage.NiagaraKits.Sent_<short>`, backs off on `RateLimited` (`RetryAfter`), retries transient `UploadFailed`, stops immediately on `ContentRejected`, and substitutes a **64x64 noisy near-white texture (`pale()`, RGB 250–255)** because flat solid-color white maps get rejected by Roblox moderation.
- **Occluded-window Studio filming & SSIM diff (`Stage.luau`, `studio.py`, `compare.py`):** captures Studio on Windows even when occluded behind other windows using `windows-capture`, detects viewport bounds via a magenta calibration flash, reads 14-bit 4x4px binary corner frame tags, waits for the 2nd appearance of each frame to avoid tearing, and scores MAE/255, `% > 24`, and grayscale SSIM over the lit-pixel mask (`dilate(max > 12, 9x9)`). Sanity rule: *a check that cannot fail proves nothing*—intentionally drop one layer to verify the diff score degrades.
