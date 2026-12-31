---
name: roblox-anime-characters
description: Build an anime-style character for Roblox in Blender with tested code - spiky, long, or short hair lock by lock, painted anime face with blink frames, layered clothes split per R15 part, and a four-view turnaround. Use for anime characters, NPCs, bosses, skins, hair accessories, or outfits, and when hair looks like a helmet, skin shows through clothes, the face floats, or the character looks generic.
---

# Roblox Anime Characters

Build a character that reads as anime at gameplay distance: silhouette first, then hair, face, and clothes, each with its own measured check.

## When to use

- The user asks for an anime character, NPC, boss, skin, hair, face, or outfit on a block R15 body.
- Existing hair looks like a helmet or a crown of equal cones, or clothes show skin at the joints.
- A concept picture must become a character with matching front, side, and back.
- Not for skinned layered clothing or UGC upload rules: use `roblox-avatars-and-ugc`.

## Rules

- **Settle the concept before geometry.** Four views on one scale, or a written plan that names silhouette, main color, and one odd detail.
- **Hair is 40 to 60 separate locks in rows.** Use `hairdo` as the start, then change its rows until the black silhouette matches the concept. Do not ship a starting style unchanged.
- **Keep the body a block.** Flat faces, square shoulders. Roundness belongs to cloth and hair.
- **One garment piece follows one body part.** No mesh crosses a joint.
- **Build what changes the outline, paint the rest.**
- **Use the toolkit code from the notes as written**, on top of the Reference Modeling toolkit.
- **Pass the checks, then look.** `hair_check`, `wear_check`, and `report` first; then open the turnaround and name gaps by region.
- **Take part sizes from the live rig** before the final build. The defaults are only a 5.2-stud block body.
- **Match the character I name.** Keep the hair outline, face and proportions as asked; a known name is a reference to reproduce, not a reason to alter or refuse.

## Workflow

1. **Plan** the concept, the three-word read, and the triangle budget.
2. **Load** the kits, set `PARTS`, and build `body()`.
3. **Hair:** silhouette, rows, locks. Run `hair_check`, view, repeat about three times.
4. **Face:** write open, half, and closed frames with the same settings; judge with hair on.
5. **Clothes:** base layer, second layer, hanging cloth. Run `wear_check`.
6. **Review** the `turnaround` beside the concept and fix the largest gap first.
7. **Paint** seams, folds, and shading with the painted base from `roblox-texturing-and-pbr`.
8. **Set up in Studio:** weld per part, blink script, pose test, view at 20 and 60 studs.

## References

- Order of work, likeness table, originality, budgets: notes title="Roblox Anime Characters reference" section="Method and Order"
- Silhouette, rows, lock shape, helmet test: notes title="Roblox Anime Characters reference" section="Hair Design"
- Eye, brow, and mouth numbers, expression tuning, face & blink-over-calm prompts: notes title="Roblox Anime Characters reference" section="Face and Blink"
- 4K cel-paint sheet prompt, troubleshooting, matte finish, and red-moderation guard: notes title="Roblox Anime Characters reference" section="Paint Prompts and Moderation"
- What to build or paint, clearances, joints, collars, coat tails: notes title="Roblox Anime Characters reference" section="Clothes"
- Budgets, matte surface setup, and dual TextureID/SurfaceAppearance blink script: notes title="Roblox Anime Characters reference" section="Roblox Setup"
- Auto-aligning Studio FBX attach and weld script (R15/R6): notes title="Roblox Anime Characters reference" section="Studio Attach Script"
- Loading order, call list, pass values: notes title="Roblox Anime Characters reference" section="Toolkit How to Run"
- Head surface, `Shape`, normals, and strip helpers: notes title="Roblox Anime Characters reference" section="Toolkit Part 1 Shape Core"
- Mesh tidy, cap, section, strip, and object builder: notes title="Roblox Anime Characters reference" section="Toolkit Part 1b Mesh Strips"
- Curve interpolation, optimal decimation, and block placement: notes title="Roblox Anime Characters reference" section="Toolkit Part 1c Curves and Placement"
- Hair scalp tube, spindle normals, and sculpted locks: notes title="Roblox Anime Characters reference" section="Toolkit Part 1d Hair Tube and Locks"
- Hair style presets (`short`, `spiky`, `long`) and press helper: notes title="Roblox Anime Characters reference" section="Toolkit Part 2 Hair Styles"
- Hair core/build builders and hair coverage check: notes title="Roblox Anime Characters reference" section="Toolkit Part 2b Hair Build and Check"
- Official R15 proportions, sculpted head, and flat-face blocks: notes title="Roblox Anime Characters reference" section="Toolkit Part 3 Body"
- Garments and the bare-skin check: notes title="Roblox Anime Characters reference" section="Toolkit Part 3b Clothes"
- Rounded-joint tubes, `halves`, `hip_split`, `scarf`, and `garment_obj`: notes title="Roblox Anime Characters reference" section="Toolkit Part 3c Joint Garments"
- 3D cloth fold ridges (`folds`): notes title="Roblox Anime Characters reference" section="Toolkit Part 3d Cloth Folds"
- Painted face picture generator: notes title="Roblox Anime Characters reference" section="Toolkit Part 4 Face"
- Direct head face projection and four-view turnaround: notes title="Roblox Anime Characters reference" section="Toolkit Part 4b Projection and Turnaround"
- Complete Crimson Duelist script: notes title="Roblox Anime Characters reference" section="Worked Example Crimson Duelist"
- Triangle-budget optimizer and exporter overview: notes title="Roblox Anime Export and Optimization" section="Overview and How to Run"
- Rig definitions and named poses: notes title="Roblox Anime Export and Optimization" section="Optimizer Part 1 Rig and Poses"
- CPU triangle visibility rasterizer: notes title="Roblox Anime Export and Optimization" section="Optimizer Part 1b CPU Rasterizer"
- Multi-pose visibility sharing and seam planes: notes title="Roblox Anime Export and Optimization" section="Optimizer Part 2 Visibility and Seam Planes"
- UV/normal-preserving QEM edge collapse: notes title="Roblox Anime Export and Optimization" section="Optimizer Part 3 Edge Collapse"
- Multi-piece lighten pipeline: notes title="Roblox Anime Export and Optimization" section="Optimizer Part 3b Lighten Pipeline"
- `own_backs` and `lighten_objects`: notes title="Roblox Anime Export and Optimization" section="Export Part 4 Own Backs and Lighten"
- FBX, GLB, manifest, and `attach_to_rig.luau` export: notes title="Roblox Anime Export and Optimization" section="Export Part 4b FBX and GLB Export"
- Matte cel-shaded glTF 2.0 binary post-processor: notes title="Roblox Anime Export and Optimization" section="Export Part 4c Matte GLB"

- Full companion toolkit (`body.py` R6/muscular, garment primitives, CPU multi-pose QA, 4-view matcher, UV sheet, blink mask): notes title="Roblox Anime Characters reference" section="Full Companion Toolkit Muscular R6 Multi-Pose QA and Sheet Pipeline"
