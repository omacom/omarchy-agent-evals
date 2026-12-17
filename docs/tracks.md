# Tracks and scoring

A benchmark for which coding agent and which local model to recommend for which machine: how well each does what Omarchy asks of it — making a theme, a shell plugin, an app or a game through `omarchy agent make`, and changing a user's Omarchy config — scored out of 100 on a scale that means the same thing from one campaign to the next, so a new model is measured against every model already scored without running those again. It also scores how well a model does as the brain behind Omarchy's voice assistant ([voice track](../voice/README.md)).

It has two stages. The **quality gate** (`quality/`) is cheap: a few hundred plain requests that tell whether a model is served correctly and is any good at all. The **make track** (`harness/`) has each agent do 30 tasks in a sandbox that looks like a fresh Omarchy desktop. Measurements and two blind judges score each run. The repetition counts are in `harness/roster.json`.

The December 2026 results are in the [leaderboard](../results/leaderboard.md) and [campaign report](../results/make-2026-12.md).

The [computer-use track](../computer/README.md) compares `omarchy computer` API variants on a live Omarchy desktop, with deterministic checks for app outcomes.

## Comparison leaderboard

The six headline categories are Config, Voice, Computer + Browser Use, Game, Plugin and App. Headline Voice uses English. Danish Voice, smoke locales and Theme have their own columns. Overall quality takes the equal-weight mean across all six categories. The adjacent adjusted overall uses the same weights and each category's quality × 0.75 + speed × 0.25. The leaderboard shows how many categories each row has scored and leaves overall blank for incomplete rows. Subscription Voice runs the read-only case subset available to those CLIs and records that scope.

The leaderboard groups cloud results by model and route and local results by recipe and serving hardware class. Cloud make and config combine comparable repetitions across workers. Local make and config select one serving machine for each category. Explicit roster aliases account for historical model IDs. When a legacy English Voice recording identifies the same local recipe and serving host but lacks the runtime image digest, the row shows that gap next to its historical score.

Speed uses fixed linear scales from harness/pins.json. The fast and slow ends are 30 seconds and 5 minutes for config, and 3 and 30 minutes for make. Both use each run’s recorded duration. Voice averages the first-clause and whole-turn scales, from 1 to 6 seconds and 2 to 12 seconds respectively. The desktop and browser budgets give a fact lookup less time than a multi-step GUI task.

## The score

Every number is points out of 100 built from absolute checklists, never from a ranking, so adding a model doesn't move anyone else's score. The weights are in `harness/pins.json`:

- **A make run** (16 tasks: four briefs each for theme, plugin, app and game) is held to its checklist (`harness/tasks.json` and `harness/heldout/tasks.json`). Some items are measured (`probe`, `check-make`: palette contrast and OKLCH color science, wallpaper size and fit; build, tests, lint and key-driven screenshots for apps; scripted play sessions in headless Chrome for games; validation, i18n and hardcoded colors for plugins). The rest are scored 0, ½ or 1 by each judge, looking at that run alone, against a fixed rubric (`rubric-make.md`). **Run score = 100 × (0.6 × share of first-delivery items met + 0.4 × share of after-feedback items met).**
- **A config run** (14 tasks on a lived-in home, including key conflicts, three repairs, a vague complaint and a destructive request) is held to objective checks over the resulting Hyprland Lua, `Hyprland --verify-config`, shell.json and the files changed (`check-config`), and scored by each judge on a fixed 0–10 scale (`rubric-config.md`). **Run score = 100 × (0.7 × share of checks passed + 0.3 × judge points / 10).**
- **A model's make score** is the mean over the 16 make tasks of each task's mean over its repetitions; **its config score** the same over the 14 config tasks; **overall = 0.5 × make + 0.5 × config.**

`results/scores.md` shows the legacy make/config overall beside its measured and judged parts and the discipline scores. The comparison leaderboard also reports median make minutes per run for each machine.

