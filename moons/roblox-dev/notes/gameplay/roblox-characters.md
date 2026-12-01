---
title: Roblox Characters reference
---

<!-- tldr:start -->
Respawn-safe Roblox character architecture: generation-guarded CharacterAdded/CharacterRemoving cleanup scopes, Animator track and KeyframeMarker ownership (replacing deprecated Humanoid:LoadAnimation), R6/R15/custom rig contracts, Input Action System priority overrides, tool ancestry handling, and a lifecycle stress matrix.
<!-- tldr:end -->

## Respawn-Safe Character Lifecycle

Never cache `Character`, `Humanoid`, or `HumanoidRootPart` across spawns without invalidating them. Guard before teardown so a deferred callback for an old character cannot tear down a newer one, and re-check the generation counter after every yielding call (`WaitForChild`):

```lua
--!strict
local Players = game:GetService("Players")
local localPlayer = Players.LocalPlayer

local generation = 0
local activeCharacter: Model? = nil
local cleanupFns: { () -> () } = {}

local function teardownCharacter()
	generation += 1
	activeCharacter = nil
	for _, fn in cleanupFns do
		fn()
	end
	table.clear(cleanupFns)
end

local function bindCharacter(character: Model)
	-- Reject stale deferred calls BEFORE tearing down the active spawn
	if localPlayer.Character ~= character then return end
	teardownCharacter()
	activeCharacter = character
	local myGen = generation

	local humanoid = character:WaitForChild("Humanoid", 10)
	local root = character:WaitForChild("HumanoidRootPart", 10)
	if not (humanoid and humanoid:IsA("Humanoid") and root and root:IsA("BasePart")) then
		return
	end
	-- Re-verify after yields: player may have respawned while waiting
	if generation ~= myGen or localPlayer.Character ~= character then return end

	local diedConn = humanoid.Died:Connect(function()
		if generation ~= myGen then return end
		-- handle gameplay death UI/state (teardown still happens on CharacterRemoving)
	end)
	table.insert(cleanupFns, function()
		diedConn:Disconnect()
	end)
end

localPlayer.CharacterRemoving:Connect(function(character: Model)
	if activeCharacter == character then
		teardownCharacter()
	end
end)
localPlayer.CharacterAdded:Connect(bindCharacter)
if localPlayer.Character then
	task.defer(bindCharacter, localPlayer.Character)
end
```

On the **server**, run the same pattern per `Player` inside `Players.PlayerAdded`, iterate `Players:GetPlayers()` for players already joined before the script booted, and clear the player's entire scope on `Players.PlayerRemoving`.

## Rigs Animation Checks and Stress Matrix

### Animator Tracks and KeyframeMarkers

Always load animations via the rig's `Animator` (under `Humanoid` for avatars, or under `AnimationController` for non-Humanoid NPCs/props)—never use deprecated `Humanoid:LoadAnimation()`. Store every track and marker connection in the character cleanup scope:

```lua
--!strict
local function playActionAnim(animator: Animator, animId: string, scopeClean: { () -> () }): AnimationTrack
	local anim = Instance.new("Animation")
	anim.AnimationId = animId
	local track = animator:LoadAnimation(anim)

	local markerConn = track:GetMarkerReachedSignal("HitWindow"):Connect(function(param: string)
		-- Trigger local VFX/SFX only; server independently validates combat hits
	end)

	track:Play(0.1)
	table.insert(scopeClean, function()
		markerConn:Disconnect()
		if track.IsPlaying then track:Stop(0.1) end
		track:Destroy()
		anim:Destroy()
	end)
	return track
end
```

**Animation verification points:**
- Confirm animation asset ownership/permissions match the experience (or group).
- Check `Priority` (`Core`, `Idle`, `Movement`, `Action`..`Action4`), `Looped`, blend-in/out times, and clean stop on state exit.
- For server-controlled NPCs, load and play on the authoritative side chosen by the project and verify replication to all clients.

### Rigs, Movement, Tools, and Appearance

