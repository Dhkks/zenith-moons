---
name: roblox-monetization-compliance
description: Build and audit Roblox monetization systems for reliability and 2026 policy compliance—Developer Products, ProcessReceipt, BindReceiptHandler, Game Passes, Experience Subscriptions, Roblox Plus, Creator Rewards, AdService rewarded video, paid random item odds disclosure, PolicyService, Maturity Questionnaire, 2026 age checks and TextChatService safety, refund webhooks, clawbacks, and purchase support. Use when adding or auditing Robux purchases, fixing "paid and got nothing" bugs, disclosing egg/crate/luck odds, gating restricted players, or handling refunds.
---

# Roblox Monetization Compliance

Ensure every Robux purchase produces exactly one crash-safe grant and every purchase, random-item, ad, chat, and refund flow complies with Roblox policies (facts as of October 2026—recheck official Creator Hub docs before shipping).

## When to use

- Implementing or auditing `ProcessReceipt`, `BindReceiptHandler`, Game Pass ownership caching, Experience Subscriptions, or Roblox Plus prompts.
- Adding `AdService` rewarded video or immersive ads and validating reward rules.
- Auditing eggs, crates, wheels, luck passes, server luck boosts, or pity timers under Paid Random Items and `PolicyService` rules.
- Enforcing 2026 age-checked chat (`TextChatService`), `TextService` filtering, and mixed-age UX.
- Setting up Transaction Refunded webhooks, Open Cloud clawbacks, or idempotent support re-grant tools.

## Rules

- **One `ProcessReceipt` owner; atomic grant + `PurchaseId`.** Save the grant and processed `PurchaseId` in the player's session-locked profile in one non-yielding write, then return `PurchaseGranted` only after saving succeeds. Never grant from `PromptProductPurchaseFinished` or client remotes.
- **Refuse at prompt time, never at receipt time.** Once `ProcessReceipt` fires, the player has paid. Keep retired product grant handlers forever and assert at startup that every configured product has a grant.
- **Cache Game Pass and Subscription status server-side.** Populate on join with retries (`UserOwnsGamePassAsync`, `GetUserSubscriptionStatusAsync`), update on purchase/status change, never cache `false` on API errors, and reapply character perks on `CharacterAdded`.
- **Never hard-code prices.** Fetch live prices on the client via `GetProductInfoAsync` so regional pricing, price optimization, and Roblox Plus discounts display accurately.
- **Disclose flattened final-outcome odds from one source of truth.** Any random system reachable by Robux directly, indirectly (Robux-buyable currency), or via paid modifiers (luck, pity) must flatten tier weights to 100%, update live with active modifiers/caps/owned uniques, use a worded `"Odds"`/`"Details"` control on every surface, and never round a non-zero chance to `0%`.
- **Fail closed on `PolicyService`.** Fetch `GetPolicyInfoForPlayerAsync` on the server with retries; if it errors, treat `ArePaidRandomItemsRestricted = true` and `IsPaidItemTradingAllowed = false`. Enforce in the server prompt/trade path, not UI only.
- **No simulated gambling or legacy Premium payouts.** Avoid stake-and-multiply mechanics even for free currency; use `HasRobloxSubscription` and `PromptRobloxSubscriptionPurchase` instead of deprecated `MembershipType`/`PromptPremiumPurchase`, and design for Creator Rewards (not retired Premium Payouts).
- **Keep a per-player purchase log.** Record `PurchaseId`, product key, `CurrencySpent`, grant contents, and timestamp for refunds, resets, and support. Never ask players for passwords or payment details.

## Workflow

1. **Inventory money and random paths.** Use `script_read` to inspect receipt handlers, pass/subscription services, shop UIs, and drop/luck modules. Map every direct, indirect, and modifier Robux path, and compare configured IDs against the Creator Dashboard list.
2. **Implement or repair server-authoritative grants and gates.** Use `multi_edit` to centralize `ProcessReceipt` (or filtered `BindReceiptHandler`), `PassService`, `SubscriptionService`, `AdService` safe-zone handling, fail-closed `PolicyService`, and `TextChatService` party/filter guards under `ServerScriptService`.
3. **Wire live price and odds disclosure UI.** Use `multi_edit` and `execute_luau` to bind client labels to `GetProductInfoAsync`, share one `Flatten.Compute` module between server rolls and client odds modals, and verify worded `"Odds"` controls on every purchase surface.
4. **Run statistical and startup checks.** Use `execute_luau` to run startup product-grant assertions and the chi-square test comparing `Flatten.Compute` against server rolls across base, boosted, capped, and pity states.
5. **Verify in Play mode.** Run `start_stop_play` and `screen_capture` to test Studio purchases, forced-restricted policy paths, `WatchingAd` safe zones, and odds pop-ups on phone layouts.

## References

- Money map, Developer Products, `ProcessReceipt`, and `BindReceiptHandler`: notes title="Roblox Monetization Compliance reference" section="Money Map Developer Products and ProcessReceipt"
- Game Passes, Experience Subscriptions, Roblox Plus, and Creator Rewards: notes title="Roblox Monetization Compliance reference" section="Game Passes Subscriptions Plus and Creator Rewards"
- Rewarded video (`AdService`), immersive ads, and reward sizing: notes title="Roblox Monetization Compliance reference" section="Rewarded Video and Immersive Ads"
- Paid random items, `Flatten`, pity/modifier disclosure, chi-square test, `PolicyService`, and Maturity Questionnaire: notes title="Roblox Monetization Compliance reference" section="Paid Random Items Odds Disclosure and PolicyService"
- 2026 age checks, `TextChatService` party channels, `TextService` filtering, and mixed-age UX: notes title="Roblox Monetization Compliance reference" section="Age Checks Chat Safety and Mixed-Age Design"
- Refund webhooks (HMAC-SHA256), Open Cloud clawbacks, debt, and idempotent support tools: notes title="Roblox Monetization Compliance reference" section="Refunds Webhooks Clawbacks and Purchase Support"
