---
title: Roblox Avatars and UGC reference
---

<!-- tldr:start -->
End-to-end Roblox avatar and UGC craft: rigid accessory/bundle/emote hard limits (`<= 4,000` tris, `10,742` body cap, Normal/Slender/Classic bounds), layered clothing cage rules + Blender cage validator + `WrapLayer.DebugMode`, Marketplace Oct 2026 fees/advances/dynamic pricing curve (`30%–70%`) and irreversible Limited switches, `HumanoidDescription` `*Async` outfit systems + `AvatarEditorService` secure try-on, and `Avatar Settings` scale/collision/hurtbox fairness in gameplay.
<!-- tldr:end -->

## UGC Specs Accessories Body Bundles and Emotes

### Rigid Accessories Hard Limits and Bounds
- **Mesh & texture:** 1 watertight mesh **`<= 4,000` tris** (no holes, backfaces, internal faces, or 5+ n-gons), 1 UV set (`0..1`), texture `<= 2048x2048` (`SurfaceAppearance` or single color texture). Emissive masks allowed (`EmissiveStrength` `0..40`, higher upload fee/advance).
- **Handle rules:** `Material = Plastic`, `Transparency = 0`, `VertexColor = (1, 1, 1)`, zero extra Scripts/Parts/welds—keep only `Accessory > Handle > Attachment(s), SurfaceAppearance, WrapLayer`. `AvatarPartScaleType` StringValue (`Classic` = Importer `Default`, `ProportionsNormal` = `Rthro`, `ProportionsSlender` = `Rthro Narrow`, set by Accessory Fitting Tool).
- **Bounding boxes (`W x H x D` studs — Normal | Slender | Classic):**
  - Hat: `1.87x2.5x1.87` | `1.78x2.5x1.78` | `3x4x3` (`HatAttachment`)
  - Hair: `1.87x3.12x2.18` | `1.78x3.12x2.08` | `3x5x3.5` off-center down/back (`HairAttachment`)
  - Face: `1.87x1.25x1.25` | `1.78x1.25x1.18` | `3x2x2` (`FaceFrontAttachment` / `FaceCenterAttachment`)
  - Neck: `2.95x3.68x2.16` | `2.59x3.39x1.92` | `3x3x2` (`NeckAttachment`)
  - Front: `2.95x3.68x3.24` | `2.59x3.39x2.88` | `3x3x3` (`BodyFrontAttachment`)
  - Back: `9.86x8.59x4.87` | `8.64x7.91x4.32` | `10x7x4.5` off-center back (`BodyBackAttachment`)
  - Waist: `3.94x4.29x7.57` | `3.76x3.29x6.73` | `4x3.5x7` (`WaistFront/Center/BackAttachment`)
  - Shoulders: `Right/LeftShoulderAttachment` (moves with arm) or `Right/LeftCollarAttachment` / `NeckAttachment` (fixed).
- **Gotchas:** Modeling only to Classic bounds fails Normal/Slender checks. Hats/hair must touch the head (floating breaks policy). Game-only armor/weapons are NOT UGC and skip Marketplace limits/fees.

