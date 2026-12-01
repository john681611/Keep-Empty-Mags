# Verification (plan task 7)

Author: john681611. Status: in progress. Reads: [spec.md](spec.md) section 5
and section 8.

## Local (Workbench play, host)

| Test | Result | Notes |
|---|---|---|
| T1 Empty rifle magazine, R, room in inventory | Pass | Empty ends up in inventory when the reload ends. |
| T2 Same, inventory full | Not testable | Taking the new magazine frees the space the empty needs. |
| T3 Empty MG box, R | Pass | M249 and M60 boxes. The M249 reload takes about 8 s. |
| T4 Double tap R, empty magazine (combat) | Pass | Needs a Workbench restart after any input config change. |
| T4b Double tap R, part-filled magazine (combat) | Pass | Dropped at the player's feet when the reload ends. |
| T5 Rebind combat reload | Pass | Own "Keep Empty Mags" category in Settings > Controls. |
| T6 Part-filled magazine, R | Pass | Same as vanilla. |
| T7 Change weapon during a reload | **Known issue KI-1** | See below. |
| T8 AI reloads | Pass | |
| Gamepad double tap X, prone, MG combat reload | Pass | User: "Testing worked fine". |
| Combat drop notification | Pass | Empty/partial/full wording added afterwards, retest. |
| T10 Script log | Pass | No KEM errors or warnings. |
| Vanilla controls with the input override | Pass | Fire, reload and weapon swap work. |

## Multiplayer

Not yet run (peer client, dedicated server). Deferred at the user's request
until it works locally.

## Known issues

- **KI-1: switching weapon mid-reload can lose the combat drop.** The user
  double tapped R, switched away once the magazine was out, switched back, and
  reloaded with R or a double tap. The magazine was kept, as in a normal
  reload. Likely cause: the switch ends the reload early, so the watch acts at
  once (possibly before the engine has placed the magazine), and the later
  reloads start with no magazine in the weapon to watch. The user rated this
  low priority: keep it as a known issue unless it turns out to be an obvious
  error.
