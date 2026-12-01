# Agent notes: Keep Empty Mags

An Arma Reforger addon that keeps the empty magazine when the player reloads.
It is a local nested git repo (branch `main`) with no GitHub remote yet. The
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
| 3 Build prep | `docs/sdlc/plan.md` + finish this AGENTS.md | **Next. Not started.** |
| 3 Build onward | code, tests | Blocked until the user accepts `plan.md` |

Rules for the stages:
- Do not write any mod code until the user accepts `plan.md`.
- The user signs off each artifact before you commit it as accepted. Use
  `ask_user` for reviews.
- Commit after each accepted artifact. The user has not asked for a GitHub
  remote yet.

## Next step: Stage 3 (Build prep)

1. Read `docs/sdlc/intent.md` and `docs/sdlc/spec.md`.
2. Write `docs/sdlc/plan.md`: ordered tasks that start with the spike (S1 to
   S4 in spec section 5). It must say how the result of S1 picks between
   design 3.1 (intercept R) and fallback 3.4 (hold R to keep). Each task has a
   done check.
3. Finish this AGENTS.md (build and test commands, file layout, conventions).
4. Get the user to sign off `plan.md`, then commit it.

## Vanilla reference files

- Agents cannot extract the vanilla `.pak` files. Ask the user to copy vanilla
  files out of Workbench. Workbench "DUPE" saves the copy *inside this addon*
  as `<name>_DUPE.c` / `.conf`. Move it straight into `_vanilla_ref/`
  (gitignored) and delete the `.meta` file, or the duplicate classes compile
  into the mod.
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