### Body Bundles, Dynamic Heads, Emotes, and Animation Packs
- **R15 body bundles:** 15 watertight meshes (outer cages exempt), frozen transforms, pivots at `(0, 0, 0)`, outer cage required for layered clothing. Caps: Dynamic Head `<= 4,000`, Torso (`Upper+Lower`) `<= 1,750`, each arm/leg `<= 1,248`, **whole body `10,742`** (auto-setup caps limbs and adds tris—leave several hundred margin). Eyebrows/eyelashes (`1.5x0.5x0.5`) must bundle with body/makeup. Shoes = `LeftShoeAccessory` + `RightShoeAccessory` inside a `Model`.
- **Emotes:** **`< 10 s`** hard limit, R15 rig, `CurveAnimation` source (convert `KeyframeSequence` first), upload only an `Animation` with `AnimationId` set. Root displacement and per-frame speed are capped (exact thresholds unpublished; community reports `> 1 stud/frame` fails—spread snaps over 2–3 frames and bake steady FPS).
- **Emote wheel & APIs:** Up to **8 slots**, top clockwise. `StarterGui:SetCoreGuiEnabled(Enum.CoreGuiType.EmotesMenu, false)` hides wheel only (`/e` chat still works); `StarterPlayer.UserEmotesEnabled = false` (Studio-only) blocks user emotes; `GuiService:SetEmotesMenuOpen(bool)`; `Humanoid:PlayEmoteAsync(name)`. `HumanoidDescription:SetEmotes({ [name] = { assetId } })` takes Marketplace emote IDs (not raw animations).
- **Animation packs:** Slots `Idle/Walk/Run/Jump/Fall/Climb/Swim/MoodAnimation` (default `Animate` script only; selling is closed pilot per 2026 reports). Games can sell in-experience packs by swapping `Animate` script IDs.
```lua
--!strict
-- Server curated emote setup (preserve empty/existing slots where possible)
local MarketplaceService = game:GetService("MarketplaceService")
local FREE_EMOTES: { [string]: number } = { Wave = 0, Cheer = 0 }
local PREMIUM_EMOTES: { [string]: number } = { Victory = 0 }
local WHEEL_ORDER = { "Wave", "Cheer", "Victory" }

local function ownsAsset(player: Player, assetId: number): boolean
	local ok, owns = pcall(function() return MarketplaceService:PlayerOwnsAssetAsync(player, assetId) end)
	return ok and owns == true
end
local function setupEmotes(player: Player, humanoid: Humanoid)
	local desc = humanoid:GetAppliedDescription()
	local emotes = desc:GetEmotes()
	for name, id in FREE_EMOTES do emotes[name] = { id } end
	for name, id in PREMIUM_EMOTES do if ownsAsset(player, id) then emotes[name] = { id } end end
	desc:SetEmotes(emotes)
	local equipped = {}
	for _, name in WHEEL_ORDER do
		if emotes[name] and #equipped < 8 then table.insert(equipped, { Slot = #equipped + 1, Name = name }) end
	end
	desc:SetEquippedEmotes(equipped)
	if humanoid.Parent then pcall(function() humanoid:ApplyDescriptionAsync(desc) end) end
end
```

## Layered Clothing Pipeline Cages and WrapLayer

### Hard Specs and RBF Cage Mechanics
- **Garment mesh:** 1 watertight mesh **`<= 4,000` tris** (typical: T-shirt `1.2k–2k`, detailed coat `3k–3.8k`), closed hems/cuffs, 3–4 loops across elbows/shoulders, slight clearance outside body, 1 UV set, textures `<= 2048x2048`. Bounds: **`8 x 8 x 8` studs** centered on attachment (Tops `BodyFrontAttachment`, Bottoms `WaistCenterAttachment`; `_Att` suffix mesh sets attachment in 3D Importer).
- **Cages:** `<Name>_InnerCage` (exact untouched official template) + `<Name>_OuterCage` (duplicated from inner, moved outward only). **Never add/delete/collapse vertices or alter cage UVs** (never run Remesh, Decimate, Subdivide, Merge by Distance, Mirror+merge, Boolean, or Clean Up on cages).
- **Fitting & failure modes:** Engine matches garment inner cage to body outer cage by **UVs** (`BoundCage`), uses inner->outer delta as thickness, and deforms the mesh via an **RBF solver**. Next clothing layer binds to **your outer cage**: too tight crushes garment, too loose floats next layer, wavy outer cage ripples only when layered under jackets, garment poking outside outer cage turns rigid, identical inner/outer cages fail validation.
- **Blender edit & skinning:** Freeze transforms before edit & export. Select covered outer cage verts -> `Shrinkwrap` (Project or Nearest Surface Point, small positive offset, vertex group) -> light `Smooth`/`Corrective Smooth` -> Apply -> feather boundaries; align breaks with joints. Skinning: parent with empty groups -> `Data Transfer` (Vertex Groups > Nearest Face Interpolated from mannequin) -> Apply -> **`Limit Total 4`** -> **`Normalize All`**; collars `100%` `UpperTorso`; skirts blend `LowerTorso` at waist to 50/50 both `UpperLegs` at hem (prevents thigh tearing). Export FBX with armature, garment, both cages, `_Att` marker (exclude mannequin).

