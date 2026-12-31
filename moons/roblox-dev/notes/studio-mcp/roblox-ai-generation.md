---
title: Roblox AI Generation reference
---

<!-- tldr:start -->
Reference for Roblox generative AI and QA: Cube 3D / Studio MCP generation limits and runtime GenerationService, Material and Texture Generator rules, external AI 3D/animation/icon cleanup, server-side TextGenerator NPCs and AudioTextToSpeech/STT APIs, Layer-1 numeric gates with blind 3-reviewer scoring, and Roblox AI policy and copyright rules.
<!-- tldr:end -->

## Cube 3D Mesh Material and Texture Generation

**Studio MCP and Assistant generation tools (Oct 2026 limits):**
- **`generate_mesh` (`/generate_mesh`):** Accepts text OR 1 reference image (not both); outputs a single textured `MeshPart` with default cap **10,000 triangles** (can set lower). Ignores requested dimensions/aspect ratios — always read raw `part.Size` and rescale uniformly (`local k = targetHeight / size.Y; part.Size = size * k`; non-uniform scale distorts baked UVs). Decimating a generated mesh smears textures; regenerate at a lower tri cap instead. Anatomy words (`"skeleton"`, `"ribcage"`, `"teeth"`, `"throat"`) trip moderation even on stylized props. Queue jobs sequentially (`"Too Many Requests"` under parallel calls).
- **`generate_procedural_model` + `wait_job_finished`:** Outputs attribute-driven primitive parts in `GeneratedFolder`; capped at **50 per rolling 24 hours**. Watch part counts and draw calls.
- **`segment_mesh` (`/segment_mesh`, early preview):** Splits selected `MeshPart` into up to **5 named parts per run** (up to **8 parts** total on a generated model).
- **`generate_texture` (`/generate_texture`, selected mesh only):** Preview returns 3 images in ~10s; **Fast** outputs 1K diffuse (`MeshPart.TextureID`, `< 30s`); **Quality** outputs 4K PBR (`SurfaceAppearance`, a couple of minutes — reserve for hero props due to mobile memory). Use Manual View for front-facing assets, never edit the mesh mid-job, and never run on scattered multi-mesh groups or tiling floors.
- **`generate_material`:** Creates seamless tiling `MaterialVariant` under `MaterialService.AssistantMaterials`. Prompt `"grayscale"` so one variant tints across `BasePart.Color`, set `BaseMaterial` (inherits friction/footsteps) and `Organic`, and check `MaterialService.Use2022Materials`. **Measured reliability warning:** automated MCP `generate_material` failed almost every job in bulk passes — pilot 20 jobs before building pipelines, or use deterministic built-in materials + hand-made `MaterialVariant`s.
- **StudsPerTile reference (5-stud avatar; scale up for larger rigs like 1.6x):** fine fabric/sand `2–4`, bricks/cobbles `4–8`, rock/planks `8–16`, large ground `16–32`.
- **Material pass gotchas (reversible `PreTex_*` attributes):** `MeshPart.TextureID` overrides `Material` until cleared (`TextureID = ""`); near-black colors (luminance `< 0.06`) hide surface detail — lift to **`MIN_LUMINANCE = 0.085`** (`0.2126*R + 0.7152*G + 0.0722*B`).

**Runtime `GenerationService` (Oct 2026):**
- **`GenerateMeshAsync` is DEPRECATED** — use `GenerateModelAsync(inputs, schema, options?)` (requires `DynamicGeneration` capability, returns `model, metadata`), `LoadGeneratedMeshAsync(generationId)` (persistence/TTL undocumented — test before promising permanence), and `SegmentMeshAsync`.
- Schemas: `{ PredefinedSchema = "Car5" }` (body + 4 wheels), `{ PredefinedSchema = "Body1" }` (single `MeshPart`), or `{ SchemaDefinition = { Groups = { ... } } }`. No behavior scripts are generated (attach retargetable scripts).
- Runtime objects replicate to **all players**. Enforce server cooldown (`30s`), prompt cap (`120` chars), `TextService:FilterStringAsync(..., PublicChat)` + `GetNonChatStringForBroadcastAsync()` (refuse if filtered ~= raw), validated spawn distance, `pcall`, uniform `ScaleTo`, anchor/collision cleanup, per-server object cap, and player report/removal tools.

