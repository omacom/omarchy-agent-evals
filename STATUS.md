# Status

As of 2026-12-10. README.md says how the benchmark works; this file says where it stands.

## Validated

Pinned to Omarchy quattro `70a1063c4f0184e467b6dc121ae8bf58cebb4a40` (2026-12-09), with rubric versions make `0183d16292e6`, config `5fbcdbb7333a` and checkers' version `97007bb96765` (`scores` prints them; a change to a rubric, the tasks, the judge layout, a judge or a checker changes them).

Five smoke campaigns on a test machine (RTX 5090 laptop, 128 GB) ran every piece end to end, and were deleted afterwards. The first:

- `setup` cloned the pinned Omarchy and checked the machine; `campaign` ran Claude Sonnet 5.5 on `game-snake` and `cfg-keyboard` twice, Claude Fable 5.2, Claude Opus 5.5 and GPT-6.2 Sol (Codex) on `cfg-keyboard`, and Qwen4 35B-A3B on llama.cpp (started, speed-probed at 175 tok/s decode and 24,650 tok/s prefill, run, stopped) on both tasks: every agent type except agy ran.
- The game runs went through Game Vibes Studio's prompt, the look tools ran offscreen inside the sandbox, the play-tests measured 60 fps, and `probe`, `check-make` and `check-config` scored them; `judge-prep` laid all nine runs out blind (a grep over the layout for agent and model names finds none), `judge claude` scored each run alone, twice (`PASS=2`), `tally`, `archive` (45 MB for nine runs, no credentials in it) and `restore` (sha256 checked), and `scores` worked end to end.
- The second, after a review, ran Sonnet on `game-snake`, `cfg-keyboard` and `cfg-hook` through the one-command `campaign` (judged, tallied, archived, scored), then `restore`d the archive: the agent's Hyprland Lua was evaluated inside the sandbox, the theme-set hook was exercised there, the judges ran with the rest of the campaign hidden, and the archive held no key or account record.
- A third, after a second review, ran Sonnet on `game-snake`, `cfg-webapp` and `cfg-hook` the same way: all three measured and scored with the run directory read-only to the agent's code, the webapp icon read inside the sandbox, every result stamped with the checkers' version, and no judge transcript left in the machine's home.
- A fourth and a fifth, after a third and a fourth review, ran Sonnet on `game-snake` and `cfg-hook`, then ran the same command again and restored the archive: both kept every judgment as it was, with nothing measured or judged twice, and every probe and result carried the current checkers' version.
- The quality gate ran on the same Qwen4 (8 items per suite: GSM8K 8/8, HumanEval 8/8 executed in the podman sandbox, needle at 64K 8/8).
- Stability, from far too few runs to settle anything: Sonnet's two repetitions scored 94.5 and 95.5 on `game-snake` (the measured items identical) and 85 and 88 on `cfg-keyboard`. The judge scoring the same run twice moved a make run's score by 0–5 points (one or two items by half a point) and a config run's by 0–3 (one judge point). Measured items didn't move at all. Each model's score is a mean over 66 runs, so the per-run noise shrinks a lot in it; the anchor campaign's three repetitions will say by how much, and if the judge's share is too noisy, `PASS=2` halves it at double the judging cost.

## The December campaign (running)

Started 2026-12-10 14:14 on the final task set: 17 dev tasks and 13 held-out (README.md, "Held-out tasks"), and the roster in `harness/roster.json`. Before it, one OpenRouter smoke campaign (DeepSeek V4.1 Flash on four held-out make tasks and `cfg-webapp`, deleted afterwards) ran the API route, measured the runs, judged them on the coordinator with both judges, and tallied: scores 88–98, $0.11–0.14 per make run and $0.003 per config run.

- `cph-fd-64` (Strix Halo, 64 GB): Claude Fable 5.2 and Opus 5.5 ×3 alongside each other, then Sonnet 5.5 and Haiku 5.5 ×1.
- `dhh-dell-n1x-64`: GPT-6.2 Sol ×3, then GPT-6.2 Astra, GPT-6.1 Terra and GPT-6 Luna ×1; beside them the dearer API models ×1, cheapest first, capped at $250 there (`EVAL_BUDGET_USD`).
- `dhh-a16-48`: the cheaper API models ×1, cheapest first, capped at $100 there.
- Judging runs on the coordinator as the runs are measured (`judge-loop`), read-only.
- Local models come after a machine's cloud and API runs, alone on it: the play-tests measure frame rates, and a model serving beside them would lower them. Inkling 2 Mini and Qwen4 on Gufo are installed on `cph-fd-64` and Inkling 2 Mini on TensorFold on `dhh-dell-n1x-64` for that, and stay installed. The RTX 5090 laptop and the Sparks join as the voice track frees them.
- The budget for this track is $400 of API and judge spend. Judges and the native CLIs run on subscriptions; `harness/spend` counts what the API models cost. The OpenRouter key's own usage can't measure this track, since the voice track spends from the same key.

## Gaps in this campaign

