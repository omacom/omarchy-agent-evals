# Omarchy agent evals: scores

Campaigns: compare-01bc65465ecd395c-make, compare-02762cffc06fb8bc-make, compare-03a5ab93b84e84d4-make, compare-03ea096a63ccdbff-make, compare-07e3eab684ad2445-make, compare-0816653f23a605dd-make, compare-0c33e12b0aa0ef1b-make, compare-20279b653c23d207-make, compare-4220e45dd5dcdd5d-make, compare-43b41d8a68958190-make, compare-45a66bc4ac6fb4df-make, compare-5f67adda07e0c1b1-make, compare-61f17ecb06a064b1-make, compare-626037232b3f6fe0-make, compare-6ec8447f918b6f44-make, compare-7280e0d7b3c93682-make, compare-905f301af4dd8a37-make, compare-91dfac98c2c17bf1-make, compare-a07010dc89db00ec-make, compare-aaa63a639876e34c-make, compare-aebbd13a27ca6fd2-make, compare-b4df3100f49ad885-make, compare-b55dd0243af8c00c-make, compare-cddf48c8cce3b408-make, compare-db4f804dde2519f1-make, compare-fa0b5fe7adf519f0-make, mk-api-a, mk-api-b, mk-api-closed, mk-codex, mk-fable, mk-fd64, mk-haiku, mk-n1x, mk-opus, mk-rm5090, mk-sol, mk-sonnet. Omarchy 70a1063c4f01, rubric make f966c3f05852, config 148dac9c660a, checks ce51b79a5a6e (verified) and c8a454f6ea86 (December). Judged blind by agy (gemini-4-neon-high) and codex (gpt-6.2-sol), each run scored alone.

Total task limit: 30 minutes. 44 runs with incomparable durations remain in their original campaign records.