- **R6 / R15 / Custom rigs:** Avoid hardcoding R15 limb names (`RightHand`, `UpperTorso`) when R6 or custom `StarterCharacter` models are supported. Anchor attachments/VFX by `Attachment` names, tags, or a tiny rig adapter branching on `Humanoid.RigType`. For custom rigs, document the `PrimaryPart` contract, collision groups, mass, camera subject, and manual loading when `CharacterAutoLoads = false`.
- **Movement ownership:** Use `Humanoid:Move()` for standard locomotion. To rebind default movement/jump or add sprint/crouch, prefer the edit-time Input Action System (`InputContext`/`InputAction`/`InputBinding`) with `Workspace.PlayerScriptsUseInputActionSystem` enabled, giving your `InputContext` higher `Priority` and `Sink` than default `PlayerScripts` contexts. Apply `BasePart:ApplyImpulse()`, `AssemblyLinearVelocity`, or `LinearVelocity`/`AlignPosition` only for explicit physics abilities (dashes, knockback), and never let two controllers fight over the same body.
- **Tools and appearance:** Tools move between `player.Backpack` and `character` on equip/unequip—listen to `Equipped`, `Unequipped`, and `AncestryChanged` instead of assuming a static parent. Edit avatar appearance through `Humanoid:ApplyDescription()` using an up-to-date `HumanoidDescription`.

### Lifecycle Stress Matrix

Test every character feature against:
1. Initial spawn + ordinary death + `Reset Character` menu action.
2. Rapid repeated respawn + respawn occurring mid-`WaitForChild` setup.
3. Character replacement without death + player leaving during setup.
4. Tool equipped while dying + two players dying simultaneously.
5. Every supported rig (`R6`, `R15`, custom `StarterCharacter`).

Confirm zero duplicate callbacks, zero lingering `AnimationTrack`s, valid `Camera.CameraSubject`, no stale tagged parts, and preserved player-scope data.

## Character Teleport Speed Stack Collisions and Respawn

### Detection, Safe Teleportation, and Speed Modifier Stacks

- **Accessory-safe `playerFromPart(part)`:** Walk upward via `part:FindFirstAncestorOfClass("Model")` in a loop until `model:FindFirstChildOfClass("Humanoid")` is found (handles `Accessory` handle parts nested inside sub-models), then resolve `Players:GetPlayerFromCharacter(model), humanoid`.
- **Server `teleportCharacter(char, targetCF)`:** Unseat first (`humanoid.Sit = false` and clear seat weld), zero `root.AssemblyLinearVelocity` and `AssemblyAngularVelocity`, call `char:PivotTo(targetCF + Vector3.new(0, 3, 0))`, and grant a brief movement anti-cheat exemption (`1.5 s`).
- **Non-clobbering `WalkSpeed` stack (`setModifier`):** Never let two systems overwrite `Humanoid.WalkSpeed` directly. Store `{ [Humanoid]: { [string]: number } }`, recompute `BASE_SPEED * product` whenever a named modifier is added or cleared (`nil`), and clean up on `humanoid.Destroying` (full production order: base -> additive -> multiplicative -> clamp; still validate movement server-side because client `WalkSpeed` edits do not replicate).

### Manual Respawn, Kill Credit, Modern Collision Groups, and Dressing

- **Manual respawn:** Set `Players.CharacterAutoLoads = false`, connect `humanoid.Died:Once`, wait via `task.delay(5, spawnPlayer, player)`, and re-check `if player.Parent ~= Players then return end` before calling `player:LoadCharacterAsync()`.
- **Once-only death & kill credit (`watchDeath`):** Guard `humanoid.Died` with a local `fired` boolean (guards manual `ChangeState(Dead)` triggers); track `{ attacker, at }` on every server damage call and award kill credit once inside `Died` (set `humanoid.BreakJointsOnDeath = false` for ragdolls).
- **Disable player-player collisions (modern Sept 2026 `workspace` API; `PhysicsService` registration methods deprecated; `32`-group cap):**

```lua
--!strict
if not workspace:IsCollisionGroupRegistered("Players") then
	workspace:RegisterCollisionGroup("Players")
end
workspace:CollisionGroupSetCollidable("Players", "Players", false)
-- Set part.CollisionGroup = "Players" on character BasePart descendants + DescendantAdded
```

