# Spec: Keep Empty Mags

Author: john681611. Status: accepted. Reads: [intent.md](intent.md).

## 1. What we learned about the vanilla 1.9 reload

Sources: vanilla scripts copied from Workbench, the Script API docs that ship
with Arma Reforger Tools, the vanilla `resourceDatabase.rdb`, and in-game tests.

| # | Finding | Evidence |
|---|---|---|
| F1 | The reload runs in the engine. No vanilla script drops the magazine. | `CharacterReload` is never read in `SCR_CharacterControllerComponent.OnPrepareControls`. Reload methods are `proto external` (`CharacterControllerComponent.ReloadWeapon`, `ReloadWeaponWith`). |
| F2 | Script can intercept the player's reload. `CharacterCommandHandlerComponent.HandleWeaponReloading(ctx, dt, cmd)` is an `event`. The engine work is in `HandleWeaponReloadingDefault`. `SCR_CharacterCommandHandlerComponent` does not override it, so a `modded class` can. | `generated/Character/CharacterCommandHandlerComponent.c`. The vanilla `HandleMelee` override shows that an override replaces the default. |
| F3 | Script can see that a reload is starting: `CharacterInputContext.WeaponIsStartReloading()`, `GetWeaponReloadType()` and `SetReloadWeapon(int)`. The reload type values are not documented. | `generated/Character/CharacterInputContext.c` |
| F4 | The owner can call `CharacterControllerComponent.DetachCurrentMagazine()`. The vanilla "Detach magazine" inspection action does this from the client. | `SCR_DetachMagazineUserAction.PerformActionInternal` |
| F5 | There is a script hook after a reload: `CharacterControllerComponent.OnReloaded(owner, weapon)`. | API docs |
| F6 | Quick-slot and inventory-drag reloads do not go through the reload input. They call `ReloadWeaponWith(item)` from `SCR_CharacterInventoryStorageComponent.ReloadCurrentWeapon`. | `SCR_CharacterInventoryStorageComponent.c` |
| F7 | Part-filled magazines already go back to inventory, so the mod leaves them alone (intent question 2). | In-game test |
| F8 | Empty MG belts and boxes are dropped on the ground like rifle magazines, so the same path handles them (intent question 3). Magazines whose prefab is set to `IsDeletedWhenEmpty` are deleted and are out of scope. | In-game test, `BaseMagazineComponent.IsDeletedWhenEmpty` |
| F9 | Vanilla expects dropped empties. `SCR_GarbageSystem` gives empty magazines a quarter of the normal lifetime on the ground. | `SCR_GarbageSystem.HandleMagazine` |
| F10 | Reload input. Keyboard: `R`, `InputFilterClick`, so it fires on release of the first tap. Gamepad: `X`, `InputFilterHoldOnce` 250 ms. Nothing else uses double tap of R. Double tap is already used elsewhere (`CharacterRaiseWeapon` on double tap of Ctrl), so `InputFilterDoubleClick` is a supported pattern. | `chimeraInputCommon.conf` `Action CharacterReload` |

Consequence of F10: a double tap of R always fires the vanilla reload on the
first tap. So the keep path cannot start the moment R is pressed. It has to
wait for the double tap window (section 3.2).

## 2. Requirements

| ID | Requirement |
|---|---|
| R1 | When a player reloads with **R** and the current magazine (or MG belt or box) is **empty**, the empty magazine ends up in the player's inventory. If there is no room, it is dropped on the ground. |
| R2 | The keep reload takes about 1 s longer than vanilla. The extra time is one constant, `KEM_Settings.EXTRA_RELOAD_TIME_S`. |
| R3 | A new action, **KEM_FastReload**, does the vanilla reload and drops the empty magazine. Players can rebind it in Settings > Controls. Defaults: double tap of R on keyboard, double tap of X on gamepad. |
| R4 | Reloads where the magazine is not empty behave exactly as vanilla (no delay, no change). |
| R5 | AI reloads behave exactly as vanilla. |
| R6 | Works on a listen server, in single player and on a dedicated server. All inventory changes are made by the server. Other players see the same result. |
| R7 | Quick-slot and inventory-drag reloads stay vanilla: the empty magazine is dropped (decision D2). |

## 3. Design

### 3.1 Approach: replace the drop with "detach, then reload"

For a keep reload, the mod does not change what the engine does with the old
magazine. It never lets the engine reach the drop:

1. Stop the vanilla reload from starting (F2).
2. Ask the engine to **detach** the empty magazine (F4). This is the same
   request as the vanilla "Detach magazine" action, which puts the magazine
   into inventory, or on the ground if it does not fit. That is exactly R1.
3. After the extra time, ask the engine to **reload** (`ReloadWeapon()`). The
   weapon is now empty, so there is nothing to drop.

Both engine requests are already used from the owning client by vanilla code,
and the engine replicates them, so the server stays in charge (R6) without new
RPCs.

### 3.2 Flow

```
Player taps R, current magazine empty, player-controlled character
  -> HandleWeaponReloading (owner): WeaponIsStartReloading() is true
     -> do not call HandleWeaponReloadingDefault (vanilla reload held back)
     -> state = PENDING, start the double tap window
        |-- KEM_FastReload fires within the window (second R tap)
        |      -> state = FAST: call ReloadWeapon() (vanilla behaviour, mag dropped)
        |-- window ends with no second tap
               -> state = KEEPING: DetachCurrentMagazine()
               -> after EXTRA_RELOAD_TIME_S in total from the first tap: ReloadWeapon()
               -> state = IDLE
Any other case (magazine not empty, AI, state FAST)
  -> call HandleWeaponReloadingDefault unchanged
```

- The double tap window sits inside the extra time, so the keep reload costs
  `EXTRA_RELOAD_TIME_S` in total, not window + extra.
- A fast reload in the window starts a moment later than vanilla because of the
  window. This is the price of putting both on R. If you rebind the fast reload
  to a key of its own, it fires at once.
- Cancel: the sequence is dropped if the weapon changes, the character dies,
  goes unconscious or enters a vehicle, or a reload is already under way
  (`IsReloading()`).
- Gamepad: the vanilla reload is hold X (250 ms). A single tap of X never fires
  it, so the double tap of X goes straight to `KEM_FastReload` with no window.
  The keep path on gamepad is the vanilla hold of X, held back as above.

### 3.3 Components (planned files)

| File | Purpose |
|---|---|
| `Scripts/Game/KEM_Settings.c` | `EXTRA_RELOAD_TIME_S = 1.0` and the double tap window. The one place to tune them. |
| `Scripts/Game/KEM_CharacterCommandHandler.c` | `modded class SCR_CharacterCommandHandlerComponent`: overrides `HandleWeaponReloading` and owns the state machine above. |
| `Scripts/Game/KEM_CharacterController.c` | `modded class SCR_CharacterControllerComponent`: adds the `KEM_FastReload` action listener (owner only) and the cancel hooks (death, weapon change). |
| `Configs/System/chimeraInputCommon.conf` (inherited override) | Adds `Action KEM_FastReload` (keyboard: R double click; gamepad: X double click) and adds it to the character weapon context. |
| Keybinding settings config | Lists `KEM_FastReload` in Settings > Controls so players can rebind it. |

The state machine runs only on the owning client of a player-controlled
character (`SCR_PlayerController.GetLocalControlledEntity() == owner`). On the
server and on proxies, `HandleWeaponReloading` passes straight to the default,
so they simply run whatever reload or detach the owner requested.

### 3.4 Fallback design: hold to keep (if the spike shows the reload cannot be held back)

If the vanilla reload cannot be reliably held back or changed (K1), the mod
stops intercepting it and swaps the roles of the inputs:

| Input | Fallback behaviour |
|---|---|
| Tap R (vanilla `CharacterReload`) | Vanilla fast reload, empty magazine dropped. The mod does not touch it. |
| **Hold R** (new action `KEM_KeepReload`, `InputFilterHoldOnce`, about 500 ms) | Slower reload that keeps the magazine: `DetachCurrentMagazine()`, then `ReloadWeapon()` after `EXTRA_RELOAD_TIME_S`. |

- This works without interception because R's `InputFilterClick` only fires
  when the key is released within the click time. A long hold never starts the
  vanilla reload. Spike S4 confirms this.
- `KEM_FastReload` is not needed in the fallback, because tap R is already the
  fast reload. `KEM_KeepReload` is rebindable instead (R3 then applies to it).
- Gamepad: vanilla reload is already a 250 ms hold of X, so the keep reload uses
  double tap X there.