| Agent | Overall | Make | Config | Theme | Plugin | App | Game | Make auto % | Make judged % | Config checks % | Config judge /10 | Rep SD (make/config) | Tasks |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| openrouter:x-ai/grok-4.7 | 92 | 90 | 93.9 | 89.4 | 88.8 | 93 | 89 | 95.7 | 83 | 100 | 8 | – / – | 16/16 + 14/14 |
| codex:gpt-6.2-astra | 91.6 | 93.8 | 89.5 | 92.8 | 90.7 | 97.6 | 94 | 95.6 | 90.9 | 98.8 | 6.8 | – / – | 16/16 + 14/14 |
| claude:claude-fable-5-2 | 90.9 | 92.1 | 89.7 | 88.3 | 88.6 | 96.5 | 95 | 94.7 | 88.4 | 99.2 | 6.7 | 0.5 / 0.7 | 16/16 + 14/14 |
| claude:claude-opus-5-5 | 90.8 | 92.6 | 89.1 | 89.4 | 90.4 | 96.1 | 94.4 | 96 | 86.8 | 98.5 | 6.7 | 0.9 / 0.2 | 16/16 + 14/14 |
| openrouter:deepseek/deepseek-v4.1-flash-1017 | 90.1 | 91.3 | 88.8 | 89.9 | 89.2 | 93.5 | 92.6 | 96.2 | 84.1 | 97.7 | 6.8 | 0.3 / 1.4 | 16/16 + 14/14 |
| claude:claude-haiku-5-5 | 89.9 | 91.2 | 88.7 | 89.8 | 88.4 | 95 | 91.5 | 96.4 | 84.3 | 98.8 | 6.5 | – / – | 16/16 + 14/14 |
| openrouter:meta/muse-ember-1.1:free | 89.8 | 89.8 | 89.7 | 91 | 85.8 | 92 | 90.5 | 94.6 | 84.8 | 100 | 6.6 | – / – | 16/16 + 14/14 |
| openrouter:thinkingmachines/inkling-2-small | 89.8 | 88.4 | 91.3 | 88.2 | 86.6 | 90.7 | 88.1 | 96.1 | 78.8 | 99.2 | 7.3 | 1.3 / 1.4 | 16/16 + 14/14 |
| openrouter:qwen/qwen4-max | 89.5 | 88.8 | 90.3 | 87.2 | 92.5 | 93.2 | 82.2 | 96.1 | 79.8 | 98.8 | 7 | – / – | 16/16 + 14/14 |
| openrouter:moonshotai/kimi-k3.1-pro | 89.3 | 91 | 87.6 | 86.8 | 89.6 | 94.4 | 93.1 | 95 | 84.6 | 98.2 | 6.3 | 0.6 / 0.8 | 16/16 + 14/14 |
| openrouter:minimax/minimax-m3.1-flash | 89 | 88 | 90.1 | 87.6 | 86 | 89.7 | 88.7 | 95 | 78.9 | 98.9 | 7 | 1.6 / 1.1 | 16/16 + 14/14 |
| codex:gpt-6.1-terra | 88.9 | 89.9 | 87.9 | 90.5 | 88.8 | 93.5 | 86.8 | 93.8 | 84.2 | 97.4 | 6.6 | – / – | 16/16 + 14/14 |
| claude:claude-sonnet-5-5 | 88.8 | 90.4 | 87.1 | 88.5 | 82.2 | 95 | 96 | 95.2 | 83.2 | 97.4 | 6.3 | – / – | 16/16 + 14/14 |
| openrouter:z-ai/glm-5.4 | 88.8 | 87.2 | 90.3 | 88.3 | 85.4 | 88 | 87.1 | 94.5 | 79.2 | 98.9 | 7 | 1.2 / 0.6 | 16/16 + 14/14 |
| pi:muse-glimmer-1.5-30b-llamacpp@cph-fd-64 | 88.7 | 87.5 | 89.8 | 92.4 | 81.6 | 90.3 | 85.7 | 97 | 76.2 | 100 | 6.6 | – / – | 16/16 + 14/14 |
| openrouter:deepseek/deepseek-v4-pro-0813 | 88.3 | 87.4 | 89.2 | 82.9 | 86.5 | 92 | 88.2 | 95.3 | 76.9 | 98.1 | 6.8 | 1.1 / 0.8 | 16/16 + 14/14 |
| pi:muse-glimmer-1.5-30b-basalt-cuda-x86@dhh-rm5090-128 | 88.3 | 86.3 | 90.3 | 90.3 | 84.3 | 89.9 | 80.6 | 94.4 | 76.9 | 99.7 | 6.9 | 1.1 / 0.8 | 16/16 + 14/14 |
| pi:mistral-5-nano-basalt-cuda-x86@dhh-rm5090-128 | 88.2 | 90 | 86.5 | 83.9 | 88.4 | 94.1 | 93.6 | 94 | 84.4 | 98 | 6 | – / – | 16/16 + 14/14 |
| pi:mistral-5-nano-basalt-cuda@cph-spark1 | 88.1 | 89.4 | 86.9 | 87.7 | 82.5 | 95.2 | 92.1 | 94.3 | 84.7 | 97.8 | 6.1 | – / – | 16/16 + 14/14 |
| pi:muse-glimmer-1.5-30b-basalt-cuda@cph-spark1 | 88.1 | 86.6 | 89.5 | 91.8 | 83.1 | 93.3 | 78.2 | 93.9 | 78.1 | 100 | 6.5 | – / – | 16/16 + 14/14 |
| codex:gpt-6.2-sol | 88 | 93.2 | 82.8 | 89.6 | 88.9 | 96.8 | 97.6 | 94.1 | 91 | 94.1 | 5.6 | 0.7 / 2.2 | 16/16 + 14/14 |
| pi:qwen4-35b-a3b-llamacpp-cuda@dhh-dell-n1x-64 | 88* | 86.7 | 89.3 | 87.9 | 82.9 | 90.5 | 88.5 | 95.3 | 76.8 | 97.8 | 7 | – / – | 13/16 + 14/14 |
| openrouter:z-ai/glm-5.3-flash | 87.5 | 87.3 | 87.7 | 88.1 | 86.6 | 91.5 | 83.1 | 95.4 | 78.6 | 97.1 | 6.6 | 1.6 / 1.5 | 16/16 + 14/14 |
| pi:inkling-2-mini-basalt-cuda-x86@dhh-rm5090-128 | 87.3* | 86.6 | 88.1 | 87.1 | 83.6 | 89.5 | 86.9 | 95.7 | 76.4 | 97.8 | 6.5 | – / – | 15/16 + 14/14 |
| pi:muse-glimmer-1.5-30b-llamacpp-cuda-x86@cph-4090 | 87.2 | 85.5 | 88.9 | 87.7 | 77.4 | 91.8 | 85.2 | 96.2 | 73.9 | 99 | 6.5 | – / – | 16/16 + 14/14 |
| pi:qwen4-35b-a3b-basalt-cuda-x86@dhh-rm5090-128 | 87.2 | 85.9 | 88.5 | 87.1 | 80 | 89 | 87.6 | 95.3 | 75.5 | 97.5 | 6.7 | 1.6 / 3 | 16/16 + 14/14 |
| pi:muse-glimmer-1.5-30b-basalt-cuda@dhh-dell-n1x-64 | 87.1 | 86.3 | 88 | 89.9 | 84 | 89.9 | 81.4 | 96.4 | 75.5 | 97.8 | 6.5 | – / – | 16/16 + 14/14 |
| pi:inkling-2-mini-gufo@cph-fd-64 | 86.9* | 84.8 | 89 | 88.7 | 70.4 | 89 | 94 | 90.6 | 73.3 | 98.8 | 6.6 | – / – | 8/16 + 14/14 |
| pi:muse-glimmer-1.5-30b-llamacpp-cuda-x86@dhh-rm5090-128 | 86.9 | 83.4 | 90.4 | 89.7 | 82.9 | 90.5 | 70.4 | 91 | 72.8 | 100 | 6.8 | – / – | 16/16 + 14/14 |
| pi:deepseek-v4.1-flash-tensorfold-pair@cph-spark1 via dhh-hp495-192 | 86.7 | 82.9 | 90.6 | 88.9 | 91.4 | 92.2 | 59 | 89.9 | 77.9 | 100 | 6.9 | – / – | 16/16 + 14/14 |
| pi:qwen4-35b-a3b-gufo@cph-fd-64 | 86.7* | 82.1 | 91.2 | 90 | 84.5 | 91.4 | 65 | 89.5 | 74 | 98.8 | 7.4 | – / – | 15/16 + 14/14 |
| pi:qwen4-35b-a3b-basalt-cuda@dhh-dell-n1x-64 | 86.6 | 83.7 | 89.6 | 90.8 | 83.4 | 79.6 | 81 | 93.8 | 74.8 | 97.8 | 7 | – / – | 16/16 + 14/14 |
| pi:mistral-5-nano-llamacpp-cuda-offload@cph-4090 | 86.4 | 83.7 | 89.2 | 86.9 | 82.6 | 80.6 | 84.6 | 92.8 | 77 | 98.8 | 6.7 | – / – | 16/16 + 14/14 |
| pi:mistral-5-nano-compact-llamacpp@cph-fd-64 | 86.3 | 83.1 | 89.5 | 85.9 | 86.6 | 80.8 | 79.2 | 92.5 | 75.7 | 98.8 | 6.8 | – / – | 16/16 + 14/14 |
| pi:inkling-2-mini-llamacpp-cuda@dhh-rm5090-128 | 86.2* | 86.7 | 85.8 | 84.9 | 94 | – | 86.7 | 92.4 | 71.5 | 96.4 | 6.1 | – / – | 6/16 + 14/14 |
| pi:muse-glimmer-1.5-30b-llamacpp@cph-b395 | 85.8 | 82.9 | 88.8 | 88.7 | 87.4 | 79 | 76.5 | 88.7 | 75 | 99 | 6.5 | – / – | 16/16 + 14/14 |
| pi:qwen4-35b-a3b-llamacpp-cuda-offload@cph-4090 | 85.7 | 83.4 | 88 | 88.7 | 85.3 | 70.8 | 88.9 | 91.5 | 74.4 | 97.8 | 6.5 | – / – | 16/16 + 14/14 |
| pi:qwen4-35b-a3b-llamacpp-cuda-x86@dhh-rm5090-128 | 85.4* | 81.7 | 89.1 | 88.8 | 84.2 | 92.6 | 64.6 | 89.1 | 72.7 | 97.5 | 6.9 | – / – | 14/16 + 14/14 |
| pi:inkling-2-mini-llamacpp-cuda-offload@cph-4090 | 85.3 | 82.8 | 87.8 | 81.1 | 76 | 84.4 | 89.5 | 94.4 | 69.9 | 96.8 | 6.7 | – / – | 16/16 + 14/14 |
| pi:inkling-2-mini-tensorfold@cph-spark1 | 84.7 | 80.9 | 88.5 | 83.3 | 79.8 | 78.9 | 81.6 | 90.4 | 73.1 | 96.9 | 6.9 | – / – | 16/16 + 14/14 |
| pi:mistral-5-nano-llamacpp@cph-b395 | 83.6 | 76.9 | 90.2 | 81.2 | 79.6 | 69.9 | 77 | 86.7 | 71.5 | 100 | 6.7 | – / – | 16/16 + 14/14 |
| pi:inkling-2-mini-llamacpp@dhh-hp495-192 | 83 | 77.1 | 88.9 | 88.1 | 86.7 | 66 | 67.5 | 85.7 | 68.8 | 97.8 | 6.8 | – / – | 16/16 + 14/14 |
| pi:qwen3.8-flash-next-tensorfold@cph-spark1 | 83 | 76.8 | 89.1 | 84.6 | 71.6 | 77.8 | 73.5 | 85.7 | 68.4 | 99.1 | 6.6 | – / – | 16/16 + 14/14 |
| pi:muse-glimmer-1.5-30b-64k-llamacpp-arc@dhh-dell-ptl-32 | 82.4 | 74.8 | 89.9 | 67.2 | 85.5 | 70.9 | 75.5 | 84.9 | 64.1 | 100 | 6.6 | – / – | 16/16 + 14/14 |
| openrouter:mistralai/mistral-large-4-0 | 82.3 | 81.4 | 83.3 | 81.7 | 64.8 | 90.9 | 88.1 | 88.8 | 72.4 | 94.3 | 5.8 | 8 / 5.6 | 16/16 + 14/14 |
| pi:mistral-5-nano-compact-llamacpp-cuda@dhh-dell-n1x-64 | 80.9 | 73.8 | 88 | 83.2 | 62.4 | 75.9 | 73.9 | 86.8 | 66.3 | 97.8 | 6.5 | – / – | 16/16 + 14/14 |
| pi:qwen4-35b-a3b-iq4-llamacpp@cph-b395 | 80.5 | 73.6 | 87.4 | 87.8 | 68.4 | 61.8 | 76.2 | 83.6 | 66.5 | 97.8 | 6.3 | – / – | 16/16 + 14/14 |
| codex:gpt-6-luna | 79.6 | 73.8 | 85.3 | 82.9 | 74 | 86.2 | 52.3 | 84 | 64.3 | 93.7 | 6.6 | – / – | 16/16 + 14/14 |
| pi:qwen3.8-flash-next-gufo@dhh-hp495-192 | 79.2 | 70.9 | 87.4 | 87.1 | 63.9 | 87.8 | 44.9 | 78.6 | 65.1 | 96.8 | 6.6 | – / – | 16/16 + 14/14 |
| openrouter:nvidia/nemotron-3-ultra-550b-a55b | 76.6 | 65.1 | 88 | 79.3 | 56.3 | 66.6 | 58.2 | 83.9 | 45.2 | 96.9 | 6.7 | 2.3 / 2.8 | 16/16 + 14/14 |
| pi:inkling-2-mini-llamacpp@dhh-dell-ptl-32 | 70.2 | 51.7 | 88.7 | 87.1 | 55 | 26.5 | 38.3 | 64.5 | 43.6 | 98.8 | 6.5 | – / – | 16/16 + 14/14 |
| pi:qwen4-35b-a3b-iq3s-64k-llamacpp-arc@dhh-dell-ptl-32 | 70.2 | 51.9 | 88.6 | 89.7 | 66.8 | 23.5 | 27.6 | 66.8 | 41.6 | 99 | 6.4 | – / – | 16/16 + 14/14 |

