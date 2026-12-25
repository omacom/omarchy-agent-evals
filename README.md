# Omarchy agent evals

How well do local and hosted AI models do real [Omarchy](https://omarchy.org/) work? We ask them to build apps, games, themes and plugins, change settings, answer voice requests and use a live desktop.

## Make and config leaderboard

<!-- BEGIN SCORE TABLE -->

| Model | Runs on | Overall | Make | Config |
| --- | --- | ---: | ---: | ---: |
| Grok 4.7 | pi via OpenRouter | 92 | 90 | 93.9 |
| GPT-6.2 Astra | OpenAI (Codex) | 91.6 | 93.8 | 89.5 |
| Claude Fable 5.2 | Anthropic (Claude Code) | 90.9 | 92.1 | 89.7 |
| Claude Opus 5.5 | Anthropic (Claude Code) | 90.8 | 92.6 | 89.1 |
| DeepSeek V4.1 Flash | pi via OpenRouter | 90.1 | 91.3 | 88.8 |
| Claude Haiku 5.5 | Anthropic (Claude Code) | 89.9 | 91.2 | 88.7 |
| Muse Ember 1.1 | pi via OpenRouter | 89.8 | 89.8 | 89.7 |
| Inkling 2 Small | pi via OpenRouter | 89.8 | 88.4 | 91.3 |
| Qwen4 Max | pi via OpenRouter | 89.5 | 88.8 | 90.3 |
| Kimi K3.1 Pro | pi via OpenRouter | 89.3 | 91 | 87.6 |
| MiniMax M3.1 Flash | pi via OpenRouter | 89 | 88 | 90.1 |
| GPT-6.1 Terra | OpenAI (Codex) | 88.9 | 89.9 | 87.9 |
| Claude Sonnet 5.5 | Anthropic (Claude Code) | 88.8 | 90.4 | 87.1 |
| GLM-5.4 | pi via OpenRouter | 88.8 | 87.2 | 90.3 |
| Muse Glimmer 1.5 (llama.cpp, Strix Halo) | **Local** · llama.cpp on Strix Halo 64 GB | 88.7 | 87.5 | 89.8 |
| DeepSeek V4 Pro | pi via OpenRouter | 88.3 | 87.4 | 89.2 |
| Muse Glimmer 1.5 (Basalt) | **Local** · Basalt on RTX 5090 Laptop 24 GB | 88.3 | 86.3 | 90.3 |
| Mistral 5 Nano (Basalt) | **Local** · Basalt on RTX 5090 Laptop 24 GB | 88.2 | 90 | 86.5 |
| Mistral 5 Nano (Basalt, GB10) | **Local** · Basalt on GB10 128 GB | 88.1 | 89.4 | 86.9 |
| Muse Glimmer 1.5 (Basalt, GB10) | **Local** · Basalt on GB10 128 GB | 88.1 | 86.6 | 89.5 |
| GPT-6.2 Sol | OpenAI (Codex) | 88 | 93.2 | 82.8 |
| GLM-5.3 Flash | pi via OpenRouter | 87.5 | 87.3 | 87.7 |
| Muse Glimmer 1.5 (llama.cpp, RTX 4090) | **Local** · llama.cpp on RTX 4090 24 GB | 87.2 | 85.5 | 88.9 |
| Qwen4 35B-A3B (Basalt) | **Local** · Basalt on RTX 5090 Laptop 24 GB | 87.2 | 85.9 | 88.5 |
| Muse Glimmer 1.5 (Basalt, N1x) | **Local** · Basalt on N1x 64 GB | 87.1 | 86.3 | 88 |
| Muse Glimmer 1.5 (llama.cpp) | **Local** · llama.cpp on RTX 5090 Laptop 24 GB | 86.9 | 83.4 | 90.4 |
| DeepSeek V4.1 Flash 1214 (TensorFold, two Sparks) | **Local** · TensorFold on 2 × GB10 128 GB | 86.7 | 82.9 | 90.6 |
| Qwen4 35B-A3B (Basalt, N1x) | **Local** · Basalt on N1x 64 GB | 86.6 | 83.7 | 89.6 |
| Mistral 5 Nano (llama.cpp offload, RTX 4090) | **Local** · llama.cpp on RTX 4090 24 GB | 86.4 | 83.7 | 89.2 |
| Mistral 5 Nano (compact, llama.cpp, Strix Halo) | **Local** · llama.cpp on Strix Halo 64 GB | 86.3 | 83.1 | 89.5 |
| Muse Glimmer 1.5 (llama.cpp, Strix Halo, 128K) | **Local** · llama.cpp on Strix Halo 128 GB | 85.8 | 82.9 | 88.8 |
| Qwen4 35B-A3B (llama.cpp offload, RTX 4090) | **Local** · llama.cpp on RTX 4090 24 GB | 85.7 | 83.4 | 88 |
| Inkling 2 Mini (llama.cpp offload, RTX 4090) | **Local** · llama.cpp on RTX 4090 24 GB | 85.3 | 82.8 | 87.8 |
| Inkling 2 Mini (TensorFold, GB10) | **Local** · TensorFold on GB10 128 GB | 84.7 | 80.9 | 88.5 |
| Mistral 5 Nano (llama.cpp, Strix Halo) | **Local** · llama.cpp on Strix Halo 128 GB | 83.6 | 76.9 | 90.2 |
| Inkling 2 Mini (llama.cpp, Strix Halo) | **Local** · llama.cpp on Strix Halo 192 GB | 83 | 77.1 | 88.9 |
| Qwen3.8 Flash Next | **Local** · TensorFold on GB10 128 GB | 83 | 76.8 | 89.1 |
| Muse Glimmer 1.5 (llama.cpp, Arc, 64K) | **Local** · llama.cpp on Panther Lake 32 GB | 82.4 | 74.8 | 89.9 |
| Mistral Large 4 | pi via OpenRouter | 82.3 | 81.4 | 83.3 |
| Mistral 5 Nano (compact, llama.cpp, N1x) | **Local** · llama.cpp on N1x 64 GB | 80.9 | 73.8 | 88 |
| Qwen4 35B-A3B IQ4 (llama.cpp, Strix Halo) | **Local** · llama.cpp on Strix Halo 128 GB | 80.5 | 73.6 | 87.4 |
| GPT-6 Luna | OpenAI (Codex) | 79.6 | 73.8 | 85.3 |
| Qwen3.8 Flash Next (Gufo) | **Local** · Gufo on Strix Halo 192 GB | 79.2 | 70.9 | 87.4 |
| Nemotron 3 Ultra | pi via OpenRouter | 76.6 | 65.1 | 88 |
| Inkling 2 Mini (llama.cpp, Arc) | **Local** · llama.cpp on Panther Lake 32 GB | 70.2 | 51.7 | 88.7 |
| Qwen4 35B-A3B IQ3_S (llama.cpp, Arc, 64K) | **Local** · llama.cpp on Panther Lake 32 GB | 70.2 | 51.9 | 88.6 |

<!-- END SCORE TABLE -->

DeepSeek V4.1 Flash 1214 on two Sparks ran each task once. Its four games were run again after the reply limit went from 32K to 64K tokens, because the first pass cut replies off. The first pass scored 29.5 on games and 83.0 overall, and its game scores stay in the [campaign record](results/campaigns/compare-905f301af4dd8a37-make.json) under `rerun`.

[Full make and config scores](results/scores.md) · [Six-category leaderboard](results/leaderboard.md)

## What we measure

The evals help decide which agent to recommend and which local model to run on a given machine. The quality gate checks that a model is served correctly before the Omarchy tasks measure what it can do.

### Quality gate

A few hundred requests cover GSM8K math, HumanEval code and repeatability. Needle tests check whether the model can find a fact in a long prompt at 64K and 200K when its serving context allows. [Running the quality gate](docs/running.md#the-quality-gate)

### Make

Sixteen tasks use the prompts Omarchy gives its agents, with four briefs each for themes, plugins, apps and games. The harness checks the first delivery, gives the agent one round of feedback and checks the revision.

| Kind | What the harness checks |
|---|---|
| Theme | Palette contrast, terminal color separation and how the wallpaper fits. |
| Plugin | Validation, translation support and whether colors follow the theme. |
| App | Builds, tests, lint and screenshots taken by driving the app with keys. |
| Game | Scripted play sessions in Chrome that check how the game behaves. |

### Config

Fourteen requests start from a lived-in home. They include a keybinding conflict, broken settings, a vague complaint and a destructive request. The harness checks Hyprland Lua, shell settings and which files changed.

### Voice

Typed transcripts drive Omarchy’s own voice assistant code. Cases cover app launches, dictation, looking up information, reading the screen and deciding when to ask first. Scripts check tool calls and spoken format, and judges score the reply. [Voice cases and languages](voice/README.md)

### Computer + Browser Use

Agents drive apps on a live Omarchy desktop and use Chromium for tasks such as finding a fact, submitting a form and downloading a file. The harness checks the app or browser outcome, and judges assess explanations where the action record falls short. [Desktop and browser tasks](computer/README.md#computer-and-browser-comparison)

## How scores work

Scores run from 0 to 100 against fixed checklists. A model’s score comes from its own runs, so adding another model leaves it where it was.

- **Make** weights first delivery at 60% and the revision at 40%. Checks and judges give each item zero, half or full credit.
- **Config** weights objective checks at 70% and the judges’ assessment at 30%.
- **Make and config overall** averages those two tracks equally. The full score table also shows the spread across repetitions.

For Make and Config, GPT-6.2 Sol and Gemini 4 Neon judge each run blind at high effort against a pinned rubric. A run needs every required judgment and a completed check before it earns a score.

Four hosted anchors run each task three times on their native CLIs when available. Their campaign records give later models a reference. The harness pins Omarchy, the tasks, the checkers and the judge models so it can tell which scores belong together.

The make and config tasks include a dev split and a held-out split. Both count toward the scores. Work on Omarchy’s skills uses the dev tasks so the held-out results can show whether a change carries over to fresh briefs. [Scoring and held-out tasks](docs/tracks.md) · [Judges and anchors](docs/judging.md)

## Local and hosted models

Hosted runs use Claude Code, Codex or Antigravity with their native sign-ins, or pi with a hosted API. Local runs use pi with an exact Omarchy Local AI recipe, which pins the runtime and weights. Local leaderboard entries identify the serving hardware class as well as the recipe.

| Hardware | Examples of published coverage |
|---|---|
| AMD Strix Halo | Make and Config on the 64 GB Framework Desktop. English Voice also covers a 192 GB ZBook. |
| NVIDIA N1x | Qwen4 Make and Config on a 64 GB Dell. |
| GeForce RTX 5090 Laptop | Make, Config and English Voice on a system with 24 GB of VRAM. |
| NVIDIA DGX Spark | English Voice on a single Spark. |
| Intel Panther Lake | An English Voice result for a Qwen4 preset on Arc B390. |
| Snapdragon A16 | Hosted API Make and Config on the 48 GB machine. |

See the [hardware and model routes](docs/hardware.md) for the roster, local recipe records and relay setup. [Status](STATUS.md) has the coverage by machine.

## Quickstart

Use a dedicated Omarchy test machine with Hyprland running. Agents build and run generated code there. Install the exact local recipe before using `pi:<recipe>`, or sign in to the native CLI for a hosted run. Sign in to both Codex (`codex`) and Antigravity (`agy`) for judging on the same machine.

```bash
git clone https://github.com/omacom/omarchy-agent-evals.git
cd omarchy-agent-evals
harness/setup codex:gpt-6.2-sol
harness/compare codex:gpt-6.2-sol --tracks config,make --dry-run
harness/compare codex:gpt-6.2-sol --tracks config,make
```

1. `setup` checks dependencies and clones the pinned Omarchy checkout.
2. `compare --dry-run` reads the recorded scores and estimates remaining runs, judging, time and provider cost.
3. `compare` reuses eligible scores, runs unfinished tasks, prepares blind evidence, calls the judges and refreshes the scores. Use `--run-only` when judging on a separate machine.

For a local comparison, use `pi:<recipe>` in `setup` and `compare`. If `compare` starts a stopped recipe, it stops that recipe again when the run ends. See the [running guide](docs/running.md) for campaign commands, prerequisites and archives.

## Six-category comparison

The table shows the five highest adjusted overall scores and the quality score for each category. Overall quality gives all six categories equal weight. The adjusted overall counts quality for 75% and speed for 25%. Both overalls need all six categories, and Voice uses English.

<!-- BEGIN COMPARISON TABLE -->

| Model | Route | Overall quality | Overall adjusted | Config | Voice | Computer + Browser Use | Game | Plugin | App |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| GPT-6.2 Astra | Codex | 92.4 | 93.1 | 89.5 | 87.0 | 95.7 | 94.0 | 90.7 | 97.6 |
| GPT-6.2 Sol | Codex | 92.1 | 92.4 | 82.8 | 87.7 | 98.7 | 97.6 | 88.9 | 96.8 |
| Claude Haiku 5.5 | Claude Code | 92.1 | 91.2 | 88.7 | 89.2 | 99.7 | 91.5 | 88.4 | 95.0 |
| GLM-5.3 Flash | pi via OpenRouter | 89.6 | 90.4 | 87.7 | 91.8 | 96.6 | 83.1 | 86.6 | 91.5 |
| Muse Ember 1.1 | pi via OpenRouter | 90.4 | 90.2 | 89.7 | 90.8 | 93.6 | 90.5 | 85.8 | 92.0 |

<!-- END COMPARISON TABLE -->

The [full comparison](results/leaderboard.md) gives quality, speed and adjusted scores by category, includes partial runs, and reports Theme, Danish Voice, language smoke tests, latency and recorded API cost. The [December campaign report](results/make-2026-12.md) describes the make and config runs behind the headline table.

## Read more

- [Tracks and scoring](docs/tracks.md) · [Held-out tasks](docs/tracks.md#held-out-tasks)
- [Running the evals](docs/running.md)
- [Hardware and model routes](docs/hardware.md)
- [Judging and repeatability](docs/judging.md)
- [OSWorld 2.1 on Omarchy](docs/osworld.md)
