---
title: Roblox AI Pitfalls reference
---

<!-- tldr:start -->
High-signal 2026 Roblox pitfall catalog and grep lint pass covering stale/renamed APIs, networking and StreamingEnabled security, DataStore limits and idempotent ProcessReceipt monetization, Motor6D and Animator bugs, responsive UI and Input Action System rules, and Blender FBX/GLB asset import fixes.
<!-- tldr:end -->

## Stale APIs and Luau Lint Pass

Roblox's OpenGameEval benchmark (Dec 2025, 47 tasks) showed leading models score near-perfect on atomic edits but very low on contextual reasoning (finding non-literally-named scripts/signals in an existing place). Always search the place first, then run the lint pass below.

**Wrong / Deprecated -> Current 2026 Replacement:**
- **Scheduler:** `wait`, `spawn`, `delay` -> `task.wait`, `task.spawn`, `task.defer`, `task.delay` (prefer events over polling loops).
- **Jan 14, 2026 `Async` renames (always wrap in `pcall`):** `GetProductInfo` -> `GetProductInfoAsync`; `PlayerOwnsAsset`, `PlayerOwnsBundle`, `AwardBadge`, `LoadCharacter`, `IsInGroup`, `IsFriendsWith`, `ApplyDescription`, `PlayEmote`, `CreateHumanoidModelFrom*`, `GetHumanoidDescriptionFrom*` -> `+Async`; `GetRankInGroup`/`GetRoleInGroup` -> `GroupService:GetRolesInGroupAsync`; `ReserveServer`/`ReserveServerAsync`/`TeleportPartyAsync` -> `TeleportOptions.ReservedServerId` (GUID) + `TeleportAsync` (Oct 2026); `PromptPremiumPurchase` -> `PromptRobloxSubscriptionPurchase`.
- **Animation:** `Humanoid:LoadAnimation` -> `humanoid:WaitForChild("Animator"):LoadAnimation(anim)` (server-created `Animator`).
- **Physics & Instances:** `BodyVelocity` -> `LinearVelocity` (needs `Attachment0`, `MaxForce > 0`, `RelativeTo`); `BodyPosition` -> `AlignPosition`; `BodyGyro` -> `AlignOrientation`; `BodyForce`/`BodyThrust` -> `VectorForce`; `BodyAngularVelocity` -> `AngularVelocity`; `.Velocity`/`.RotVelocity` -> `AssemblyLinearVelocity`/`AssemblyAngularVelocity`; `SetPrimaryPartCFrame`/`GetPrimaryPartCFrame` -> `PivotTo`/`GetPivot`; `:Remove()` -> `:Destroy()` or `Parent = nil`.
- **Raycasting:** `FindPartOnRay(Ray.new(o, d))`, `Blacklist`/`Whitelist` -> `workspace:Raycast(origin, dir * maxDist, params)` with `Enum.RaycastFilterType.Exclude`/`Include` (direction magnitude is range, not unit length; use `Include = { workspace.Terrain }` for prop grounding).
- **Chat (legacy removed Apr 30, 2025; Oct 2026 lockdown):** Never use `Chat:Chat`, `ChatServiceRunner`, `SayMessageRequest`, `Player.Chatted`, or read `TextChatMessage.Text` / moderate in `OnIncomingMessage` (plan for `TextChatMessage.Text == ""` by May 2027). Use `TextChatService` (`TextChannel:SendAsync`, `TextChatCommand`, `TextChannelWindow`).
- **Fonts:** `Enum.Font.GothamBold` (removed -> Montserrat; Arial -> Arimo) -> `label.FontFace = Font.fromName("Montserrat", Enum.FontWeight.Bold)`.
- **Clocks:** `tick()` -> `os.clock()` (local durations), `workspace:GetServerTimeNow()` (cross-machine), `time()` (Server Authority simulation), `os.time()` (UTC whole seconds for daily resets).
- **Luau idioms (New Type Solver default early 2026):** No `goto`, `io.*`, `os.execute`, `debug.sethook`, or `getfenv`/`setfenv`. Use `+=`, `` `{n}` `` interpolation, `if..then..else`, generalized iteration, `table.clone`, `table.freeze`, `buffer`, `--!strict`, and drop old `:: any` workarounds.
- **Invented API members AI hallucinates:** `player.Health`/`WalkSpeed` (live on `Character.Humanoid`); `Players.LocalPlayer` is `nil` on server; `part.Touched(hit)` passes `BasePart`, not `Player`; `TweenService:Create` arg 2 is `TweenInfo`, not a number; `Humanoid.Running` is an event, not a bool; `UserOwnsGamePass` -> `UserOwnsGamePassAsync(userId, passId)`.

