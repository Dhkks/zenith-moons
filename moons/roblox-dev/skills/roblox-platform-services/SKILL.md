---
name: roblox-platform-services
description: Integrate Roblox platform services safely in Luau—TextChatService chat groups and OnIncomingMessage, GroupService roles, BadgeService bulk queries, MarketplaceService GetProductInfoAsync, ProcessReceipt, PromptPurchaseFinished, subscriptions, PolicyService paid-random-item compliance, maturity labels, HttpService and Open Cloud budgets, MessagingService pub/sub, reserved/private servers, and live-ops kill switches. Use when wiring monetization, receipts, policy checks, chat/group/badge APIs, external HTTP/Open Cloud calls, cross-server events, private servers, or kill switches.
---

# Roblox Platform Services

Wire Roblox's social, monetization, policy, cloud, and live-ops services on the server with 2026 Async APIs, idempotent receipts, shared-quota throttling, and fail-closed compliance checks.

## When to use

- Checking group ranks (`GroupService:GetRolesInGroupAsync`), user badges (`BadgeService:GetUserBadgesAsync`), chat eligibility (`TextChatService:GetChatGroupsAsync`), or `Player:IsVerified()`.
- Implementing Developer Products (`ProcessReceipt`), asset purchases (`PromptPurchaseFinished`), subscriptions (`GetUserSubscriptionStatusAsync`), dynamic pricing (`GetProductInfoAsync`), or `PolicyService` compliance.
- Calling external backends or Roblox Open Cloud via `HttpService`, broadcasting cross-server updates via `MessagingService`, spinning up private/reserved servers, or adding live-ops kill switches.

## Rules

- **Use 2026 Async APIs only.** Never call deprecated `GetProductInfo`, `GetRankInGroup`, `GetRankInGroupAsync`, `ReserveServerAsync`, or pairwise `CanUsersChatAsync`.
- **Wrap every web call in `pcall` and cache.** Group roles, badge checks, product info, policy queries, and HTTP calls yield and can fail; fail closed on policy and monetization checks.
- **One `ProcessReceipt`, server-verified grants only.** Assign `MarketplaceService.ProcessReceipt` in exactly one server module; persist `PurchaseId` before returning `PurchaseGranted`, and never grant from `PromptPurchaseFinished` or client signals.
- **Respect shared per-experience quotas.** DataStore and MessagingService limits are shared between game servers and Open Cloud (`publishMessage`), and external `HttpService` (`500/min`) is separate from Open Cloud (`2500/min`).
- **Keep secrets server-only.** Fetch API keys with `HttpService:GetSecret` and never place credentials or webhook URLs in source or `ReplicatedStorage`.
- **Test kill switches and policy gates before release.** Release flags default off; kill switches default on and apply immediately.

## Workflow

1. **Audit existing handlers.** Run `script_grep` and `script_search` to confirm there is only one `ProcessReceipt` assignment, one `TextChatService.OnIncomingMessage` client owner, and no deprecated API names.
2. **Inspect server services and config.** Use `script_read` and `inspect_instance` on existing economy, chat, moderation, and live-config modules so new platform calls share one retry/cache layer.
3. **Implement server-authoritative integrations.** Use `multi_edit` to add `pcall`-wrapped `GroupService`, `BadgeService`, `MarketplaceService`, `PolicyService`, `HttpService`, `MessagingService`, and `TeleportOptions.ReservedServerId` flows in `ServerScriptService`.
4. **Add client presentation and compliance UI.** Use `multi_edit` / `execute_luau` to display `GetProductInfoAsync` prices, numeric paid-random-item odds summing to `100%`, and waiting states for `HttpService` requests.
5. **Verify in Play mode.** Run `start_stop_play`, inspect server/client output with `get_console_output`, capture compliance UI with `screen_capture`, and confirm fail-closed behavior and kill-switch toggling.

## References

- Chat groups, `OnIncomingMessage`, group roles, bulk badge checks, `IsVerified`, and safe kicks: notes title="Roblox Platform Services reference" section="Chat Groups Badges and Verification"
- Dynamic prices, subscriptions, `ProcessReceipt`, `PromptPurchaseFinished`, `PolicyService`, paid random items, and maturity labels: notes title="Roblox Platform Services reference" section="Monetization Policy and Compliance"
- `HttpService` quotas and secrets, Open Cloud, `MessagingService`, reserved/private servers, and live-ops kill switches: notes title="Roblox Platform Services reference" section="HttpService Open Cloud Messaging and Live Ops"
- ConfigService Live Config and Global State: notes title="Roblox Platform Services reference" section="ConfigService Live Config and Global State"
- HttpService Secrets Store and Open Cloud APIs: notes title="Roblox Platform Services reference" section="HttpService Secrets Store and Open Cloud APIs"
- Cross-Server MessagingService Architecture and Quotas: notes title="Roblox Platform Services reference" section="Cross-Server MessagingService Architecture and Quotas"
- RequestAsync SetCore SocialService Subscriptions and TextChatService: notes title="Roblox Platform Services reference" section="RequestAsync SetCore SocialService Subscriptions and TextChatService"