- The default flips from "keep" to "drop". This goes against intent ("default
  reload keeps"), so if the fallback is used, intent.md gets a note.
- It uses the same detach-then-reload sequence and the same constant, so most of
  the code is shared with 3.1.

### 3.5 Mitigation if detach does not put the magazine in inventory (K2)

If `DetachCurrentMagazine()` drops the magazine instead, the server moves it
into the player's inventory once it is detached (`TryInsertItem`, from
`OnItemRemoved` on the weapon storage). If that fails, it stays on the ground.
This applies to both 3.1 and 3.4.

## 4. Risks and unknowns

| # | Risk | Likelihood | Mitigation |
|---|---|---|---|
| K1 | Not calling `HandleWeaponReloadingDefault` on the owner may not stop the server from starting the reload, if the server reads the replicated reload input itself. | Medium | Spike S1 tests this on a dedicated server first. Fallback is 3.4 (hold R to keep). |
| K2 | `DetachCurrentMagazine()` may drop to the ground rather than to inventory in some stances or for MG belts. | Low to medium | Spike S2. Mitigation 3.5. |
| K3 | `ReloadWeapon()` called straight after a detach may fail because the detach animation is still running. | Medium | Wait for `IsReloading()` or a detach finished signal before reloading. The extra time already gives about 1 s. |
| K4 | The double tap window feels like input lag on a keep reload. | Low | It is inside the extra second the user asked for. |
| K5 | Overriding `chimeraInputCommon.conf` clashes with other mods that also override it. | Low | Compatibility with other mods is out of scope (intent). Inheriting rather than copying keeps the clash small. |
| K6 | Reload type values in `SetReloadWeapon` / `GetWeaponReloadType` are undocumented. | Low | The design does not set them. It only reads `WeaponIsStartReloading()`. |

## 5. Verification plan

**Spike (first Build task, throwaway code, no commit):**
- S1: Override `HandleWeaponReloading` to never call the default. On a local
  dedicated server with one client, check that R no longer reloads for that
  client, the server agrees, and no desync is logged.
- S2: Call `DetachCurrentMagazine()` on an empty rifle magazine and on an
  empty MG belt, standing and prone, with full and with free inventory. Note
  where the magazine goes.
- S3: Call `ReloadWeapon()` straight after a detach. Note whether it reloads.
- S4 (only if S1 fails): hold R for about 500 ms and check that vanilla
  `CharacterReload` does not fire, while an `InputFilterHoldOnce` action on R
  does.

If S1 fails, Build continues with design 3.4 and the acceptance tests swap
roles: tap R drops, hold R keeps.

**Acceptance tests (manual, Workbench Peer Tool or local dedicated server plus client):**

| Test | Expected |
|---|---|
| T1 Empty rifle magazine, R, free inventory | Empty magazine in inventory. Reload about 1 s longer than vanilla. |
| T2 Same, inventory full | Empty magazine on the ground, as vanilla. |
| T3 Empty MG belt or box, R | As T1 and T2. |
| T4 Double tap R, empty magazine | Vanilla reload, magazine dropped. |
| T5 Rebind KEM_FastReload to another key | That key does the T4 behaviour, and a double tap of R is now a keep reload. |
| T6 Part-filled magazine, R | Identical to vanilla (back to inventory, no delay). |
| T7 Change weapon or die during the window | Sequence cancels, no stuck state, no error. |
| T8 AI reloads | Identical to vanilla. |
| T9 Second client watches the first | Sees the same magazine result. |
| T10 Script log | No errors or warnings from `KEM_` code. |

No automated test harness exists for engine reload behaviour, so the tests are
manual. Each one is recorded in `docs/sdlc/verification.md` with pass or fail.

## 6. Out of scope

As in intent: refilling and repacking, arsenal and inventory UI, AI, other
mods, and magazines that vanilla deletes when empty (F8).

## 7. Decisions

- **D1 Gamepad default for KEM_FastReload: double tap X.** A single tap of X
  does not fire the vanilla reload (it needs a 250 ms hold), so there is no
  clash.
- **D2 Quick-slot and inventory-drag reloads: leave vanilla.** They drop the
  empty magazine. The mod does not touch
  `SCR_CharacterInventoryStorageComponent.ReloadCurrentWeapon`.
- **D3 Fallback if the reload cannot be intercepted: hold R to keep** (3.4),
  requested by the user at spec review.

## 8. Amendment after the spike (supersedes sections 3.1 to 3.5)