- **Disable Reset button (client-only, not security):** Retry `pcall(StarterGui.SetCore, StarterGui, "ResetButtonCallback", false)` up to `10` times with `task.wait(0.5)` because `CoreScripts` register `ResetButtonCallback` asynchronously on join.
- **Dress NPC/character as user (`dressAsUser`):** Server-side `pcall(Players.GetHumanoidDescriptionFromUserIdAsync, Players, userId)` followed by `pcall(humanoid.ApplyDescriptionAsync, humanoid, desc)` (stagger calls when dressing many NPCs).

## Avatar Description Cache and Load Ordering

- **`ApplyDescriptionAsync` yield race & cache diff:** `Humanoid:ApplyDescriptionAsync` (replaces deprecated `ApplyDescription`) yields while fetching meshes and textures—wrap in `pcall` and re-check that the character and `Humanoid` are still alive afterward. **Cache gotcha:** `ApplyDescriptionAsync` diffs against Roblox's internal cached description; if another script directly modified body parts, accessories, or scales on the character, call **`Humanoid:ApplyDescriptionResetAsync`** instead so stale direct edits are cleared.
- **`CharacterAdded` vs `CharacterAppearanceLoaded`:**
  - `Player.CharacterAdded` fires **before** avatar appearance loads—edits made immediately can be overwritten when appearance arrives. Always connect `CharacterAdded` **and** handle an already-present `player.Character` (never connect after a yield without checking existing). Position characters explicitly on `CharacterAdded` rather than relying on random `SpawnLocation` picks.
  - **`Player.CharacterAppearanceLoaded` fires on the server only.** Apply `HumanoidDescription` overrides, swap default `Animate` IDs, and measure/cache scaled avatar hitboxes/bounds after `CharacterAppearanceLoaded` (re-measuring whenever the description changes).
- **`CreateHumanoidModelFromDescriptionAsync` in Edit mode:** Calling `Players:CreateHumanoidModelFromDescriptionAsync(desc, Enum.HumanoidRigType.R15)` in Studio Edit mode (e.g., tooling or preview harnesses) can return a rig **without `Motor6D` joints**—construct test/preview rigs from rig attachments or inspect joint types before animating.

## HumanoidDescription R15 R6 and Rig Compatibility

### `HumanoidDescription` Outfits and Emotes

`HumanoidDescription` declaratively specifies body part IDs, skin colors, proportions, accessories, classic clothing, default animations, and emotes.
- **Clone from live state:** Always start edits from `humanoid:GetAppliedDescription()`, never from a blank `Instance.new("HumanoidDescription")` (blank descriptions wipe existing scales, colors, and defaults).
- **Build server-side from IDs:** Never pass a `HumanoidDescription` instance over a `RemoteEvent`. Send plain asset IDs from the client, validate them against an allowlist (`MarketplaceService:GetProductInfoAsync`) on the server, and construct/apply via `Humanoid:ApplyDescriptionAsync` server-side.
- **Custom emotes and clip overrides:** Register custom emotes via `desc:SetEmotes(emoteTable)` (mapping emote names to arrays of asset IDs) and equip them to the wheel with `desc:SetEquippedEmotes(nameList)`. Override individual locomotion clips via `HumanoidDescription` animation IDs or the `StringValue`/`Animation` children read by `Animate`.

### R15 vs R6 Rig Constraints

- **R15 (15 blocky parts):** Short-legged proportions mean real-world human running knee angles drive the shin into the pelvis—author poses against an **R15 proxy** aligned on its actual pivots. Pick one route explicitly before modeling: **A** (standard avatar body), **B** (R15-compatible custom rig), or **C** (fully custom rig). Never rename R15 bones (the importer fails to build a `Humanoid` and catalog animations stop playing). For non-R15 `StarterCharacter`s, ship your own `Animate` script in `StarterCharacterScripts`.
- **R6 (rigid single-part limbs):** R6 has no elbows, knees, wrists, or ankles; each part is weighted 100% to one bone. Never assume R15 joint axes on R6 or imported custom rigs, and inspect imported R6 models for missing `Motor6D` joints (especially shoulders).
- **Dual joint lookup (`AnimationConstraint` + `Motor6D`):** Code that searches exclusively for `IsA("Motor6D")` works on R6/legacy rigs but fails silently on modern physics-simulated avatars—always accept both `Motor6D` and `AnimationConstraint`.