**14-pattern `script_grep` / ripgrep lint sweep:**
```text
(^|[^.:\w])(wait|spawn|delay)\(
[Hh]umanoid:LoadAnimation
Body(Velocity|Position|Gyro|Force|Thrust|AngularVelocity)
FindPartOnRay|Ray\.new|Blacklist|Whitelist
:(GetProductInfo|PlayerOwnsAsset|PlayerOwnsBundle|AwardBadge|LoadCharacter|IsInGroup|GetRankInGroup|GetRoleInGroup|IsFriendsWith|ApplyDescription|PlayEmote|ReserveServer)\(
OnServerEvent:Connect\(function\(\w+,\s*\w*(price|cost|damage|amount|reward)
:SetAsync\(
PromptProductPurchaseFinished|PromptPurchaseFinished
SetPrimaryPartCFrame|\.Velocity\b|RotVelocity|:Remove\(\)
tick\(\)
InvokeClient
game\.Chat|ChatService|SayMessageRequest|\.Chatted|OnIncomingMessage
Enum\.Font\.
RenderFidelity|RegisterKeyframeSequence
```

## Networking Security and Replication Pitfalls

1. **Client-trusted numbers:** Never accept `price`, `cost`, `damage`, `amount`, `reward`, `position`, or `owned` from a client. Client sends intent (`itemId`); server looks up `Catalog[itemId]`, checks eligibility, and mutates atomically.
2. **Type, `NaN`, range, and ownership validation:** Exploiters send tables, `NaN`, `math.huge`, negatives, deep nested tables, and foreign Instances.
```lua
local function finiteNumber(x: any, lo: number, hi: number): boolean
	return typeof(x) == "number" and x == x and x >= lo - 1e-9 and x <= hi + 1e-9
end

local function ownsTool(player: Player, inst: any): boolean
	if typeof(inst) ~= "Instance" or not inst:IsA("Tool") then return false end
	local char = player.Character
	return (char ~= nil and inst:IsDescendantOf(char)) or inst:IsDescendantOf(player.Backpack)
end
```
3. **Rate limits:** Wrap every `OnServerEvent` in a per-player token bucket (silent drop + log; never kick on a single lag burst). **Oct 2026 rule:** player-entered **non-chat text** must be rate-limited to **1 submission/min**.
4. **Never call `RemoteFunction:InvokeClient`:** A rogue or disconnected client can hang the server thread indefinitely or throw errors. Use `RemoteEvent` request/reply with timeout, or keep state server-side.
5. **No client-side security:** `LocalScript` checks, cooldowns, hidden buttons, and `WalkSpeed` checks are trivially bypassed. Enforce on the server; **Server Authority** (Jul 9, 2026) blocks speed/fly at engine level.
6. **Unordered replication:** Under Next Generation Replication (forced by Server Authority), property and attribute updates are eventually consistent and **unordered relative to `RemoteEvent`s**. Never set an attribute and expect a fired remote to read it — pass the value in the remote payload or listen to `GetAttributeChangedSignal`.
7. **`StreamingEnabled` (default ON for new places; forced by Server Authority):** Deep `workspace.A.B.C` chains and 1-arg `WaitForChild` break, and unstreamed `Instance`s sent over remotes arrive as **`nil`** on clients. Use `CollectionService:GetInstanceAddedSignal(tag)` with removal cleanup; reserve `ModelStreamingMode = Persistent` for small essential models.
8. **Join/spawn races and memory leaks:** Always connect `Players.PlayerAdded` **and** loop over existing `Players:GetPlayers()` via `task.spawn` (same for `CharacterAdded`), and clean player-keyed tables/connections in `PlayerRemoving`.
9. **Network ownership and combat:** Call `SetNetworkOwner` on the assembly root only (errors on Anchored parts). Set NPC roots to `SetNetworkOwner(nil)` to prevent ownership-hop jitter; never set `nil` on player characters. Held `Tool`s are client-owned, so server `Touched` is spoofable — use server spatial queries or server-validated hit reports (distance, angle, cooldown, LoS).
10. **Secrets and child-name collisions:** Never place API keys or webhooks in source or `ReplicatedStorage`; use `HttpService:GetSecret(name)` on the server. Avoid `FindFirstChild` collisions (e.g. an animation clip named `Origin` shadowing a `RemoteEvent` named `Origin`) by separating folders or checking `IsA`.

