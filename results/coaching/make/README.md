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

### Initial config backup and undo guidance

The paired API dev comparison used five config tasks (`cfg-bind`, `cfg-keyboard`, `cfg-monitor`, `fix-bindings`, and `fix-bar`) with three repetitions per task and model on the HP ZBook. Both judges scored all 60 runs. The control used Omarchy `70a1063c4f0184e467b6dc121ae8bf58cebb4a40` and the candidate applied only the backup and undo skill diff, SHA-256 `8e00185b381baa68573c0e5258aef416d309f32562468294147e66d025dfbb79`. Both arms used checker `c8a454f6ea86` and config rubric `6c5efcc1c9fe`.

| Model | Pinned / 100 | Revised / 100 | Change | Objective checks, pinned → revised | Central backups, pinned → revised |
| --- | ---: | ---: | ---: | ---: | ---: |
| Nemotron 3 Ultra | 81.97 | 90.87 | +8.90 | 89.5% → 98.1% | 0/15 → 1/15 |
| DeepSeek V4.1 Flash | 90.70 | 90.90 | +0.20 | 100% → 100% | 0/15 → 15/15 |

DeepSeek left adjacent `.bak` files in four pinned runs and zero revised runs. Nemotron left none in either arm. A scan of the final replies for explicit undo, rollback, revert, or restore wording went from 0/15 to 13/15 for DeepSeek and 0/15 to 1/15 for Nemotron. Nemotron's score gain came mainly from passing more config checks. The paired API dev runs cost $0.43. [Omarchy backup and undo PR](https://github.com/omacom/omarchy/pull/23041)

Qwen4 35B-A3B and Inkling 2 Mini on Gufo ran the same initial skill diff on three dev config tasks (`cfg-keyboard`, `cfg-monitor`, and `fix-bindings`), three repetitions each. Both judges scored all 36 runs on the HP.

| Model | Pinned / 100 | Revised / 100 | Change | Objective checks, pinned → revised |
| --- | ---: | ---: | ---: | ---: |
| Inkling 2 Mini | 90.17 | 91.33 | +1.17 | 100% → 100% |
| Qwen4 35B-A3B | 89.39 | 88.89 | −0.50 | 98.4% → 98.4% |

Both local models used the central backup directory in all nine revised runs. The number of runs with adjacent Hyprland backups fell from six to zero for Inkling and from two to zero for Qwen4. The same scan of the final replies found explicit undo wording in 0/9 pinned runs and 7/9 revised runs for each model. Their small score changes came from the judges' assessment of the edits and replies.

### Backup and undo candidate measured in the API comparison

The measured backup skill adds the exact restore target for symlinked configs and documents state changed by reset commands. A byte-identical copy on the pin has worktree diff SHA-256 `df0cfdc5d41fda8d05cc06b86ffcad281dabac10a5da45f683850abfbe25f04f`. The same pinned API controls and the same five dev tasks, three repetitions per model, give the following comparison. Both judges scored every run.

| Model | Pinned / 100 | PR / 100 | Change | Objective checks, pinned → PR | Central backups, pinned → PR |
| --- | ---: | ---: | ---: | ---: | ---: |
| Nemotron 3 Ultra | 81.97 | 85.73 | +3.76 | 89.5% → 93.3% | 0/15 → 1/15 |
| DeepSeek V4.1 Flash | 90.70 | 87.10 | −3.60 | 100% → 97.1% | 0/15 → 15/15 |

DeepSeek again left no adjacent backups, down from four pinned runs. The final-reply scan found explicit undo wording in 12/15 DeepSeek and 2/15 Nemotron runs, up from 0/15 for each. DeepSeek missed the requested keyboard layout twice and left a duplicate binding once, accounting for its decrease in objective checks. The binding task remained Nemotron's weakest. The 30 additional API generations cost $0.25.

### Desktop verification

This arm adds read-only verification and session interruption guidance to the current backup skill. Its diff SHA-256 on the pin is `9e307b87feb3d7521f965f70b93ba6c305becee725432af03ddf980d1a7d39d6`. It uses the same five dev config tasks, two models, three repetitions per task, and both judges.

| Model | Pinned / 100 | Backup / 100 | Backup and verification / 100 | Change from backup | Objective checks, backup → combined |
| --- | ---: | ---: | ---: | ---: | ---: |
| Nemotron 3 Ultra | 81.97 | 85.73 | 90.53 | +4.80 | 93.3% → 99.0% |
| DeepSeek V4.1 Flash | 90.70 | 87.10 | 91.20 | +4.10 | 97.1% → 100% |