### Blender Pre-Export Cage Validator and Studio `WrapLayer` Debugging
```python
import bpy

def cage_report(name):
    inner = bpy.data.objects[f"{name}_InnerCage"].data
    outer = bpy.data.objects[f"{name}_OuterCage"].data
    problems = []
    if len(inner.vertices) != len(outer.vertices):
        problems.append(f"vertex count {len(inner.vertices)} vs {len(outer.vertices)}")
    if len(inner.polygons) != len(outer.polygons):
        problems.append(f"face count {len(inner.polygons)} vs {len(outer.polygons)}")
    uv_in, uv_out = inner.uv_layers.active, outer.uv_layers.active
    if uv_in is None or uv_out is None:
        problems.append("missing UV layer")
    else:
        for i, (a, b) in enumerate(zip(uv_in.data, uv_out.data)):
            if (a.uv - b.uv).length > 1e-5:
                problems.append(f"UV differs at loop {i}"); break
    moved = sum(1 for a, b in zip(inner.vertices, outer.vertices) if (a.co - b.co).length > 1e-5)
    if moved == 0: problems.append("outer cage identical to inner cage")
    seen = {}
    for v in outer.vertices:
        key = tuple(round(c, 5) for c in v.co)
        if key in seen: problems.append(f"collapsed vertices {seen[key]} and {v.index}"); break
        seen[key] = v.index
    return problems or ["ok"], moved
```
- **Studio properties:** 3D Importer fills `WrapLayer.ReferenceMeshId`, `ReferenceOrigin`, `CageMeshId` (blank = bad cage naming/export). `WrapLayer.AutoSkin` (requires `StarterPlayer.LoadCharacterLayeredClothing` Enabled/Default): `Disabled` (authored weights), `EnabledPreserve` (transfers if unskinned), `EnabledOverride` (always overrides—use to isolate weight vs cage bugs). `WrapLayer.Puffiness` is **deprecated**.
- **`WrapLayer.DebugMode` (unsaved) + `WrapLayer.Color`:** `BoundCage` (UV/topology mismatch), `BoundCageAndLinks` (excess travel), `Reference`, `OuterCage` (waviness/gaps), `LayerCageFittedToPrev`, `PreWrapDeformerOuterCage`, `HSRInner` / `HSRInnerReverse` (poke-through; `BaseWrap.HSRAssetId`), `SkinningTransfer` (joint pulls), `Rbf`.
- **Non-Marketplace garments:** Custom cages work on creatures/non-R15, but non-R15 targets require a manual `Weld` to the parent part. Always test across Classic/Normal/Slender/wide/tall/short bodies x alone/under jacket/over hoodie x idle/run/jump/overhead/crouch/sit x long hair.

## Marketplace Fees Dynamic Pricing Limiteds and Sales

### Eligibility, Fees, and Refundable Publishing Advances (Oct 2026)
- **Eligibility (2D & 3D unified Jul 2026):** Upload requires Gov ID verification (or linked verified parent) + upload fee. Publishing/staying on sale requires ID + **2-step verification** + **Roblox Plus or Premium 1000/2200** (individual or group owner; lapsed membership pulls items off sale) + publishing advance.
- **Creator lock:** Creator (user or group) cannot be transferred after upload; all sub-assets (meshes/textures) must belong to the same creator (`Asset ids not owned` error otherwise).
- **Upload fee (non-refundable; re-charged per update):** **`80` Robux** standard (`500` Robux with emissive mask).
- **Publishing advances (Non-Limited | Paid Limited | Emissive Non-Limited):**
  - Hat, Face: `1,500` | `13,000` | `7,500`; Hair: `1,000` | `6,000` | `5,000`.
  - Neck, Shoulder, Front, Back, Waist: `1,000` | `15,000` | `5,000`.
  - Layered clothing (Jacket/T-Shirt/Shirt/Sweater/Pants/Dress/Shorts/Shoes): `600` | `5,000` | `3,000`.
  - Body: `2,500` | `20,000`; Head, Emotes: `1,500` | `10,000`; Classic 2D: `10`. Free Limited: market per-unit fee (no advance).
