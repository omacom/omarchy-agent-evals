# Quick mode

Run `harness/quick` on a disposable Omarchy QEMU worker with a live Hyprland session. Quick v1 runs twelve fixed tasks once, prints a table and writes a JSON record to `results/quick/`. It uses the existing automatic checkers and needs no judge sign-ins. Allow up to 30 minutes after preparing the worker and model.

Prepare the Make and Config checkout with `JUDGE_HERE= harness/setup`. Check out Omarchy separately at `computer.omarchy` in [harness/pins.json](../harness/pins.json). Set up the [keyless worker-loopback relay](hardware.md#relay-setup) for the model. Give OpenRouter credentials to the relay process on its own machine.

```bash
harness/quick openrouter:deepseek/deepseek-v4.1-flash-1017 \
  --endpoint http://127.0.0.1:11438/api/v1 --context 131072 \
  --computer-omarchy ~/computer-omarchy
```

For an already serving local recipe, use `pi:<recipe>` and the worker side of its `/v1` relay. Pass the selected variant's full token window as `--context`, the serving machine’s short hostname as `--model-host`, and the runtime's image digest as `--runtime-id`. Stream `harness/quick --sample-memory` from that same host to a file on the worker and use that path as `--memory-log`. Start the sampler before Quick, keep it running until the table prints, and synchronize the two machines’ clocks. The record identifies the serving host and runtime as operator-attested. Quick sends requests to the running recipe and leaves lifecycle management to the operator.

| Group | Quick v1 gate |
| --- | --- |
| Config | At least 4 of 6 tasks pass every automatic check. Keybind, keyboard layout, window rule, external monitor, broken bindings and missing bar. |
| Make | At least 2 of 3 first deliveries pass. Net speed plugin must validate, render and read network data. Stopwatch must build, pass tests and show the running state. Snake must run without errors and respond to play. Each delivery also needs at least 75% of its automatic checklist points. |
| Needle | Find the locker code at 10% depth with an input that fills at least 97% of the configured serving context. The context floor is 131,072 tokens. |
| Voice | Launch Obsidian through the expected recorded tool call and pass the spoken-format checker. |
| Computer | Leave the correct result visible in Omacalc and report it. |
| Speed | At least 25 tok/s on the short prompt, a measured decode rate after 32K, and a first token within 90 seconds on that prompt. |
| Memory | No new swap-outs or kernel OOM kills during the run. For a local recipe the gate uses the serving host. For a hosted model it uses the worker, since provider memory is unavailable. |

The speed probes finish before any agent task starts. They size prompts using the endpoint’s token counts and vary the prefix between runs to avoid cache reuse. The table labels each timing source. TensorFold reports first-token time directly. For llama.cpp and Basalt, server prompt-evaluation time estimates first-token time. If a metric is missing, Quick uses client elapsed time, which includes any queue and transport delay.

Config deliveries get the measured 32K prefill time plus 45 seconds, bounded to 65–125 seconds per task and by the 30-minute run limit. Quick uses the measured first-token time if prefill is unavailable and 65 seconds if neither is available. The table counts timeouts separately from check results. A missing Config or Make check fails the completion gate.

The record includes actual prompt sizes, sampled machine-wide peak RAM and VRAM where available, the largest gap between readings, peak swap already in use, changes to the swap and OOM counters, and the duration. The memory gate uses cumulative counters from before the first probe and after the last check. Swap-ins can come from pages evicted before the run. Logs and checker evidence stay under `data/quick/`, outside the full-suite scores.