Source: [spike.md](spike.md). Status: accepted.

**Design: vanilla reload, then pick up.**

1. When the local player's reload starts (`WeaponIsStartReloading()`) with an
   empty current magazine, remember that magazine entity. The reload is not
   changed: `HandleWeaponReloadingDefault` always runs.
2. Poll every 100 ms. Once `IsReloading()` is false and that magazine is on the
   ground (it is its own root parent), call
   `TryInsertItem(mag, EStoragePurpose.PURPOSE_DEPOSIT)`. If it fails (no room),
   the magazine stays on the ground, as in vanilla.
3. Stop watching after `KEM_Settings.PICKUP_TIMEOUT_S` (20 s), or if the
   magazine is deleted or picked up by someone else.
4. **Combat reload** (`KEM_CombatReload`, default double tap R, gamepad double
   tap X). The first tap has already started the vanilla reload. The second
   tap marks that reload as "combat", and the magazine is then **always
   dropped**, empty or not:
   - Empty: the pick-up is cancelled, so it stays on the ground.
   - Part-filled: vanilla puts it back in inventory. When the reload ends, the
     mod takes that magazine out of inventory onto the ground at the player's
     feet (user decision: dropping at the end of the reload is acceptable).
   - Speed: **no speed-up** (spike S6 found no way without overriding the
     vanilla animation graphs; user decision). The combat reload plays at
     vanilla speed. Its only difference is that it always drops the magazine.
   - The combat reload sits behind an internal feature flag,
     `KEM_Settings.COMBAT_RELOAD_ENABLED` (on by default), so it can be turned
     off without other code changes.
   - If double tap R does not work well in play, other inputs are reconsidered
     (for example hold R).
5. To support the combat reload, the watch starts for **every** reload of the
   local player's weapon, not only empty ones. It remembers the magazine that
   was in the weapon at the start.

New spike items (run before task 3):

- **S6 speed:** find out whether the reload animation can be sped up from
  script or config, for example a speed variable in the character animation
  graph. Report the options and their costs. Graph edits are a last resort
  (clash risk).
- **S7 part-filled drop:** after a reload, take a specific magazine out of
  inventory onto the ground (`TryRemoveItemFromStorage`, or an equivalent
  drop) and confirm where it lands.

Changes to requirements:

- **R2 changed:** no extra reload time. The keep reload is exactly as fast as
  vanilla (user decision: a part-filled magazine already goes back to inventory
  with no time cost). `EXTRA_RELOAD_TIME_S`, `DOUBLE_TAP_WINDOW_S` and
  `KEEP_HOLD_TIME_S` are removed. `PICKUP_TIMEOUT_S` is the only tuning value.
- **R1 detail:** the empty is visible on the ground for the rest of the reload
  animation before it goes into inventory. Accepted by the user as "not ideal
  but not bad".
- **R6 (multiplayer):** deferred until it works locally. The pick-up is called
  on the owning client, as the vanilla inventory UI does. Whether the server
  accepts it is checked in the acceptance tests. If it does not, the server does
  the pick-up instead (old section 3.5).
- **R3 changed:** `KEM_FastReload` becomes `KEM_CombatReload`. It always drops
  the magazine (empty or part-filled) and plays at vanilla speed. Defaults:
  double tap R, double tap X. Players can rebind it. It is behind the internal
  flag `COMBAT_RELOAD_ENABLED`.
- Risks K1, K3, K4 and K6 no longer apply. K2 (detach drops to ground) became
  the design. K7 (no speed-up without graph edits) was confirmed by S6, and
  the speed-up was dropped.

### 8.1 Additions after local testing (user requests)

- **Drop notification:** when a combat reload drops the magazine, the local
  player sees a vanilla-style notification naming it and its state: "<magazine name> dropped (empty|partial|full)". It uses vanilla `SCR_NotificationInventoryItemName` with the
  magazine's replication ID, a `modded enum ENotification` value
  `KEM_MAGAZINE_DROPPED`, and a `Configs/Notifications/Notifications.conf`
  override (the same approach as ACE Anvil).
- **Translations before release:** every player-facing text (controls menu
  category and entry, notification) moves to a string table and is translated
  into all game languages before the mod is published.
- **Known issue KI-1** (switching weapon mid-reload can lose the combat drop):
  accepted as low priority, see [verification.md](verification.md).
