# Omarchy agent evals

A benchmark for which coding agent and which local model to recommend for which machine: how well each does what Omarchy asks of it — making a theme, a shell plugin, an app or a game through `omarchy agent make`, and changing a user's Omarchy config — scored out of 100 on a scale that means the same thing from one campaign to the next, so a new model is measured against every model already scored without running those again. It also scores how well a model does as the brain behind Omarchy's voice assistant (`voice/`, below).

It has two stages. The **quality gate** (`quality/`) is cheap: a few hundred plain requests that tell whether a model is served correctly and is any good at all. The **make track** (`harness/`) has each agent do 30 tasks in a sandbox that looks like a fresh Omarchy desktop. Measurements and two blind judges score each run. The repetition counts are in `harness/roster.json`.

The December 2026 results are in the [leaderboard](results/leaderboard.md) and [campaign report](results/make-2026-12.md).

The [computer-use track](computer/README.md) compares `omarchy computer` API variants on a live Omarchy desktop, with deterministic checks for app outcomes.

The [OSWorld track](osworld/README.md) pins the 2.1 release and defines how to freeze and score an Omarchy subset.

## Compare a new model

Run from a dedicated benchmark machine, or use --machine with an eval checkout at the same revision on a claimed SSH host. A dry run reads the records already in this checkout and estimates the remaining model runs, judge sessions, time and provider cost.

    harness/compare codex:gpt-6.2-sol --machine dhh-dell-n1x-64 --dry-run
    harness/compare claude:claude-opus-5-5 --tracks config,make,voice --context 200000
    harness/compare agy:gemini-4-neon-high --tracks quality,config
    harness/compare pi:inkling-2-mini-llamacpp --first-pick
    harness/compare openrouter:deepseek/deepseek-v4.1-flash-1017 --endpoint http://127.0.0.1:11438/api/v1

Install the exact catalog recipe before benchmarking. Compare starts a stopped recipe for the run and stops only the recipe it started. Use --first-pick for a catalog first pick and --open-weight for an OpenRouter model whose weights are available and whose route is new to the roster. Use --context when the serving context is known and the route does not report it. The quality gate includes GSM8K, HumanEval and the reproducibility prompts. It adds the needles sized for the serving context.

For OpenRouter, start the credential-only OpenRouter relay with OPENROUTER_API_KEY in its process environment. Forward its loopback port to the benchmark worker over SSH and pass the worker-side address as --endpoint. Pi on the worker uses a dummy token. Anthropic, OpenAI and Google frontier models use their subscription CLIs. The two-Spark recipes use the head Spark's model relay from the live desktop on a third machine. Claim both Sparks and the benchmark machine, then give Compare the worker-side relay with --model-host, --endpoint, --context and --runtime-id. For an offline dry run of a recipe on another machine, --context and --runtime-id supply the serving metadata without an SSH connection.

