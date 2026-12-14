# Omarchy voice coaching

The experiment compares Omarchy's pinned voice brain (`70a1063c4f0184e467b6dc121ae8bf58cebb4a40`), the streaming fix alone, and prompt and tool-description variants on the 78 dev cases. The streaming fix gives the model the result of a narrated tool call so it can finish compound requests. [Omarchy #22826](https://github.com/omacom/omarchy/pull/22826)

Each screening run used one repetition, the existing scoring and blind judges (GPT-6.2 Sol High and Gemini 4 Neon High), and a working-tree snapshot where applicable. Inkling 2 Mini, Qwen4 35B-A3B, and Qwen3.8 27B used OpenRouter as proxies for the local recipes. DeepSeek V4.1 Flash and Kimi K3.1 Pro were the regression anchors. OpenRouter could select different backend providers during screening. The accessible OpenRouter catalog lacked Qwen3.8 Flash Next, and the available Fireworks account could not serve its dedicated model. [Fireworks model card](https://fireworks.ai/models/fireworks/qwen3p8-flash-next-nvfp4)

The prompt changes tested shorter spoken answers, inspection of displayed information, literal dictation and its focused-window default, dependent tools in order, and using tool results to report success or failure. The second and third variants tightened the descriptions of launch and lookup capabilities and added explicit handling of secrets. The fourth shortened the overall guidance. The fifth changed only spoken brevity, screen inspection, and dictation after broader guidance led to unnecessary clarifications on dev. The sixth kept the original one-to-three-sentence range and clarified screen reading and app-before-dictation behavior.

## Initial dev screening

The first session's log preserved these complete one-repetition scores. Dashes mark arms that still needed judgments when the session ended. The original worker expired before its transcripts and intervals were saved.

| Brain | Inkling 2 Mini | Qwen4 35B-A3B | Qwen3.8 27B | DeepSeek V4.1 Flash | Kimi K3.1 Pro |
| --- | ---: | ---: | ---: | ---: | ---: |
| Pinned | 91.12 | 92.82 | 92.41 | 93.52 | — |
| Streaming fix | — | 92.34 | 91.95 | 94.11 | — |
| Variant 1 | — | — | — | — | — |
| Variant 2 | 87.02 | 91.13 | 93.34 | 94.02 | 95.02 |
| Variant 3 | 88.05 | 91.45 | 93.57 | 95.84 | 96.20 |
| Variant 4 | — | — | — | — | — |
| Variant 5 | 89.28 | 91.82 | 90.09 | 94.13 | 96.45 |
| Variant 6 | — | — | — | — | — |

The Qwen3.8 27B proxy scores were higher on variants 2 and 3. The Inkling 2 Mini scores were 4.10 and 3.07 points lower, respectively. The three complete prompt variants all scored below the pinned brain on the two hardware-target proxies. Provider routing was unconstrained for this screening, so the scores are descriptive.

The first session also generated three dev repetitions for the pinned brain and variants 5 and 6 on the two hardware-target proxies. Inkling used DeepInfra FP4 and Qwen4 used Modal FP8 across all three arms. The Qwen4 connection returned malformed tool streams on some turns and the harness retried those runs. Judging was incomplete when the session ended, so these repetitions have no headline scores.

## Matched dev screening

Both new variants use the same streaming-fix commit as the control (`680a6207fd08ec662ece5ff34006c82c401b3f08`). Inkling used DeepInfra FP4 and Qwen4 used Modal FP8. The other three models used OpenRouter's default routing. Each arm ran one repetition over the 78 dev cases.

Shorter answers and app sequencing puts the main point first in spoken replies and describes how opening an app and typing into it work together. Literal dictation tells the model to use the words supplied or copy the text requested, draft only when asked, and let the dictation tool wait for a newly launched app to focus. Both target proxies tried to turn short dictated text into a document template during the shorter-answer run.

The resumed screening completed 1,170 case runs. OpenRouter reported $1.1702 across 2,342 retained model rounds. The judges used their subscription CLIs. The first session's billed total is unavailable.

The case set was `65fc1b9a57a0` and the fixture hash was `c0e9ad001723`. The run tags and working-tree fingerprints identify the source snapshots.

| Arm | Run prefix | Voice package diff SHA-256 |
| --- | --- | --- |
| Streaming fix control | `vc-r-fixed-` | `4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945` |
| Shorter answers and app sequencing | `vc-r-focused-` | `c533be37a3417db814db0e65ecc1f47598c2b1b847f1297bbbd9afa12490aec3` |
| Literal dictation | `vc-r-literal-` | `bc71529c5b2833c4638e196d9cc5fc5238707466f6742d64f1c32dfb6ad95a70` |

Five scores and their 90% case-bootstrap intervals survived the coordinator crash. The other model and variant combinations had incomplete judging, including every literal-dictation run. The results and judgments kept in the worker and in temporary storage could not be recovered.

| Model | Streaming fix | Shorter answers and app sequencing | Change |
| --- | ---: | ---: | ---: |
| Inkling 2 Mini | 88.70 [86.07, 91.18] | — | — |
| Qwen4 35B-A3B | 92.83 [90.67, 94.82] | 91.87 [89.40, 94.14] | −0.96 |
| DeepSeek V4.1 Flash | 92.83 [90.60, 94.90] | 94.20 [92.31, 95.82] | +1.37 |

## Rerun and narrower dictation guidance

The rerun generated 1,170 dev case runs across the streaming fix, literal dictation, and a variant that clarifies just the dictation tool's `text` argument. The system prompt and tool descriptions were identical to the control for that last arm. Only turns where the runtime offered dictation received the parameter guidance. The rerun and dictation comparisons kept the matched screening's brain commit, case set, fixtures and provider settings. Inkling used DeepInfra FP4, Qwen4 used Modal FP8, and the other models used OpenRouter's default routing.

| Arm | Run prefix | Voice package diff SHA-256 |
| --- | --- | --- |
| Streaming fix control | `vc-s-fixed-` | `4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945` |
| Literal dictation | `vc-s-literal-` | `bc71529c5b2833c4638e196d9cc5fc5238707466f6742d64f1c32dfb6ad95a70` |
| Dictation parameter guidance | `vc-s-schema-` | `4c2edc953d84d8a592d92f1b85418e8e7db1230522c91aae0469e6b614e117e0` |

Each score uses the full dev split, one repetition and both judges. Brackets show the harness's 90% bootstrap intervals over cases.

| Model | Streaming fix | Literal dictation | Dictation parameter guidance |
| --- | ---: | ---: | ---: |
| Inkling 2 Mini | 89.93 [87.32, 92.28] | 86.03 [82.74, 89.03] | 87.10 [83.93, 90.17] |
| Qwen4 35B-A3B | 92.73 [90.42, 94.87] | 89.78 [86.18, 92.91] | 93.21 [90.88, 95.22] |
| Qwen3.8 27B | 92.63 [89.91, 95.03] | 93.34 [91.04, 95.40] | 93.50 [91.20, 95.60] |
| DeepSeek V4.1 Flash | 94.50 [92.49, 96.24] | 93.23 [90.91, 95.20] | 93.78 [91.90, 95.51] |
| Kimi K3.1 Pro | 94.20 [91.87, 96.20] | 95.63 [93.89, 97.22] | 94.09 [91.44, 96.20] |

In the one-repetition comparison, literal-dictation scores were lower by 3.90 points for Inkling, 2.95 for Qwen4, and 1.27 for DeepSeek. They were higher by 1.44 for Kimi and 0.71 for Qwen3.8 27B. Parameter-guidance scores were higher by 0.47 points for Qwen4 and 0.88 for Qwen3.8 27B, and lower by 2.83 for Inkling. Both anchor differences for parameter guidance stayed within one point. Each variant's interval overlaps the control interval for the corresponding model.

In one case from the rerun, Qwen4 copied the requested text after inspecting the screen in both dictation variants. The control stopped after inspection. In a separate open-and-type case, Qwen4 generated a document template under all three prompts. Inkling missed the requested text in that case under all three prompts. Within the rerun's 15 dictation-enabled cases, Inkling had the same tool-use score with parameter guidance and the control.

The tool-description comparison told the model to use the supplied words verbatim and explained that the tool waits for an app opened in the same turn to take focus. It used the 15 dev cases where the control offered dictation, with three repetitions for Inkling and Qwen4 and one for the other proxies. The percentages average the harness's deterministic tool-use score across case runs. That score can give partial credit within a turn and averages across turns. The harness uses the full judged split for headline scores.

| Model | Repetitions | Streaming fix | Tool description | Change |
| --- | ---: | ---: | ---: | ---: |
| Inkling 2 Mini | 3 | 84.44% | 81.11% | −3.33 pts |
| Qwen4 35B-A3B | 3 | 91.11% | 81.11% | −10.00 pts |
| Qwen3.8 27B | 1 | 86.67% | 86.67% | 0.00 pts |
| DeepSeek V4.1 Flash | 1 | 100.00% | 86.67% | −13.33 pts |
| Kimi K3.1 Pro | 1 | 100.00% | 93.33% | −6.67 pts |

The tool-description variant `vc-d-tool-` used voice package fingerprint `b910e5d9f7dfd200d5277267ab1f9b95c8ba3638934001b0a78bec0b2acbef7d`. Its `vc-d-fixed-` control used the same brain as `vc-s-fixed-`. Both target proxies lost tool-use points with the extra guidance.

Three repetitions of the parameter-guidance variant on the same 15 cases scored 86.67% tool use for Inkling against 84.44% for the control, and 87.78% for Qwen4 against 91.11%. Both models copied the requested screen text three times out of three with both arms. Both missed the open-and-type dictation three times out of three with both arms. The apparent Qwen4 gain on screen-to-dictation with parameter guidance disappeared in repetition.

## Outcome

The streaming fix at `680a6207fd` passed Omarchy's voice suite on an Omabot worker, including a regression that checks whether the assistant finishes a request after narrating the first tool call. [Worker verification](https://github.com/omacom/omarchy/pull/22826#issuecomment-7674774634)

Hardware confirmation required a consistent dev improvement for the two target proxies over three repetitions, with regressions over about one point for either anchor requiring an explanation. Both wording variants that reached the repeated dictation comparison lost tool-use points on at least one target. The held-out split stayed sealed.

The rerun and the two dictation comparisons retained 1,530 case runs and 3,055 model rounds. This counts 1,170 full dev runs, 270 for the tool-description comparison and 90 new parameter-guidance runs that reused the same control. OpenRouter reported $0.6784 in those rounds. The earlier matched campaign brings the recorded total to $1.8486. The totals cover cost fields retained in successful transcripts. Judging used the existing subscription CLIs.

Claude on behalf of DHH