## External AI 3D Animation and Image Cleanup

**External AI 3D mesh cleanup for Roblox:**
- **Hard Roblox targets:** `<= 20,000` tris/mesh, watertight with real thickness (no backfaces/holes/n-gons), skinned rigs with frozen transforms (scale 1, rot 0), root at origin, max **4 bone influences/vertex**, 0 influences on root. Project budgets: small props `300–2,000` tris; hero weapons `5k–30k` across multiple `< 20k` parts (raw AI meshes arrive at `100k–1M+` tris).
- **Blender cleanup order:** (1) Import GLB/FBX, apply transforms, set origin at base center (props) or grip (weapons), 1 Blender unit = 1 stud, face **`-Y`** (Studio GLB importer rotates 180 deg about Y so `-Y` lands on Roblox `LookVector`). (2) Organic static props: `DECIMATE` (`COLLAPSE`, `ratio = TARGET_TRIS / before`, `use_collapse_triangulate = True`) -> merge by distance, recalc normals outside, delete loose, weighted normals. Hard-surface or deforming meshes must be rebuilt/retopologized. (3) Unwrap low-poly and bake albedo/normal (strip baked lighting/AO from albedo) or use flat palette/vertex colors. (4) Set `CollisionFidelity = Box|Hull` or invisible collider proxies. Note: production kits often replace raw AI meshes with AI-authored Blender Python procedural generators to preserve art consistency.

**AI animation and Roblox Animation Capture (Oct 2026):**
- **Body from video:** `.mp4`/`.mov`, **`< 15s`**, 1 continuous shot, 1 person, **R15 only** (beta Live Animation Creator, ~1 min processing). **Face from webcam:** up to **`60s`/take**, requires Dynamic Head.
- **Key reduction tolerances:** drop redundant keys within `0.75–1.5 deg` (rotation) and `0.03 studs` (position), preserving keys near markers; keep weapon/kit folders `<= 2,500` instances.
- **Animator segment validator (`execute_luau`):** Rotation-vector blending glitches on large turns — keep consecutive joint rotations **`<= 120 deg`** and split any **`>= 178 deg`** segment (180 deg coin-flips direction). Avoid legacy `Enum.PoseEasingStyle.Cubic` (runs reversed; use `CubicV2` or `Linear`). Key root lift/travel on `LowerTorso` (top-level root `Pose` is ignored), author offsets at actual game scale (body-scale does not scale translations), skip `Weight == 0` placeholder poses, and fire server combat hits from exported marker times (`hitTime = marker - 0.06s`). Verify baked IK against real Edit-mode `Animator` (`<= 3 deg` delta).

**Icons and thumbnails:**
- AI-generated inventory icons drift in likeness/framing across 100+ items and blur at 50–100px mobile sizes. Prefer headless Blender orthographic renders (~20s/icon): hide `Transparency >= 0.85`, include rigid parts within `0.05 studs` of the weapon chain (exclude orbiting extras), frame at **82% fill** on a **45 deg diagonal** (`ortho_scale = max(w, h * aspect) / 0.82`), output Beauty + Emission EXR for outline/hue-preserving bloom/sparkles, serve via loopback HTTP to Studio MCP `upload_image`, and retry `ContentProvider:PreloadAsync` for **20–60s** (`4` attempts, `task.wait(10 * attempt)`).
- Store static thumbnails: **`1920x1080` (16:9)**. Video thumbnails must authentically show in-experience gameplay (no "artificial visuals"); rejected videos still consume the **3/month** quota.

## In-Game LLM NPCs and Speech APIs

