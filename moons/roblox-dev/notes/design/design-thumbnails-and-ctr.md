---
title: Design Thumbnails and CTR reference
---

<!-- tldr:start -->
Roblox thumbnails, icons, titles, and CTR/qPTR reference: Little's Law CCU model, CTR vs PTR vs qPTR definitions, 16:9 Home tile specs (<3 MB, 2-5 personalisation slots, 10 gallery slots, 3 videos/mo) and policy rules, 3-element composition and safe-zone geometry, 8 genre dialects plus top-game title/icon rules, Studio PhotoStudio MCP capture and animation/VFX freeze scripts, 2-gate 10-point scoring rubric, and Lehr sample-size / multi-armed bandit A/B testing decisions.
<!-- tldr:end -->

## Discovery Funnel CTR to CCU and Store Specs

### Metric Definitions and Little's Law

- **CTR** = clicks / impressions (Sponsored ads).
- **PTR** = plays / Home Recommended impressions (Acquisition dashboard; top ranking signal).
- **qPTR** = qualified plays / Home Recommended impressions (filters accidental clicks and instant bounces; primary thumbnail KPI). Replacing Home Recommended icons with 16:9 tiles (March 2024; mobile/tablet rollout updated Feb 2025) lifted unique plays by **`+7.2%`** (Roblox staff post).
- **CCU model:** `avg CCU = (sessions/day * avg session minutes) / 1,440`; peak CCU is typically `1.5x–2.5x` average.
- **Ranking eligibility:** Only organic Home "Recommended for You" feeds ranking (Sponsored ads, Search, Friends, Continue, Charts do not). Custom thumbnails are mandatory for Home impressions (auto-generated Studio camera thumbnails get `0`). Ads attribute plays/earnings up to `30 days` (`48 h` reporting lag).
- **Post-CTR fix order:** 1) First-play bounce (`<60 s` and `61–180 s`), 2) Promise delivery in minutes 1–2, 3) D2–7 and D8–28 return hooks, 4) Session depth up to the `60 min/user/game/day` ranking cap, 5) Intentional co-play, 6) Repeatable monetization, 7) Server fill.

### Platform Specs and Policy Rules

| Asset | Dimensions / Format | Limits & Surfaces |
|---|---|---|
| Home Personalisation Thumbnails | `1920 x 1080` (16:9; non-16:9 is stretched), JPG/PNG/GIF/TGA/BMP, **`< 3 MB`** | `2–5` active slots (`Thumbnails -> Home Page` tab); personalisation activates at 2 |
| Details Gallery | `1920 x 1080` 16:9 images or videos | Up to `10` total (`Experience Detail Page` tab); add 1-sentence alt text |
| Video Thumbnails | Real gameplay footage, no voice/lyrics/fake UI | Free, **`3` uploads/month** (rejected uploads count); unsupported on Xbox/PS/VR; appears first on details |
| Game Icon | `1:1` square, min `512 x 512` (renders `~150 x 150` or `50 px`) | `1` icon per locale (`Places -> <start place> -> Icon`); Continue/Search/Charts |
| Event / Sponsored | `16:9` on Home (auto-resized if not) | Up to `5`/event; up to `10`/ad campaign |

- **Hard policy bans:** No off-platform links, Discord handles, or QR codes (use Social Links); no Robux piles, `"FREE ROBUX"`, real-money prices, or promotional/discount claims; no other games' IP/duplicative layouts; must match Content Maturity label; AI art obeys identical rules. Remove stale seasonal thumbnails immediately after events.

## Composition Genre Patterns and Title-Icon Craft

### Composition Geometry and Subtraction Pass

- **Hard cap: `3` readable elements** (1. focal subject **`30–45%`** of 16:9 frame or **`60–80%`** of icon, 2. secondary promise element, 3. optional logo/text). Face height `>= 8–10%` of frame; tiny-avatar vs giant-subject ratio `>= 1:4`.
- **Value contrast:** In greyscale, separate subject from background by **`30–40` lightness points** (on `0–100` scale). Add `10–20%` edge vignette, rim light + contact shadow, and keep hero above mid-grey for dim phone screens. Add dark outline + bright rim on icons so they pop on both dark and light Roblox themes.
- **Safe areas:** Keep **bottom `15–20%`** (player count/metadata) and **`~5%` corners** free of essential detail; place all 3 elements inside the center `80% x 70%`. Put focal point on upper rule-of-thirds looking **into** the frame; never crop through eyes.
- **Text discipline:** Prefer text-free (zero localization cost). If used on thumbnails: max `2–3` payoff words, heavy font `>= 8–10%` height (`90–110 px` at 1080p), `6–10 px` dark outline/shadow, top/side third only. Skip spam (`"UPDATE"`, `"NEW!!"`, `"FREE"`, `"OP"`). Keep icons text-free unless an established brand.
- **Subtraction order:** Cut 1) `>2` characters, 2) stickers/arrows/emojis, 3) bright background clutter, 4) particles crossing faces, 5) non-payoff text. Still unclear at `320 x 180`, `160 x 90`, or `1%` blur? Move camera closer.

