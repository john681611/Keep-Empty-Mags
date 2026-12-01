# Keep Empty Mags

An Arma Reforger mod (base game only) that keeps your empty magazines when you
reload, and adds a separate reload that drops the magazine on purpose.

> Built with an AI coding agent (GitHub Copilot) for the code, research and
> translations, directed, reviewed and play-tested by john681611.

Since 1.9 you can refill rifle magazines from box magazines of a matching
calibre, so empty magazines are worth keeping. In vanilla, reloading drops them
on the floor.

## What it does

| Action | Default key | Result |
|---|---|---|
| Reload | R (gamepad: hold X) | The vanilla reload, unchanged and at the same speed. When it ends, the empty magazine is picked up into your inventory. If there is no room, it stays on the ground. Part-filled magazines go back to inventory as in vanilla. |
| Reload and drop magazine | Double tap R (gamepad: double tap X) | The vanilla reload, but the magazine is always dropped: empty, part-filled or full. A notification says what was dropped, for example "Empty STANAG 30rnd dropped". |

- Works with detachable magazines and machine gun boxes and belts.
- AI reloads are not changed.
- The empty magazine is visible on the ground for the rest of the reload
  animation, then goes into your inventory.
- Rebind "Reload and drop magazine" in Settings > Controls > Keep Empty Mags.
- Translated into all 13 game languages.

## Known issues and limits

- **Not yet tested in multiplayer** (listen server or dedicated server). The
  pick-up and drop are requested by the reloading player's own client, as the
  vanilla inventory screen does. If the server rejects them, a later version
  moves them to the server.
- **Switching weapon mid-reload** can lose the drop of a "Reload and drop
  magazine". The magazine is then kept, as on a normal reload.
- **Quick-slot and inventory-drag reloads** are unchanged: they still drop the
  empty magazine.
- There is no faster reload. A faster animation needs new animations and
  overrides of the vanilla animation graphs, which is out of scope.
- Mods that also override `chimeraInputCommon.conf`, `keyBindingMenu.conf` or
  `Notifications.conf` should still work, because this mod only adds its own
  named entries. Mods that replace the player reload in other ways may clash.

## For modders

- Settings (one place): `Scripts/Game/KEM_Settings.c`.
  - `PICKUP_TIMEOUT_S`: how long a reload is watched (MG box reloads take about 8 s).
  - `COMBAT_RELOAD_ENABLED`: turns "Reload and drop magazine" off.
- How it works: `KEM_CharacterCommandHandler.c` watches the local player's
  reload. The vanilla reload always runs unchanged (skipping
  `HandleWeaponReloadingDefault` blocks every reload). When the reload ends it
  picks up or drops the magazine that was in the weapon at the start.
- Text: edit `Language/KEM_localization.st`, then run
  `python Tools/export_string_table.py` to regenerate the per-language files.
- Checks: `python -m unittest discover -s Tests` (static contract checks).
- After changing any input config, restart Workbench. Input configs only load
  at startup.
- Design history: `docs/sdlc/` (intent, spec, plan, spike, verification).

## Licence

[Arma Public License (APL)](https://www.bohemia.net/community/licenses/arma-public-license). See `LICENSE.txt`.
