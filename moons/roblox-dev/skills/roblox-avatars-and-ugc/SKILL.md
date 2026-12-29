---
name: roblox-avatars-and-ugc
description: Author, validate, publish, and script Roblox UGC accessories, body bundles, emotes, layered clothing cages (WrapLayer), Marketplace pricing/Limiteds, HumanoidDescription outfit persistence, AvatarEditorService in-game editors, and Avatar Settings scale/hitbox fairness. Use when building UGC items, debugging WrapLayer cages, implementing outfit/try-on editors, pricing Marketplace Limiteds, or normalizing avatar scale and hitboxes in gameplay.
---

# Roblox Avatars and UGC

Create compliant Marketplace UGC (rigid accessories, body bundles, emotes, layered clothing), run safe in-game outfit/avatar editors (`HumanoidDescription` + `AvatarEditorService`), and enforce fair avatar scale and collision in gameplay.

## When to use

- Modeling or validating rigid UGC accessories, R15 body bundles, dynamic heads, emotes, or layered clothing cages (`_InnerCage` / `_OuterCage` + `WrapLayer`).
- Planning Marketplace eligibility, upload fees, publishing advances, dynamic floor pricing, Limited drops, or in-experience purchase verification.
- Building `HumanoidDescription` outfit/uniform systems, DataStore outfit codecs, or `AvatarEditorService` catalog browsers and server try-on pipelines.
- Normalizing avatar body scale, `Avatar Settings` collision (`SingleCollider`), camera eye height, and fixed hurtboxes for fair PvP/obby gameplay.

## Rules

- **Respect hard UGC caps and attachment bounds.** Rigid and layered accessories must be 1 watertight mesh **`<= 4,000` tris**, 1 UV set in `[0, 1]`, textures `<= 2048x2048`, `Material = Plastic`, `Transparency = 0`, `VertexColor = (1, 1, 1)`. R15 body bundles need 15 parts totaling `<= 10,742` tris (`Head <= 4,000`, torso `<= 1,750`, each limb `<= 1,248`) plus an outer cage. Test Normal, Slender, and Classic bounds (Classic-only fails Normal/Slender).
- **Never alter layered clothing cage topology or UVs.** Keep `_InnerCage` locked from the official template and edit `_OuterCage` outward only (`Shrinkwrap` + light `Smooth`). Never run Remesh, Decimate, Subdivide, Merge by Distance, or Boolean on cages, and keep `<= 4` bone influences/vertex.
- **Use current `Async` APIs and guard `HumanoidDescription` mutations.** Replace deprecated non-`Async` calls (`ApplyDescription`, `PlayerOwnsAsset`, `SearchCatalog`, etc.) with `*Async` equivalents (`ApplyDescriptionAsync`, `ApplyDescriptionResetAsync`, `PlayerOwnsAssetAsync`, `SearchCatalogAsync`). Never call `SetAccessories(layeredOnly, true)`—it wipes rigid hats/hair; always read `GetAccessories(true)` first. Never use deprecated `WrapLayer.Puffiness`.
- **Keep try-on and commerce server-authoritative.** Never send a client-created `HumanoidDescription` over a `RemoteEvent` (arrives `nil`); send validated numeric asset IDs only, classify via cached `GetProductInfoAsync`, rebuild from `baseDescription` with a latest-wins throttled queue, and preview locally in a `ViewportFrame`. Verify `PromptPurchaseFinished` with `PlayerOwnsAssetAsync` + retry backoff.
- **Decouple gameplay hitboxes and camera from avatar visuals.** Never measure body height with `Model:GetExtentsSize()` (includes tall hats). Filter accessories out of raycasts or use fixed yaw-only server hurtboxes + `SingleCollider` (`Avatar Settings`), and remember `JumpHeight` does not scale with avatar height while `Head` eye height does.
- **Treat Marketplace Limited switches as irreversible.** Enabling `Resellable` cannot be undone and permanently disables restocking; creator ownership cannot be transferred after upload; re-publishing an item as Limited violates "overly similar" rules.
- **Anime hair, face or outfit: use `roblox-anime-characters`.** It holds the tested lock, face and clothing generator and the checks for bare scalp, covered eyes and skin that shows through clothes.

## Workflow

1. **Validate UGC meshes and cages offline.** Check tri caps (`<= 4,000` accessory / `<= 10,742` body), `VertexColor = (1, 1, 1)`, and Normal/Slender/Classic bounding boxes in Blender; for layered clothing run the Blender `cage_report` validator (matching vert/face count, identical UVs, non-identical outer cage, zero collapsed verts) and `Limit Total 4` + `Normalize All`.
2. **Import, fit, and debug in Studio.** Import FBX/GLB via 3D Importer (`Scale Unit = Studs`) or load assets via `insert_asset`, upload textures via `upload_image`, and inspect `WrapLayer.DebugMode` (`BoundCage`, `OuterCage`, `HSRInner`, `SkinningTransfer`) and `WrapLayer.AutoSkin` across body types and animations using `execute_luau`, `start_stop_play`, `screen_capture`, and `video_capture`.
3. **Implement outfit, editor, and purchase systems.** Use `script_read` and `multi_edit` to wire server `HumanoidDescription` outfit codecs (`AccessoryType.Name`, versioned JSON `< 1 KB`), `AvatarEditorService` client browsing (`PromptAllowInventoryReadAccess` only on tab open, `rbxthumb://`), throttled server try-on (`MIN_INTERVAL = 0.5`), pre-save ownership checks, and `PlayerOwnsAssetAsync` purchase confirmation.
4. **Verify gameplay scale, collision, and fairness.** Configure `Avatar Settings` (documenting chosen settings since scripts cannot read them), wire character measurement + yaw-only hurtboxes via `multi_edit`, and test tall/wide/hatted avatars through doorways, cover, and emotes with `start_stop_play` and `screen_capture`.

## References

- R6 rigid garments (haori, kimono), the R6/R15 rig reference file, and Blender-painted patterns: notes title="Roblox Procedural Blender Assets reference" section="Blender-Painted Garments and the Roblox Rig Reference"
- Rigid accessories, Normal/Slender/Classic bounds, R15 body bundles, emotes, and animation packs: notes title="Roblox Avatars and UGC reference" section="UGC Specs Accessories Body Bundles and Emotes"
- Layered clothing specs, outer cage rules, Blender cage validator, skinning, and WrapLayer debugging: notes title="Roblox Avatars and UGC reference" section="Layered Clothing Pipeline Cages and WrapLayer"
- Marketplace eligibility, upload fees/advances, dynamic floor revenue share, Limiteds, and purchase verification: notes title="Roblox Avatars and UGC reference" section="Marketplace Fees Dynamic Pricing Limiteds and Sales"
- HumanoidDescription cache/async APIs, AccessoryBlob traps, and DataStore outfit codec: notes title="Roblox Avatars and UGC reference" section="HumanoidDescription and Outfit Persistence"
- AvatarEditorService catalog browsing, inventory permissions, and secure server try-on: notes title="Roblox Avatars and UGC reference" section="AvatarEditorService and Secure Try-On"
- Avatar Settings collision modes, body measurement, yaw-only hurtboxes, and PvP/obby fairness rules: notes title="Roblox Avatars and UGC reference" section="Avatar Body Scale Collision and Gameplay Fairness"

- Automated cranial BVH hair and headgear fitting (`fit_hair.py`): notes title="Roblox Avatars and UGC reference" section="Automated Cranial BVH Hair and Headgear Fitting"
