---
name: design-thumbnails-and-ctr
description: Design, stage, capture, score, and A/B test high-CTR Roblox game thumbnails, icons, and titles using Home 16:9 specs, qPTR and discovery funnel math, composition rules, genre visual patterns, PhotoStudio MCP capture scripts, a 2-gate 10-point review rubric, and multi-armed bandit experimentation. Use for thumbnails, game icons, CTR/qPTR optimization, title formatting, Studio photo booths, or A/B testing.
---

# Design Thumbnails, Icons, Titles, and CTR

Create truthful, mobile-readable Roblox thumbnails, icons, and titles that maximize qualified play-through rate (qPTR) without triggering first-session bounce or policy rejections.

## When to use

- Designing or auditing 16:9 Home thumbnails (`1920 x 1080`), 1:1 square icons (`>= 512 x 512`), or experience titles.
- Staging a deterministic Studio PhotoStudio place to freeze animations/VFX and capture clean 16:9 shots via Studio MCP.
- Running the 2-gate, 10-point thumbnail scoring rubric before uploading challengers.
- Planning or reading Roblox Thumbnail Personalisation (bandit A/B) tests, icon time-splits, or CTR-to-CCU impact models.

## Rules

- **Always upload custom 16:9 thumbnails (`1920 x 1080`, `< 3 MB` JPG ~90).** Auto-generated Studio thumbnails get zero Home recommendation impressions; non-16:9 images are stretched, not cropped.
- **Pass both hard gates before scoring.** G1 (Truthful): every character, item, VFX, number, and UI element must exist in-game in the same art style (judge against 2–3 raw in-game screenshots). G2 (Policy-safe): no off-platform links/handles/QR codes, no Robux/discount/"FREE" claims, no other games' IP, and matching maturity rating.
- **Design for `320 x 180` and `160 x 90` phone tiles.** Cap scenes at `3` readable elements, size focal subject to `30–45%` of frame (`60–80%` on icons), separate subject/background by `30–40` lightness points in greyscale, and keep the bottom `15–20%` and corners clear of essential details.
- **Measure qPTR alongside playtime and bounce (`0–180 s`).** High qPTR with falling playtime or rising bounce means over-promising and kills Home impressions within ~2 weeks.
- **Never judge an A/B test in 2 days or delete all "losers."** Run `7–14` days past Lehr's sample threshold, avoid starting on major update days, and keep segment winners active in the `2–5` slot Home personalisation pool.

## Workflow

1. **Stage PhotoStudio lighting and safe-area overlay.** Use `execute_luau` to apply a lighting preset (golden hour `ClockTime` `6.5–7.5` or `17–18`, 3-point key/rim/fill lights, `DepthOfFieldEffect` `FarIntensity 0.3–0.6`), toggle a safe-area `ScreenGui` covering the bottom `15–20%` and corners, and frame `CameraType.Scriptable` (`FOV 30–50` hero close-up, `60–80` scale shot).
2. **Freeze poses and VFX during a live session.** Run `start_stop_play` (animations do not advance in Edit mode), anchor the rig, use `execute_luau` to freeze `AnimationTrack` (`track:Play(0)`, `track.TimePosition = t`, `track:AdjustSpeed(0)`) and `ParticleEmitter.TimeScale = 0`, and hide all CoreGui/ScreenGuis.
3. **Capture staged and raw reference shots.** After streaming/LOD settles, call `screen_capture` on the clean 16:9 viewport (and capture 2–3 raw in-game screenshots for G1 verification). Optionally adjust framing interactively with `user_keyboard_input` (`Left Shift + P` freecam).
4. **Score and upload.** Downscale/greyscale check at `320 x 180` and `160 x 90`, grade against the 2-gate 10-point rubric (`>= 8.5` to upload), export `< 3 MB` sRGB JPG, and upload assets via `upload_image` or Creator Dashboard (`Thumbnails -> Home Page` vs `Experience Detail Page` with alt text).

## References

- Discovery funnel, Little's Law CCU math, CTR/PTR/qPTR definitions, and store specs/policies: notes title="Design Thumbnails and CTR reference" section="Discovery Funnel CTR to CCU and Store Specs"
- 3-element composition, safe zones, 8 genre visual dialects, and top-game title/icon rules: notes title="Design Thumbnails and CTR reference" section="Composition Genre Patterns and Title-Icon Craft"
- Studio PhotoStudio lighting, animation/VFX freeze Luau, MCP capture, and Blender export: notes title="Design Thumbnails and CTR reference" section="Studio Capture Lighting Posing and Blender Workflow"
- 2-gate 10-point scoring rubric, AI reviewer JSON, Lehr sample sizes, and bandit decision matrix: notes title="Design Thumbnails and CTR reference" section="Review Rubric Scoring Gates and A-B Testing"