- **Rebates:** Advances repay from Roblox's `30%` cut (`~30%` of sale price/sale; e.g., `600` jacket @ `150 R$` breaks even in `14` sales; `1,500` hat @ `200 R$` in `25` sales; `13,000` limited hat @ `300 R$` in `145` sales). Toggling off-sale/on-sale does not re-charge advance. Check live Creator Dashboard floors on publish day.

### Dynamic Floor Pricing, Progressive Share, and Limited Rules
- **Pricing fields:** `Amount Above Price Floor` (`0` floats with floor), `Do Not Price Below` (hard minimum), `Regional Pricing` (on by default).
- **Marketplace progressive creator share (multiple of price floor):** `1.0x = 30%`, `1.3x = 37%`, `1.5x = 41%`, `2.0x = 50%`, `2.5x = 57%`, `3.0x = 62%`, `3.5x = 65%`, `4.0x = 67%`, `5.0x = 69%`, `6.0x+ = 70%`. On a `100 R$` floor, `2.0x` earns `100 R$`/sale vs `30 R$` at `1.0x` (>3x payout/sale)—start unknown items at **`1.5x–2x`**.
- **Other splits & escrow:** In-experience sale = **`30%` creator / `40%` experience owner / `30%` Roblox** (selling own item in own game = `70%`; progressive curve does not apply). Limited primary = `30% / 40% affiliate / 30%`. Limited resale = **`10%`** original creator. **30-day escrow** on earnings.
- **Limited caps & irreversible switches:** Free Limiteds `50/day` first listing; Paid Limiteds max qty **`3,000`**; buyer caps `9 purchases/min`, `3/user/item`, `60 s` in-experience before Limited buy; drops schedulable `30 days` ahead.
  1. **Resellable:** Can enable later, **cannot disable**, **permanently disables restocking** (unavailable in Japan).
  2. **Limited status:** Re-publishing existing item as Limited violates "overly similar" policy.
  3. **Per-user limit:** Treat as fixed (applies to original stock based on current ownership).
- **Policy:** No political/religious/gore/drug/sexual/dating themes, Roblox branding, recolor spam, hidden avatars/UI, or unowned IP; updates are fixes only. Never sell P2W stats via avatar items; crates must disclose odds; free Limiteds need playtime anti-bot gates.

### In-Experience Sales and Ownership Confirmation
- `Experience By Place ID` (API-only, original stock) requires game owner opt-in. Rentals (`TimedOptions`: 3/7/14-day) expire—never hardcode durations. `PromptPurchaseFinished` is NOT a receipt and does not fire for DevProducts/GamePasses; always confirm with **`PlayerOwnsAssetAsync`** (or `PlayerOwnsBundleAsync`) + retry backoff and re-check on `PlayerAdded`.
```lua
--!strict
local MarketplaceService = game:GetService("MarketplaceService")
local BONUS_ITEMS: { [number]: string } = { [0] = "GoldTrail" }

local function ownsWithRetry(player: Player, assetId: number): boolean
	for attempt = 1, 4 do
		local ok, owns = pcall(function() return MarketplaceService:PlayerOwnsAssetAsync(player, assetId) end)
		if ok and owns then return true end
		task.wait(attempt) -- 1, 2, 3 s backoff
		if player.Parent == nil then return false end
	end
	return false
end
MarketplaceService.PromptPurchaseFinished:Connect(function(player, assetId, isPurchased)
	local bonus = BONUS_ITEMS[assetId]
	if bonus and isPurchased and ownsWithRetry(player, assetId) then
		player:SetAttribute("Bonus_" .. bonus, true)
	end
end)
```

## HumanoidDescription and Outfit Persistence

