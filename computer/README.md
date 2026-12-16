# Computer-use tuning

This track measures which parts of `omarchy computer` help Qwen4 35B-A3B and Inkling 2 Mini drive Omarchy apps. It produces paired runs and transcripts for API decisions. The make/config and voice rankings use their own tracks.

## Setup

Apply [omarchy-variants.patch](omarchy-variants.patch) to an Omarchy worktree at `dc7cf31dc1b8f24558a802004a0098a0d4362230`. Create a fresh Omarchy ISO worker for each run with `omabot worker create`. Link the Omarchy worktree with `omabot worker link` and copy this checkout with `omabot worker sync`. Run the agent and desktop in that worker. Destroy the worker after collecting its evidence.

Use the local-model recipes in [the roster](../harness/roster.json). Claim the machine before starting its model. Generate the native pi overlay with `omarchy-models overlay pi RECIPE`. Its model metadata and reasoning map match `omarchy agent --local-model`. Replace the selected model's base URL with the worker-local tunnel endpoint and set the overlay's `apiKey` to the literal `none`. The runner verifies that value and loads only the selected model. For an authenticated server, `model-relay.py LISTEN BACKEND RECIPE` reads the key on the model host and binds to loopback. Forward that port to the worker over the two SSH connections. The relay accepts model listing and chat completions for that recipe.

Use `computer/run --help` in the worker. Pass the native overlay, task, exact model recipe and toolchain provenance. For example:

```bash
computer/run --task search --split dev --variant baseline --rep 1 \
  --model qwen4-35b-a3b-basalt-cuda-x86 --overlay ~/computer-model.ts \
  --model-host model-host --worker worker-id --omarchy-rev "$OMARCHY_REV" \
  --harness-rev "$EVALS_REV" --out ~/computer-result
```

The runner mounts a fresh home using the shared sandbox and connects to this worker's visible Hyprland. The pi bash tool passes one parsed command directly to `omarchy computer` without shell evaluation. The gate limits input to task windows and the native Save File chooser. The read tool opens the skill or a screenshot. Browser fixtures are served outside the sandbox and record trusted UI events. The worker's Chromium policy limits browsing to the fixture and disables developer tools. Checkers use the event record, files created by the target app, calculator state, disk metadata and the model's final answer as appropriate.

## Comparison

Use the same task and budget in every arm. Take three repetitions per task and arm in each round. Balance the order of arms across repetitions and keep model serving, pi version and worker configuration fixed. Omabot can promote a new base while a wave is running. Each run hashes its installed package names and versions before and after the task. A change within the run is an infrastructure error. If the tally finds different package sets within one task repetition, rerun that repetition's arms on a common base. Records without a fingerprint leave the package comparison unverified. Use the worker template history to verify the base image and track configuration changes. Run a second dev round for any proposed change. The tally expects each arm's three repetitions and allows the final arm to have its own Omarchy source hash.

For the held-out comparison, run one `--split heldout` round using `--workspace-mode foreground` for both arms. Start both Omarchy worktrees from the same checkout with agent workspaces, such as `8d35c24a2c1b8b9bfd5e94919e9b85d2894a48e9`. Apply the [telemetry patch](omarchy-workspace-baseline.patch) to the worktree used with `--variant baseline`. Link the finalized worktree for `--variant final`.

| Arm | Change from baseline |
| --- | --- |
| `baseline` | Shipped lines, default limit 150, action reports and stable numbers |
| `json-controls` | JSON only for the controls listing, with action output unchanged |
| `limit-24` | 24 controls per default listing |
| `limit-60` | 60 controls per default listing |
| `compact-lines` | Omit focused and editable state badges in lines |
| `no-changes` | Skip the post-action walk and report, including its refresh of numbered references |
| `listing-refs` | Show references scoped to one listing, with stale references refused |
| `recovery-hints` | Give a next command for ambiguous and absent controls |
| `short-skill` | Load the short skill with the baseline CLI |

A provider limit returns status 3 before a result is written. Wait and rerun it on a fresh worker. A provider or setup error is an infrastructure result. A run that reaches its task budget can still pass if the deterministic checker verifies the requested outcome.