### Layered Clothing

Layered clothing wraps 3D garments over any body and stacks multiple layers using standard R15 attachment names plus deformation cages (`Bone`-skinned meshes).
- **Test bulky layers:** Puffy jackets and dresses clip far more than a bare block dummy predicts—test every emote and combat pose across multiple body packages wearing bulky layered clothing.
- **Extreme proportions:** Layered clothing stretches to fit, so extreme avatar proportions can expose thin/stretched regions around armpits, crotch, and collars.

### `LocalTransparencyModifier`

`LocalTransparencyModifier` (on `BasePart`, `Beam`, `Decal`, `Explosion`, etc.) is strictly per-client and does not replicate, making it ideal for local hiding without fighting server/other scripts writing `.Transparency`:
- Hide equipped weapons during draw/flourish swaps, hide other players in photo mode (restoring on exit), or run local death/dissolve fades for nearby dying characters (e.g., within `260` studs) driven by a server death attribute.
- **Avoid writer collisions:** Multiple local systems writing `LocalTransparencyModifier` on the same character (first-person body hiding, camera obstruction fades, ghost/stealth effects) overwrite each other—route them through one local visibility coordinator.

## SetStateEnabled WalkSpeed and Tool Inventory Authority

### `Humanoid:SetStateEnabled`

- `Humanoid:SetStateEnabled(state, enabled)` **does not replicate**—changes stay strictly on the machine that called them.
- For player characters (whose `Humanoid` is simulated on the owning client), call `SetStateEnabled` on the **client**, never the server.
- For server-owned NPCs, disable unneeded states (such as `Enum.HumanoidStateType.Climbing` when NPCs never climb) on the server to cut unnecessary physics state checks.

### `Humanoid.WalkSpeed` Authority and Modifier Ownership

- `WalkSpeed` (and `Humanoid.Health`) can be modified locally by a client; never treat client-side values as server truth—validate movement speed and combat outcomes server-side against server state.
- **Single modifier owner:** Never let status effects, buffs, or abilities write `Humanoid.WalkSpeed` or `Humanoid.Health` directly (they overwrite each other when effects overlap or expire). Store active modifiers in one server table and have one owner recompute the effective `WalkSpeed`.
- **Stuck-player watchdog gotcha:** Compare observed movement against the character's **expected** effective speed rather than a hardcoded constant, or heavy slow debuffs will falsely trigger the stuck watchdog and "fix" the slow. Ensure the watchdog accounts for anchored root, `WalkSpeed`, `PlatformStand`, disabled controls, and stale ability locks.
- **Zero foot-slide rule:** Match each locomotion animation clip's authored ground speed metadata to the `WalkSpeed` at which it plays.

### `Tool` Architecture and Edit-Mode Reloading

- **Data inventory, not Backpack storage:** Keep the player's real inventory in their server profile data table, and instantiate a `Tool` **only** for the currently equipped/held item.
- **Zero scripts inside `Tool`s:** Put no `Script` or `LocalScript` inside `Tool` instances—cloning scripted tools duplicates code per player, causes fixes to miss copies, and drifts validation logic. Instead, match `Tool.Name` to a shared config key (e.g., `CombatConfig.Weapons[tool.Name]`) handled by central client/server controllers.
- **Studio Edit-mode `require` cache:** Studio's Edit environment caches `require()` results for tool/pipeline modules—when developing batch or authoring tools in Edit mode, clone the `ModuleScript` and `require(clone)` (then destroy the clone) so edits take effect immediately.

## Humanoid States Unstuck Guards and Class Rigs

### Humanoid Defaults, States and Scaling Tiers