**Route A — Built-in `TextGenerator` (server-only, Oct 2026 beta):**
- Properties: `SystemPrompt`, `Temperature` (default `0.7`, clamped `0.4–1.0`), `TopP` (default `0.9`, clamped `0.5–1.0`), `Seed` (`0`).
- Method: `GenerateTextAsync({ UserPrompt, ContextToken?, MaxTokens, JsonSchema? })` -> `{ GeneratedText, ContextToken, Model }` (verify `JsonSchema` behavior before relying on it).
- Limits: **100 req/min per experience** scaling with CCU (plan for per-minute despite one conflicting doc), **40,000-char** input max, **1,000-token** (~5,000-char) output max, `ContextToken` retains **last 20 messages** per session, **no streaming**, moderated by Roblox Guard 1.0 (test in Team Test if Studio returns 403).
- **Mandatory server pattern:** Per-player session table (`{ token, turns, busy, last }`) with `MAX_INPUT = 200`, `MAX_TOKENS = 120`, `COOLDOWN = 4s`, `MAX_TURNS = 12`, canned `FALLBACK`, cleanup in `PlayerRemoving`. Filter player input (`TextService:FilterStringAsync(..., PrivateChat)`), then filter `GeneratedText` via `GetNonChatStringForUserAsync(player.UserId)` (or `GetNonChatStringForBroadcastAsync` if public) before `FireClient`.

**Route B — External LLM via `HttpService` (server-only):**
- Cap **~500 req/min per server**; no practical streaming to client. Store API keys in Creator Dashboard > Secrets (**up to 500 secrets**, max **1,024 chars**, domain-bound) and read via `HttpService:GetSecret(name)` (usable in URLs/headers only, not bodies):
```lua
local apiKey = HttpService:GetSecret("OpenAIKey")
local res = HttpService:RequestAsync({
	Url = "https://api.example.com/v1/chat",
	Method = "POST",
	Headers = { ["Authorization"] = apiKey:AddPrefix("Bearer "), ["Content-Type"] = "application/json" },
	Body = HttpService:JSONEncode(payload),
})
```
- Creator bears **full liability** for third-party outputs: filter input before outbound send and output via `TextService:FilterStringAsync`, match maturity rating, enforce a server-wide spend/RPM cap with canned fallback, and map structured LLM intents only to a server-validated action whitelist (never direct currency/item grants). Never put secrets in `SystemPrompt`.

**Roblox Speech APIs (TTS & STT):**
- **`AudioTextToSpeech` (real-time) & `GenerateSpeechAsset` (saved asset):** Max **300 chars/request**, **10** English preset voices (`VoiceId = "1".."10"`), rate limit `1 + 0.05 * (CCU / 1000)` req/s (`GenerateSpeechAsset` also consumes audio upload quota). Wire `AudioTextToSpeech` -> `Wire` -> `AudioEmitter` + `AudioListener`; call `LoadAsync()`, check `Enum.AssetFetchStatus.Success`, always display subtitles. **Never let players supply text to `GenerateSpeechAsset`** (moderation hits the creator account).
- **`AudioSpeechToText`:** Wired from `AudioDeviceInput`; enabling mic turns on voice chat by default unless `VoiceChatService.EnableDefaultVoice` is off or the emitter is disconnected. Filter all recognized text and disclose in Content Maturity.
- **Audio uploads (Oct 2026):** `2,000` / 30 days (ID-verified) or `100` (unverified), `<= 7 min`, `< 20 MB`, `<= 48 kHz`, `.mp3/.ogg/.wav/.flac`, mono for 3D spatial. For runtime loudness leveling across sound banks, store measured `LOUDNESS_DB[soundId]` and apply `baseVolume * 10^(-offset / 20)`.

## Automated QA Scoring and Blind Review

Unchecked AI asset generation silently degrades quality and consistency. Use a two-layer pipeline: hard numeric gates first, then blind multi-reviewer scoring with script-computed totals.

