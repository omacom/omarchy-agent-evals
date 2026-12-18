# Running the evals

## Compare a new model

Run from a dedicated benchmark machine, or use --machine with an eval checkout at the same revision on a claimed SSH host. A dry run reads the records already in this checkout and estimates the remaining model runs, judge sessions, time and provider cost.

    harness/compare codex:gpt-6.2-sol --machine dhh-dell-n1x-64 --dry-run
    harness/compare claude:claude-opus-5-5 --tracks config,make,voice --context 200000
    harness/compare agy:gemini-4-neon-high --tracks quality,config
    harness/compare pi:inkling-2-mini-llamacpp --first-pick
    harness/compare openrouter:deepseek/deepseek-v4.1-flash-1017 --endpoint http://127.0.0.1:11438/api/v1

Install the exact catalog recipe before benchmarking. Compare starts a stopped recipe for the run and stops only the recipe it started. Use --first-pick for a catalog first pick and --open-weight for an OpenRouter model whose weights are available and whose route is new to the roster. Use --context when the serving context is known and the route does not report it. The quality gate includes GSM8K, HumanEval and the reproducibility prompts. It adds the needles sized for the serving context.

See [hardware and model routes](hardware.md#relay-setup) for OpenRouter and two-Spark setups.

The Computer + Browser Use suite extends [#11](https://github.com/omacom/omarchy-agent-evals/pull/11) and needs the stacked suite changes. Use a dedicated Omarchy QEMU worker with a clean checkout at the browser pin. Pass its checkout as --computer-omarchy. Use --computer-host and --computer-endpoint with a separate worker and a keyless worker-loopback model relay. Its record retains the model machine and each trial retains the desktop worker and package fingerprint.

The command keeps eligible scored runs at the recorded pins and prepares blind evidence for unfinished runs. Use --run-only if the benchmark worker has no judge sign-ins. Use the existing judge-from workflow for make/config on a separate judging machine. Voice and desktop can resume in judging mode from their saved evidence. Keep the judging machine's credentials on that machine while models run on workers.

## Running a campaign

A campaign runs on a test machine with a desktop session, never on one that holds credentials it doesn't need: the agents run model-written code (builds, games in Chrome, hooks). Claim the machine first (`omabot machine claim`).

```bash
git clone <this repo> ~/omarchy-agent-evals && cd ~/omarchy-agent-evals
harness/setup claude:claude-opus-5-5 pi:qwen4-35b-a3b-llamacpp-cuda-x86   # clones the pinned Omarchy, lists anything missing

# One command each: runs, judging, the record, the scores, the archive.
harness/campaign 2026-12-anchors claude:claude-fable-5-2 agy:gemini-4-neon-high claude:claude-opus-5-5 codex:gpt-6.2-sol
harness/campaign 2026-12-rtx5090 pi:qwen4-35b-a3b-llamacpp-cuda-x86 pi:qwen4-35b-a3b-basalt-cuda-x86
```

The harness needs bwrap, lua, jq, ImageMagick (`magick`), Chromium or Google Chrome, Qt 6's qmllint, cmake, node, a running Hyprland session (`hyprctl` and `Hyprland --verify-config` are used), `playwright-cli`, `pi` and `omarchy-models` for local models, and `claude`, `agy` and `codex`, signed in, for cloud agents and judging. `setup` checks all of it and installs nothing.

Agents are `claude:<model>` (Claude Code), `codex:<model>`, `agy:<model>` (Antigravity) and `pi:<recipe>` (a local model served by omarchy-models, in pi with Omarchy's overlay, as `omarchy agent make --local-model` runs it). A local model runs alone: every model is stopped, it is started as installed, its raw serving speed is measured into the campaign's `speed/`, it does its runs one at a time, and it is stopped again. A cloud agent uses the machine's own sign-in, mounted into each run rather than copied, since a copy refreshes its token on its own and signs the machine out. The campaign refreshes it once before an agent's runs. Run names come from `harness/prefixes.json`, or from the model's name.

Variables (`harness/common.sh`): `EVAL_DATA` (default `./data`, untracked: campaigns, the pinned Omarchy clone, quality answers, archives), `OMARCHY_CLONE`, `EVAL_MACHINE` (the machine's name in results; default its hostname), `REPS` (3), `PARALLEL`, `JUDGES` ("codex agy"), `TASKS` (a subset, for smoke tests), `NO_JUDGE`, `NO_ARCHIVE`, `EVAL_ARCHIVE`, `EVAL_ARCHIVE_RSYNC`. A campaign is resumable: run the same command again and finished runs and judgments are kept; run it with more agents and they join it.

Make gets one 30-minute wall-clock budget from the opening turn through feedback. Config keeps its per-turn limit within the same 30-minute ceiling. The harness checks the files left at the deadline. For earlier 60-minute-per-turn runs, run `harness/archive-durations data/archive/*.tar.zst > results/legacy-task-durations.json` to recover the archived first-turn and last-turn timestamps. An archived run whose campaign record lacks the archive digest must match the original run ID and recorded agent-turn duration. Where timestamps are unavailable, the recorded agent-turn duration is the fallback. Longer runs stay in their original campaign records and need a new run for the leaderboards.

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

A turn that ends on a subscription or provider limit (a usage limit, a rate limit, a 429, an exhausted balance) is the service's failure, not the model's: `run` stops it unfinished and `bench` waits, 15 minutes more each time (`LIMIT_WAIT`, `LIMIT_RETRIES`), and makes the run again from the start, so a limit never shows up as a low score. API models' spend is what each provider billed per message, which pi records: `harness/spend` sums it per campaign, the leaderboard shows it per model, and `EVAL_BUDGET_USD` stops a machine starting new API runs once its campaigns have spent that much.

## Adding a new model

1. Gate it: `quality/run <label> <base-url> <model-id>` (below). A model that does badly on GSM8K or HumanEval, or loses facts in its context, is broken or weak, and the make track would spend hours finding that out.
2. Run its campaign on each machine class it's meant for: `harness/campaign <name> pi:<recipe>`. One local model is 30 runs, about 8–15 hours on a fast machine, plus 60 judge sessions (2 judges × 30 runs, about an hour).
3. `harness/scores` puts the model beside the anchors using the absolute scores already recorded in `results/campaigns/`. Run it without campaign arguments to refresh the README tables, then commit those tables and `results/` together. To regenerate just the README tables from the published `results/scores.json`, use `harness/scores --readme`.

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

One command per model (see [voice/README.md](../voice/README.md)):

```bash
voice/eval openrouter:meta/muse-ember-1.1:free ember
```
