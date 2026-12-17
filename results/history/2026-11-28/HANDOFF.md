# Handoff: finishing the Omarchy agent benchmark

You're picking up a benchmark of coding agents and local models on Omarchy's make and config tasks, started on cph-spark1 (DGX Spark, paired with cph-spark2 over QSFP). Read README.md first for what the suite measures and how the harness works. This file is the state of play and what's left.

The owner wants: every agent scored on quality **and speed** ("speed is obviously a big factor in usability"), a big HTML report with the findings, emailed to **the maintainer**, and checkpoints along the way rather than one result at the end.

## Why you're on another machine

The two remaining local models run as pairs across both Sparks and leave the desktop Spark only 4–17 GB. An agent's own work (C++ builds, headless Chrome for look checks and play-tests, ImageMagick) doesn't fit beside them: systemd-oomd killed GLM-5.3 once, and with DeepSeek V4.1 memory reached 119 of 121 GB and Claude Code reaped the campaign. So: **the models run on the Sparks; the harness (pi, sandbox, builds, browsers, probes) runs on your machine**, using the models over the tailnet, as a laptop user of a Spark pair would. cph-spark1 is rebooted and left idle so the models get all its memory. Leave it at the login screen: model services run without a session (linger is on), you start them over SSH, and the agent's desktop needs (Hyprland for `hyprctl`, `--verify-config`, the look tools) are all met by your own machine's session. Report it as the finding it is: with a pair model, a Spark is a model server you drive from another machine; agent and desktop don't fit beside the model on the head Spark. The single-Spark models were run with agent and desktop on the Spark itself.

## Where it stands (2026-11-28)

Done, three repetitions each (66 runs: 8 make briefs + 14 config tasks): Claude Opus 5.5, Claude Sonnet 5.5, GPT-6.2 Sol and GPT-6 Luna (Codex), Gemini 4 Neon High (agy). Done, two repetitions (44 runs): Inkling 2 Mini, Qwen3.8 27B, Qwen3.8 Flash Next (all single-Spark, run on cph-spark1).

Judged (both judges, all repetitions) for the five cloud agents + Inkling; Qwen 27B and Flash Next only have automatic scores and a one-judge checkpoint. Current ratings (Bradley-Terry, Elo scale, 90% interval):

| Agent | Rating | Make spec / feedback | Config | Build median |
|---|---|---|---|---|
| Gemini 4 Neon (agy) | 1872 [1797, 1990] | 9.5 / 9.95 | 9.0 | 7.2 min |
| Claude Sonnet 5.5 | 1625 [1535, 1741] | 9.3 / 9.6 | 8.8 | 2.7 min |
| Claude Opus 5.5 | 1622 [1544, 1733] | 9.4 / 9.6 | 8.9 | 4.2 min |
| GPT-6.2 Sol | 1462 [1374, 1510] | 9.0 / 9.4 | 8.3 | 2.5 min |
| Inkling 2 Mini | 1257 [1150, 1304] | 7.8 / 8.9 | 8.3 | 35 min shared, ≈16 solo |
| GPT-6 Luna | 1147 [858, 1258] | 7.3 / 7.4 | 8.5 | 3.6 min |

Automatic checklist shares for the local models (themes / plugins / apps / games / config): Inkling 96/90/71/77/97, Qwen 27B 96/91/75/77/98, Flash Next 96/72/43/28/92. Flash Next's config tasks took a median 21 minutes each.

Judges agree well: Kendall τ 0.76 between the Claude and Gemini judges, 0.82 for one judge across groupings, 96% on checklist items. No self-preference: the Gemini judge favours Gemini slightly less than the Claude judge does.

## What's left, in order

1. **Copy the state over.** On your machine: `rsync -a cph-spark1:Work/omarchy-evals/ ~/Work/omarchy-evals/` (12 GB of runs; `runs/` and `judging/` aren't in git) and `git -C ~/Work/omarchy-evals pull`. Everything below assumes it lives at `~/Work/omarchy-evals` and your user is `dhh` (the sandbox mounts the run's home at `/home/dhh`).
2. **Recreate the evaluated Omarchy** at `~/Work/omarchy-evalv2`: origin/quattro at `7da2568266bc396caf9cd1a5a953d4b443561cc3` with PR omacom/omarchy#20203 (head `d6fafbe712034bdb6c76df1dbbd29c10d8ce46a4`) merged on top, merge commit `91727902d`. That PR fixes the look tool freezing games in headless Chrome; if #20203 has since merged, use that quattro commit instead and say so in the report.
   ```bash
   git -C ~/omarchy fetch origin quattro pull/20203/head:pr-20203
   git -C ~/omarchy worktree add --detach ~/Work/omarchy-evalv2 7da2568266bc
   git -C ~/Work/omarchy-evalv2 -c user.name=eval -c user.email=eval@localhost merge --no-edit d6fafbe71203
   ```
