# Intent: Keep Empty Mags

Author: john681611. Status: accepted.

## Problem

Since Arma Reforger 1.9, reloading a weapon whose magazine is empty drops that
empty magazine on the floor. The only way to keep it is to pick it up by hand
after the reload.

This matters now because 1.9 lets players refill rifle magazines from box
magazines of a matching calibre. Empty magazines have become worth keeping, and
in some situations players don't want to lose them.

## Proposed outcome

- **Default reload keeps the empty magazine.** The reload takes about 1 second
  longer. The extra time is set in one place in the mod. The empty magazine goes
  into the player's inventory. If there is no room, it is dropped on the ground,
  as vanilla does today.
- **An alternate input does the vanilla fast reload.** This is a new keybind
  that players can rebind, not a hard-coded input. Its default is a double tap
  of reload (R). It performs the standard reload and drops the empty magazine.

## Affected users and systems

- Players who reload detachable-magazine weapons (rifles, pistols, SMGs) and
  machine guns that use boxes or belts.
- The vanilla 1.9 reload flow and the reload input binding.
- Dedicated servers. The kept magazine must end up in the right place for
  everyone in multiplayer.

## Constraints

- Minimal mod. Change only what is needed in the reload.
- Base game only (`58D0FB3206B6F859`). No other mod dependencies.
- All platforms (PC, Xbox, PlayStation and headless server).

## Out of scope

Anything that is not part of the reload itself, for example refilling or
repacking magazines, inventory or arsenal behaviour, UI beyond what the
alternate input needs, and AI reload behaviour.

## Success criteria

- Works on a dedicated server: the default reload puts the empty magazine in the
  player's inventory, or on the ground if there is no room.
- The alternate input behaves exactly like the vanilla 1.9 reload.

## Decisions

- The extra reload time is about 1 second, set in one place in the mod.
- The fast reload uses a new keybind that players can rebind. Its default is a
  double tap of reload (R).
- Compatibility with other mods (ACE Magazine Repack, Inventory Stacks) is not
  a concern.

## Open questions (to answer in Design)

1. Does a double tap of R clash with an existing reload hold or double-press
   action? What is the controller default?
2. Do part-filled magazines already go back to inventory in vanilla 1.9? The
   assumption is yes, and that this mod leaves them unchanged.
3. Do machine gun boxes and belts drop as empty items in the same way, or are
   some of them deleted?
4. Which reload code paths drop the magazine (player script or engine), and can
   they be hooked without replacing the vanilla reload? How should the extra
   second be added (a delay or a longer animation)?

## Note: how the result differs (added at wrap-up)

The intent stands, but the build changed some decisions. See spec.md
section 8 and spike.md for the reasons.

- **No extra reload time.** The keep reload is as fast as vanilla, because a
  part-filled magazine already goes back to inventory at no time cost (user
  decision).
- **The alternate input became "Reload and drop magazine".** Default double tap
  R, gamepad double tap X, rebindable. It always drops the magazine (empty,
  part-filled or full) and shows a notification of what was dropped. It is
  behind an internal flag.
- **No faster reload.** Not possible without new animations and graph
  overrides (spike S6). Tabled.
- **Translated** into all 13 game languages.
- **Order:** the user chose to publish before the multiplayer tests (success
  criterion "works on a dedicated server" is still to be verified).
