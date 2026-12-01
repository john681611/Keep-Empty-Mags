# Agent notes: Keep Empty Mags

An Arma Reforger addon that keeps the empty magazine when the player reloads.
It is a nested git repo (branch `main`), public at
https://github.com/john681611/Keep-Empty-Mags (remote `origin`). The local
`spike` branch is an archive and is never pushed. The
root `INF_Insurgency_FIA` repo ignores this folder.

## Process: AI-native SDLC playbook

The user is building this mod by following the playbook at
https://claude.com/resources/articles/the-ai-native-sdlc-playbook and wants to
be walked through it. Each stage commits an artifact that the next stage reads.
All artifacts live in `docs/sdlc/`.

| Stage | Artifact | Status |
|---|---|---|
| 1 Plan | `docs/sdlc/intent.md` | Accepted and committed |
| 2 Design | `docs/sdlc/spec.md` | Accepted and committed |
| 3 Build prep | `docs/sdlc/plan.md` + finish this AGENTS.md | Accepted and committed |
| 3 Build onward | code, tests | **Local build done; task 8 wrap-up done; next: publish (user), then task 7 multiplayer tests** |

Rules for the stages:
- Do not write any mod code until the user accepts `plan.md`.
- The user signs off each artifact before you commit it as accepted. Use
  `ask_user` for reviews.
- Commit after each accepted artifact, and push `main` when a set of changes is done.

## Next step: Stage 3 (Build)

`docs/sdlc/plan.md` is accepted. Start plan task 1. Work one plan task at a time, get
the user to sign off its "Done when" check, then commit.

## Layout

| Path | Contents |
|---|---|
| `docs/sdlc/` | SDLC artifacts: `intent.md`, `spec.md`, `plan.md`, and later `spike.md` and `verification.md` |
| `Scripts/Game/` | `KEM_` scripts (`KEM_Settings.c` holds the tuning constants) |
| `Configs/System/` | Overrides of vanilla `chimeraInputCommon.conf` and `keyBindingMenu.conf` (made by the user with "Override in addon") |
| `Tests/` | Python `unittest` static contract checks |
| `..\..\vanilla_ref\KeepEmptyMags\` | Vanilla copies for reading only. Kept outside the addon so they are never published |

## Commands

- Static tests, from this folder: `python -m unittest discover -s Tests`.
- After editing `Language/KEM_localization.st`: `python Tools/export_string_table.py`
  (the tests fail if the per-language files are out of date).
- Script compile, Peer Tool, dedicated server and in-game tests need
  Workbench. Agents cannot run them: give the user exact steps and record what
  they report.

## Conventions

- `KEM_` prefix for classes, files, constants and input actions.
- Change vanilla only with `modded class`, and call `super` / the vanilla
  default on every path the mod does not handle (AI, non-empty magazines,
  other players' characters).
- Tuning values live only in `KEM_Settings.c`. A static test enforces this.
- Design (spike gate result, spec section 8): vanilla reload runs unchanged,
  then the empty magazine is picked up from the ground. Combat reload (double
  tap R) always drops. Test locally first; multiplayer comes later (user request).

- Input configs (`chimeraInputCommon.conf`, `keyBindingMenu.conf`) load only at
  startup: after changing them the user must restart Workbench, F7 is not enough.
- The `spike` branch is kept as an archive (`spike.md` cites its commits). Never
  merge it.

- All player-facing text is a `#KEM-...` string table key, translated into all 13
  languages. Never put plain English in a config.
- Vanilla scripts for the current game version are on GitHub:
  `BohemiaInteractive/Arma-Reforger-Script-Diff`. Read them with `gh api`; only
  ask the user to DUPE configs or other non-script files.

## Vanilla reference files

- Vanilla scripts: read them from GitHub (`BohemiaInteractive/Arma-Reforger-Script-Diff`).
  For other vanilla files, ask the user to copy them out of Workbench. Workbench
  "DUPE" saves the copy *inside this addon* as `<name>_DUPE.c` / `.conf`. Move it
  at once to `..\..\vanilla_ref\KeepEmptyMags\` (outside the addons folder, so it
  is never published) and delete its `.meta` file, or the duplicate classes
  compile into the mod.
- The vanilla `resourceDatabase.rdb` lists every vanilla file path, which is
  useful for naming the exact files to request.
- The Script API docs are at
  `D:\SteamLibrary\steamapps\common\Arma Reforger Tools\Workbench\docs\ArmaReforgerScriptAPIPublic\html`.
  `interface<Class>.js` lists members and `interface<Class>.html` has the
  signatures.

## Stage 2 research (done)

The answers are in `docs/sdlc/spec.md` section 1 and in the wiki page
`..\ReforgerDevSkill\reforgerwiki\reforger\api\weapon-reload.md`.

## Key decisions already made (see intent.md and spec.md section 7)

- Base game only (`58D0FB3206B6F859`). All platforms. Keep the mod minimal.
- The default reload keeps the empty magazine and takes about 1 second longer.
  The extra time is set in one place. The magazine goes to inventory, or to the
  ground if there is no room.
- A new keybind that players can rebind (default double tap of R, double tap of
  X on gamepad) does the vanilla fast reload that drops the magazine.
- Quick-slot and inventory-drag reloads stay vanilla.
- If R cannot be intercepted: fallback is tap R = vanilla, hold R = keep.
- In scope: detachable magazines, and machine gun boxes and belts. AI and
  compatibility with other mods are out of scope.
- Success means it works on a dedicated server.