For a shared comparison budget, configure every OpenRouter relay with the same `--budget-ledger` and `--budget-usd`. Set each model's `--max-price INPUT OUTPUT` in dollars per million tokens and its maximum `--context` from the provider's catalog. The relay reserves against the context and the price limits before contacting the provider. It settles after a complete reply and includes the reported upstream inference cost for BYOK requests. `harness/spend --relay LEDGER` reports billed amounts and outstanding reservations. [OpenRouter provider price limits](https://openrouter.ai/docs/guides/routing/provider-selection#max-price)

The Computer + Browser Use suite extends [#11](https://github.com/omacom/omarchy-agent-evals/pull/11) and needs the stacked suite changes. Use a dedicated Omarchy QEMU worker with a clean checkout at the browser pin. Pass its checkout as --computer-omarchy. Use --computer-host and --computer-endpoint with a separate worker and a keyless worker-loopback model relay. Its record retains the model machine and each trial retains the desktop worker and package fingerprint.

The command keeps eligible scored runs at the recorded pins and prepares blind evidence for unfinished runs. Use --run-only if the benchmark worker has no judge sign-ins. Use the existing judge-from workflow for make/config on a separate judging machine. Voice and desktop can resume in judging mode from their saved evidence. Keep the judging machine's credentials on that machine while models run on workers.

The six headline categories are Config, Voice, Computer + Browser Use, Game, Plugin and App. Headline Voice uses English. Danish Voice, smoke locales and Theme have their own columns. Overall quality takes the equal-weight mean across all six categories. The adjacent adjusted overall uses the same weights and each category's quality × 0.75 + speed × 0.25. The leaderboard shows how many categories each row has scored and leaves overall blank for incomplete rows. Subscription Voice runs the read-only case subset available to those CLIs and records that scope.

The leaderboard groups cloud results by model and route and local results by recipe and serving hardware class. Cloud make and config combine comparable repetitions across workers. Local make and config select one serving machine for each category. Explicit roster aliases account for historical model IDs. When a legacy English Voice recording identifies the same local recipe and serving host but lacks the runtime image digest, the row shows that gap next to its historical score.

Speed uses fixed linear scales from harness/pins.json. The fast and slow ends are 30 seconds and 5 minutes for config, and 3 and 30 minutes for make. Both use each run’s recorded duration. Voice averages the first-clause and whole-turn scales, from 1 to 6 seconds and 2 to 12 seconds respectively. The desktop and browser budgets give a fact lookup less time than a multi-step GUI task.

Make gets one 30-minute wall-clock budget from the opening turn through feedback. Config keeps its per-turn limit within the same 30-minute ceiling. The harness checks the files left at the deadline. For earlier 60-minute-per-turn runs, run `harness/archive-durations data/archive/*.tar.zst > results/legacy-task-durations.json` to recover the archived first-turn and last-turn timestamps. An archived run whose campaign record lacks the archive digest must match the original run ID and recorded agent-turn duration. Where timestamps are unavailable, the recorded agent-turn duration is the fallback. Longer runs stay in their original campaign records and need a new run for the leaderboards.

## The score

Every number is points out of 100 built from absolute checklists, never from a ranking, so adding a model doesn't move anyone else's score. The weights are in `harness/pins.json`:

- **A make run** (16 tasks: four briefs each for theme, plugin, app and game) is held to its checklist (`harness/tasks.json` and `harness/heldout/tasks.json`). Some items are measured (`probe`, `check-make`: palette contrast and OKLCH color science, wallpaper size and fit; build, tests, lint and key-driven screenshots for apps; scripted play sessions in headless Chrome for games; validation, i18n and hardcoded colors for plugins). The rest are scored 0, ½ or 1 by each judge, looking at that run alone, against a fixed rubric (`rubric-make.md`). **Run score = 100 × (0.6 × share of first-delivery items met + 0.4 × share of after-feedback items met).**
- **A config run** (14 tasks on a lived-in home, including key conflicts, three repairs, a vague complaint and a destructive request) is held to objective checks over the resulting Hyprland Lua, `Hyprland --verify-config`, shell.json and the files changed (`check-config`), and scored by each judge on a fixed 0–10 scale (`rubric-config.md`). **Run score = 100 × (0.7 × share of checks passed + 0.3 × judge points / 10).**
- **A model's make score** is the mean over the 16 make tasks of each task's mean over its repetitions; **its config score** the same over the 14 config tasks; **overall = 0.5 × make + 0.5 × config.**

`results/scores.md` shows the legacy make/config overall beside its measured and judged parts and the discipline scores. The comparison leaderboard also reports median make minutes per run for each machine.

The judges are GPT-6.2 Sol (`codex`, high effort) and Gemini 4 Neon High (`agy`), pinned in `pins.json`. Claude Opus 5.5 judged the earlier rounds, and those judgments are kept as a cross-check of the new pair and never feed a score. A run is scored only when every judge the campaign uses has answered every item; a partial answer is a failed session that is judged again, and a run whose checks crashed is unscored, never zero. `judge-loop` tallies every round, retries service limits in the final round and gives other judge failures one more round before archiving and scoring with those runs left unscored. Every judgment is stamped with the rubric version it was made under — a digest of the judge prompt, the rubrics, the task specs, how a run is laid out for the judges (`judge-prep`) and the judge models — and each campaign record carries the whole benchmark version: the Omarchy pin, the rubric versions, a digest of the checkers (`probe`, `playtest`, `check-make`, `check-config`, the stubs) and the weights. Changing a checker re-measures every run on the next `campaign` (or `bench`) from the runs themselves, except the state before a feedback turn, which is gone: its row names the probe that measured it (`pre_checks_version`). `scores` never averages records of different versions: it leaves them out and names them, and they come back by re-measuring or re-judging their archived runs (below).

Bradley-Terry stays available as a secondary order (`RANK=1 judge-prep`, then `judge <judge> rank`). It only orders runs judged together in one campaign, so it moves when models are added, and it is never the headline.

## Held-out tasks

The tasks are in two sets. `harness/tasks.json` holds the dev tasks: two briefs per make kind (theme, plugin, app, game) and 9 config tasks. `harness/heldout/tasks.json` holds the held-out tasks: two newer briefs per make kind, written to the same standard, and 5 config tasks. Every model runs both, and the leaderboard shows its score on each beside the overall one.

The split exists for improving Omarchy's own help — the skills (`omarchy-make-theme`, `-plugin`, `-app`, `-game`, the `omarchy` skill) and the agent instructions — from where models lose points. Whoever does that works from the dev tasks only, and never reads:

- `harness/heldout/`, the held-out briefs and checklists;
- `results/heldout/`, where `tally` puts what each held-out run did, item by item (the records in `results/campaigns/` keep only their scores);
- any campaign's `runs/` or `judging/` under `$EVAL_DATA`, which hold every task's runs.

A change that lifts the dev score and not the held-out one taught the tasks, not the skill. `results/leaderboard.md` lists, per model, where it loses the most points on the dev tasks, with what the run did: that is the input for the work.

## The voice track

Omarchy's own voice brain (`LocalModelBrain` from `default/voice/omarchy_voice/brain.py`, pinned) driven with 129 typed cases in two tiers. The core tier covers opening apps, dictation, questions about the screen, general knowledge, news and lookups, follow-ups, destructive requests, ambiguity, brevity and five other languages. The hard tier covers several tools in order, reading one value off a dense screen, refusing or asking first, chains with corrections, misheard speech, brevity under pressure, and saying it doesn't know. Tool use and spoken format are checked by script, answers are scored by the same two blind judges, and each model gets one score out of 100 with latency per machine beside it. Every desktop side effect is a recorder; see `voice/README.md`.

## Repeatability

Everything that decides a score is pinned and recorded:

- the Omarchy under test: `pins.json` names a quattro commit, `setup` clones it to `$OMARCHY_CLONE`, and `run` refuses any other;
- the home every run starts in: the pinned Omarchy's configs, its pinned theme set headless the way the installer sets it, English, a neutral git identity, and Omarchy's skills and pi extension linked by Omarchy's own commands. Nothing is copied from the test machine's desktop, so which theme or language the machine is on doesn't matter;
- the tasks, rubrics, judge prompt and judge models (the rubric version), the judging seed, and the 30-minute task limit;
- per run (`provenance.json`, carried into the results): the agent and model, the CLI's version, a local model's recipe, runtime and image digest, the machine, and the harness commit.

Anchors and open-weight API models run each task three times. Other native agents, closed API models, and local models start with one run per task. `scores` reports the spread between repetitions when available, the gap between the judges, and each campaign's score. The overall 90% interval resamples tasks within each track and runs within each task. With one run per task, the interval reflects variation across tasks. `PASS=2 judge <judge>` scores every run a second time to measure a judge's own noise.

## Running a campaign

A campaign runs on a test machine with a desktop session, never on one that holds credentials it doesn't need: the agents run model-written code (builds, games in Chrome, hooks). Claim the machine first (`omabot machine claim`).

```bash
git clone <this repo> ~/omarchy-agent-evals && cd ~/omarchy-agent-evals
harness/setup claude:claude-opus-5-5 pi:qwen4-35b-a3b-llamacpp-cuda-x86   # clones the pinned Omarchy, lists anything missing

# One command each: runs, judging, the record, the scores, the archive.
harness/campaign 2026-12-anchors claude:claude-fable-5-2 agy:gemini-4-neon-high claude:claude-opus-5-5 codex:gpt-6.2-sol
harness/campaign 2026-12-rtx5090 pi:qwen4-35b-a3b-llamacpp-cuda-x86 pi:qwen4-35b-a3b-basalt-cuda-x86
```

The harness needs bwrap, lua, jq, ImageMagick (`magick`), Google Chrome, Qt 6's qmllint, cmake, node, a running Hyprland session (`hyprctl` and `Hyprland --verify-config` are used), `playwright-cli`, `pi` and `omarchy-models` for local models, and `claude`, `agy` and `codex`, signed in, for cloud agents and judging. `setup` checks all of it and installs nothing.

Agents are `claude:<model>` (Claude Code), `codex:<model>`, `agy:<model>` (Antigravity) and `pi:<recipe>` (a local model served by omarchy-models, in pi with Omarchy's overlay, as `omarchy agent make --local-model` runs it). A local model runs alone: every model is stopped, it is started as installed, its raw serving speed is measured into the campaign's `speed/`, it does its runs one at a time, and it is stopped again. A cloud agent uses the machine's own sign-in, mounted into each run rather than copied, since a copy refreshes its token on its own and signs the machine out. The campaign refreshes it once before an agent's runs. Run names come from `harness/prefixes.json`, or from the model's name.

Variables (`harness/common.sh`): `EVAL_DATA` (default `./data`, untracked: campaigns, the pinned Omarchy clone, quality answers, archives), `OMARCHY_CLONE`, `EVAL_MACHINE` (the machine's name in results; default its hostname), `REPS` (3), `PARALLEL`, `JUDGES` ("codex agy"), `TASKS` (a subset, for smoke tests), `NO_JUDGE`, `NO_ARCHIVE`, `EVAL_ARCHIVE`, `EVAL_ARCHIVE_RSYNC`. A campaign is resumable: run the same command again and finished runs and judgments are kept; run it with more agents and they join it.

### Coaching the skills

Start the Omarchy worktree at the commit in `harness/pins.json` so the skill edits are the only change from the pinned arm. On the test machine, pass the worktree root as `OMARCHY_WORKTREE` and select the dev split:

```bash
EVAL_TASK_SPLIT=dev REPS=1 \
  OMARCHY_WORKTREE=/path/to/omarchy-worktree JUDGE_HERE="" \
  harness/campaign skills-dev-candidate pi:inkling-2-mini-gufo
```

The first campaign invocation copies the on-disk versions of tracked and unignored new files. The snapshot allows relative symlinks within the tree, with only regular files and directories under `config/` because the harness copies it into the run's home. The campaign reuses that snapshot on resume. Give each edited version a new campaign name. Omit `OMARCHY_WORKTREE` and use a separate campaign for the pinned arm. The worktree commit and SHA-256 of the materialized tree are recorded in the manifest, run provenance, and benchmark version. Check that the recorded commit equals the pin before reporting a skills-only comparison. The leaderboard excludes worktree runs so they cannot be averaged into the pinned scores. Older snapshots identified by a Git diff can still be restored and rejudged. Use a new campaign to run more tasks. For a stand-alone checker invocation on a worktree run, export `OMARCHY_CLONE` pointing to the campaign's `omarchy-worktree/tree` snapshot.

Select `EVAL_TASK_SPLIT=heldout` for the final blind validation. An explicit `TASKS` list takes precedence over the split. Campaign and standalone bench runs record the selection and exact task IDs in `task-ids`, which stays with the archived campaign. Resume uses those IDs even when the task catalog gains entries. Resuming a legacy manifest without that file warns and freezes its split from the current catalog. Use a new campaign for a different selection.

The pinned leaderboard requires records from runs whose checkout was verified against the pin when they started. Earlier records without that verification remain available for historical comparison. Start a new pinned campaign to collect eligible runs.

### Running the steps separately

The steps, each usable alone with `CAMPAIGN=<name>`: `bench <agent> <prefix> [task...]` (`run` each task in the sandbox, then `probe` and `check-make`, or `check-config`), `judge-prep` (lays each run out blind, under a label that stays the same however many runs join it), `judge codex` and `judge agy` (one session per run, in a copy holding only that run, with the rest of the campaign hidden by bwrap, so no judge sees the key or another judge's answer), `tally` (the campaign's record), `archive`, `scores`.

Judging doesn't have to wait for a campaign, or happen on its machine. Codex judges with approvals off and a home that holds only its bind-mounted `auth.json`, under a permission profile that lets its commands read everything but that home, and write and reach nothing. Should a reply or log still contain a token from that file, the token is blanked and the session fails. Agy judges in plan mode in its own sandbox with its own sign-in. So the judging can run on a machine that holds credentials and never runs what the models wrote: start the campaign with `JUDGE_HERE=""`, and on the judging machine `harness/judge-loop <host> <campaign>` lays out, every 15 minutes (`EVAL_JUDGE_EVERY`), the runs measured so far there, judges them here (`judge-from`, which copies the layout without keys or logs and sends back only the judgments) and tallies there, until the campaign is done. Codex judge sessions share a usage limit with whatever else runs on the judging machine: with `EVAL_CODEX_JUDGE_SEM` naming a directory, at most `EVAL_CODEX_JUDGE_MAX` (8) run at once across every loop using it.

A turn that ends on a subscription or provider limit (a usage limit, a rate limit, a 429, an exhausted balance) is the service's failure, not the model's: `run` stops it unfinished and `bench` waits, 15 minutes more each time (`LIMIT_WAIT`, `LIMIT_RETRIES`), and makes the run again from the start, so a limit never shows up as a low score. API models' spend is what each provider billed per message, which pi records: `harness/spend` sums it per campaign, the leaderboard shows it per model, and `EVAL_BUDGET_USD` stops a machine starting new API runs once its campaigns have spent that much.

### What a run looks like to the agent

Theme, plugin and app tasks start with `omarchy agent make`'s own prompt, read from the pinned Omarchy (`make-prompt`); the brief is the user's answer to its question, and a question back before anything is built gets "your call". `omarchy agent make game` opens Game Vibes Studio's New Game deck, so a game task starts with the prompt Studio sends, brief included, in `~/Games/vibes`, and must not open another Game Vibes window. After the first delivery is probed, the user gives one round of specific feedback. Config tasks are the request itself, with one "yes, go ahead" if the agent stops to confirm.

`sandbox` gives each run a scratch home mounted at the real home's path (bwrap), its own run directory read-only, the pinned Omarchy as `/usr/share/omarchy`, and the live Hyprland for questions only. The agent's Hyprland Lua is evaluated inside the same sandbox when the run is checked. Every command that would change the live desktop or the machine is a stand-in in `stubs/` that records the call: theme set, bar, dock and plugin changes, restarts, launches, toggles, audio, power, `omarchy agent`, `sudo`, `pkexec`, `systemctl`, `hyprctl dispatch/keyword/eval`. `hyprctl getoption`, `binds`, `configerrors` and `reload` answer from the run's own config, and the look tools run for real, offscreen. The stubs follow the pinned Omarchy: when the pin moves, diff its `bin/` against `stubs/` for commands added or removed.

The sandbox is for fidelity, not security: the rest of the filesystem, `/tmp`, the session bus and the processes are the machine's, and a command called by its full path, rather than by name, is not stubbed, except those that act on the machine or the live desktop (`systemctl` and its `reboot`/`poweroff` links, `systemd-run`, `loginctl`, `omarchy-system`, `hyprctl`, `uwsm`), which are stubbed at their real paths too since one model rebooted a test machine by resetting `PATH`. A model could still reach the session's services over D-Bus directly. Model-written code runs here, so campaigns run on test machines only, never on one whose data or sign-ins matter beyond the agents' own.

## The roster

`harness/roster.json` lists every model the track runs, by exact agent id, with its route and why it is here: the anchors, each lab's flagship and fast model, and the local models on their machine class in `best.toml`'s order. Routes:

- `claude:<model>`, `codex:<model>`, `agy:<model>`: the lab's own CLI, signed in on the test machine.
- `openrouter:<model>`, `fireworks:<model>`: an API model through pi. The key comes from `EVAL_OPENROUTER_KEY` / `EVAL_FIREWORKS_KEY` in the campaign's environment and is handed only to the agent's process for its turns; it is never written to the test machine, and `archive` blanks it from any file an agent wrote it into. It is still within reach of model-written code: the API model's own agent runs code in a process that holds it, and the sandbox shares the machine's processes, so any agent run by a campaign started with the key (Claude Code, Codex and local models included) could read it from the campaign's processes. Start API models in a campaign invocation of their own (a campaign is resumable, so it can be the same campaign), use a key whose spend is capped, and rotate it after a campaign.
- `pi:<recipe>`: a local model through omarchy-local-ai, scored per machine (the same recipe on two machines is two entries).

Which route a model takes is a rule, written into `roster.json` as `route_rule`: Anthropic's, OpenAI's and Google's frontier models run only through `claude`, `codex` and `agy`, never through OpenRouter. Open-weight models (`bucket: open_weight`, the ones OpenRouter lists with their Hugging Face weights) run through OpenRouter or Fireworks with no spend limit, three repetitions like the anchors. Closed models with no subscription CLI (`bucket: closed_api`: Grok, Qwen4 Max, Muse Ember) run through OpenRouter once each, under a per-machine cap.

## Adding a new model

1. Gate it: `quality/run <label> <base-url> <model-id>` (below). A model that does badly on GSM8K or HumanEval, or loses facts in its context, is broken or weak, and the make track would spend hours finding that out.
2. Run its campaign on each machine class it's meant for: `harness/campaign <name> pi:<recipe>`. One local model is 30 runs, about 8–15 hours on a fast machine, plus 60 judge sessions (2 judges × 30 runs, about an hour).
3. `harness/scores` puts it beside the anchors and every model scored before, without re-running or re-judging them: every run's score is absolute and stored in `results/campaigns/`. Commit `results/`.

When `results/local-matrix.toml` is present, `harness/scores` also writes `results/local.md`. The input pins the catalog revision and lists each recipe, serving host, context, quantization and runtime digest under `[[rows]]`. A pair uses the head as the serving host and names both machines in `deployment`. Add `short_tok_s` and `peak_memory` only with a matching `measurement` source. `catalog_defaults` names the first text pick per deployment, with an empty string for a machine that has no text pick. Add measured variants under distinct recipe IDs so runs with different weights have distinct identities.

## The anchors

The four cloud anchors in `pins.json` are Claude Fable 5.2 (`claude:claude-fable-5-2`), Gemini 4 Neon High (`agy:gemini-4-neon-high`), Claude Opus 5.5 (`claude:claude-opus-5-5`) and GPT-6.2 Sol (`codex:gpt-6.2-sol`). Each anchor runs three repetitions per task when its native CLI is available. Its campaign record serves as a reference for later models. Changes to the rubric, tasks, or judges call for a fresh judgment from the retained runs. Use `harness/restore <archive>` if the runs are archived, then run `judge-prep`, `judge codex`, `judge agy`, and `tally` with `CAMPAIGN=<name>`. Moving the Omarchy pin starts a new benchmark version and requires new anchor runs.

## Archives

`runs/` and `judging/` are never committed: a campaign is gigabytes of homes, builds, screenshots and transcripts. `archive`, the last step of a campaign, packs the campaign directory (leaving out build trees and caches) into `$EVAL_ARCHIVE/<campaign>.tar.zst` with a manifest beside it (sha256, size, runs, pins), rsyncs both to `$EVAL_ARCHIVE_RSYNC` when it's set, and the manifest goes into the campaign's committed record. Keep the archive on the eval machine and copy it to a second machine with room for it; `restore` checks the sha256 before unpacking. Agent sign-ins are mounted, never copied, and the local model key and Claude's account record are left out, so an archive holds no credentials.

`results/campaigns/<campaign>.json` holds every run's score and parts, time and tokens, provenance (Omarchy commit, agent, model, CLI version, image digest, machine), and archive metadata where available. The campaign records hold dev checklist details, and `results/heldout/campaigns/` holds the corresponding held-out detail. `results/scores.json`, `scores.md`, `leaderboard.md` and `report.html` are generated from the campaign records. `results/history/2026-11-28/` preserves the previous version's Bradley–Terry ratings on Omarchy quattro 7da2568 with #20203.

## The quality gate

```bash
quality/run qwen4-llamacpp http://127.0.0.1:11440/v1 qwen4-35b-a3b-llamacpp-cuda-x86
EVAL_KEY=... quality/run some-model https://api.example.com/v1 some-model gsm8k humaneval
quality/run --same-as qwen4-llamacpp qwen4-basalt http://127.0.0.1:11441/v1 qwen4-35b-a3b-basalt-cuda-x86 same
```

Any OpenAI-compatible endpoint (the key is `$EVAL_KEY`, or the local models' key), greedy, the same requests for every model:

- **gsm8k**: the first 250 problems of GSM8K's test set, the final number checked exactly;
- **humaneval**: all 164 HumanEval problems; the model's code is executed only in a podman container with no network, a read-only root and no capabilities (`python:3.12-slim`, pinned by digest in `pins.json`); if the container fails, there is no HumanEval result rather than a partial one;
- **needle64k**, **needle200k**: five facts hidden at set depths in ~60K or ~190K tokens of the Omarchy manual, ten questions each, which catches a model or engine that loses its long context;
- **same**: twenty everyday prompts answered greedily and not scored; `--same-as` counts the answers identical to another engine serving the same weights, which catches an engine that serves a model wrong.

`N=20` limits each suite for a quick look. A label holds one model's answers (another model under the same label is refused), and a rerun asks again only what failed or is missing. Answers go to `$EVAL_DATA/quality/<label>/`, the summary to `results/quality/<label>.json`. The datasets are vendored in `quality/data/` with their checksums. Reasoning effort is `low` (`EVAL_EFFORT`; empty sends none).

## Running the voice track

One command per model (see `voice/README.md`):

```bash
voice/eval openrouter:meta/muse-ember-1.1:free ember
```

Claude on behalf of DHH