### Cache Model, `*Async` APIs, and Outfit Codec
- **Cache model:** `Humanoid:GetAppliedDescription()` returns a **copy** of the cached state—always start edits from it. `Humanoid:ApplyDescriptionAsync(desc, verification?)` diffs against cache and breaks if other scripts manually added/removed accessories or shirts; use **`ApplyDescriptionResetAsync`** whenever other systems mutate the character. Keep player applies on the server (client OK for `ViewportFrame`).
- **Current `*Async` APIs (old non-`Async` deprecated):** `Players:GetHumanoidDescriptionFromUserIdAsync`, `GetHumanoidDescriptionFromOutfitIdAsync`, `CreateHumanoidModelFromDescriptionAsync`, `Player:LoadCharacterWithHumanoidDescriptionAsync`.
- **Flags & traps:** `UseAvatarSettings` (applies universe settings to NPCs), `StaticFacialAnimation` (cheap NPC crowds). `ProportionScale` (`0..1`) is ignored when `BodyTypeScale == 0`; scales are R15-only and resize accessories only if `Humanoid.AutomaticScalingEnabled == true`.
- **AccessoryBlob trap:** Calling `SetAccessories(layeredOnly, true)` **wipes all rigid hats/hair**. Always `GetAccessories(true)`, preserve desired rigid entries (e.g. non-layered `Hair`/`Face` for uniforms), assign distinct `Order` to layered garments (higher renders on top; equal `Order` is arbitrary), and write back via `SetAccessories(list, true)`. Set classic `Shirt`/`Pants` as R6 fallback.
- **Spawn timing & NPCs:** `CharacterAdded` fires before appearance loads—wait for `Player.CharacterAppearanceLoaded` (or set `CharacterAutoLoads = false` + `LoadCharacterWithHumanoidDescriptionAsync` to avoid a `~300 ms` avatar flash). After yielding, re-check `humanoid.Parent` and `humanoid.Health > 0`. For NPC crowds, pre-build `~8` templates via `CreateHumanoidModelFromDescriptionAsync` in `ServerStorage`, `Clone()`, enable `StaticFacialAnimation`, strip distant layered clothing, and anchor/disable states on statues.
```lua
--!strict
-- Versioned DataStore outfit codec (< 1 KB JSON; stores AccessoryType.Name, never .Value)
local OUTFIT_VERSION = 2
local PARTS = { "Head", "Torso", "LeftArm", "RightArm", "LeftLeg", "RightLeg", "Face" }
local COLORS = { "HeadColor", "TorsoColor", "LeftArmColor", "RightArmColor", "LeftLegColor", "RightLegColor" }
local SCALES = { "HeightScale", "WidthScale", "DepthScale", "HeadScale", "BodyTypeScale", "ProportionScale" }

local function encode(desc: HumanoidDescription)
	local out = { v = OUTFIT_VERSION, parts = {}, colors = {}, scales = {}, acc = {},
		shirt = desc.Shirt, pants = desc.Pants, tshirt = desc.GraphicTShirt }
	for _, p in PARTS do out.parts[p] = (desc :: any)[p] end
	for _, p in COLORS do out.colors[p] = ((desc :: any)[p] :: Color3):ToHex() end
	for _, p in SCALES do out.scales[p] = math.round((desc :: any)[p] * 1000) / 1000 end
	for _, e in desc:GetAccessories(true) do
		table.insert(out.acc, { id = e.AssetId, t = e.AccessoryType.Name, o = if e.IsLayered then e.Order else nil })
	end
	return out
end
local function decode(saved: any, isAllowed: (number) -> boolean): HumanoidDescription
	local desc = Instance.new("HumanoidDescription")
	for p, id in saved.parts do (desc :: any)[p] = id end
	for p, hex in saved.colors do (desc :: any)[p] = Color3.fromHex(hex) end
	for p, s in saved.scales do (desc :: any)[p] = s end
	local list = {}
	for _, a in saved.acc do
		local ok, accType = pcall(function() return (Enum.AccessoryType :: any)[a.t] end)
		if ok and isAllowed(a.id) then
			table.insert(list, { AssetId = a.id, AccessoryType = accType, IsLayered = a.o ~= nil, Order = a.o })
		end
	end
	desc:SetAccessories(list, true)
	desc.Shirt, desc.Pants, desc.GraphicTShirt = saved.shirt, saved.pants, saved.tshirt
	return desc
end
```