### Genre Dialects and Top-Game Store Patterns

Audit `20` phone tiles in your genre monthly: keep `2–3` recognition cues + `1` difference cue. Never mix *Mood art* (character/atmosphere, no headline) and *Number art* (giant `$` or `$/s` income fantasy, incremental/tycoon only):
- **Simulators:** Grinning/shocked avatar + collectible burst + big stat (`30–45%` hero); truth trap: unreachable numbers.
- **Tycoons:** High-angle glowing base + grinning owner + income/sec; truth trap: endgame base implied as start.
- **Obbies:** Low-angle tall colorful tower + tiny mid-fall avatar + lava/void.
- **Horror:** Dark frame, single monster with **bright glowing eyes**, 1–2 tiny scared avatars, 1 accent hue, heavy vignette, no text.
- **Anime/Battlegrounds:** 1–2 fighters clashing mid-attack, diagonal massive real VFX (freeze real emitters).
- **Roleplay/Social:** Fashionable group doing an activity in golden daylight; consistent template frame (swap inner scene only).
- **RNG/Collection:** Glowing rarity reveal + amazed avatar + real odds/banner matching code.
- **Trend (steal/escape):** Bright chaotic diagonal showing thief + prize + pursuer + `$/s` rate; never copy unlicensed memes/layouts.
- **Titles & Icons (top-game rules):** Keep fixed brand + `1` moving slot (`[🎃] Brand`, `Brand [UPDATE]` or `[SOON]`->`[NOW]`); never use `"Roblox"`/`"Blox"` on games created `>= 22 June 2022`. `8/10` top icons are tight character faces readable at `50 px`. Seasonal swaps recolor a fixed template (keep evergreen gallery slots beyond slot 1); A/B test platform event borders on vs off.

## Studio Capture Lighting Posing and Blender Workflow

### Deterministic PhotoStudio Setup via Studio MCP

Build a dedicated PhotoStudio place with `3–5` photogenic sets and lighting preset folders (`ClockTime` `6.5–7.5` or `17–18` for golden hour, or night for neon). Add three-point lighting: Sun key (`3/4` from camera side), bright complementary `SpotLight`/`PointLight` rim behind/above subject (must still glow at `320 x 180`), soft fill near camera, modest `Atmosphere.Density`, `BloomEffect`, `ColorCorrectionEffect`, and `DepthOfFieldEffect` (`FarIntensity = 0.3–0.6`, low `NearIntensity`).

Because animations do not advance in Edit mode, start a Play/Run session (`start_stop_play`), then use `execute_luau` to freeze rigs/VFX, set exact camera framing (`FOV 30–50` hero close-up, `60–80` scale shot), and hide all UI before calling `screen_capture`:

```lua
--!strict
-- Run inside Play/Run session via execute_luau before screen_capture
local StarterGui = game:GetService("StarterGui")
local Players = game:GetService("Players")

local function freezePose(animator: Animator, animId: string, freezeAt: number)
	local anim = Instance.new("Animation")
	anim.AnimationId = animId
	local track = animator:LoadAnimation(anim)
	track:Play(0)
	track.TimePosition = freezeAt
	track:AdjustSpeed(0)
end

local function freezeVfx(root: Instance)
	for _, d in root:GetDescendants() do
		if d:IsA("ParticleEmitter") then
			d:Emit(12)
			d.TimeScale = 0
		end
	end
end

local function lockShot(cframe: CFrame, fov: number)
	local cam = workspace.CurrentCamera
	cam.CameraType = Enum.CameraType.Scriptable
	cam.FieldOfView = fov
	cam.CFrame = cframe
	StarterGui:SetCoreGuiEnabled(Enum.CoreGuiType.All, false)
	local lp = Players.LocalPlayer
	if lp then
		for _, g in lp.PlayerGui:GetChildren() do
			if g:IsA("ScreenGui") then g.Enabled = false end
		end
	end
end
```

