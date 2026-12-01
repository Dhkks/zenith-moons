---
name: gameplay-economies-and-progression
description: Build server-authoritative Roblox economies, currencies, XP and unlock curves, skill trees, weighted RNG drop tables, luck and pity counters, pet hatching and client-rendered pet following, rebirth and prestige loops, UTC daily reward streaks, promo code redemption, and Game Pass or Developer Product shops with idempotent ProcessReceipt handling. Use for coins, gems, shops, eggs, pets, drops, pity, rebirth, codes, daily rewards, or monetization wiring.
---

# Gameplay Economies and Progression

Design balanced, exploit-proof Roblox economies and retention loops where every transaction, roll, streak, and receipt executes synchronously on the server against one canonical profile.

## When to use

- Designing soft/premium currency faucets, sinks, minutes-of-income pricing, XP curves, or skill trees.
- Implementing weighted RNG drop tables, luck stacking, soft/hard pity, or egg hatching with client-rendered following pets.
- Building rebirth/prestige bulk math, UTC daily reward streaks, or promo code redemption systems.
- Wiring Game Passes and Developer Products (`MarketplaceService.ProcessReceipt`) with idempotent receipt storage and `PolicyService` compliance.

## Rules

- **Check, deduct, and record with zero yields.** Validate `n == n and n >= 0 and n < math.huge` (keep exact integers `< 2^53`), check balances/caps, mutate profile state, and mark claims/receipts in one synchronous block before any save or remote call.
- **Never trust client clocks, odds tables, or prices.** Compute daily/weekly keys from server `os.time()` in UTC, drive UI odds from the exact server roll table, fetch live Robux prices with `GetProductInfoAsync`, and gate paid random items and paid trading via `PolicyService:GetPolicyInfoForPlayerAsync` (fail closed on error).
- **Keep one global `ProcessReceipt` and store receipts in the profile.** Record `PurchaseId` and apply the grant in the same saved document, save before returning `PurchaseGranted`, and force paid grants past full inventory caps. Never grant inside `PromptProductPurchaseFinished`.
- **Save durable canonical state, not derived numbers.** Save total XP (not level), recompute skill tree bonuses from owned node sets, keep code lists in `ServerStorage`, and truncate (never round up) displayed currency strings.
- **Render following pets on the client.** Replicate equipped pet IDs via compact attributes and animate pooled anchored models locally in one `RunService.PreRender` loop with distance culling.

## Workflow

1. **Inspect existing economy and persistence modules.** Use `search_game_tree`, `script_grep`, and `script_read` to locate `PlayerData`, existing `ProcessReceipt` assignments, and shared config tables.
2. **Author shared math and server catalogs.** Use `multi_edit` to define pure math/odds/streak modules in `ReplicatedStorage` and keep secret code lists or server asset templates in `ServerStorage`.
3. **Implement synchronous server services and client UI.** Wire rate-limited remotes, `AnalyticsService:LogEconomyEvent`, idempotent `ProcessReceipt`, and client-side pet/shop/countdown displays with `multi_edit`.
4. **Verify transactions, edge cases, and policy gates.** Use `start_stop_play` and `execute_luau` to test bulk rebirth bounds, UTC rollover offsets, failed-save receipt redelivery, restricted-policy players, and remote fuzzing; inspect `get_console_output`.

## References

- Currencies, faucets/sinks, analytics, XP curves, skill trees, and upgrade loops: notes title="Gameplay Economies and Progression reference" section="Currencies Faucets Sinks and Progression Curves"
- Weighted RNG, luck stacking, pity protection, PolicyService, and pet hatching/following: notes title="Gameplay Economies and Progression reference" section="RNG Drop Tables Luck Pity and Pet Hatching"
- Rebirth/prestige closed-form math, truncating formatters, and UTC daily reward streaks: notes title="Gameplay Economies and Progression reference" section="Rebirth Prestige and Retention Loops"
- Promo code normalization, anti-bruteforce lockouts, live codes, and global limits: notes title="Gameplay Economies and Progression reference" section="Promo Codes Redemption Systems"
- Game Pass caching, idempotent ProcessReceipt, regional pricing, and multiplier rules: notes title="Gameplay Economies and Progression reference" section="Shops Game Passes and ProcessReceipt"
- Live-Ops Monetization Rewarded Ads and Progression Ceilings: notes title="Gameplay Economies and Progression reference" section="Live-Ops Monetization Rewarded Ads and Progression Ceilings"