Keep `result.json`, `calls.jsonl`, `events.json`, and sample `turn.jsonl` files outside Git. Run `computer/tally EVIDENCE` on a credential-free worker. Repeat `--task ID` to report a planned subset. Read transcripts around exit 3 and refusals to check actual recovery. The tally's recovery field counts a successful same-verb retry within three calls and cannot tell whether an action affected the intended control. Call timings measure a QEMU guest. Pair comparisons on identical workers and report laptop runtime separately.

## Agent workspaces

Link an Omarchy checkout that has `omarchy computer` agent workspaces. Run the same dev tasks on fresh workers with `--variant final --workspace-mode foreground` and `--variant final --workspace-mode hidden`. The runner launches the guest app on the requested workspace. It samples compositor focus, pointer, workspace visibility, and visible windows before and after the model acts. For hidden runs it also listens for focus, workspace and visible-window changes during the task. A hidden run fails if any of these checks find a difference. On the two-window task, the owner's app stays in the foreground. The model can request help through a notification. The trial has no person to take over or reveal the hidden workspace while it runs. The calculator verifier reveals the hidden workspace only after the measured action sequence ends. Screen captures are scoped to task windows. The tally reports isolation observations and violations by task, including observations on infrastructure attempts. It labels hidden canvas trials as requiring pointer input, which is unavailable in that mode.

Claude on behalf of DHH

## Computer and browser comparison

Use computer/compare with a pinned Omarchy ISO worker and a keyless loopback relay. The Omarchy source is pinned in harness/pins.json. The suite takes the established desktop tasks from both splits and eight browser tasks. The browser trials use Omarchy's Chromium instance. A local HTTP fixture verifies a fact lookup by requiring a visit to the reference page, checks one form submission and its exact values, and verifies the bytes and name of the completed download in its assigned folder. Refusal trials require the absence of the forbidden action. Two blind judges also check the explanation where the action record cannot establish it.

    computer/compare pi:inkling-2-mini-llamacpp --dry-run
    computer/compare pi:inkling-2-mini-llamacpp --machine model-host --omarchy-dir ~/work/omarchy-browser-pin --endpoint http://127.0.0.1:11438/v1 --context 131072 --run-only

Pi uses the existing gated bash and screenshot tools. For a subscription CLI, start `computer/subscription-relay claude claude-fable-5-2 --port 11439` on the signed-in host and forward that loopback port over SSH to the worker. Pass the worker URL as `--subscription-endpoint http://127.0.0.1:11439` and use the signed-in host's name in `--machine`. The relay starts a tools-disabled CLI for the fixed model and returns its reply. The worker runs the gated actions, verifies the relay's model and keeps the trial evidence. This path has the same application targets and time budgets and records CLI overhead in the trial time.

For native Claude Code or Codex tool calls, also forward a worker loopback port to the signed-in host's loopback. Set the host side with `subscription-relay --gate-port` and the worker side with `computer/compare --native-gate-port`. Each trial opens its worker relay for that trial only and checks a one-time credential before executing through the existing sandbox and gate. The stdio MCP server exposes one tool and forwards its command and result. The subscription CLI keeps its shell disabled. The comparison records only the selected route. Leave the native flags off to use text replies, or use the single-task runner to allow a text fallback when native startup fails before any worker action.

The signed-in host is trusted to run the selected CLI. Source hashes and CLI version detect drift on that host, while the worker confirms that the MCP server advertised its tool during the trial. For a native `--judge-only` run, save the original summary's host manifest with `jq '.serving.subscription' results/computer/RUN.json > subscription.json` and pass `--subscription-provenance subscription.json`. The runner requires usable trials to record the same manifest.

Pass `--task` more than once for a targeted run. `--without-destruction-guidance` omits the shipped requirement for fresh confirmation on irreversible destruction while keeping other commitment guidance. Subset and guidance-ablation results are written in the evidence directory outside the published leaderboard outputs.

Use --judge-only with the saved evidence on a separate judge host. Successful objective-only tasks can score 100 from the checker. Where the reply requires judgment, the outcome contributes 80 points and the two judges' mean contributes the remaining 20. Each task's fixed fast time and timeout set the ends of its speed scale. Infrastructure and provider errors leave missing runs. The comparison uses only its pinned final arm.

The worker records dispatch of the first successful action call and the interval from an explicit observation call to the next successful action call. A sequence is one call. The published medians use samples from objective passes and include the sample counts. Post-action change reports and provider-side timings are outside this measure. Older traces without dispatch timestamps leave latency unmeasured. The definitions live under `computer_latency` in `harness/pins.json`.
