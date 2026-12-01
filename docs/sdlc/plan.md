# Plan: Keep Empty Mags

Author: john681611. Status: accepted. Reads: [intent.md](intent.md),
[spec.md](spec.md).

Each task ends with a **Done when** check. Tasks run in order. Task 2 is a
gate: its result picks design 3.1 (intercept R) or fallback 3.4 (hold R to
keep), and later tasks list what changes for each.

## Who does what

- **Agent:** writes scripts, configs, Python static tests and docs, runs the
  static tests, and commits after each task you sign off.
- **You:** anything that needs Workbench or the game: compiling scripts,
  overriding vanilla configs ("Override in addon"), running the Peer Tool or a
  local dedicated server, and the in-game tests. The agent gives exact steps
  for each.

## Conventions

- Prefix `KEM_` for new classes, files, constants and input actions.
- Change vanilla only with `modded class`, and call `super` / the vanilla
  default on every path the mod does not handle (spec R4, R5).
- Scripts in `Scripts/Game/`, configs in `Configs/`, static tests in `Tests/`
  (Python `unittest`, same style as the other addons in this folder).
- Vanilla copies live outside the addon (`..\..\vanilla_ref\KeepEmptyMags\`), because
  Workbench publishes the whole addon folder. No `_DUPE` file may
  remain in the addon.

## Tasks

### 1. Project skeleton and static test harness

- Create `Scripts/Game/KEM_Settings.c` holding `EXTRA_RELOAD_TIME_S = 1.0`,
  the double tap window and (fallback only) the hold time.
- Create `Tests/test_keep_empty_mags.py` with the first contract checks:
  - `addon.gproj` depends only on `58D0FB3206B6F859`.
  - No `*_DUPE*` file and no vanilla copy exists inside the addon.
  - The extra reload time is defined once, in `KEM_Settings.c`, and is not
    repeated as a literal anywhere else.
- **Done when:** `python -m unittest discover -s Tests` passes, and Workbench
  compiles the scripts with no errors (you check).

### 2. Spike: can the reload be held back? (gate)

Throwaway code on a `spike` git branch. It is never merged.

- S1: `modded class SCR_CharacterCommandHandlerComponent` overrides
  `HandleWeaponReloading`. For the local player it logs and skips
  `HandleWeaponReloadingDefault` when the magazine is empty. Everywhere else it
  calls the default.
- S2: a debug key calls `DetachCurrentMagazine()` and logs where the magazine
  ends up (inventory or ground) for an empty rifle magazine and an empty MG
  belt, standing and prone, with room in inventory and with a full inventory.
- S3: after S2, call `ReloadWeapon()` straight away and after 1 s, and log
  whether each reload starts.
- S4 (only if S1 fails): a test action on R with `InputFilterHoldOnce`
  (500 ms). Check that holding R fires it and does not fire `CharacterReload`.
- You run each check in **Workbench Peer Tool with a dedicated server and one
  client**. You report the logs and what you saw.
- Results go in `docs/sdlc/spike.md`.
- **Done when:** `spike.md` records S1 to S3 (and S4 if needed), and you pick
  **3.1** (S1 passed: no reload on client or server, no desync) or **3.4**
  (S1 failed). The `spike` branch is deleted.

### 3. Input action and keybinding

- You override two vanilla configs into the addon with "Override in addon", so
  they inherit and keep the vanilla resource ID:
  `Configs/System/chimeraInputCommon.conf` and
  `Configs/System/keyBindingMenu.conf`.
- The agent adds the new action to both:
  - 3.1: `KEM_FastReload`. Keyboard R with `InputFilterDoubleClick`, gamepad X
    with `InputFilterDoubleClick`. Added to the character weapon context next to
    `CharacterReload`.
  - 3.4: `KEM_KeepReload`. Keyboard R with `InputFilterHoldOnce` (hold time
    from `KEM_Settings`, written into the conf), gamepad X with
    `InputFilterDoubleClick`.
  - A "Keep Empty Mags" entry in the controls menu so players can rebind it.
- Contract test: the action name is the same in both configs and in the scripts.
- **Done when:** the action shows in Settings > Controls and can be rebound,
  and pressing it in game prints a temporary debug line (you check).

### 4. Keep reload logic

- 3.1: `Scripts/Game/KEM_CharacterCommandHandler.c` adds the state machine
  from spec 3.2 (IDLE, PENDING, KEEPING, FAST). It runs only for the local
  player's own character. Every other case calls
  `HandleWeaponReloadingDefault`.
- 3.4: the `KEM_KeepReload` listener runs the detach, wait, reload sequence.
  The vanilla reload is not touched.
- Both: the sequence is detach (`DetachCurrentMagazine()`), then wait for the
  rest of `EXTRA_RELOAD_TIME_S`, then `ReloadWeapon()`. It only runs when the
  current magazine is empty.
- Contract tests: the override calls the vanilla default on the fall-through
  path; the sequence checks for an empty magazine before it detaches.
- **Done when:** in single player, acceptance tests T1, T4 and T6 pass (you
  check).

### 5. Fast reload and cancel hooks

- `Scripts/Game/KEM_CharacterController.c` (`modded class
  SCR_CharacterControllerComponent`): registers the action listener for the
  local player only, and cancels a pending sequence on weapon change, death,
  unconsciousness or entering a vehicle.
- 3.1: `KEM_FastReload` within PENDING runs `ReloadWeapon()` at once (vanilla
  drop).
- **Done when:** acceptance tests T4, T5 and T7 pass in single player (you
  check).

### 6. Inventory fallback for detached magazines (only if spike S2 shows a ground drop with room in inventory)

- Spec 3.5: on the server, when an empty magazine leaves the weapon during the
  keep sequence and lands on the ground, move it into the player's inventory
  with `TryInsertItem`. If that fails, it stays on the ground.
- **Done when:** T1 and T3 pass on a dedicated server (you check). Skipped and
  marked "not needed" in this file if S2 showed inventory.

### 7. Multiplayer acceptance

- You run the full acceptance list from spec section 5 (T1 to T10) in Peer Tool
  with a dedicated server and two clients. In the 3.4 case, the roles of tap and
  hold are swapped as described in the spec.
- Results go in `docs/sdlc/verification.md`, one row per test, pass or fail,
  with notes.
- **Done when:** every test passes, or you accept any that fail as known
  issues.

### 8. Docs and wrap-up

- `README.md`: what the mod does, the default keys, how to rebind, the tuning
  constant, and known limits (quick-slot reloads still drop, other input mods
  may clash).
- If 3.4 was used, add a note to `intent.md` that the default became "drop".
- Wiki: update `reforger/api/weapon-reload.md` with the spike results
  (remove its "not yet confirmed" note).
- Update `AGENTS.md` to say the build is complete.
- **Done when:** you sign off the README. Publishing to the Workshop is a
  separate step that you ask for.

## Risks this plan tracks

| Spec risk | Where it is settled |
|---|---|
| K1 reload cannot be held back | Task 2 (S1), gate |
| K2 detach drops to the ground | Task 2 (S2), task 6 |
| K3 reload right after detach fails | Task 2 (S3), task 4 |
| K5 input config clash | Task 3, README known limits |

## Amendment after the spike

Source: [spike.md](spike.md) and spec section 8. Status: accepted.

- **Task 2:** done locally. Gate result: "vanilla reload, then pick up" (neither
  3.1 nor 3.4).
- **Task 1 follow-up:** `KEM_Settings.c` keeps `PICKUP_TIMEOUT_S = 20` and the
  feature flag `COMBAT_RELOAD_ENABLED = true`. The contract test is updated to
  match.
- **Task 2b:** done (spike.md). S6: no speed-up. S7: the part-filled drop
  works.
- **Task 2b (new):** spike S6 (reload speed) and S7 (drop a part-filled
  magazine after the reload), locally on the `spike` branch. Results go in
  `spike.md`. **Done when:** S6 has a recommendation you accept, and S7 shows
  where the magazine lands.
- **Task 3:** only `KEM_CombatReload` (double tap R, double tap X). No
  `KEM_KeepReload`.
- **Task 4 (replaced):** `modded class SCR_CharacterCommandHandlerComponent`
  remembers the weapon's magazine when the local player's reload starts, always
  calls `HandleWeaponReloadingDefault`, and runs the watch from spec 8.
  **Done when:** locally, rifle and MG box empties end up in inventory (tests
  T1 and T3) and T6 (part-filled) is unchanged.
- **Task 5:** the combat reload marks the current reload: the empty stays on the
  ground, and a part-filled magazine is dropped from inventory at the end (S7).
  Speed-up dropped (S6). Same cancel hooks (weapon change, death and so on)
  plus the 20 s limit.
- **Task 6:** dropped from the local scope. It returns only if task 7 shows the
  server rejects the client-side pick-up.
- **Task 7:** run locally first, then peer client and dedicated server, as the
  user asked.
- **Task 5b (new):** the drop notification for the combat reload (spec 8.1).
- **Task 8 addition:** before publishing, move all player-facing text to a
  string table (`#KEM_...` keys, like ACE's `#ACE_...`) and translate it into
  every game language.
- **Order change (user decision):** task 8 (wrap-up) and publishing come
  before task 7's multiplayer tests.
- **Task 8 status:** translations done (13 languages), README written,
  intent.md note added.
