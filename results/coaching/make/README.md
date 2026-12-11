# Omarchy skill coaching

The skill edits target failures seen on the dev split. The comparison uses the same pinned Omarchy runtime, task definitions, checkers, weights, and judge pair in both arms. The worktree arm freezes the skill changes on top of Omarchy `70a1063c4f0184e467b6dc121ae8bf58cebb4a40`. Its commit and Git diff SHA-256 distinguish it from the pinned leaderboard.

## Dev evidence

The December 11 campaign records contained 686 dev runs across 24 agent IDs when reviewed. 529 had scores from both judges, covering 21 agent IDs. The review filtered by the IDs in `harness/tasks.json` before reading checker evidence or judge notes.

| Priority | Intervention | Affected scored runs | Agent IDs | Mean loss in points | Points × agent IDs |
| ---: | --- | ---: | ---: | ---: | ---: |
| 1 | Verify plugin controls, updates, and rendering | 55 | 21 | 10.55 | 221.58 |
| 2 | Inspect wallpaper sets, palette readability, and the applied revision | 64 | 21 | 9.87 | 207.17 |
| 3 | Exercise app interactions, test persistence, and verify the installed build | 55 | 20 | 9.40 | 188.00 |
| 4 | Store config backups centrally and give exact undo instructions | 262 | 19 | 9.67 | 183.76 |
| 5 | Play through a game, trigger its mechanics, and restart | 45 | 20 | 8.82 | 176.42 |
| 6 | Verify config behavior, especially when combining settings | 23 | 12 | 12.18 | 146.17 |
| 7 | Prefer read-only config checks and disclose session interruptions | 26 | 9 | 10.84 | 97.54 |
| 8 | Verify plugin strings and number formatting in another locale | 59 | 21 | 3.01 | 63.25 |

For make runs, the estimates sum points lost on relevant items under the existing stage weights, average over each affected agent's applicable scored runs, then average across the affected agents. Config check estimates use the weight of failed checks. Config note estimates use the full judge deduction on affected runs because config judges give a single score. These are ceilings for prioritization. The categories overlap and should not be added.

- Nemotron lost plugin updates through a Canvas without repaint signals and a process output handler that expected signal arguments. Inkling shipped a data sampler with a timer that never started. Luna tried to call a C++ URL method from QML. Loading the widget successfully did not expose these defects.
- Some apps built with the scaffold's tests while their requested actions still failed. The judges found repeated rows wired to the first row, a drag that moved the display but never saved the order, and a save that failed on a fresh profile because its data directory was absent.
- Several games rendered a title or a static scene while starting, scoring, or the first placement threw an exception. Playing across the first state transitions would have found these failures.
- Theme previews use the first wallpaper. The rest of a set can still contain unrelated subjects, watermarks, unreadable terminal hues, or a low-contrast color. Some feedback revisions never reached the desktop.
- GPT-6.2 Sol passed the config checkers on most dev runs. Both judges repeatedly flagged adjacent config backups, missing undo, and live Hyprland mutations during verification. In two of three repetitions a script passed the same toggle argument to two commands with different meanings. A Tiny mode command caused a reboot in the original campaign.

## Measurements

The first targeted worktree smoke run passed all objective checks. It also showed that a model reading a fixed number of lines could miss the backup and undo guidance, which now appears near the start of the config skill. That smoke run is excluded from the before/after comparison.

Spark 1's Codex sign-in returned an expired-token error. The affected Luna and Sol attempts are excluded because they did not produce model output. December campaign scores remain evidence for diagnosing those models, with their original source and machine provenance.