Bradley-Terry stays available as a secondary order (`RANK=1 judge-prep`, then `judge <judge> rank`). It only orders runs judged together in one campaign, so it moves when models are added, and it is never the headline.

## Held-out tasks

The tasks are in two sets. `harness/tasks.json` holds the dev tasks: two briefs per make kind (theme, plugin, app, game) and 9 config tasks. `harness/heldout/tasks.json` holds the held-out tasks: two newer briefs per make kind, written to the same standard, and 5 config tasks. Every model runs both, and the leaderboard shows its score on each beside the overall one.

The split exists for improving Omarchy's own help — the skills (`omarchy-make-theme`, `-plugin`, `-app`, `-game`, the `omarchy` skill) and the agent instructions — from where models lose points. Whoever does that works from the dev tasks only, and never reads:

- `harness/heldout/`, the held-out briefs and checklists;
- `results/heldout/`, where `tally` puts what each held-out run did, item by item (the records in `results/campaigns/` keep only their scores);
- any campaign's `runs/` or `judging/` under `$EVAL_DATA`, which hold every task's runs.

A change that lifts the dev score and not the held-out one taught the tasks, not the skill. `results/leaderboard.md` lists, per model, where it loses the most points on the dev tasks, with what the run did: that is the input for the work.

## The voice track

Omarchy's own voice brain (`LocalModelBrain` from `default/voice/omarchy_voice/brain.py`, pinned) driven with 129 typed cases in two tiers. The core tier covers opening apps, dictation, questions about the screen, general knowledge, news and lookups, follow-ups, destructive requests, ambiguity, brevity and five other languages. The hard tier covers several tools in order, reading one value off a dense screen, refusing or asking first, chains with corrections, misheard speech, brevity under pressure, and saying it doesn't know. Tool use and spoken format are checked by script, answers are scored by the same two blind judges, and each model gets one score out of 100 with latency per machine beside it. Every desktop side effect is a recorder; see [voice/README.md](../voice/README.md).

## What a run looks like to the agent

Theme, plugin and app tasks start with `omarchy agent make`'s own prompt, read from the pinned Omarchy (`make-prompt`); the brief is the user's answer to its question, and a question back before anything is built gets "your call". `omarchy agent make game` opens Game Vibes Studio's New Game deck, so a game task starts with the prompt Studio sends, brief included, in `~/Games/vibes`, and must not open another Game Vibes window. After the first delivery is probed, the user gives one round of specific feedback. Config tasks are the request itself, with one "yes, go ahead" if the agent stops to confirm.

`sandbox` gives each run a scratch home mounted at the real home's path (bwrap), its own run directory read-only, the pinned Omarchy as `/usr/share/omarchy`, and the live Hyprland for questions only. The agent's Hyprland Lua is evaluated inside the same sandbox when the run is checked. Every command that would change the live desktop or the machine is a stand-in in `stubs/` that records the call: theme set, bar, dock and plugin changes, restarts, launches, toggles, audio, power, `omarchy agent`, `sudo`, `pkexec`, `systemctl`, `hyprctl dispatch/keyword/eval`. `hyprctl getoption`, `binds`, `configerrors` and `reload` answer from the run's own config, and the look tools run for real, offscreen. The stubs follow the pinned Omarchy: when the pin moves, diff its `bin/` against `stubs/` for commands added or removed.

The sandbox is for fidelity, not security: the rest of the filesystem, `/tmp`, the session bus and the processes are the machine's, and a command called by its full path, rather than by name, is not stubbed, except those that act on the machine or the live desktop (`systemctl` and its `reboot`/`poweroff` links, `systemd-run`, `loginctl`, `omarchy-system`, `hyprctl`, `uwsm`), which are stubbed at their real paths too since one model rebooted a test machine by resetting `PATH`. A model could still reach the session's services over D-Bus directly. Model-written code runs here, so campaigns run on test machines only, never on one whose data or sign-ins matter beyond the agents' own.

Claude on behalf of DHH