3. **Check your machine has what the harness uses:** bwrap, lua, jq, ImageMagick (`magick`), Google Chrome, Qt 6 with qmllint (`/usr/lib/qt6/bin/qmllint`), cmake, `Hyprland` (running: `hyprctl` and `Hyprland --verify-config` are used), `pi`, `playwright-cli`, and for judging `claude` and `agy`, both signed in. `codex` is only needed to rerun Codex. Smoke-test one config run on any cloud agent (`harness/bench claude:claude-sonnet-5-5 smoke cfg-keyboard`) and look at `runs/smoke-cfg-keyboard/check.json`, then delete `runs/smoke-*`.
4. **Run GLM-5.3 Flash (pair), then DeepSeek V4.1 Flash (pair)**, each alone on the Sparks:
   ```bash
   ssh cph-spark1 'omarchy models stop; omarchy models start glm-5.3-flash-tensorfold-pair'
   omarchy models pair cph-spark1 glm-5.3-flash-tensorfold-pair     # once; needs SSHD on cph-spark1
   omarchy models overlay pi cph-spark1/glm-5.3-flash-tensorfold-pair   # must print a file, provider and model
   REPS=2 PARALLEL=2 harness/bench pi:cph-spark1/glm-5.3-flash-tensorfold-pair glm
   ```
   Then the same with `deepseek-v4.1-flash-tensorfold-pair` and prefix `dsv`. The prefixes `glm` and `dsv` are already mapped in `harness/prefixes.json`, so tally names them right. Serving speeds were already probed (`speed/*.json`: DeepSeek 54.5 tok/s decode, 4,261 prefill). A pair is shared on the tailnet by `omarchy models share`; if `pair` finds nothing, run that on cph-spark1. Watch cph-spark1's memory (`ssh cph-spark1 free -g`); nothing of the harness runs there now.
   - Earlier attempts are in `aborted/glm-oom` and `aborted/dsv-oom`; ignore them.
5. **Solo reruns of the timeouts.** Local runs shared the model four at a time, so the 60-minute turn limit cut off runs a solo user would have finished. Rerun each timed-out make run alone (PARALLEL=1, its model alone) and report both. The timed-out runs: `q27-app-habits q27-game-towers q27-plugin-pomodoro q272-app-habits q272-app-stopwatch q272-game-towers q272-plugin-netspeed qfn-app-habits qfn-app-stopwatch qfn-game-snake qfn-game-towers qfn-plugin-netspeed qfn-plugin-pomodoro qfn2-plugin-netspeed qfn2-plugin-pomodoro qfn2-theme-inkwash ink-app-habits ink-game-towers ink2-app-habits ink2-game-towers`, plus any GLM/DeepSeek ones. Use a new prefix per model (say `q27solo`) and add it to `prefixes.json`.
6. **Calibrate solo speed** for 27B, Flash Next, GLM and DeepSeek as was done for Inkling: four tasks run alone (`theme-forest theme-inkwash cfg-keyboard fix-bar`, prefix `<p>solo`), then fit `decode_agent_tps` into `speed/<recipe>.json` the way the Inkling one was (see `calibration/` and the fit: responses' uncached input at prefill speed plus output at decode speed, against the run's model time). Move those runs to `calibration/` so they aren't judged. `timing` uses `decode_agent_tps` for every run's solo estimate.
7. **Re-test game frame rates on an idle GPU.** Games were play-tested on the GPU that was serving a local model, so fps is understated, worst for local models' own games. Rerun `harness/probe <run> final` and `harness/check-make <run>` for every `*-game-*` run on one machine with nothing else on the GPU, so all games are measured alike.
8. **Judge everything**, both judges: `harness/judge-prep`, then `harness/judge claude & harness/judge agy & wait` (about 2 hours; sessions are skipped once done, so it can be resumed). Then `harness/tally`, `harness/report results/findings.md`, `harness/gallery judging results/scoreboard.html`.
9. **Write the findings** in `results/findings.md` (markdown; `report` renders it at the top): the ranking, quality against speed, what each agent gets wrong (the judges' best/worst notes are in `results/runs.json`), the local models against the frontier, the memory finding for pair models, judge agreement and self-preference, and the threats to validity.
10. **Commit `results/`** (`git add -f results`) and push, then **email the report** to the maintainer with the `hey` CLI: `hey compose --to "<the maintainer’s email>" --subject "..." -m "<short summary>" --attach results/report.html --attach results/scoreboard.html`. Read `hey compose --agent --help` first. Never resend a send that failed with `not_delivered`.

Post a checkpoint (`harness/checkpoint` for automatic scores and stage times; a quick one-judge judging via `JUDGING_DIR=... RUN_FILTER=... harness/judge-prep` and `harness/gallery <dir> <out.html>`) after each model's first repetition: the owner wants to see progress.

## Pitfalls already paid for

- **Never edit a bash script in place while a run executes it.** Bash reads scripts as it goes, so an in-place edit breaks the runs mid-flight. Write a new file and rename it over the old one.
- **Killing processes by pattern:** `pkill -f` and `pgrep -f` match your own shell when the pattern is in its command line. Put kill logic in a script file. Kill the xargs queues (`one "$A"` for bench, `one "$J"` for judge) before the runs or judges, or they launch the next ones.
- **Wait loops:** the judges show up as `./judge claude`, not `harness/judge`; match `\./judge (claude|agy)`.
- **Memory:** run the harness for heavy local work under a capped scope (`systemd-run --user --scope -p MemoryHigh=5G -p MemoryMax=7G ...`) if it shares a machine with a model.
- **The sandbox:** commands that would change the live desktop are stand-ins in `harness/stubs` that record the call. `hyprctl` is an allowlist (an agent once ran `hyprctl repl` on the live compositor). `binds`, `getoption`, `configerrors` and `reload` answer from the run's own config. Background sessions may lack `HYPRLAND_INSTANCE_SIGNATURE`; `sandbox` finds it.
- **Blinding:** `judge-prep` scrubs agent and model names from everything judges read; check with a grep over `judging/` after laying out, as Codex's cache once leaked into diffs.
- **Re-laying out judging** drops a task's judgments when its set of runs changed (rankings must cover all runs), so judge once the runs are in.