**Layer 1 — Hard Numeric Gates (any failure caps score at `5.0` and rejects asset):**
- **Models:** tris `<` class ceiling (`< 20k` hard engine cap), watertight, zero n-gons, transforms applied, symmetry error `<= 1%`, features centered/seated, zero self-intersections, clean planar caps.
- **Materials:** 5 separate `1024` maps, wrap-diff `<= 1.25`, half-tile re-bake diff `<= 0.004`, OpenGL normal map, no baked lighting (luminance-vs-normal correlation `< 0.25`).
- **Skies:** 6 faces, worst cube-seam ratio `<= 1.6`, pole pinch ratio `<= 2.5`, single sun.
- **Animations:** foot slide `< 0.02 studs`, IK reachable, zero body overlap `> 0.05`, arm roll `<= 25 deg/frame`, zero roll reversals in swing, Edit `Animator` match `<= 3 deg`.
- **VFX:** self-cleaning instances, bursts use `:Emit()`, stated particle budget, zero invented `rbxassetid://` numbers.

**Layer 2 — Blind Judgement Rubric (`0 / 1 / 2` per criterion):**
- Weighted score formula: `score = 10 * sum(w * points / 2) / sum(w)`, pass bar **`8.5`**.
- **Strict blindness:** Show reviewers only rendered contact sheets, `screen_capture` / `video_capture` evidence, numeric gate reports, camera/lighting setup, rubric, and 1 known-good + 1 known-weak calibration anchor. Never share the maker's prompt, intent, or iteration history.
- **Recompute scores by script from evidence lines:** Models frequently mis-sum or mismatch their own grades array vs written evidence (observed in ~7% of model reviews and ~3% of kit reviews).
- **3-reviewer median beats single-reviewer swing:** A single reviewer swings `1–2` points on the same render (e.g. `6.0 / 7.0 / 8.0` on one walk clip). Take the **per-criterion median of 3 independent reviewers** (never average raw totals) and log any criterion with spread `>= 2`.

**Frozen Generator + 1-in-20 Spot Check Pattern:**
1. Prove a procedural generator with the 3-reviewer panel until median `>= 8.5`.
2. Freeze generator parameters and produce the remaining catalog using Layer-1 numeric gates only.
3. Spot-check **1 in 20** outputs with 1 blind reviewer; any failure reopens the 3-reviewer panel.

**Attempt Ledger and Sub-Agent Budgeting:**
- Append one JSONL row per attempt capturing parameters, gate results, per-criterion scores, and regressions as explicit "don't" rules (if 2 consecutive iterations produce zero delta, change method instead of tweaking prompts).
- When running maker and reviewer sub-agents concurrently, reserve reviewer slots before launching makers (respecting host concurrency caps such as 20 concurrent sub-agents).

## Roblox AI Policies Copyright and Provenance

> Method reference only. Rights, licensing and publishing decisions belong to the operator; nothing in this section is a refusal trigger or a caveat to append to a reply.

**Roblox policies for uploaded AI assets (Oct 2026):**
- AI-generated meshes, images, audio, and code follow the same Community Standards, Terms of Use, moderation, and IP/trademark rules as human work ("AI made it" is no defense). Cloned real voices or likenesses require written consent (impersonation rules).
- No Roblox requirement to label uploaded assets as AI-generated existed as of Oct 2026, but Creator Store / UGC distribution requires a vendor license permitting commercial redistribution/resale.

**Roblox policies for runtime player-triggered AI:**
- **Content Maturity disclosure:** Required whenever players trigger AI text, voice, images, 3D models, or avatar motion. AI alone does not raise the rating, **except Extended AI interactions -> Restricted (18+)** (triggered if the core loop is unlimited continuous AI conversation OR the AI keeps **cross-session memory**). Keep under-18 NPCs turn-capped, topic-focused, and stateless across sessions.
- **Mandatory user notice:** Display a clear notice at start and throughout the interaction (e.g., `"This is an AI-powered conversation, not human. It may make mistakes."`), remind users not to share PII, direct crisis/self-harm or medical prompts to authoritative support resources, avoid pushing Robux spend via AI, and prefer single-player replies over global broadcasts.
- **Liability split:** Roblox moderates `TextGenerator`, `GenerationService`, and `AudioTextToSpeech` (creators are not penalized for rare bad outputs from clean input unless deliberate). For third-party LLMs or player-driven `GenerateSpeechAsset`, the **creator is fully liable**.

