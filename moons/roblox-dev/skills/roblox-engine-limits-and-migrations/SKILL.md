---
name: roblox-engine-limits-and-migrations
description: Reference 2025-2026 Roblox API renames and deprecations, Server Authority and Input Action System migration, Next Generation Replication, DataStore/Open Cloud unified budgets, engine quotas and defaults, age-checked TextChatService lockdown, fail-closed PolicyService regional compliance, and console/VR release checklists. Use when auditing deprecated APIs, migrating to Server Authority or IAS, checking DataStore/MemoryStore/asset limits, implementing paid-random-item compliance, or shipping on Xbox/PlayStation/Quest VR.
---

# Roblox Engine Limits and Migrations

Keep Roblox code compliant with 2025-2026 API renames, Server Authority, Input Action System, unified DataStore quotas, age/policy rules, and console/VR platform gates.

## When to use

- Auditing or replacing deprecated Roblox APIs (`*Async` renames, `ReservedServerId`, `FontFace`, `AudioPlayer.Asset`, `ViewportDisplaySize`, `PromptRobloxSubscriptionPurchase`, `TextChatService`).
- Migrating a place to `Workspace.AuthorityMode = Server`, Next Generation Replication, or `Workspace.PlayerScriptsUseInputActionSystem`.
- Looking up exact quotas and defaults for DataStore, MemoryStore, MessagingService, HttpService, Remotes, Workspace, Humanoid, UI, VFX, Audio, Assets, or Terrain.
- Implementing fail-closed `PolicyService` gates for paid random items, trading, subscriptions, commerce, or non-chat text rate limiting.
- Running pre-release checklists for Xbox, PlayStation, Meta Quest, or PC VR.

## Rules

- **Use current `*Async` and 2026 APIs in all new code.** Never generate removed APIs (legacy `Chat`, `PromptCreateAssetAsync`, `CameraAction`, `OpenCloudService:InvokeAsync`), and distinguish deprecated-but-working APIs from removed ones.
- **Never use a `RemoteEvent` as a property fence.** Under Next Generation Replication, small property updates are unordered relative to remotes—pass values in the remote or listen to `GetAttributeChangedSignal`.
- **Follow `BindToSimulation` invariants under Server Authority.** Use `time()` (not `os.clock()`/`tick()`), read `InputAction` (not `UserInputService`), never call `:Destroy()`, reparent, or `EquipTool` inside `BindToSimulation`, and keep predicted attributes within `64` attributes and `50`-char names/strings.
- **Fail closed on `PolicyService`.** One server `PolicyGate` caches per-player flags; errors and missing keys resolve to restrictive (`ArePaidRandomItemsRestricted = true`, `IsPaidItemTradingAllowed = false`). Never infer country or age from `LocalizationService` or `PolicyService`.
- **Disclose exact numeric odds and rate-limit non-chat text.** Paid random items (including indirect currency paths and luck boosts) must show numeric odds summing to `100%` before purchase; signs/pet names must be `TextService`-filtered and limited to `1` submission/min/player.
- **Complete the maturity questionnaire for every published place.** Unrated places are unplayable for all users.

## Workflow

1. **Scan for stale APIs and risky patterns.** Run `script_grep` for deprecated calls (`ReserveServer`, `LoadCharacter`, `GetProductInfo`, `PlayerModule:GetControls`, `SayMessageRequest`, `RenderFidelity`, `IsTenFootInterface`, `PromptPremiumPurchase`, `AudioPlayer.AssetId`).
2. **Inspect Workspace and PlayerScripts flags.** Call `inspect_instance` on `Workspace` and `StarterPlayer` to check `AuthorityMode`, `StreamingEnabled`, `SignalBehavior`, `PlayerScriptsUseInputActionSystem`, `MeshStreamingAndImprovedLoDs`, and `ImprovedPhysicsReplication`.
3. **Apply targeted migrations and compliance gates.** Use `multi_edit` to update deprecated calls, wire `PolicyGate` and `ConfigService`, migrate input to `InputContext`/`InputAction`/`InputBinding`, and throttle DataStore background jobs via `GetRequestBudgetForRequestType`.
4. **Verify in Studio.** Run `start_stop_play` and inspect `get_console_output` for deprecation warnings, throttle errors, or deferred-signal issues; use `screen_capture` to verify 10-foot console readability, odds disclosure UI, and safe areas.

## References

- 2025-2026 Async renames, teleport/chat/UI deprecations, and NOT-deprecated list: notes title="Roblox Engine Limits and Migrations reference" section="API Renames and Deprecations 2025-2026"
- Mesh streaming, 4K textures, UI Styling, CCL, ConfigService, and DataStore unification: notes title="Roblox Engine Limits and Migrations reference" section="Engine Rendering UI and Cloud Changes 2025-2026"
- Server Authority, BindToSimulation, NGR, physics replication, and IAS rollout: notes title="Roblox Engine Limits and Migrations reference" section="Server Authority NGR and Input Action System"
- DataStore, MemoryStore, Messaging, HTTP, Remote, Teleport, and Ban quotas: notes title="Roblox Engine Limits and Migrations reference" section="Service and Network Quotas"
- Workspace, Humanoid, UI, VFX, Audio, Asset, and Terrain limits/defaults: notes title="Roblox Engine Limits and Migrations reference" section="World UI Audio and Asset Limits"
- Age checks, Kids/Select, TextChatService lockdown, and fail-closed PolicyGate: notes title="Roblox Engine Limits and Migrations reference" section="Age Rules TextChat Lockdown and Compliance"
- Xbox, PlayStation, Meta Quest, and PC VR release checklists: notes title="Roblox Engine Limits and Migrations reference" section="Console and VR Release Checklists"