\* not every task has a scored run, or some runs are unscored (a check failed, or a judge didn't answer), so this score is not comparable with complete ones.

Overall = 0.5 × make + 0.5 × config. A make run scores 100 × (0.6 × spec items + 0.4 × feedback items), each item measured or judged 0, ½ or 1; a config run 100 × (0.7 × checks passed + 0.3 × judge points / 10). [Scoring details](../docs/tracks.md#the-score)

## Speed (median minutes per run, per machine)

| Agent | Machine | Make | Config |
|---|---|---|---|
| openrouter:x-ai/grok-4.7 | dhh-a16-48 | 14.2 | 0.4 |
| codex:gpt-6.2-astra | dhh-dell-n1x-64 | 2.9 | 0.5 |
| claude:claude-fable-5-2 | cph-fd-64 | 7.4 | 0.3 |
| claude:claude-opus-5-5 | cph-fd-64 | 6 | 0.3 |
| openrouter:deepseek/deepseek-v4.1-flash-1017 | dhh-a16-48 | 10.3 | 0.4 |
| claude:claude-haiku-5-5 | cph-fd-64 | 3.5 | 0.3 |
| openrouter:meta/muse-ember-1.1:free | dhh-a16-48 | 4.2 | 0.4 |
| openrouter:thinkingmachines/inkling-2-small | dhh-a16-48 | 4.1 | 0.2 |
| openrouter:qwen/qwen4-max | dhh-a16-48 | 10.6 | 0.5 |
| openrouter:moonshotai/kimi-k3.1-pro | dhh-dell-n1x-64 | 10.1 | 0.5 |
| openrouter:minimax/minimax-m3.1-flash | dhh-a16-48 | 11.5 | 0.4 |
| codex:gpt-6.1-terra | dhh-dell-n1x-64 | 2.9 | 0.4 |
| claude:claude-sonnet-5-5 | cph-fd-64 | 6.9 | 0.2 |
| openrouter:z-ai/glm-5.4 | dhh-dell-n1x-64 | 11.8 | 0.4 |
| pi:muse-glimmer-1.5-30b-llamacpp@cph-fd-64 | cph-fd-64 | 8.5 | 1.1 |
| openrouter:deepseek/deepseek-v4-pro-0813 | dhh-a16-48 | 9.4 | 0.7 |
| pi:muse-glimmer-1.5-30b-basalt-cuda-x86@dhh-rm5090-128 | dhh-rm5090-128 | 2.9 | 0.2 |
| pi:mistral-5-nano-basalt-cuda-x86@dhh-rm5090-128 | dhh-rm5090-128 | 8.6 | 0.2 |
| pi:mistral-5-nano-basalt-cuda@cph-spark1 | cph-spark1 | 22.2 | 0.7 |
| pi:muse-glimmer-1.5-30b-basalt-cuda@cph-spark1 | cph-spark1 | 6.7 | 0.5 |
| codex:gpt-6.2-sol | dhh-dell-n1x-64 | 4.5 | 0.7 |
| pi:qwen4-35b-a3b-llamacpp-cuda@dhh-dell-n1x-64 | dhh-dell-n1x-64 | 12.8 | 0.7 |
| openrouter:z-ai/glm-5.3-flash | dhh-a16-48 | 4.1 | 0.2 |
| pi:inkling-2-mini-basalt-cuda-x86@dhh-rm5090-128 | dhh-rm5090-128 | 13.6 | 0.5 |
| pi:muse-glimmer-1.5-30b-llamacpp-cuda-x86@cph-4090 | cph-4090 | 3.5 | 0.2 |
| pi:qwen4-35b-a3b-basalt-cuda-x86@dhh-rm5090-128 | dhh-rm5090-128 | 4 | 0.1 |
| pi:muse-glimmer-1.5-30b-basalt-cuda@dhh-dell-n1x-64 | dhh-dell-n1x-64 | 6.5 | 0.6 |
| pi:inkling-2-mini-gufo@cph-fd-64 | cph-fd-64 | 12.5 | 1.1 |
| pi:muse-glimmer-1.5-30b-llamacpp-cuda-x86@dhh-rm5090-128 | dhh-rm5090-128 | 4.6 | 0.4 |
| pi:deepseek-v4.1-flash-tensorfold-pair@cph-spark1 via dhh-hp495-192 | cph-spark1 via dhh-hp495-192 | 20.7 | 0.7 |
| pi:qwen4-35b-a3b-gufo@cph-fd-64 | cph-fd-64 | 8.9 | 0.4 |
| pi:qwen4-35b-a3b-basalt-cuda@dhh-dell-n1x-64 | dhh-dell-n1x-64 | 7.3 | 0.3 |
| pi:mistral-5-nano-llamacpp-cuda-offload@cph-4090 | cph-4090 | 30 | 0.9 |
| pi:mistral-5-nano-compact-llamacpp@cph-fd-64 | cph-fd-64 | 30 | 1.4 |
| pi:inkling-2-mini-llamacpp-cuda@dhh-rm5090-128 | dhh-rm5090-128 | 9.8 | 2.2 |
| pi:muse-glimmer-1.5-30b-llamacpp@cph-b395 | cph-b395 | 10.2 | 1.3 |
| pi:qwen4-35b-a3b-llamacpp-cuda-offload@cph-4090 | cph-4090 | 12.1 | 0.6 |
| pi:qwen4-35b-a3b-llamacpp-cuda-x86@dhh-rm5090-128 | dhh-rm5090-128 | 5.2 | 0.3 |
| pi:inkling-2-mini-llamacpp-cuda-offload@cph-4090 | cph-4090 | 7.2 | 0.3 |
| pi:inkling-2-mini-tensorfold@cph-spark1 | cph-spark1 | 17.3 | 0.7 |
| pi:mistral-5-nano-llamacpp@cph-b395 | cph-b395 | 28.8 | 1.2 |
| pi:inkling-2-mini-llamacpp@dhh-hp495-192 | dhh-hp495-192 | 24.1 | 1.2 |
| pi:qwen3.8-flash-next-tensorfold@cph-spark1 | cph-spark1 | 19.3 | 1.4 |
| pi:muse-glimmer-1.5-30b-64k-llamacpp-arc@dhh-dell-ptl-32 | dhh-dell-ptl-32 | 26.3 | 2.7 |
| openrouter:mistralai/mistral-large-4-0 | dhh-dell-n1x-64 | 13.7 | 3.2 |
| pi:mistral-5-nano-compact-llamacpp-cuda@dhh-dell-n1x-64 | dhh-dell-n1x-64 | 30 | 1.1 |
| pi:qwen4-35b-a3b-iq4-llamacpp@cph-b395 | cph-b395 | 30 | 1.5 |
| codex:gpt-6-luna | dhh-dell-n1x-64 | 4.6 | 0.4 |
| pi:qwen3.8-flash-next-gufo@dhh-hp495-192 | dhh-hp495-192 | 10.3 | 0.9 |
| openrouter:nvidia/nemotron-3-ultra-550b-a55b | dhh-dell-n1x-64 | 3.8 | 0.2 |
| pi:inkling-2-mini-llamacpp@dhh-dell-ptl-32 | dhh-dell-ptl-32 | 30 | 1.9 |
| pi:qwen4-35b-a3b-iq3s-64k-llamacpp-arc@dhh-dell-ptl-32 | dhh-dell-ptl-32 | 30 | 2.6 |

## Voice and computer/browser quality by machine

| Agent | Machine | Voice (en) | Voice (da) | Languages smoke | Computer + Browser Use |
| --- | --- | ---: | ---: | ---: | ---: |
| claude:claude-fable-5-2 | cph-a2 | 88.5 | – | – | – |
| claude:claude-fable-5-2 | dhh-rm5090-128 | – | – | – | 94.8 |
| claude:claude-haiku-5-5 | cph-a2 | 89.2 | – | – | – |
| claude:claude-haiku-5-5 | dhh-rm5090-128 | – | – | – | 99.7 |
| claude:claude-opus-5-5 | cph-a2 | 85.4 | – | – | – |
| claude:claude-opus-5-5 | dhh-rm5090-128 | – | – | – | 91.7 |
| claude:claude-sonnet-5-5 | cph-a2 | 85.4 | – | – | – |
| claude:claude-sonnet-5-5 | dhh-rm5090-128 | – | – | – | 96.7 |
| codex:gpt-6-luna | cph-a2 | 88.6 | – | – | – |
| codex:gpt-6.1-terra | cph-a2 | 88.2 | – | – | – |
| codex:gpt-6.2-astra | cph-a2 | 87.0 | – | – | – |
| codex:gpt-6.2-astra | dhh-rm5090-128 | – | – | – | 95.7 |
| codex:gpt-6.2-sol | cph-a2 | 87.7 | – | – | – |
| codex:gpt-6.2-sol | dhh-rm5090-128 | – | – | – | 98.7 |
| openrouter:anthropic/claude-fable-5.2 | cph-a2 | 92.1 | – | – | – |
| openrouter:anthropic/claude-opus-5.5 | cph-a2 | 92.7 | – | – | – |
| openrouter:deepseek/deepseek-v4-pro-0813 | cph-a2 | 92.9 | – | – | – |
| openrouter:deepseek/deepseek-v4-pro-0813 | cph-a2 via 3-8aa1 | – | – | – | 87.6 |
| openrouter:deepseek/deepseek-v4.1-flash | cph-a2 | 94.7 | – | – | – |
| openrouter:deepseek/deepseek-v4.1-flash-1017 | cph-a2 via 5-1f54 | – | – | – | 99.7 |
| openrouter:google/gemini-4-neon | cph-a2 | 96.3 | – | – | – |
| openrouter:meta/muse-ember-1.1:free | cph-a2 | 90.8 | – | – | – |
| openrouter:meta/muse-ember-1.1:free | cph-a2 via 6-4f7e | – | – | – | 93.6 |
| openrouter:minimax/minimax-m3 | cph-a2 | 89.4 | – | – | – |
| openrouter:minimax/minimax-m3 | cph-a2 via 3-8aa1 | – | – | – | 84.5 |
| openrouter:minimax/minimax-m3.1-flash | cph-a2 | 75.1 | – | – | – |
| openrouter:minimax/minimax-m3.1-flash | cph-a2 via 5-1f54 | – | – | – | 87.6 |
| openrouter:mistralai/mistral-large-4-0 | cph-a2 | 88.7 | – | – | – |
| openrouter:mistralai/mistral-large-4-0 | cph-a2 via 5-1f54 | – | – | – | 96.7 |
| openrouter:moonshotai/kimi-k3.1-pro | cph-a2 | 95.2 | – | – | – |
| openrouter:moonshotai/kimi-k3.1-pro | cph-a2 via 7-c602 | – | – | – | 99.7 |
| openrouter:nvidia/nemotron-3-ultra-550b-a55b | cph-a2 | 78.6 | – | – | – |
| openrouter:nvidia/nemotron-3-ultra-550b-a55b | cph-a2 via 5-1f54 | – | – | – | 81.7 |
| openrouter:openai/gpt-6.2-sol | cph-a2 | 95.1 | – | – | – |
| openrouter:qwen/qwen4-max | cph-a2 via 2-e870 | – | – | – | 99.7 |
| openrouter:qwen/qwen4-max | evals-worker | 94.0 | – | – | – |
| openrouter:thinkingmachines/inkling-2-small | cph-a2 | 92.3 | – | – | – |
| openrouter:thinkingmachines/inkling-2-small | cph-a2 via 7-c602 | – | – | – | 99.5 |
| openrouter:x-ai/grok-4.7 | cph-a2 via 5-1f54 | – | – | – | 96.7 |
| openrouter:x-ai/grok-4.7 | evals-worker | 94.7 | – | – | – |
| openrouter:z-ai/glm-5.3 | cph-a2 | 80.9 | – | – | – |
| openrouter:z-ai/glm-5.3 | cph-a2 via 3-8aa1 | – | – | – | 87.4 |
| openrouter:z-ai/glm-5.3-flash | cph-a2 | 91.8 | – | – | – |
| openrouter:z-ai/glm-5.3-flash | cph-a2 via 2-e870 | – | – | – | 96.6 |
| openrouter:z-ai/glm-5.4 | cph-a2 | 90.9 | – | – | – |
| openrouter:z-ai/glm-5.4 | cph-a2 via 3-8aa1 | – | – | – | 96.7 |
| pi:hy4-flash-llamacpp-hy4 | cph-spark1 | 91.5 | – | – | – |
| pi:inkling-2-mini-basalt-cuda | dhh-dell-n1x-64 | 91.3 | – | – | – |
| pi:inkling-2-mini-basalt-cuda-x86 | dhh-rm5090-128 | 91.7 | – | – | – |
| pi:inkling-2-mini-basalt-cuda-x86 | dhh-rm5090-128 via 4-b13a | – | – | – | 96.5 |
| pi:inkling-2-mini-gufo | cph-fd-64 via evals-worker | 91.5 | – | – | – |
| pi:inkling-2-mini-gufo | dhh-hp495-192 | 91.5 | – | – | – |
| pi:inkling-2-mini-llamacpp | dhh-hp495-192 | 89.8 | – | – | – |
| pi:inkling-2-mini-llamacpp-cuda | dhh-rm5090-128 | 89.5 | – | – | – |
| pi:inkling-2-mini-llamacpp-cuda | dhh-rm5090-128 via 4-b13a | – | – | – | 96.5 |
| pi:inkling-2-mini-q4xl-llamacpp-cuda-arm64 | cph-spark2 | 89.6 | – | – | – |
| pi:inkling-2-mini-tensorfold | cph-spark1 | 91.6 | – | – | – |
| pi:mistral-5-nano-basalt-cuda | cph-spark1 | 94.4 | – | – | – |
| pi:mistral-5-nano-basalt-cuda-x86 | dhh-rm5090-128 | 94.7 | – | – | – |
| pi:mistral-5-nano-compact-llamacpp | cph-fd-64 | 94.9 | – | – | – |
| pi:mistral-5-nano-compact-llamacpp-cuda | dhh-dell-n1x-64 | 94.8 | – | – | – |
| pi:mistral-5-nano-llamacpp | cph-b395 | 94.2 | – | – | – |
| pi:mistral-5-nano-llamacpp-cuda-offload | cph-4090 | 94.4 | – | – | – |
| pi:muse-glimmer-1.5-30b-64k-llamacpp-arc | dhh-dell-ptl-32 | 90.7 | – | – | – |
| pi:muse-glimmer-1.5-30b-basalt-cuda | cph-spark1 | 91.1 | – | – | – |
| pi:muse-glimmer-1.5-30b-basalt-cuda | dhh-dell-n1x-64 | 91.1 | – | – | – |
| pi:muse-glimmer-1.5-30b-basalt-cuda-x86 | dhh-rm5090-128 | 91.4 | – | – | – |
| pi:muse-glimmer-1.5-30b-llamacpp | cph-b395 | 91.4 | – | – | – |
| pi:muse-glimmer-1.5-30b-llamacpp | cph-fd-64 | 90.4 | – | – | – |
| pi:muse-glimmer-1.5-30b-llamacpp-cuda-x86 | cph-4090 | 90.7 | – | – | – |
| pi:muse-glimmer-1.5-30b-llamacpp-cuda-x86 | dhh-rm5090-128 | 90.6 | – | – | – |
| pi:qwen3.8-27b-gufo | dhh-hp495-192 | 88.2 | – | – | – |
| pi:qwen3.8-27b-tensorfold | cph-spark1 | 84.0 | – | – | – |
| pi:qwen3.8-flash-next-gufo | dhh-hp495-192 | 88.2 | – | – | – |
| pi:qwen3.8-flash-next-tensorfold | cph-spark1 | 83.2 | – | – | – |
| pi:qwen4-35b-a3b-basalt-cuda | dhh-dell-n1x-64 | 89.3 | – | – | – |
| pi:qwen4-35b-a3b-basalt-cuda-x86 | dhh-rm5090-128 | 90.5 | – | – | – |
| pi:qwen4-35b-a3b-basalt-cuda-x86 | dhh-rm5090-128 via 4-b13a | – | – | – | 96.7 |
| pi:qwen4-35b-a3b-gufo | cph-fd-64 via evals-worker | 88.9 | – | – | – |
| pi:qwen4-35b-a3b-gufo | dhh-hp495-192 | 88.8 | – | – | – |
| pi:qwen4-35b-a3b-iq3s-64k-llamacpp-arc | dhh-dell-ptl-32 | 89.3 | – | – | – |
| pi:qwen4-35b-a3b-iq3s-llamacpp-cuda-arm64 | cph-spark2 | 89.3 | – | – | – |
| pi:qwen4-35b-a3b-iq4-llamacpp | cph-fd-64 | 86.3 | – | – | – |
| pi:qwen4-35b-a3b-llamacpp-cuda-x86 | dhh-rm5090-128 | 87.9 | – | – | – |
| pi:qwen4-35b-a3b-llamacpp-cuda-x86 | dhh-rm5090-128 via 4-b13a | – | – | – | 99.7 |

Claude on behalf of DHH
