---
name: roblox-social-and-commerce
description: Build Roblox platform growth, social, and monetization integrations including RFY/Creator Rewards/Roblox Plus/DevEx rules, subscription state machines and per-cycle ledgers, CommerceService physical goods, BadgeService achievement mirrors, ExperienceNotificationService and Events, SocialService friend invites and referral mailboxes, Avatar Context Menus and block syncing, and CaptureService photo modes. Use when integrating subscriptions, badges, referrals, notifications, physical merch, inspect/context menus, or screenshot photo mode.
---

# Roblox Social and Commerce

Ship trustworthy Roblox monetization, growth, and social features that keep authority on the server, honor grace periods and regional eligibility, and avoid platform policy violations.

## When to use

- Designing for 2026 RFY discovery, Creator Rewards, Roblox Plus discounts, regional pricing, or DevEx payout rules.
- Implementing experience subscriptions with separate access (`IsSubscribed`) and delivery (paid cycle) gates.
- Integrating `CommerceService` physical goods, Shopify bundles, or in-game avatar item booths.
- Building a saved achievement ledger mirrored to `BadgeService` within rate budgets.
- Scheduling personal `ExperienceNotificationService` alerts, Update Announcements, or `SocialService` Event RSVPs.
- Adding `SocialService` friend invites, generated share links, or offline referral mailboxes.
- Enabling Avatar Context Menus, Inspect Menus, custom profile cards, and server-synced block lists.
- Creating a `CaptureService` photo mode with leashed free camera and HUD hiding.

## Rules

- **Prompt-finished never equals purchase or send.** Never grant items on `PromptSubscriptionPurchaseFinished`, `PromptCommerceProductPurchaseFinished`, or `GameInvitePromptClosed` (`recipientIds` is always empty).
- **Separate subscription access from delivery.** Gate perks/zones on `IsSubscribed` (stays true during renewal grace), and gate monthly bundles/currency on a confirmed `Paid` cycle from `GetUserSubscriptionPaymentHistoryAsync` keyed by `CycleStartTime`.
- **Poll late-arriving `GetJoinData()` and distrust `LaunchData`.** Poll up to `10` times at `1 s` intervals for `ReferredByPlayerId`/`LaunchData`, treat `LaunchData` as untrusted user input, and never grant currency from it.
- **Sync client block lists to the server.** `GetCore("GetBlockedUserIds")` is client-only—sync to the server, enforce in both directions, and drop blocked requests silently.
- **Retry `StarterGui:SetCore`/`GetCore` with backoff.** CoreGui registers asynchronously at startup; wrap calls in `pcall` + retry loop.
- **Never hard-code prices or gate core progression behind prompts.** Render prices from `GetProductInfoAsync` / `GetSubscriptionProductInfoAsync`, hide ineligible Commerce/Subscription tabs via `PolicyService`, and never require notifications, invites, or screenshot shares to progress.

## Workflow

1. **Inspect existing monetization and profile modules.** Use `script_search` and `script_grep` to locate session-locked profile stores, `MarketplaceService`, `PolicyGate`, and `StarterGui:SetCore` scripts.
2. **Author server ledgers and compliance checks.** Use `multi_edit` to place `SubscriptionLedger`, `BadgeMirror`, `ReferralMailbox`, `NotifyQueue`, and `BlockSync` under `ServerScriptService`, and client UI/photo-mode controllers under `StarterPlayerScripts`.
3. **Wire Studio UI shells and attributes.** Use `execute_luau` to configure separate real-money vs Robux shop tabs, `DisplayPrice` labels, and `CaptureBegan`/`CaptureEnded` HUD containers.
4. **Verify state transitions and UI.** Run `start_stop_play` with `get_console_output` and `screen_capture` to verify `SetCore` retries, HUD hiding during capture, and eligibility gating; verify real purchases, referrals, and notifications in a published test experience.

## References

- 2026 RFY, Creator Rewards, Roblox Plus, DevEx, and regional pricing: notes title="Roblox Social and Commerce reference" section="Discovery RFY Creator Rewards and Roblox Plus"
- Subscription state machine, grace periods, per-cycle ledger, and webhooks: notes title="Roblox Social and Commerce reference" section="Subscriptions State Machine and Billing"
- CommerceService physical goods, Shopify bundles, and 30%/40% avatar sales: notes title="Roblox Social and Commerce reference" section="Physical Commerce and Avatar Sales"
- BadgeService quotas, achievement ledger, and budgeted badge mirror: notes title="Roblox Social and Commerce reference" section="Badges and Achievement Ledger"
- Experience Notifications, Update Announcements, Events, and MemoryStore queue: notes title="Roblox Social and Commerce reference" section="Experience Notifications and Events"
- Friend invites, referrals, share links, and offline referral mailbox: notes title="Roblox Social and Commerce reference" section="Friend Invites Referrals and Share Links"
- Avatar Context Menu, Inspect Menu, profile APIs, and block-list syncing: notes title="Roblox Social and Commerce reference" section="Avatar Context Menus Profiles and Blocks"
- CaptureService photo mode, leashed camera, and HUD hiding: notes title="Roblox Social and Commerce reference" section="Photo Mode and CaptureService"
- Sponsored Ads UGC Boundaries and Marketplace Rules: notes title="Roblox Social and Commerce reference" section="Sponsored Ads UGC Boundaries and Marketplace Rules"
