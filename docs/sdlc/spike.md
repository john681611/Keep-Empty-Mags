# Spike results (plan task 2)

Author: john681611. Status: done, local only. Code: local `spike` branch, not published (commits
`571e55e` to `592354b`). Tested in Workbench play mode on the host (local
player). The peer client and dedicated server were deferred at the user's
request: get it working locally first.

## What was tried

| Version | Approach | Result |
|---|---|---|
| v1 | Hold back R (skip `HandleWeaponReloadingDefault`), detach, reload 1 s later | Held back, but the request never cleared. Skipping the default every frame also blocked our own detach and reload, so nothing happened. |
| v2 | As v1, but clear the request once with `SetReloadWeapon(0)` | Hold-back works. The detach (type 6) drops the magazine **on the ground**. `ReloadWeapon()` 1 s later is refused because the detach animation is still running. |
| v3 | Hold back, `TryMoveItemToStorage` the magazine from the weapon into inventory, reload when ready | The engine turns the move into a detach (type 6) and drops the magazine. Its pick-up then grabs any empty magazine already on the ground, not the new one. |
| v4 | Hold back, detach, pick that exact magazine up from the ground, reload | The pick-up works, but when the detach animation ends the engine drops the magazine **again**. A split reload is also clearly slower than vanilla. |
| **v5** | **Vanilla reload unchanged. When it finishes, pick that exact empty magazine up from the ground.** | **Works.** Rifle 3/3 (reload 3.9 s), M249 box (reload 8.1 s), M60 box. Same speed and animation as vanilla. |

## Findings

- `SetReloadWeapon(0)` clears a reload request. Not calling
  `HandleWeaponReloadingDefault` while a request is open blocks every reload
  and detach request, including our own.
- Reload types seen in `GetWeaponReloadType()`: 3 = reload into an empty
  weapon, 4 and 5 = reload that swaps out the current magazine (5 for R),
  6 = detach.
- `DetachCurrentMagazine()` and a move out of the weapon storage both run the
  detach animation and leave the magazine on the ground. The engine controls the
  magazine until that animation ends.
- In the vanilla reload, the old magazine leaves the weapon about 0.7 s in and
  lies on the ground until the reload ends (`IsReloading()` false). A
  `TryInsertItem(mag, PURPOSE_DEPOSIT)` after that sticks.
- MG box reloads are long (about 8 s for the M249), so any watch needs a
  generous limit (20 s).
- "No room" almost never happens: the new magazine leaves inventory and frees
  the space the empty one needs.

## Gate decision

Neither spec design 3.1 (hold back R) nor fallback 3.4 (hold R) is needed. The
user chose **"vanilla reload, then pick up"** (spec amendment, section 8).
Multiplayer and dedicated server checks move to the acceptance stage.

## Task 2b: S6 and S7

| Spike | Result |
|---|---|
| S6 reload speed | **Not feasible without a heavy override.** `player_main.agr` has no reload speed or play-rate variable. The reload runs through the `CMD_Weapon_Reload` command, with animations chosen per weapon type (`player_main_*.asi`). Speeding it up means overriding the vanilla player graph, and likely each weapon's graph too. That breaks with game updates and clashes with other mods. **User decision: no speed-up for now.** |
| S7 part-filled drop | **Works.** After the vanilla reload ends, the part-filled magazine is back in inventory. `SCR_InventoryStorageManagerComponent.TryRemoveItemFromInventory(mag)` drops it on the ground at the player's feet. Seen twice (18/30, 17/30), with the reload ending at about 3.1 s. |
