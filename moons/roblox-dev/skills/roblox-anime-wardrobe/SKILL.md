---
name: roblox-anime-wardrobe
description: Build anime outfits and separate Character Head Packets on blocky Roblox R15 rigs (Method 1) or reconstruct classic block R6 characters part by part (Method 2), with live R15 rig capture, matte GLB patching, and Studio Fabric glare calibration.
---

# Roblox Anime Wardrobe

Choose the right outfit/head construction path before generating art or meshes, and keep anime surfaces matte in Roblox Studio.

## Choose the method

- **Method 1 — Tailored rig + UV-painted outfit + separate head packet:** use for R15 (default) or fitted outfits needing clean deformation, layered cloth returns, and swappable heads.
- **Method 2 — Per-part 3D reconstruction on classic block R6:** use for rigid block R6 (`2x2x1` torso, `1x2x1` limbs) built from 3D generators on a 4-job symmetric budget.

## Companion scripts (`$ZENITH_MOON_ROBLOX_DEV`)

- `scripts/anime/capture_block_r15.luau` — Studio capture of exact block R15 parts, attachments, and `Motor6D`/`AnimationConstraint` frames (`< 0.005` stud bind-pose check).
- `scripts/anime/matte_glb.py` — patches exported `.glb` materials to fully matte (`roughnessFactor=1`, `metallicFactor=0`, `specularFactor=0`, `ior=1`).
- `scripts/anime/replicate_images.py` — stdlib-only batch image-edit runner (`--dry-run`, `--resume`, SHA-256 receipts).

## Hard checks

- Capture the live rig first instead of trusting memory (`2.40` waist, `4.00` neck, `1.00` upper arm width on stock block R15).
- Seat separate heads by jaw/face width, never by hair bounding box.
- Reverse triangle winding and transform normals whenever mirroring a reconstructed R6 limb.
- Test unlit albedo vs moving-camera orbit to separate painted highlights from specular glare; use `Enum.Material.Fabric` + `Reflectance = 0` for matte cloth checks.

## Reference notes

- Method 1 tailored R15 outfits and head packets: notes title="Roblox Anime Wardrobe and R6 Reconstruction reference" section="Method 1 Tailored Rigs and Character Head Packets"
- Method 2 per-part R6 reconstruction and budgets: notes title="Roblox Anime Wardrobe and R6 Reconstruction reference" section="Method 2 Per-Part R6 Reconstruction"
- Studio matte calibration, gray-mesh trap, and live R15 capture: notes title="Roblox Anime Wardrobe and R6 Reconstruction reference" section="Studio Matte Calibration and Block R15 Capture"