- **Defaults:** `WalkSpeed = 16`, `JumpPower = 50` (`UseJumpPower = true`, `0–1000`), `JumpHeight = 7.2`, `MaxSlopeAngle = 89`, R15 height `= 0.5 * RootPart.Size.Y + HipHeight`, `RespawnTime = 5 s`, `SpawnLocation.Duration = 10 s` ForceField, `BreakJointsOnDeath = true`, `RequiresNeck = true`, default `Health` script regens `1%/s` (replace in `StarterCharacterScripts` for custom regen). Use **`player:LoadCharacterAsync()`** (replaces deprecated `Player:LoadCharacter()`).
- **Critical Humanoid gotchas:**
  - `Players:CreateHumanoidModelFromDescriptionAsync` may create `AnimationConstraint` joints with no `Motor6D`—handle both.
  - `Humanoid:MoveTo` times out after **`8 s`** (arrival `~1 stud`)—re-issue on `MoveToFinished(false)` or break into shorter waypoints.
  - `Humanoid:SetStateEnabled` **does not replicate**—disable `FallingDown`/`Ragdoll` on the owning client. `ChangeState` only runs on the owning machine.
  - **Wall-jump exploit fix:** `FloorMaterial ~= Enum.Material.Air` fires on steep walls. Verify grounded state with `5` downward rays requiring at least one hit with `Normal.Y >= 0.55`, and disable native `Jumping` while on steep surfaces.
  - Always handle both existing `player.Character` and `CharacterAdded` (first spawn can complete before Studio listeners attach), and clean up per-character tables on `AncestryChanged`/`Destroying`.
  - Health writes are server-only through one damage function (`TakeDamage` respects `ForceField`; direct `Health =` bypasses it).
- **Production unstuck & fall guards:**
  - *Client unstuck (`PostSimulation`):* `GetPartBoundsInBox` on a `0.45 x 0.7 x 0.45` core of `HumanoidRootPart` against anchored solid non-character/tool parts + `Terrain:ReadVoxels` occupancy `> 0.85`; after `2` stuck frames, revert to `lastClear` and zero velocity (skip if `Anchored` or `CutsceneLock`).
  - *Server fall guard:* Sample grounded position every `0.25 s`; enforce per-area drop rules (avoid a global drop threshold that breaks intended drops); horizontal jump `> 400 studs` triggers teleport reset.
- **NPC count tiers:** Dozens = server-owned `Humanoid` (`SetNetworkOwner(nil)`); dozens to hundreds = `AnimationController` + `Animator` + `AlignPosition`; hundreds+ = anchored server CFrame + client interpolation.

### Character Select and Class Systems with Different Rigs

Define classes in a shared `ClassDef` table (`rig: "Avatar" | "Custom"`, `customRig`, `outfit`, `stats`, `abilities`, `animationSet`, `footstepSet`, `unlock`). Replicate active class via server `Class` attributes on both `player` and `character`.

**Three ways to apply class appearance (server):**
1. **Outfit over player avatar:** Wait for `CharacterAppearanceLoaded`, then `pcall(humanoid.ApplyDescriptionAsync, humanoid, desc)` (yields).
2. **Full avatar replacement:** `player:LoadCharacterWithHumanoidDescriptionAsync(desc)`.
3. **Custom rig swap:** Set `Players.CharacterAutoLoads = false`, clone template from `ServerStorage.Rigs`, ensure `PrimaryPart = root`, **copy missing `StarterCharacterScripts` manually** (Roblox does not always auto-copy on manual swap), `rig:PivotTo(spawnCf)`, assign `player.Character = rig`, `rig.Parent = workspace`, then destroy the old rig.

- **Rig template checklist:** Must include `Humanoid`, `HumanoidRootPart`, intact joints, `Animator`, skeleton-matched `Animate` script, and all parts **unanchored** (so the player receives network ownership). Custom cameras must rebind on `CharacterAdded`. Normalize competitive hitboxes across rig sizes.
- **Security & persistence:** Validate unlocks on the server (cache `UserOwnsGamePassAsync`), team caps, and cooldowns; allow swaps only at spawn or between rounds (prevents mid-fight heal-swap exploits). Save `lastClass` and per-class progress (`classes[id]`) with fallback validation on load.
