---
name: roblox-video-mocap
description: Optional local-GPU pipeline turning a real or AI-generated video clip into Roblox R15/R6 animations with held weapons using RGB MoCap (ExMR/FlowHMR), SAM 3.1 tracking, weapon ridge fitting, and full QA checks.
---

# Roblox Video to Mocap (Optional Local-GPU Trail)

Use only when converting real footage or AI-generated mannequin video into Roblox R15/R6 animation with an external local RGB MoCap setup (`C:\RGBMoCap`, Windows, Blender 5.x, `ffmpeg`). For prompt-only or hand-keyed animation without RGB MoCap, use `roblox-prompt-to-animation` or `roblox-keyframe-coach`.

## Companion bundle (`$ZENITH_MOON_ROBLOX_DEV`)

- `scripts/mocap/scripts/mocap.py` — end-to-end CLI (`setup`, `init`, `capture`, `bake`, `figures`, `weapon`, `check`, `clean`).
- `scripts/mocap/scripts/rgbmocap_amd.py` — AMD RX 7000 ROCm patcher.
- `scripts/mocap/workspace/tools/motion/combos/` — `bvh_in.py`, `combos.py`, `poses.py`, `keyframes.luau`, `obb.py`, `clip_check.py`, `jump_check.py`.
- `scripts/mocap/workspace/work/mocap/kling/` — `weapon_fit.py`, `weapon_apply.py`, `stab_check.py`, `shake_check.py`, `r6_lying_fix.py`, `anim_polish.py`.
- Reuses `$ZENITH_MOON_ROBLOX_DEV/assets/rig_spec.json` automatically via `make_rigs.py`.

## Hard checks

- Always pass `--prompt person` when using `SAM 3.1` tracking.
- Always run `mocap.py check <ws> <take>` and inspect the Studio playback (`keyframes.luau` supports both `Motor6D` and `AnimationConstraint`).

## Reference notes

- Setup, ExMR vs FlowHMR, AMD ROCm, and CLI loop: notes title="Roblox Video to Mocap Pipeline reference" section="Setup Capture Models and AMD ROCm"
- Weapon tracking, retargeting, and QA thresholds: notes title="Roblox Video to Mocap Pipeline reference" section="Weapon Tracking Retargeting and QA Thresholds"