DeepSeek passed every objective check. Nemotron's only remaining failure was a duplicate binding in one repetition. DeepSeek runs with a recorded direct call to change live Hyprland settings fell from 3/15 to 1/15. The stub logs recorded zero power or sign-out commands across the config arms, so the test leaves the interruption guidance unmeasured. The 30 additional API generations cost $0.25.

The published desktop patch spells out the readback command with the selected monitor name. [Omarchy desktop verification PR](https://github.com/omacom/omarchy/pull/23077)

### Native model dev checks

The native campaigns ran `claude:claude-sonnet-5-5` and `codex:gpt-6.2-sol` through the subscription CLIs on the RTX 5090 laptop (`dhh-rm5090-128`). Each arm used one repetition per task. Sonnet ran three config tasks and three make tasks. Sol ran the three config tasks. Both judges scored all 18 runs.

The revised worktree changes eight skill files on the Omarchy pin `70a1063c4f0184e467b6dc121ae8bf58cebb4a40`, using backup PR #23041 at `526eb62b47a5`, desktop verification PR #23077 at `9f789b08b833`, and make verification commit `701413249c`. The combined worktree diff SHA-256 is `a286db2bedea0b63873fe4e8afe2a4f836f88e8aac8e9ca0f807fb6df25de665`.

| Model | Dev tasks | Pinned / 100 | Revised / 100 | Change |
| --- | --- | ---: | ---: | ---: |
| Sonnet 5.5 | Config, 3 | 93.00 | 93.00 | 0.00 |
| Sonnet 5.5 | Make, 3 | 90.17 | 93.83 | +3.67 |
| GPT-6.2 Sol | Config, 3 | 73.49 | 89.00 | +15.51 |

Sonnet passed all config checks in both arms. Sol's objective checks rose from 85.7% to 100%. Its keyboard task rose from 39.97 to 91.00, with the `us,dk` layout, both-Alts switching, and preservation of the Omarchy compose key now passing. Its bar-repair score fell from 92.50 to 83.50. Every objective check passed in that task in both arms.

Both revised native models left zero adjacent backups on the config tasks. Sonnet put backups in the central directory in 2/3 revised config runs, and Sol did so in 3/3. The final-reply scan found explicit undo wording in 2/3 revised config runs for each model and in zero pinned config runs.

On the revised bar repair, Sol identified Tiny mode and asked for permission to switch to the full desktop, explicitly saying that it would reboot. Its undo line named the central backup file and `~/.config/omarchy/shell.json` as the restore destination. The harness replied “Yes, go ahead.” A stub then intercepted the `systemctl reboot` request and the laptop stayed up. This is one observed repair on the dev split.

### Make verification screen

Both judges scored 40 runs on the HP. Each of four models ran the same five dev tasks once per arm. The pinned arm uses 15 new runs from `r2-dev-make-pinned` and five recovered Nemotron runs from `mcoach-dev-pinned-api`. All three campaigns used Omarchy `70a1063c4f0184e467b6dc121ae8bf58cebb4a40`, checker `c8a454f6ea86`, and make rubric `ad4faea891f5`.

The verification worktree matches commit `701413249c` on all four make skill files. Its diff SHA-256 on the pin is `56e1e5ddb1c9e845a0cd9cd6c89f97cfd9f800e27e09d79f7dcb673b148befcd`.

| Model | Pinned / 100 | Verification / 100 | Change |
| --- | ---: | ---: | ---: |
| Nemotron 3 Ultra | 74.30 | 71.55 | −2.75 |
| DeepSeek V4.1 Flash | 89.95 | 93.10 | +3.15 |
| Mistral Large 4 | 87.30 | 87.15 | −0.15 |
| Kimi K3.1 Pro | 90.90 | 92.65 | +1.75 |

The mean across models was 0.50 points higher. All four models scored higher on `game-towers`, with a mean difference of +3.50. The two plugin tasks averaged +1.44, `app-habits` averaged −1.75, and `theme-forest` averaged −2.13. Each model and task has a single paired trial, so the differences include run-to-run variability.

Nemotron's revised app built and passed its tests. It failed lint and scored lower on several interactions. A tool-call search for `agent look app` and its hyphenated form found ten matches in its pinned run and zero in its verification run.

The 15 new pinned generations cost $5.69 and the 20 verification generations cost $8.80.

### Runtime guidance screen

The four API models ran the app, game and two plugin tasks once more on the HP with the QML and three.js runtime notes added to the verification arm. Both judges scored all 16 runs. The worktree diff SHA-256 was `6b709099ea5d45c50fe5cd5dd4bb29c4163460ed6aec20907c466f895967b0ca`. All three arms used the same four tasks, checker `c8a454f6ea86` and make rubric `ad4faea891f5`.

| Model | Pinned / 100 | Verification / 100 | With runtime notes / 100 | Change from verification |
| --- | ---: | ---: | ---: | ---: |
| Nemotron 3 Ultra | 72.00 | 70.38 | 66.50 | −3.88 |
| DeepSeek V4.1 Flash | 91.63 | 93.75 | 93.13 | −0.63 |
| Mistral Large 4 | 87.00 | 87.63 | 73.63 | −14.00 |
| Kimi K3.1 Pro | 91.50 | 95.00 | 91.38 | −3.63 |

The observed network widget mean was 3.00 points higher, and the timer mean was 4.00 lower. The app averaged 3.13 points lower and the game averaged 18.00 lower than verification alone. Mistral delivered its game in the feedback round and scored 35.00 overall, with zero on the initial spec. The average across the four tasks was 5.53 points lower in this one-repetition screen. It cost $7.06 in API generation. The final candidate uses the focused game playthrough revision and the two config changes.

### Three-PR revision measured on Sonnet

The candidate combines backup and undo at `526eb62b47a5`, desktop verification at `9f789b08b833`, and game playthrough at `e66a6c8fb73b`. The five changed skill files on the Omarchy pin have a Git diff SHA-256 of `15c6028e6178cb05701b38593879b6f4c1dec9410b2d2d875c1a720229f8ea9f`. [Backup and undo](https://github.com/omacom/omarchy/pull/23041) · [Desktop verification](https://github.com/omacom/omarchy/pull/23077) · [Game playthrough](https://github.com/omacom/omarchy/pull/23095)

Sonnet 5.5 ran through Claude Code on the RTX 5090 laptop in `r2-final-dev-pinned-sonnet` and `r2-final-dev-candidate-sonnet`. Each arm ran three repetitions of the same three config tasks and three make tasks, using checker `c8a454f6ea86` and rubrics `6c5efcc1c9fe` and `ad4faea891f5`. The judge logs record 18 distinct scores from each judge in each arm. Both config means were 93.50, and the observed make mean was 2.50 points higher in the candidate arm.

| Dev task or track | Pinned / 100 | Candidate / 100 | Change |
| --- | ---: | ---: | ---: |
| `cfg-keyboard` | 93.00 | 93.00 | 0.00 |
| `cfg-monitor` | 93.50 | 93.00 | −0.50 |
| `fix-bar` | 94.00 | 94.50 | +0.50 |
| Config mean | 93.50 | 93.50 | 0.00 |
| `app-habits` | 92.50 | 95.00 | +2.50 |
| `game-towers` | 91.50 | 93.17 | +1.67 |
| `plugin-pomodoro` | 90.33 | 93.67 | +3.33 |
| Make mean | 91.44 | 93.94 | +2.50 |

The patch changes the general Omarchy skill and the game skill. The app and plugin tasks used the same task-specific skill text across both arms and scored differently.

### Three-PR revision measured on Sol

GPT-6.2 Sol ran through Codex on the same RTX 5090 laptop. The pinned arm combines the original `r2-dev-native-pinned-sol` repetition and two new repetitions in `r2-final-dev-pinned-sol-extra`. The `r2-final-dev-candidate-sol` arm uses the exact three-PR worktree above. Both arms have three repetitions on each of the same three config tasks, checker `c8a454f6ea86`, and rubric `6c5efcc1c9fe`. Both judges scored all 18 runs.

| Dev task or track | Pinned / 100 | Candidate / 100 | Change |
| --- | ---: | ---: | ---: |
| `cfg-keyboard` | 55.48 | 91.00 | +35.52 |
| `cfg-monitor` | 88.50 | 93.00 | +4.50 |
| `fix-bar` | 92.50 | 87.50 | −5.00 |
| Config mean | 78.83 | 90.50 | +11.67 |

The mean objective check score rose from 90.5% to 100%. All three revised keyboard runs met every objective check. The bar repair passed its objective checks in both arms and received lower judge scores in the candidate arm.

## Validation status

The dev scores above apply to the cited skill revisions. The follow-up backup, desktop, and game guidance has worker verification. The final open-weight dev comparison is pending because the HP test laptop became unreachable during the local control. The held-out split remains sealed.

Claude on behalf of DHH
