---
name: roblox-engine-api
description: Quick-reference signatures, yields flags, defaults, limits, replication/authority rules, retired API replacements, and common mistakes for 32 core Roblox engine classes and services (Players, Player, Humanoid, Animator, TweenService, Instance, Model, CollectionService, Workspace, BasePart, PhysicsService, Terrain, PathfindingService, Camera, RunService, UserInputService, ContextActionService, ProximityPrompt, GuiService, ScrollingFrame, BillboardGui, SurfaceGui, ParticleEmitter, SoundService, DataStoreService, MemoryStoreService, RemoteEvent, MessagingService, HttpService, TeleportService, MarketplaceService, BadgeService, TextChatService). Use when verifying an exact Luau API signature, checking whether a call yields, confirming server vs client authority, checking hard engine limits/quotas, or replacing deprecated Roblox methods.
---

# Roblox Engine API Reference

Compact, verified class-by-class reference for Roblox's 32 most-used engine classes and services: exact signatures, yields behavior, numeric limits and defaults, replication/authority boundaries, retired API replacements, and bug-prevention checklists.

## When to use

- Checking exact method signatures, parameter defaults, return types, and whether a call yields (`...Async` or `WaitForChild`).
- Confirming server vs client authority and `NotReplicated` properties before deciding where code runs.
- Looking up hard engine limits, throttles, timeouts, and default values (DataStore, MemoryStore, MessagingService, HttpService, RemoteEvent, Terrain, PathfindingService, ParticleEmitter, SoundService, etc.).
- Replacing retired or deprecated APIs (`Humanoid:LoadAnimation`, `FindPartOnRay`, `SetPrimaryPartCFrame`, `ReserveServerAsync`, `RenderStepped`/`Stepped`, `GetProductInfo`, `AwardBadge`, `AudioPlayer.AssetId`, `IsTenFootInterface`, `ModalEnabled`).
- Diagnosing silent runtime failures caused by engine gotchas (cached `GetAsync`, `SurfaceGui` `Instance.new` defaults, `Touched` on CFrame moves, `UpdateAsync` yielding, `ProcessReceipt` overrides).

## Rules

- **Respect authority and `NotReplicated` tags.** Never trust client-replicated properties (`WalkSpeed`), client-originated prompt/remote events, or teleport data for rewards; run DataStore, MemoryStore, MessagingService, HttpService, TeleportAsync, BadgeService awards, MarketplaceService receipts, and PhysicsService collision-group mutations on the server.
- **Wrap every yielding network/service call in `pcall` with backoff.** Applies to `DataStoreService`, `MemoryStoreService`, `MessagingService`, `HttpService`, `TeleportService`, `MarketplaceService`, `BadgeService`, `Players` lookups, `TextChatService` checks, and `Path:ComputeAsync`.
- **Use current APIs only.** Never emit removed or retired names (`Humanoid:LoadAnimation`, `SetPrimaryPartCFrame`, `FindPartOnRay`, `RenderStepped`, `Stepped`, `ReserveServer`, `PromptPremiumPurchase`, `AudioPlayer.AssetId`, `Sound.Pitch`, `ParticleEmitter.VelocitySpread`, `SetCell`).
- **Parent instances last and set explicit defaults in code.** `Instance.new` defaults can differ from Studio defaults (e.g., `ParticleEmitter.LightInfluence`, `SurfaceGui.SizingMode`/`MaxDistance`); configure properties before setting `Parent`.
- **Clean up every connection, track, and binding.** Disconnect `RunService`, `CollectionService`, and `MessagingService` connections; unbind `ContextActionService` and `BindToRenderStep`; cache and reuse `AnimationTrack`, `RaycastParams`, `OverlapParams`, and `Path` instances.

## Workflow

1. **Inspect existing scripts and instances.** Use `script_read` to review target scripts and `execute_luau` to inspect live Workspace, StarterPlayer, or service properties before editing.
2. **Look up the class section below.** Verify exact signatures, `Yields?` flags, replication rules, limits, and retired replacements in the matching reference note section before writing or refactoring Luau.
3. **Apply clean, authoritative edits.** Use `multi_edit` to update scripts with current API names, `pcall` wrappers, server validation, explicit defaults, and teardown logic.
4. **Verify in Studio.** Run `start_stop_play` and `execute_luau` to test server/client behavior, check for deprecation warnings or throttle errors, and use `screen_capture` to verify UI/world-UI/VFX output.

## References

- Players, Player, and Humanoid signatures, defaults, authority, and pitfalls: notes title="Roblox Engine API reference" section="Players and Characters"
- Animator, AnimationTrack, TweenService, Tween, and SmoothDamp: notes title="Roblox Engine API reference" section="Animation and Tweens"
- Instance, Model, and CollectionService lifecycle, pivots, streaming, and tags: notes title="Roblox Engine API reference" section="Instance Model and CollectionService"
- Workspace, BasePart, and PhysicsService spatial queries, ownership, and collision groups: notes title="Roblox Engine API reference" section="Workspace BasePart and PhysicsService"
- Terrain voxel APIs and PathfindingService navigation limits and fallbacks: notes title="Roblox Engine API reference" section="Terrain and PathfindingService"
- Camera projection/Scriptable rules and RunService frame-loop phases: notes title="Roblox Engine API reference" section="Camera and RunService"
- UserInputService, ContextActionService, and ProximityPrompt input and interaction rules: notes title="Roblox Engine API reference" section="Input and ProximityPrompt"
- GuiService, ScrollingFrame, BillboardGui, and SurfaceGui layout, insets, and world UI: notes title="Roblox Engine API reference" section="GuiService ScrollingFrame and World-Space UI"
- ParticleEmitter budgets/flipbooks and SoundService/Sound/Audio API wiring: notes title="Roblox Engine API reference" section="ParticleEmitter and SoundService"
- DataStoreService and MemoryStoreService quotas, budgets, and safe writes: notes title="Roblox Engine API reference" section="DataStoreService and MemoryStoreService"
- RemoteEvent, RemoteFunction, UnreliableRemoteEvent, MessagingService, HttpService, and TeleportService: notes title="Roblox Engine API reference" section="Networking Messaging HTTP and TeleportService"
- MarketplaceService receipts, BadgeService batches, and TextChatService channels/callbacks: notes title="Roblox Engine API reference" section="MarketplaceService BadgeService and TextChatService"