## AvatarEditorService and Secure Try-On

### Catalog Browsing, Permissions, and Platform Prompts
- **Client-only methods + `*Completed` events:** All `*Async` getters (`SearchCatalogAsync`, `GetInventoryAsync`, `GetItemDetailsAsync`, `GetBatchItemDetailsAsync`, `GetOutfitsAsync`) yield—wrap in `pcall`. All `Prompt*` methods (`PromptSaveAvatar`, `PromptCreateOutfit`, `PromptUpdateOutfit`, `PromptSetFavorite`) do NOT yield—await `*Completed` (`Enum.AvatarPromptResult`: `Success`, `PermissionDenied`, `Failed`).
- **Permissions & browsing:** Call `PromptAllowInventoryReadAccess()` once per session only when the user opens "My Items" (never on join; never persist in DataStore). Use `CatalogSearchParams` (`CreatorId` for curated shops), expand bundles via `GetItemDetailsAsync(id, Enum.AvatarItemType.Bundle)`, render `rbxthumb://type=Asset&id=<id>&w=150&h=150`, virtualize lists, debounce search `400–600 ms`, check `TimedOptions`/`ExpirationTime` for rentals. Sandboxed capabilities: `AssetRead` (catalog), `Players` + `AssetRead` (inventory/outfits), `Players` + `PlatformAvatarEditing` (prompts).
- **Secure try-on architecture:** Never pass a client `HumanoidDescription` over `RemoteEvent` (arrives `nil`). Send `{ number }` IDs only; validate integer `0 < v < 2^53`, cap count (`MAX_TRY_ON = 10`), classify via cached `MarketplaceService:GetProductInfoAsync(id, Enum.InfoType.Asset).AssetTypeId` (do not cache transient errors), throttle **`MIN_INTERVAL = 0.5 s`** with a **latest-wins queue**, rebuild from `baseDescription` captured once on first `CharacterAppearanceLoaded`, assign deterministic layer orders (`TShirt=1, Shirt/Pants=2, Shorts=3, DressSkirt=4, Sweater=5, Jacket=6`), and apply with `Enum.AssetTypeVerification.Default`. Preview locally in a `ViewportFrame` first (every server apply re-fits cages on all clients).
- **Unowned save trap:** `PromptSaveAvatar` / `PromptCreateOutfit` silently drop unowned items—always run a pre-save ownership check offering `PromptPurchase` for missing items first.

## Avatar Body Scale Collision and Gameplay Fairness

### Body Scale Variety and `Avatar Settings` Controls
- Classic blocky avatars stand `~5` studs tall; realistic bodies `~6–6.5` studs. `Humanoid` NumberValues (`BodyHeightScale`, `BodyWidthScale`, `BodyDepthScale`, `HeadScale`, `BodyTypeScale`, `BodyProportionScale`) apply to R15 only (R6 ignores body scale). `Model:ScaleTo` scales the whole rig + animation root translation, whereas `Model:GetScale()` stays `1` under Humanoid body scale values.
- **`Avatar Settings` (File menu):** Engine-level controls that are **not readable by scripts**—document chosen settings in project docs! Key options:
  - Presets: `Player Choice` vs `Consistent Gameplay` (uniform height + Single Collider).
  - Body Scale/Build/Parts: custom stud height bounds or proportion limits.
  - Clothing/Accessory `Limit Bounds`: scale-to-fit or strip outside `0..100%` padding (`0%` = body box; `100%` = up to `3x` body).
  - `Accessory Behaviors`: toggle accessory VFX, sound, and emissives (disable in horror/stealth/PvP).
  - `Collision` (`Enum.AvatarSettingsCollisionMode`): `Default` (OuterBox), **`SingleCollider`** (fixed `L x W x D` box + toggle routing touches/hits to collider vs parts), `Legacy` (InnerBox + `AvatarSettingsLegacyCollisionMode`).
  - `Animation`: Player Choice / Standard R15 / R6 / Custom Clips.