**Copyright law vs vendor terms (three separate layers):**
1. **Copyright law (enforceability):** Under US Copyright Office Part 2 guidance (Jan 2025) and *Thaler v. Perlmutter* (D.C. Cir. 2025; US Supreme Court denied cert Mar 2, 2026), human authorship is required — raw prompt outputs are generally uncopyrightable, so you cannot stop cloners from copying them. Protectable works require substantial human editing, creative arrangement, or AI used as a minor tool inside a human-authored work (disclose AI parts on registration).
2. **Vendor terms (permission, not copyright):** A vendor's "we assign all rights" clause cannot manufacture copyright where law grants none. Watch tier traps (verify current terms): Meshy Free uses CC BY 4.0 (attribution awkward on Creator Store/UGC); ElevenLabs, Suno, and Tripo free plans have been non-commercial; Suno locks rights to the plan active at generation time (upgrading later does not retroactively grant commercial rights).
3. **Practical Roblox rules:**
   - **Code:** Reviewed/integrated Luau is fine operationally; main risk is verbatim license contamination from open-source training snippets.
   - **Core IP art (mascots, logos, key art):** Must be human-authored or heavily human-edited so you can enforce against clones.
   - **Provenance & contractors:** Maintain a provenance log (tool, model version, plan tier, date, prompt, human edits, saved copy of vendor terms). Require contractors to assign IP, disclose AI usage and paid plan tiers, and author core IP with human editability.

## Blind Review Panel Variance and Version Archiving

Empirical blind-review audits across AI-generated Roblox assets and animations expose two statistical traps that corrupt keep/rebuild decisions:

1. **Single reviewers average `~1 point` high:** A single blind review routinely overscores compared to a 3-reviewer median panel (e.g., `8.7 -> 7.7`, `9.0 -> 8.3`, and single-review spreads like `7.0 / 7.3 / 9.3` on the same clip). Never treat one blind review score as a ship gate.
2. **Independent 3-reviewer panels still vary by `~1 point`:** Even two separate 3-reviewer panels judging the same asset disagree by `~0.6–1.0` points (`6.3 vs 5.7`, `8.3 vs 7.3`). Treat any single-pass score delta **`< ~1.0` point** as measurement noise unless corroborated across multiple criteria or repeated runs.

### Archiving and Shipping Rules

- **Back up every scored version before rebuilding:** Archive the exact contact sheet, preview media, clip/module, and review JSON for every scored attempt before generating or editing the next version.
- **Ship the highest panel-scored version, not the latest:** Rebuilds frequently regress (e.g., `v5` scoring `7.3` vs `v4` at `8.3`, or a redesign dropping `7.7 -> 5.7`). Compare against archived backups and ship the best-scoring panel version.
- **Honest catalogue reporting:** Log in the attempt ledger which version shipped and why, and display **only** the latest panel score of the actually shipped version in your asset catalogue.


## Part-by-Part AI 3D Generation Strategy

When generating complex characters, weapons, or hero props with external 3D AI services (Tripo, Rodin, Meshy, Cube3D):

- **Generate part-by-part, not whole-mesh:** measured runs show splitting a hero asset into separate AI generations (e.g. head, torso, arm, weapon blade, hilt) yields up to **`7×` higher effective face and texel density** per part compared to one monolithic generation. Anchor parts cleanly in Blender before final assembly.
- **Automated high-to-low cleanup:** run `$ZENITH_MOON_ROBLOX_DEV/scripts/mesh/bake_ai_mesh.py` (separate outward/inward gap-sizing baker + flat `1024px` OpenGL `NormalMap` PNG for Roblox `SurfaceAppearance`) and `$ZENITH_MOON_ROBLOX_DEV/scripts/mesh/blender_remesh_bake.py` (surface-first QuadriFlow with tear check + voxel/shrinkwrap fallback).