## DataStore and Monetization Pitfalls

1. **Read-Modify-Write race:** Never do `GetAsync` -> modify -> `SetAsync`. Use `UpdateAsync` (callback may retry multiple times, **must not yield**, no side effects, return `nil` to cancel) or a session-locked profile pattern (`ProfileStore`) to prevent rejoin/trade duplication.
2. **Failed loads must block saving:** Wrap calls in `pcall` with bounded exponential backoff + jitter. Set a `loadFailed` flag that **prevents saving** so a transient outage never overwrites real player progress with defaults. Save via dirty flags on an interval, not on every coin pickup.
3. **2026 DataStore limits and 4s read cache (per experience, shared with Open Cloud):**
   - Reads: **`300 + CCU * 40 / min`** (replaces old `60 + 10/player`).
   - Writes: **`300 + CCU * 20 / min`**; per-key throughput **`4 MB/min`**; max value **`4,194,304` chars**; storage **`500 MB + 1 MB / lifetime player`**.
   - **4s read cache:** `GetAsync` within ~4s returns a cached value; pass `DataStoreGetOptions` with `UseCache = false` when verifying writes.
4. **Serialization, keys, and shutdown:** Never save `Vector3`, `CFrame`, `Color3`, `Instance`, `EnumItem`, mixed/sparse tables, `NaN`, or invalid UTF-8. Convert to plain JSON tables with a `v = 2` schema version and migrate on load. Key by `UserId` (never `Name`). `game:BindToClose` gets **~30s** — save all loaded players **in parallel** and skip `loadFailed` players. Isolate Studio API access using a test place or key prefix.
5. **Developer Products (`ProcessReceipt`):** Never grant in `PromptProductPurchaseFinished` (fires on prompt close, spoofable/missed). Register **exactly one** `MarketplaceService.ProcessReceipt` callback per server (re-assigning overwrites the prior callback). Grant **once per `PurchaseId`**, persist `PurchaseId` in the player's save **before** returning `Enum.ProductPurchaseDecision.PurchaseGranted`, and return `NotProcessedYet` if the player left or save failed.
6. **Game Passes:** Check once on join (`pcall(UserOwnsGamePassAsync)`), cache, and re-verify via `UserOwnsGamePassAsync` inside `PromptGamePassPurchaseFinished` before granting in-session.
7. **Paid Random Items (clarified May 26, 2026):** Display numeric odds summing to **100%** before purchase (including indirect keys/tickets and active luck boosts) and honor `ArePaidRandomItemsRestricted`. Generate UI odds directly from the roll table.
8. **Post-2025 monetization shifts:**
   - Never hard-code prices (`"R$ 99"`) — fetch via `GetProductInfoAsync` (regional pricing default since Mar 30, 2026 + Plus discounts).
   - `MembershipType.Premium` closed to new subscriptions Apr 30, 2026; **Creator Rewards** replaced Premium Payouts (Jul 24, 2025); offer Plus via `PromptRobloxSubscriptionPurchase`.
   - DevEx rates: **$0.0038/R$** standard (Sep 5, 2025) and **$0.0054/R$** on eligible US 18+ spend (Jun 8, 2026).