### Measuring Avatars, Fixed Hurtboxes, and Level/Camera Rules
- **Measurement & hitboxes:** Measure in neutral pose after `CharacterAppearanceLoaded`, cache, and re-measure on description change. **Never use `Model:GetExtentsSize()`** (includes hats/halos). Filter accessory handles out of raycasts (`RaycastParams` or collision group) or test against invisible root-anchored hurtboxes. In PvP, disable default emotes and cancel active emotes on movement/damage so animations cannot duck headshots or mask attack tells.
- **Physics & camera parity:** **`JumpHeight`/`JumpPower` do NOT scale with body height**, but **camera eye height DOES** (default camera follows `Head`, letting tall avatars peek over cover)—pin camera subject to a fixed root offset or enforce height in PvP. Size doors `8–9` studs (`maxHeight + 1.5`), corridors `6+` studs, cover `>=` tallest eye height, and route obby kill bricks to `SingleCollider` or root-only checks. If scaling world/avatars up (e.g. `~8.7`-stud avatar), scale gravity proportionally (`~47.6 studs/s^2` ≈ `9.81 m/s^2`).
- **Genre policy:** Hangout/fashion -> `Player Choice` + extreme bounds; Obby -> `Player Choice` visuals + `SingleCollider`; Casual PvE -> `Player Choice` + fixed hurtbox + scaled camera; Competitive PvP -> `Consistent Gameplay` + `SingleCollider` + accessory VFX off + standard anims; Horror/stealth -> accessory VFX/sound/emissives off + tight bounds.
```lua
--!strict
-- Measure neutral avatar height (ignoring hats) + fixed yaw-only server hurtbox
local BASELINE_HEIGHT = 5
local function measure(character: Model)
	local hum = character:FindFirstChildOfClass("Humanoid")
	local root = character:FindFirstChild("HumanoidRootPart") :: BasePart?
	local head = character:FindFirstChild("Head") :: BasePart?
	if not (hum and root and head) then return nil end
	local feetY = if hum.RigType == Enum.HumanoidRigType.R15
		then root.Position.Y - root.Size.Y / 2 - hum.HipHeight
		else root.Position.Y - root.Size.Y / 2 - 2
	local height = (head.Position.Y + head.Size.Y / 2) - feetY
	return { height = height, eyeHeight = head.Position.Y - feetY, scale = height / BASELINE_HEIGHT }
end

local HURTBOX_SIZE, HURTBOX_OFFSET = Vector3.new(3, 5.5, 2), CFrame.new(0, -0.25, 0)
local function pointInHurtbox(character: Model, point: Vector3): boolean
	local root = character:FindFirstChild("HumanoidRootPart") :: BasePart?
	if not root then return false end
	local _, yaw, _ = root.CFrame:ToOrientation()
	local cf = CFrame.new(root.Position) * CFrame.Angles(0, yaw, 0) * HURTBOX_OFFSET
	local lp, h = cf:PointToObjectSpace(point), HURTBOX_SIZE / 2
	return math.abs(lp.X) <= h.X and math.abs(lp.Y) <= h.Y and math.abs(lp.Z) <= h.Z
end
```
- **Verify live (Oct 2026 caveats):** Platform body-scale limits, AES rate limits/outfit cap, emote numeric root-speed caps, animation-pack pilot status, and free-UGC reward rules are subject to live policy updates—verify on Creator Dashboard before shipping.


## Automated Cranial BVH Hair and Headgear Fitting

When adapting existing rigged hairstyles or headgear onto custom Roblox heads, R15 rigs, or Dynamic Heads, run `$ZENITH_MOON_ROBLOX_DEV/scripts/mesh/fit_hair.py --roblox`:

- Preserves the hair armature, bones, skin weights, materials, and multi-object style meshes while fitting in evaluated world space.
- Passing `--roblox` automatically converts mm thresholds to Roblox studs (`1 stud = 0.28 m`; emits both `*_mm` and `*_studs` metrics), creates a `HairAttachment` Empty on the skull crown and includes it in the GLB export, checks evaluated triangles against `--max-tris` (default `4000`, folding `ugc_tri_pass` into `result["pass"]`), and disables Draco compression.
