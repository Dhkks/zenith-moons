---
title: Roblox Video to Mocap Pipeline reference
tags: [animation, mocap, video, r15, r6, exmr, flowhmr, sam, weapon]
---

<!-- tldr:start -->
Optional local-GPU pipeline turning a real or AI-generated video clip into editable Roblox R15/R6 animations with held weapons: RGB MoCap setup (`ExMR` vs `FlowHMR`, `SAM 3.1 --prompt person`, AMD ROCm patch), `mocap.py` CLI workflow, weapon ridge tracking/retargeting (`weapon_fit.py`, `weapon_apply.py`), and quantitative QA thresholds.
<!-- tldr:end -->

## Setup Capture Models and AMD ROCm

Use this optional trail when converting a phone clip, YouTube clip, or AI-generated mannequin video into R15/R6 animation (`$ZENITH_MOON_ROBLOX_DEV/scripts/mocap/scripts/mocap.py`). It requires Windows + Blender 5.x + `ffmpeg` + an external local RGB MoCap installation (`RGBMOCAP`, default `C:\RGBMoCap`).

- **Pick the capture model per take:**
  - **`ExMR`:** faster, strong for static camera and close/medium framing.
  - **`FlowHMR`:** preferred for moving cameras and full-body acrobatic takes.
- **Tracker gotcha (`SAM 3.1`):** always pass `--prompt person` when using `SAM 3.1` tracking so it locks onto the actor instead of drifting onto background objects.
- **Clip prep:** cut the exact action window with `ffmpeg` before capture (or fetch with `yt-dlp`). When generating AI mannequin reference clips, keep a static or gentle camera, full body in frame, flat contrasty ground, and simple clothing silhouettes.
- **AMD GPU patch:** on RX 7000 cards (`gfx1101`), run `$ZENITH_MOON_ROBLOX_DEV/scripts/mocap/scripts/rgbmocap_amd.py` once to switch RGB MoCap's runtime to AMD ROCm PyTorch (`TORCH_ROCM_AOTRITON_ENABLE_EXPERIMENTAL=1` is set automatically by `mocap.py`).
- **CLI loop (`mocap.py`):**
  1. `setup` — checks RGB MoCap, Blender, `ffmpeg`, and required models.
  2. `init <ws>` — lays out `<ws>` and builds plain R15/R6 rigs from `$ZENITH_MOON_ROBLOX_DEV/assets/rig_spec.json`.
  3. `capture <ws> <video> <take> --model exmr|flowhmr --camera static|moving --person N [--tracker sam31 --prompt person]`
  4. `bake <ws> <take> [--r6 follow|share] [--much 0.8] [--straight 35,45] [--over 0.35] [--lying none|legs|arms] [--tilt 35,60]`
  5. `figures <ws> <take> [--follow] [--test]`
  6. `weapon <ws> <take> --weapon <model.blend> --paint <png|#hex> --kind blade|gun --length <m>`
  7. `check <ws> <take>` -> `clean <ws> <take> --rig R15|R6`

## Weapon Tracking Retargeting and QA Thresholds

- **Weapon `.blend` contract:** forward along `-Y`, up along `+Z`, grip origin at `(0,0,0)`, separate `Mag` part for guns/reloads.
- **On-screen weapon tracking (`weapon_fit.py`):** combines SAM hand keypoints with Hessian thin-ridge ray scoring and dynamic-programming temporal smoothing, plus automatic 2-hand grip detection (`on_screen`).
- **Weapon retargeting (`weapon_apply.py`):** applies adaptive direction smoothing, 2-bone IK off-hand grip, smooth blade roll (`edge_lead`), **depth-first self-stab clearance (`ease_clear`)** so the camera-plane silhouette stays faithful, a **`RightGrip` bone on R6** (matching Roblox `Motor6D`), and ballistic **`mag_reload()`** drop/pouch pickup.
- **Delivery QA thresholds (`check`):**
  - `human_limits.py`: zero `BROKEN` ROM envelope, hinge, or spine violations.
  - `twitch_check.py`: zero single-frame snaps/flicks or between-frame `aside()` double-image bulges.
  - `stab_check.py`: zero blade self-stabbing runs inside posed R15/R6 boxes.
  - `shake_check.py`: `< 3°/frame` held-weapon Gaussian residual (`sigma = 2` at 60fps); sharp cuts lead with the edge (`EDGE |cos| > 0.9` at `> 10` studs/s).
  - `clip_check.py` / `jump_check.py`: zero SAT OBB prop penetrations and zero 2nd-diff pops `> 0.35` studs / teleports `> 1.2` studs/frame.
  - `r6_lying_fix.py`: blend R6 limb tops back to native torso joints when torso tilt hits `35°–60°` (dives, rolls, prone).
