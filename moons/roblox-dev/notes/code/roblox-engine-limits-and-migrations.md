---
title: Roblox Engine Limits and Migrations reference
---

<!-- tldr:start -->
Canonical 2025-2026 Roblox platform reference (verified Oct 2026): 46 Async method renames and API deprecations, Engine/UI/DataStore/Open Cloud changes, Server Authority and Input Action System migration, exact service/network/world/asset quotas and defaults, age checks, TextChatService lockdown, fail-closed PolicyService compliance, and Console/VR release checklists.
<!-- tldr:end -->

## API Renames and Deprecations 2025-2026

### 46 Yielding `*Async` Renames (Jan 14, 2026 — old names deprecated, still run)

- **Badges & Marketplace:** `BadgeService:AwardBadge` -> `AwardBadgeAsync` (`UserHasBadge` -> `UserHasBadgeAsync`); `MarketplaceService:GetProductInfo`, `PlayerOwnsAsset`, `PlayerOwnsBundle` -> `...Async`.
- **Players & Groups:** `Player:LoadCharacter`, `LoadCharacterWithHumanoidDescription`, `IsInGroup`, `IsFriendsWith`, `GetFriendsOnline` -> `...Async`. `Player:GetRankInGroup` / `GetRoleInGroup` (and their `...Async` variants, Sept 2026) -> `GroupService:GetRolesInGroupAsync` (read highest role's `Rank`).
- **Avatars & Humanoids:** `Humanoid:ApplyDescription`, `ApplyDescriptionReset`, `PlayEmote` -> `...Async`; `Players:CreateHumanoidModelFromDescription`, `CreateHumanoidModelFromUserId`, `GetHumanoidDescriptionFromUserId`, `GetHumanoidDescriptionFromOutfitId` -> `...Async`.
- **Social, Catalog, Assets & Studio:** `SocialService:PromptLinkSharing` -> `PromptLinkSharingAsync`; `AvatarEditorService` 13 methods (`GetInventory`, `GetItemDetails`, `SearchCatalog`, `GetOutfits`, etc.) -> `...Async`; `AssetService:SearchAudio`, `GetAssetIdsForPackage` -> `...Async`; `InsertService:GetFreeModels`, `GetFreeDecals` -> `...Async`; `AnimationClipProvider` / `KeyframeSequenceProvider:GetAnimations` -> `GetAnimationsAsync`; `Plugin:CreateDockWidgetPluginGui`, `ImportFbxRig`, `ImportFbxAnimation`, `PromptForExistingAssetId`, `PromptSaveSelection` -> `...Async`; `StudioService:PromptImportFile(s)` & `TestService:Run` -> `...Async`.
- **Not renamed:** `Instance:WaitForChild`, `BindableFunction:Invoke`, `RemoteFunction:InvokeServer`, `RemoteFunction:InvokeClient`.

### Teleports, Chat, Monetization, Rendering, and Misc Deprecations

| Deprecated / Removed | Replacement / Notes |
|---|---|
| `ReserveServer` / `ReserveServerAsync`, `ReservedServerAccessCode`, `ShouldReserveServer`, `TeleportPartyAsync`, `TeleportToPrivateServer`, client `Teleport` | Server `TeleportService:TeleportAsync` with `TeleportOptions.ReservedServerId = HttpService:GenerateGUID(false)` (or `VipServerId` / `ServerInstanceId`, mutually exclusive). |
| Legacy `Chat` / `ChatServiceRunner` / `SayMessageRequest` (removed Apr 30, 2025); `TextChatService.ChatVersion` | `TextChatService`; direct chats require `CanUsersDirectChatAsync` + `SetDirectChatRequester`; grouping via `TextChatService:GetChatGroupsAsync` & `VoiceChatService:GetChatGroupsAsync`. |
| `PolicyService.AllowedExternalLinkReferences` / `GetExternalLinkReference` | Always returns `[]` (sunset). No in-game Discord invites or social handles; links live on experience page only (16+ since June 2026). |
| `MarketplaceService:PromptPremiumPurchase`, `Player.MembershipType` | `PromptRobloxSubscriptionPurchase(player)`, `Player.HasRobloxSubscription` (Apr 10, 2026). |
| `apis.roblox.com/game-passes/v1`, `developer-products/v1\|v2` (retired Apr 23, 2026) | Open Cloud Game Passes & Developer Products APIs (API key / OAuth 2.0, never `.ROBLOSECURITY`). |
| `require(PlayerModule):GetControls()`, `InputAction:Fire`, `Player.InputContexts.CameraContext.CameraAction` | `InputContext`/`InputAction`/`InputBinding`, `InputBinding:Fire` (`Enum.InputBindingType.Scriptable`), `Player:GetCameraState()`. |
| `MeshPart.RenderFidelity`, `AudioPlayer.AssetId`, `AssetService:PromptCreateAssetAsync` (removed), `GuiService:IsTenFootInterface`, `OpenCloudService:InvokeAsync`/`GetApiV1` | `Workspace.MeshStreamingAndImprovedLoDs`, `AudioPlayer.Asset`, `AssetService:PromptCreatePlatformContentAsync(obj)`, `GuiService.ViewportDisplaySize`, external Open Cloud REST APIs. |

**Explicitly NOT deprecated (Oct 2026):** `UnreliableRemoteEvent`, `Sound`, `ContextActionService:BindAction` (LIFO stack; only `BindActionToInputTypes` superseded; debug with `GetAllBoundActionInfo()`), and Humanoid movement APIs.

## Engine Rendering UI and Cloud Changes 2025-2026

### Rendering, Fonts, UI Styling, and Avatar Systems

- **Mesh Streaming & Cloud LoDs (Apr 2026):** `Workspace.MeshStreamingAndImprovedLoDs` (`Default`/`Enabled`/`Disabled`) ignores `MeshPart.RenderFidelity` when enabled (collision unaffected; removal of both planned in Phase 3).
- **4K Textures (Jan 30, 2026):** Stream up to `4096x4096` on `MeshPart`, `SurfaceAppearance`, `Texture`, `Decal`, and `MaterialVariant` (uploads up to `8K` transcoded to `4K`; mips drop under memory pressure; GUI images not covered).
- **Fonts:** `Enum.Font` is legacy—use `FontFace` (`Font.fromName("Montserrat", Enum.FontWeight.Bold)`). `Gotham*` -> `Montserrat`, `Arial`/`ArialBold` -> `Arimo`.
- **UI Styling (GA early 2026):** `StyleSheet`, `StyleRule` (`Selector`, `SetProperties`), `StyleLink`, `StyleDerive`, and `"$Token"` attributes (1 `StyleSheet` per tree). `StyleQuery` (`@` selectors) and Styling Transitions remained Studio Beta as of Oct 2026.
- **Character Controller Library (GA Apr 2026):** Opt-in under Avatar Settings -> Movement (`ControllerManager` + AvatarAbilities; up to `2x` faster than Humanoid; Humanoid not deprecated). **Gotcha:** `Humanoid.WalkSpeed`/`Jump`/`ChangeState` may do nothing in a CCL place.
- **Other 2026 additions:** `Player.FrustumStreaming`; custom terrain materials GA (up to `62`/game); SLIM supports StarterCharacters via `Workspace.EnableSLIMAvatars`; `EditableMesh`/`EditableImage` creation can return **`nil`** on low memory; `ConfigService` (server-only, client calls error: `ConfigService:GetConfigAsync()` returns global `ConfigSnapshot`, `SetTestingValue` overrides per server/Studio session, supports History & Restore); `SignalBehavior.Default` still `Immediate` (moving to `Deferred`); Script Sync Studio Beta (`10,000` scripts/root, `128` roots); `AvatarUnificationMode` deprecation date unverified.

### DataStore & Open Cloud Unification (July 29, 2026)

- **Unified per-experience budgets** now cover **both live servers and Open Cloud** (bulk migrations or RTBF scripts can throttle live players). Call `GetDataStore` once per store at startup.
- Override per-server defaults once at startup with `DataStoreService:SetRateLimitForRequestType(kind, baseLimit, perPlayerLimit)` (standard read/write: base up to `10,000`, per-player up to `200`; `UpdateAsync`/`OnUpdate` cannot be set). Self-throttle background jobs via `DataStoreService:GetRequestBudgetForRequestType(kind)`:

```lua
--!strict
local function waitForBudget(kind: Enum.DataStoreRequestType, reserve: number)
	while DataStoreService:GetRequestBudgetForRequestType(kind) <= reserve do
		task.wait(1)
	end
end
```

- **Storage cap (`500 MB + 1 MB * lifetime players`, enforced Apr 2026):** Counts compressed latest version only (old versions & deleted keys excluded after 30d window). Overage does **not** block writes—2-week grace period, then billed via Robux or Extended Services; unpaid dues **unpublish** the experience.
- **Throttle diagnostics:** Distinguish `GameServerThrottled`, `ExperienceThrottled`, `DatastoreThrottled`, `KeyThrottled`, and queue codes `301–306`. The old 6-second per-key write cooldown was replaced by `4 MB/min` per-key write throughput.
- **Open Cloud Luau Execution:** Headless Luau run against a place version; changes are not saved and some engine APIs are blocked.

## Server Authority NGR and Input Action System

### Server Authority (GA July 9, 2026)

Enabling `Workspace.AuthorityMode = Server` runs physics/movement authoritatively on the server with client prediction and rollback—blocking speed/physics exploits without custom anti-cheat—and **forces 5 settings**: `NextGenerationReplication = Enabled`, `PlayerScriptsUseInputActionSystem = Enabled`, `SignalBehavior = Deferred`, `StreamingEnabled = Enabled`, and `UseFixedSimulation = Enabled`.

**Rules for `RunService:BindToSimulation(fn)`:**
- Place simulation code in a shared `ModuleScript` (e.g., `ReplicatedStorage`) initialized by both server and client; callbacks **re-run during rollback**, so they must be deterministic.
- Use **`time()`** for simulation clocks (`os.clock()`, `tick()`, `os.time()`, `task.wait()` do not roll back).
- Read inputs from `InputAction` instances (`InputContext` descendants of `Player`), never `UserInputService.InputBegan`.
- Sync custom predicted state via **Attributes** written only inside `BindToSimulation` (first **`64` attributes** replicate; names & string values max **`50` chars**).
- `:Destroy()`, reparenting, `Humanoid:EquipTool()`, and `UnequipTools()` **error** inside `BindToSimulation`—record intent in an attribute and execute in `RunService.PostSimulation` on the server (weld models instead of `Tool` equip).
- Do not cache `AnimationTrack` across frames—look up via `Animator:GetTrackByAnimationId()` (`8` actively playing tracks per Animator limit at release).
- Welded assemblies predict with the character; merely parented models do not. `SetNetworkOwner` is **not** Server Authority (no latency compensation).
- VFX/audio belong in `RenderStepped` and must tolerate misprediction rollback. Read camera on server via `Player:GetCameraState()` (`CFrame`, `FieldOfView`, `ViewportSize`).

### Next Generation Replication & Physics Replication

- **Property ordering is gone under NGR:** Small property updates (`< ~50` bytes) replicate with eventual consistency and **no ordering against `RemoteEvent`s** (instance create/destroy and remote-to-remote order remain ordered). Never set an attribute and assume a subsequent `RemoteEvent` sees it—pass the value in the remote or listen to `GetAttributeChangedSignal`.
- **Physics replication rewrite (June 2026):** `Workspace.ImprovedPhysicsReplication` (`Default`/`Enabled`/`Disabled` temporary escape hatch). Physics network stats report `0 KB/s`; read **Instance State Replication (ISR)** stats instead.

### Input Action System (GA June 11, 2026)

Instances: `InputContext` (enable/disable/prioritize), `InputAction` (`Bool`, `Direction1D/2D/3D`, `ViewportPosition`; `GetState()`, `Pressed`, `Released`, `StateChanged`), `InputBinding` (`KeyCode`, `PrimaryModifier`/`SecondaryModifier`, `UIButton`, `Scale`). Always provide keyboard/mouse, gamepad, and touch bindings; parent one `InputContext` per `Player` on the server for Server Authority.

- **PlayerScripts rollout:** `Workspace.PlayerScriptsUseInputActionSystem` — Phase 1 opt-in (June 2026), Phase 2 default on (early 2027 planned), Phase 3 property removed (mid 2027 planned). Breaks `require(PlayerModule):GetControls()`, old input-sinking tricks, and forked PlayerScripts without `StarterPlayer.CreateDefaultPlayerModule = Disabled`.

## Service and Network Quotas

| Service | Metric / Resource | Limit or Formula (Verified Oct 2026) |
|---|---|---|
| **DataStore** | Name / key / scope | `50` chars max |
| **DataStore** | Value size | `4,194,304` serialized JSON chars (`< 4 MB`) |
| **DataStore** | Metadata | Key `50`, value `250`, total `300` chars (errors `512`/`513`) |
| **DataStore** | Per-key throughput | Read `25 MB/min`, Write `4 MB/min` (each req rounded up to `1 KB`) |
| **DataStore** | Server budget/min | Read `60 + 40*p`, Std Write/Remove `60 + 40*p`, Ordered Write/Remove `30 + 5*p`, List `5 + 2*p` |
| **DataStore** | Experience budget/min (servers + Open Cloud) | Read `300 + 40*CCU`, Write `300 + 20*CCU`, List `300 + 2*CCU`, Remove `300 + 40*CCU` (`UpdateAsync` = 1R + 1W) |
| **DataStore** | Queue / Cache / Versions | Queue `30` (`301–306`); `GetAsync` cache `4 s` (`UseCache = false` bypass); versions expire `30 d`; `GetSortedAsync` `1–100`; `GetVersionAtTimeAsync` max `+10 min` |
| **DataStore** | Storage cap | `500 MB + 1 MB * lifetime players` (deleted stores count `30 d`) |
| **MemoryStore** | Memory / Request Units | Memory `64 KB + 1.2 KB * users` (`8 d` falloff); `1,000 + 120 * CCU` RU/min (`UpdateAsync` `>= 2` RU) |
| **MemoryStore** | Map / Queue ceilings | `1,000,000` items, `100 MB`, `100,000` RU/min; partition ~`30,000` RU/min; hash key ~`5,000` W / `15,000` R RU/min |
| **MemoryStore** | Sizes & TTL | Key/sortKey `128` chars, value `32 KB`, max/default TTL `3,888,000 s` (`45 d`), queue invisibility `30 s` |
| **Messaging** | Payload / Topic | `1 kB` message; topic `1–80` chars |
| **Messaging** | Throughput / Subs | Sent `600 + 240*p / min`; recv/topic `40 + 80*servers / min`; recv/game `400 + 200*servers / min`; subs/server `20 + 8*p`; subscribe `240 / min` |
| **HttpService** | Rate & Ports | External `500/min/server`; Open Cloud via HttpService `2,500/min/server` (headers `x-api-key`, `content-type` only; stalls `~30 s` over cap); ports `< 1024` blocked except `80`, `443` (`1194` blocked); `CreateWebStreamClient` max `4` (Studio); `GenerateGUID` `36` chars |
| **Remotes** | Rate & Payload | Client-to-server ~`500/s/client` shared; `UnreliableRemoteEvent` `> 1,000` bytes silently dropped; no mixed tables/nil gaps/functions/metatables; un-replicated instances arrive `nil` |
| **Teleports / Bans / Badges / Mkt** | Limits | `TeleportAsync` max `50` players (same universe); `BadgeService` Award/Has `50 + 35*p/min`, Check/Get `10 + 5*p/min`, `5` free/24h then `100 R$`; `RankProductsAsync` `10/min`, `RecommendTopProductsAsync` `5/min` (wait `60 s`); Ban `DisplayReason` `400` chars (filtered), `PrivateReason` `1,000` chars, `Duration = -1` permanent |

## World UI Audio and Asset Limits

| Domain | Property / Resource | Limit or Default (Verified Oct 2026) |
|---|---|---|
| **Instances & Queries** | Names / Raycasts | `Instance.Name` `100` chars; Attribute name `100` chars (`[A-Za-z0-9.\-/_]`, no spaces, no `RBX` prefix); `Raycast` max dir `15,000` studs; prefer `GetPartBoundsInBox` over legacy `FindPartsInRegion3` (default `20` parts) |
| **Workspace** | Physics & Streaming | `Gravity = 196.2`; `FallenPartsDestroyHeight` clamped `-50,000..50,000`; `StreamingEnabled = true` (not scriptable); `StreamingMinRadius = 64`, `TargetRadius = 1024`; `ModelStreamingBehavior = Improved` recommended (models `Nonatomic`) |
| **Players & Humanoid** | Defaults | `RespawnTime = 5 s`; `WalkSpeed = 16`; `UseJumpPower = true`, `JumpPower = 50` (`0–1000`), `JumpHeight = 7.2`; `MaxSlopeAngle = 89°`; `RequiresNeck = true`; `BreakJointsOnDeath = true`; default `Health` script heals `1% MaxHealth/s` |
| **UI & Tweens** | Defaults | `BillboardGui.MaxDistance = 0` (`inf`, `AlwaysOnTop = false`, `Brightness = 1` `[0–1000]`); `SurfaceGui.MaxDistance = 1000` (`PixelsPerStud`); `TweenInfo.new()` defaults `(1, Quad, Out, 0, false, 0)` |
| **VFX** | `ParticleEmitter` | `Rate` cap `400/s` (`100/s` mobile); lifetime cap `20 s`; **gotcha:** `LightInfluence` defaults to `1` when inserted in Studio vs `0` via `Instance.new` |
| **Audio** | Playback & Upload | `Sound.Volume = 0.5` (`0–10`); `AudioPlayer.Volume` `0–10`, `PlaybackSpeed` `0–20`; upload `< 20 MB`, `< 7 min`, `<= 48 kHz`; `2,000` free/30d (ID-verified) or `100` (unverified) |
| **Assets & Publishing** | Caps & Fees | Mesh `20,000` tris; Texture `4096x4096` stream cap (plan `1024` for UVs; `256`/`512`/`1024` for `5`/`10`/`20` studs); Place file `100 MB` (`104,857,600` B); `5` new game releases/day; refundable publishing fee `1,000 R$` (`25` highly engaged players for `60 d`), expedited review `50,000 R$` |
| **Terrain** | Voxels | Voxel `4` studs; max `ReadVoxels`/`WriteVoxels` `4,194,304` voxels; `MaxExtents` `±32,000` cells (`±128,000` studs); up to `62` custom terrain materials |

## Age Rules TextChat Lockdown and Compliance

### Age Checks, Account Tiers, and Maturity Floors (2026)

- **Global chat age checks (Jan 2026):** Chat requires completed age check (bands `<9`, `9–12`, `13–15`, `16–17`, `18–20`, `21+`) and is restricted to similar bands. Never infer age from `PolicyService`; group chat-compatible players via `TextChatService:GetChatGroupsAsync(players)`. Expect many players without chat.
- **Roblox Kids (`5–8`) & Select (`9–15`, June 2026):** Only see curated games passing selection (`Minimal`/`Mild` for Kids; up to `Moderate` for Select; creator needs ID verification, 2SV, and `2+`-month Plus/Premium or per-game fee). Social hangouts, free-form drawing, and sensitive issues are excluded by default; Kids disables all communication.
- **Maturity floors:** **Games without a completed maturity questionnaire are unplayable for everyone** (including shared test places). `Content May Vary`, social hangouts (no private spaces), free-form creation, and sensitive issues = `16+`; `Restricted`, hangouts with private spaces (bedrooms/stalls/tents), romantic themes, alcohol, strong violence/blood = ID-verified `18+`. `Restricted` cannot be downgraded.

### `TextChatService` Lockdown & Non-Chat Text (Oct 21, 2026)

Opt-in via `TextChatService.PlatformIntegratedChat = Enabled` (auto opt-in Feb 2027, mandatory May 2027):
- `TextChatMessage.Text` and `.Translation` return empty strings to scripts with a warning; `OnIncomingMessage`, `Player.Chatted` moderation, `PrefixText`, and `TextChannel:SendAsync` presets become unsupported. Migrate custom UI to `TextChannelWindow`, commands to `TextChatCommand`, and presets to Quick Words.
- **Non-chat player text (required now):** Signs, pet names, and boards must be `TextService`-filtered **and** rate-limited to **`1` submission per minute per player** (or routed through a `TextChannel`).
- **Off-platform links:** `"Join our Discord"` prompts, invite codes, and social handles in-game UI are prohibited (`AllowedExternalLinkReferences` always returns `[]`).

### Paid Random Items and Fail-Closed `PolicyGate`

- **Odds disclosure (May 26, 2026):** Applies to any random outcome reachable with Robux **including indirect paths** (`Robux -> gems -> crate`, keys, rerolls, bundles containing random items). Show **every outcome's numeric percentage summing to `100%`** before purchase (no bare `(i)` icon—use a labelled `"Info"`/`"Details"` button), dynamically updated for one-time removals and active luck boosts/pity. Derive both the roll and UI odds from the same server table.
- **Single server `PolicyGate` (fail-closed):** Cache `PolicyService:GetPolicyInfoForPlayerAsync(player)` per player (retry `3x`, never infer country from `LocalizationService`). Treat missing keys or API failures as restrictive (`ArePaidRandomItemsRestricted ~= false` -> restricted; `IsPaidItemTradingAllowed == true`, `IsEligibleToPurchaseSubscription == true`, `IsEligibleToPurchaseCommerceProduct == true`). Also note flags `AreAdsAllowed`, `IsContentSharingAllowed`, `IsPhotoToAvatarAllowed`, `IsEndlessContentLoadAllowed`, `IsEndlessContentAutoplayAllowed`.
- **Server re-check:** Mirror flags to player Attributes for UI hiding only; re-check `PolicyGate.get(player)` in every prompt, `ProcessReceipt`, and trade handler. Give restricted players direct-purchase or fixed-bundle alternatives—hide, never tease locked crates.

## Console and VR Release Checklists

### Console (Xbox and PlayStation)

- **Compliance:** Complete the content maturity questionnaire before console release (reduces platform removal risk). Remove all off-platform website/social text and follow guidelines to disable the chat window on console.
- **10-foot UI & navigation:** Design for `8–10 ft` viewing distance, detect TVs with `GuiService.ViewportDisplaySize` (`Enum.DisplaySize.Large`, replacing deprecated `IsTenFootInterface`), respect TV-safe overscan insets, and cap bounds with `UISizeConstraint`. Wire explicit `NextSelection*` 4-directional + Select + Back navigation across every menu—never rely on the virtual cursor or keyboard/mouse for core flows.
- **Prompts & haptics:** Display platform-correct glyphs via `InputActionLabel` (IAS) or `UserInputService:GetStringForKeyCode()` / `GetImageForKeyCode()` (Xbox/PS images cover button keys only). Add `HapticEffects` feedback for combat, pickups, and UI confirmation.

### VR (Meta Quest and PC VR)

- **OpenXR & input:** Target OpenXR for a single implementation across Meta Quest and PC VR (PC Oculus drivers require GTX 1060+). Bind VR actions through `InputAction` and drive frame updates from `RunService.Heartbeat` rather than `task.wait()`.
- **Comfort & camera:** Keep Roblox's default `CameraModule` in `PlayerScripts`—custom VR cameras opt out of platform comfort updates and must manually honor Comfort/Default/Expert/Custom vignette, stepped rotation, and third-person-fixed settings. Never force camera shakes, rolls, or un-faded cutscenes in VR.
- **Performance (`72 FPS` Quest target):** Enable `StreamingEnabled`, optimize geometry/draw calls to hold a steady `72 FPS` without leaning on Auto Quality Mode, and minimize raycasts, semi-transparent overlays (`Decal`, `Glass`), and `SurfaceGui`s (expensive in stereoscopic VR rendering).