- **Gemini 4 Neon and Hydrogen.** Google's models run only through agy (`route_rule` in `roster.json`), and agy isn't signed in on any test machine (checked on `cph-fd-64` and `dhh-rm5090-128`), so both are gaps until it is: the Gemini anchor included. The agy judge works: it runs on the coordinator. No run went through OpenRouter for either.
- **A model rebooted a test machine.** GPT-6.2 Sol, on `fix-bar`, ran Omarchy's `omarchy-system-tiny off` with `PATH` reset to `/usr/bin:/bin`, which bypassed the stubs and reached the real `omarchy-system reboot`: `dhh-dell-n1x-64` rebooted at 14:50 and its campaigns stopped. `systemctl` (and the `reboot`, `poweroff`, `halt` and `shutdown` links to it), `systemd-run`, `loginctl` and `omarchy-system` are now stubbed at their real paths inside the sandbox too. A model could still reach logind over D-Bus directly (`busctl`, `gdbus`); a polkit rule on the test machines refusing power actions to the eval user would close that, and is a machine change for the maintainer.
- **The API key is within reach of model-written code.** It sits only in the environment of the processes that run pi, never on disk (`archive` blanks any copy an agent writes into its files), but the agent runs code it wrote in a process that holds it. The key used has no spend limit; a capped key for this track, rotated after it, closes that.
- **No local model on the Zenbook A16.** It is a Snapdragon (aarch64) machine with no GPU omarchy-local-ai supports, so nothing in `best.toml` runs there; it does API runs only.
- **dhh-sim4090-24** was unreachable and **dhh-dell-ptl-32** is out of service, so their machine classes have no local-model results.
- **Two checker versions in the first campaigns.** Review fixes to `check-make` and `check-config` (a crash on a theme with no accent, atomic writes) landed at about 14:40, while `mk-fable`, `mk-opus`, `mk-sol`, `mk-api-a` and `mk-api-b` were running, so their early runs were measured under the earlier checkers' version and `scores` leaves a campaign with two versions out. Once each has finished, its command is run again: that measures the early runs again under the current version (no model is called for a run that is done), and `judge-loop` judges what changed.
- **The key and the other agents.** The OpenRouter key was in the environment of the whole queue on `dhh-dell-n1x-64`, so the Codex runs there could have read it from the campaign's processes too; later queues start API models in invocations of their own.
- **Subscription limits.** A limit stops a run unscored and it is made again later; a weekly limit would stall the anchors until it resets.

## What's next

1. **The anchor campaign**, once this is reviewed: `harness/campaign <name> claude:claude-fable-5-2 agy:gemini-4-neon-high claude:claude-opus-5-5 codex:gpt-6.2-sol` on one test machine, 3 repetitions of all 22 tasks: 264 runs and 528 judge sessions. Roughly 8 hours of runs (three at a time per agent; cloud make runs take 3–8 minutes plus probing, config runs under a minute to a few) and 4–5 hours of judging, so a day of wall time. Its record is the reference every later model is scored against; its repetitions give the first real numbers for run-to-run stability.
2. **The local models, per machine class**, each a campaign of its own on a machine of that class (66 runs each, 7–12 hours for a model taking 15–35 minutes per make run, plus 132 judge sessions, about 2 hours), quality-gated first:
   - 128 GB and up (DGX Spark, RTX 5090 laptop, Ryzen AI Max 128 GB): Qwen3.8 Flash Next, Inkling 2 Mini, Qwen4 35B-A3B on llama.cpp and on Basalt; the GLM-5.3 Flash and DeepSeek V4.1 Flash pairs on two Sparks (models on the pair, the harness on a third machine: the head Spark has no room for builds and browsers beside a pair model).
   - 64 GB and smaller: the text picks from omarchy-local-ai's `best.toml` for each class.
3. **Re-judge, don't re-run**, whenever a rubric or a judge changes: `restore` the archives, judge, tally.

## Known gaps

- agy is installed but not signed in on the machine the smoke test used (it asks for a browser login), so neither the Gemini anchor nor the Gemini judge was exercised there, and `setup` can't tell a stale agy sign-in from a good one. The anchor campaign needs a machine where `agy -p` answers.
- The Zenbook A16 the smoke test was meant for has no `claude`, `agy` or `codex` and no sign-ins, and no local model set up. The RTX 5090 laptop, which has `claude` and `codex` signed in and Qwen4 installed, was used instead.
- `game_persists` (snake's saved high score) now also passes when the game's code saves a best: Omarchy's game frame saves nothing under the fixed seed the play-tests use, and saves no best for a round that scored nothing, which a scripted round can't avoid.
- The sandbox is for fidelity, not security (README.md, "What a run looks like to the agent"): stubs catch commands by name, and the filesystem, `/tmp`, the session bus and the processes are the machine's. Tightening it (a private `/tmp`, a PID namespace, the live Hyprland socket withheld) needs a run of every task to show nothing breaks.
- Cloud sign-ins are mounted into the runs and refreshed once before an agent's runs. Whether Claude Code and Codex can refresh a token onto a mounted file mid-campaign wasn't exercised (the token lasts about eight hours, longer than one agent's runs); a long-lived `claude setup-token` would take the question away.
- Config judge points sat between 5 and 7 for every agent on `cfg-keyboard`, where every check passed: the config judge is strict about messages, so config scores spread mostly through the checks. Worth reading the anchors' judge reasons before trusting the judge share there.

## Before this version

`results/history/2026-11-28/` holds the previous version's results: Bradley-Terry ratings, judged in groups, on quattro 7da2568 with #20203 (since merged). Its raw runs were lost before they reached a second machine, so it can't be re-scored on this scale, and its numbers are not comparable with these. It found the agents ranked Gemini 4 Neon, then Claude Sonnet 5.5 and Opus 5.5 together, then GPT-6.2 Sol, Inkling 2 Mini and GPT-6 Luna, and that a pair model leaves the head Spark no room for the agent's own work.

Claude on behalf of DHH