Save shot `CFrame` and `FOV` tables in a `ModuleScript` for repeatable seasonal re-shoots. Wait a few seconds after camera moves for streaming/LOD to settle. Never capture live gameplay with chat or player names.

### Grading, Export, and Optional Blender Path

- **Export:** Capture at `>= 1920 x 1080` pure `16:9` (or supersample `3840 x 2160` -> `1920 x 1080`), apply `10–20%` edge vignette and light post-downscale sharpen, export sRGB **JPG quality ~90** (`< 3 MB`; busy 3D PNGs hit `3–6 MB`), name `YYYY-MM-DD_idea_vN.jpg`, and upload via `upload_image` / Creator Dashboard.
- **Blender path:** Export `.obj` **near world origin** (prevents float jitter; export posed avatars during Play), match Studio FOV directly in Blender camera lens, prefer **Eevee** over Cycles (Cycles drifts realistic and risks G1 mismatch), and watch Blender 4.x **AgX** view transform desaturating bright Roblox colors.

## Review Rubric Scoring Gates and A-B Testing

### 2-Gate, 10-Point Pre-Upload Rubric

Prepare 7 inputs: full `1920 x 1080`, `320 x 180` and `160 x 90` downscales, greyscale, current icon, `2–3` raw in-game screenshots (mandatory — without them G1 is `unknown` and cannot pass), 1-line genre+promise, and optional `6–10` competitor tiles at `320 x 180`.
- **Hard Gates (any fail -> `blocked_by_gate`):** `G1_truthful` (all assets/VFX/UI/numbers exist in-game in same style) and `G2_policy` (no off-platform links/Robux claims/borrowed IP, matches maturity rating).
- **10 Scored Criteria (`0`, `0.5`, or `1` each; max `10`):** `focal_subject`, `small_size_readability` (judged ONLY from `320 x 180` & `160 x 90`), `value_contrast` (from greyscale), `genre_clarity` (1-second stranger ID), `emotion_action`, `text_discipline`, `safe_area`, `brand_consistency`, `novelty`, `clutter_control`.
- **Verdict bands:** **`8.5–10`** `upload`; `7–8` `fix_then_upload`; `5–6.5` `reshoot`; `< 5` `new_concept`.
- **Reviewer JSON format:** `{"gates":{"G1_truthful":"pass|fail|unknown","G2_policy":"pass|fail","gate_notes":""},"scores":{...},"total":8.5,"verdict":"upload","fixes":[{"criterion":"","fix":""}]}`. After `10–20` live thumbnails, correlate rubric scores against live qPTR and playtime.

### Multi-Armed Bandit A/B Testing and Sample Sizing

Roblox Thumbnail Personalisation tests **`2–5`** active Home thumbnails via a multi-armed bandit (hourly re-allocation per user group on qPTR; avg **`+8.5%`** qPTR lift, up to **`+50%`**; needs **`>= 1,000 DAU`** for reliable signal).
- **Lehr's rule (`80%` power, `5%` alpha):** `impressions/variant ≈ 16 * p * (1 - p) / d^2`:
  - `4% -> 5%` (`+25%` rel): `~6,100` imp/variant
  - `4% -> 4.6%` (`+15%` rel): `~17,000` imp/variant
  - `4% -> 4.32%` (`+8%` rel): `~60,000` imp/variant
  - `8% -> 9.2%` (`+15%` rel): `~8,200` imp/variant
- **95% CI:** `qPTR ± 1.96 * sqrt(qPTR * (1 - qPTR) / impressions)`. Run **`7–14` days** (never judge after 2 days due to novelty; never start on a major update day; never change icon, thumbnails, and title in the same week).
- **5-slot strategy:** 1 control + 2 distinct concept challengers + 2 single-variable control tweaks. Do not delete all "losers" — keep niche segment winners active.
- **Decision matrix:** qPTR up + Playtime up/flat -> **Keep**; qPTR up + Playtime down / Bounce up -> **Over-promise (retire or fix FTUE)**; qPTR down + Playtime up -> **Keep as segment winner**; both down -> **Retire**.
- **Icons (no native A/B):** Time-slice `14 days A vs 14 days B` holding thumbnails constant and trust only `>= 30%` lifts on icon-led sources (Continue/Search/Charts), or pre-test the hero face as a 16:9 thumbnail. Pre-launch, benchmark `4–6` distinct promises evenly with a small Sponsored ad test (up to `10` creatives).
