# Hardware and model routes

## The roster

`harness/roster.json` lists every model the track runs, by exact agent id, with its route and why it is here: the anchors, each lab's flagship and fast model, and the local models on their machine class in `best.toml`'s order. Routes:

- `claude:<model>`, `codex:<model>`, `agy:<model>`: the lab's own CLI, signed in on the test machine.
- `openrouter:<model>`, `fireworks:<model>`: an API model through pi. The key comes from `EVAL_OPENROUTER_KEY` / `EVAL_FIREWORKS_KEY` in the campaign's environment and is handed only to the agent's process for its turns; it is never written to the test machine, and `archive` blanks it from any file an agent wrote it into. It is still within reach of model-written code: the API model's own agent runs code in a process that holds it, and the sandbox shares the machine's processes, so any agent run by a campaign started with the key (Claude Code, Codex and local models included) could read it from the campaign's processes. Start API models in a campaign invocation of their own (a campaign is resumable, so it can be the same campaign), use a key whose spend is capped, and rotate it after a campaign.
- `pi:<recipe>`: a local model through omarchy-local-ai, scored per machine (the same recipe on two machines is two entries).

Which route a model takes is a rule, written into `roster.json` as `route_rule`: Anthropic's, OpenAI's and Google's frontier models run only through `claude`, `codex` and `agy`, never through OpenRouter. Open-weight models (`bucket: open_weight`, the ones OpenRouter lists with their Hugging Face weights) run through OpenRouter or Fireworks with no spend limit, three repetitions like the anchors. Closed models with no subscription CLI (`bucket: closed_api`: Grok, Qwen4 Max, Muse Ember) run through OpenRouter once each, under a per-machine cap.

## Relay setup

For OpenRouter, start the credential-only OpenRouter relay with OPENROUTER_API_KEY in its process environment. Forward its loopback port to the benchmark worker over SSH and pass the worker-side address as --endpoint. Pi on the worker uses a dummy token. Anthropic, OpenAI and Google frontier models use their subscription CLIs. The two-Spark recipes use the head Spark's model relay from the live desktop on a third machine. Claim both Sparks and the benchmark machine, then give Compare the worker-side relay with --model-host, --endpoint, --context and --runtime-id. For an offline dry run of a recipe on another machine, --context and --runtime-id supply the serving metadata without an SSH connection.

For a shared comparison budget, configure every OpenRouter relay with the same `--budget-ledger` and `--budget-usd`. Set each model's `--max-price INPUT OUTPUT` in dollars per million tokens and its maximum `--context` from the provider's catalog. The relay reserves against the context and the price limits before contacting the provider. It settles after a complete reply and includes the reported upstream inference cost for BYOK requests. `harness/spend --relay LEDGER` reports billed amounts and outstanding reservations. [OpenRouter provider price limits](https://openrouter.ai/docs/guides/routing/provider-selection#max-price)

## Local hardware matrix

When `results/local-matrix.toml` is present, `harness/scores` also writes `results/local.md`. The input pins the catalog revision and lists each recipe, serving host, context, quantization and runtime digest under `[[rows]]`. A pair uses the head as the serving host and names both machines in `deployment`. Add `short_tok_s` and `peak_memory` only with a matching `measurement` source. `catalog_defaults` names the first text pick per deployment, with an empty string for a machine that has no text pick. Add measured variants under distinct recipe IDs so runs with different weights have distinct identities.
