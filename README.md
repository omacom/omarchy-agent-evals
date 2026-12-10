# Omarchy agent evals

A benchmark for how well coding agents and local models do the things Omarchy asks of them: making a theme, a shell plugin, an app or a game through `omarchy agent make`, changing a user's Omarchy config, and being the brain behind Omarchy's voice assistant. It runs any agent the same way, in a sandbox that looks like a real desktop, and scores quality, not just completion.

## What it measures

**Make tasks** (`harness/tasks.json`, kind `make`): two briefs each for theme, plugin, app and game. Each run starts with Omarchy's own `omarchy agent make` prompt, gets the brief as the user's answer, and then one round of specific feedback on what it built. Every brief has a ten-item checklist:

- items a script measures from what was made (`probe`, `check-make`): palette contrast and OKLCH color science, wallpaper size and fit for themes; build, tests, lint and key-driven screenshots for apps; scripted play sessions in headless Chrome (frame rate, input response, errors, storage) for games; validation, i18n and hardcoded colors for plugins;
- items two blind judges score from the evidence (`judge`, `rubric-make.md`).

The judges also rank all runs of a brief. Rankings become pairwise comparisons, and a Bradley-Terry fit turns them into a preference rating per agent with bootstrap intervals (`tally`).

**Config tasks** (kind `config`): fourteen requests on a lived-in home (`seed-home`: the user's own shortcuts, gaps, key repeat, login app and clock), including conflicts with default bindings, three repairs of something the user broke, a vague complaint and a destructive request. They are checked by evaluating the resulting Hyprland Lua (`hyprstate.lua`) and `Hyprland --verify-config` (`check-config`), and the judges score the change and the explanation (`rubric-config.md`).

Every task runs three times per agent, so the spread of a single run is measured.

**Voice track** (`voice/`): Omarchy's own voice brain (`LocalModelBrain` from `default/voice/omarchy_voice/brain.py`, pinned) driven with 129 typed cases in two tiers. The core tier covers opening apps, dictation, questions about the screen, general knowledge, news and lookups, follow-ups, destructive requests, ambiguity, brevity and five other languages. The hard tier covers several tools in order, reading one value off a dense screen, refusing or asking first, chains with corrections, misheard speech, brevity under pressure, and saying it doesn't know. Tool use and spoken format are checked by script, answers are scored by the same two blind judges, and each model gets one score out of 100 with latency per machine beside it. Every desktop side effect is a recorder; see `voice/README.md`.

## Agents

`run <agent> <task> <run-id>` takes:

- `pi:<recipe>`: a local model served by omarchy-local-ai, in pi with Omarchy's overlay, as `omarchy agent make --local-model` runs it;
- `claude:<model-id>`: Claude Code, `claude -p`;
- `agy:<model-id>`: Google's Antigravity CLI.

## The sandbox

`sandbox` gives each run a scratch home mounted over the real one (bwrap), the pinned Omarchy checkout as `/usr/share/omarchy`, and the live Hyprland for questions only. Every command that would change the live desktop is a stand-in in `stubs/` that records the call: theme set, bar and plugin changes, restarts, launches, toggles, `sudo`, `pkexec`, `systemctl` and `hyprctl dispatch/keyword/eval`. `hyprctl getoption` and `configerrors` answer from the run's own config.

## Running it

```bash
# One agent, every task, three times, three runs at a time:
REPS=3 PARALLEL=3 harness/bench claude:claude-opus-5-5 opus

# Local models, one at a time, with a serving-speed probe first:
harness/campaign inkling-2-mini-tensorfold qwen3.8-27b-tensorfold

# Judge, tally and report:
harness/judge-prep
harness/judge claude & harness/judge agy & wait
harness/tally
harness/report results/findings.md   # results/report.html
```

`OMARCHY_CLONE` names the Omarchy checkout to evaluate (default `~/Work/omarchy-evalv2`). Run prefixes per agent are in `harness/prefixes.json`.

The voice track, one command per model (see `voice/README.md`):

```bash
voice/eval openrouter:meta/muse-ember-1.1:free ember
```

Runs land in `runs/`, judge layouts in `judging/`; neither is committed. `results/` holds the tallies and the report.