9. **MemoryStore is ephemeral:** Max **45-day** expiration and per-experience quota. Use for matchmaking, queues, cross-server locks, and transient leaderboards — never durable inventory.

## Physics Motor6D and Animation Pitfalls

1. **Motor6D composition formula:**
   `Part1.CFrame = Part0.CFrame * C0 * Transform * C1:Inverse()`
   - Never write `Motor6D.C0` every frame (fights `Animator` and spams replication).
   - For a one-off static pose: `motor.C0 = motor.Part0.CFrame:Inverse() * desiredPart1World * motor.C1`.
   - For per-frame procedural aim, modify `motor.Transform` inside **`RunService.PreSimulation`** (after animation evaluates): `motor.Transform = motor.Transform * extra` follows the animated limb; `extra * motor.Transform` re-aims the whole limb.
2. **`AnimationPriority` enum trap and joint weights:**
   - Hierarchy: `Core < Idle < Movement < Action < Action2 < Action3 < Action4`.
   - **Trap:** `Enum.AnimationPriority.Core.Value == 1000` — sorting by numeric `.Value` puts `Core` on top! Always map priorities explicitly.
   - Priority applies **per joint**: upper-body attack clips that still contain leg keyframes override locomotion and cause skating — strip lower-body keys.
   - Tracks at the same priority with weights summing `> 1` are normalized. Set `track.Priority` explicitly in code after loading.
3. **`Animator` ownership and Server Authority cap:** Never `Instance.new("Animator", humanoid)` on the client (does not replicate). Reuse the server-created `Animator` and load tracks once per character. Under **Server Authority**, do not cache tracks across frames — call `Animator:GetTrackByAnimationId()` and stay within the **8 concurrent tracks/Animator** cap.
4. **Top-level root `Pose` is ignored:** The first `Pose` under each `Keyframe` (`HumanoidRootPart` / top `Root`) is never applied by Roblox — key root motion on the first child joint (`LowerTorso`) or move the root in code.
5. **Edit-mode vs Play-mode Animator gotchas:**
   - `Players:CreateHumanoidModelFromDescriptionAsync` in Edit returns a rig **without Motor6Ds**, and `Humanoid:BuildRigFromAttachments` fails silently.
   - `AnimationTrack.TimePosition` is `float32`; `Stop()` keeps advancing time during fade-out; `StepAnimations(dt)` requires `dt > 0`.
   - Exact **180 deg** rotation segments (`>= 178 deg`) coin-flip interpolation direction — split them.
   - `KeyframeSequenceProvider:RegisterKeyframeSequence` IDs work in Studio only and fail silently on live servers.
6. **Moving models, physics replication, and Humanoid checks:**
   - Move welded models with `model:PivotTo(cf)` (never `SetPrimaryPartCFrame` or per-part `.Position`). Tween anchored parts; drive unanchored parts with `AlignPosition`/`AlignOrientation`. Create `WeldConstraint` **after** positioning parts.
   - Set NPC roots to `SetNetworkOwner(nil)`. If unexpected desync appears after the Jun 2026 backend change, test `Workspace.ImprovedPhysicsReplication = Disabled`.
   - `Humanoid.FloorMaterial ~= Enum.Material.Air` fires on steep walls (enables wall-jump exploits) — raycast the floor normal instead. Server `Humanoid.WalkSpeed` cannot catch speedhacks (measure position deltas). Note the **Character Controller Library** (Apr 11, 2026) may replace Humanoid movement properties.
   - `GetPartBoundsInBox` checks AABBs (curved meshes hit empty air) — confirm with raycast or `GetPartsInPart`. Never crank `PlaybackSpeed` 2–4x to hide foot sliding; fix scale at export (body-scaled avatars report `Model:GetScale() == 1`).

## UI Layout Input and Asset Import Pitfalls

**UI layout, scaling, and safe areas:**
- Avoid raw `UDim2.fromOffset` top-level panels, unconstrained `fromScale`, or nested double `UIScale`. Use Scale + `UIAspectRatioConstraint` + `UISizeConstraint` + **one** `UIScale` per screen. Measured phone scale for a 430-unit-tall panel: `0.97 * screenHeight / 430` (`0.880` at `844x390`, `0.846` at `667x375`).
- Never use bare `TextScaled = true` — pair with `UITextSizeConstraint` (`MinTextSize`/`MaxTextSize`). **Mobile pass bar** across `844x390`, `667x375`, `1920x1080`, and notched phone: drawn text **`>= 12px`**, tap targets **`>= 44px`** (`48px` HUD buttons), gaps **`>= 8px`**, `0` overlaps.
- Use `ScreenGui.ScreenInsets = Enum.ScreenInsets.DeviceSafeInsets` for interactive HUDs (`CoreUISafeInsets` for top bar; full-bleed for backgrounds only), not `IgnoreGuiInset = true`.
- Client builds UI; set `ResetOnSpawn = false` on persistent HUDs. Replace manual style-copy helpers with **UI Styling** (`StyleSheet`, `StyleRule`, `StyleLink`, `$token` attributes; released early 2026).
- `ClipsDescendants` does **not** round-clip `UICorner` (use `CanvasGroup`, watching memory). Never tween `Size` on layout children every frame. For custom chat UI (required by May 2027), use `TextChannelWindow` with `Target = TextChannel`.

**Device detection and Input Action System (IAS, full release Jun 11, 2026):**
- Never detect phones via `TouchEnabled` alone (matches touch laptops/tablets). Use **`UserInputService.PreferredInput`** (`KeyboardAndMouse`, `Gamepad`, `Touch`) + `GetPropertyChangedSignal("PreferredInput")` for glyphs, and `TouchEnabled and shortSide < 520` for phone layout.
- Prefer **Input Action System** (`InputAction` per verb + keyboard/gamepad/touch `InputBinding`s inside toggleable `InputContext`; required for Server Authority sim input) over keyboard-only `InputBegan`, leaked `ContextActionService` binds, or forked `PlayerModule:GetControls():Disable()` (default scripts move to IAS early 2027). If keeping `InputBegan`, always check `gameProcessedEvent`.
- Support gamepad: no hover-only reveals, wire `Selectable`/`NextSelection*`, set `GuiService.SelectedObject` on menu open.

**3D asset import and 2026 asset limits:**
- **FBX 100x scale bug:** In Blender FBX export, set **Transform > Apply Scalings: `FBX Unit Scale`** with all other scales `1.0` (1 Blender unit = 1 stud, Importer Scale Unit `Studs`). Never stack `0.01` export + `0.01` scene scale; GLB needs no scale tweak. **Never rescale animated rigs in Studio** (clip translations stay in old units). Verify against R15 (`~5 studs` tall, doors `7–8`).
- **glTF/GLB missing modifiers:** Turn **`export_apply = True`** ON so Mirror/Bevel/Solidify/WeightedNormal export (preserves Armature skinning, drops shape keys — for shape keys, apply non-Armature modifiers manually). Keep small-prop bevels `<= 2` segments (`> 2` multiplies tris `9x+`).
- **Grey/flat meshes:** Export vertex colors as the **active** color attribute with `MeshPart.Color = Color3.new(1, 1, 1)`. Palette `TextureID` overrides `Material` until cleared; near-black hides material detail.
- **Decal ID vs Image ID:** `ImageLabel.Image` and `ParticleEmitter.Texture` require the underlying **Image** asset ID, not the Decal URL ID.
- **2026 limits:** Max **`4096x4096`** textures render on MeshPart/SurfaceAppearance/Texture/Decal/MaterialVariant (since Jan 30, 2026; Decal upload UI still downsizes to 1024; clothing 2048); `RenderFidelity` is ignored under `MeshStreamingAndImprovedLoDs`; **`20,000` tris/mesh** max; max **`4` bone influences/vertex**; set `CollisionFidelity = Box|Hull` and `CanCollide = CanTouch = CanQuery = false` on pure decor; retry `PreloadAsync` for **20–60s** after fresh uploads; scan all Toolbox inserts for backdoors.
