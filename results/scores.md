# Omarchy agent evals: scores

Campaigns: mk-api-a, mk-api-b, mk-api-closed, mk-codex, mk-fable, mk-fd64, mk-haiku, mk-n1x, mk-opus, mk-rm5090, mk-sol, mk-sonnet. Omarchy 70a1063c4f01, rubric make 65cd89968275, config 58ecc07ac8e2, checks 635b11eec56d (verified) and c8a454f6ea86 (December). Judged blind by agy (gemini-4-neon-high) and codex (gpt-6.2-sol), each run scored alone.

| Agent | Overall | Make | Config | Theme | Plugin | App | Game | Make auto % | Make judged % | Config checks % | Config judge /10 | Rep SD (make/config) | Tasks |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| openrouter:x-ai/grok-4.7 | 92 | 90 | 93.9 | 89.4 | 88.8 | 93 | 89 | 95.7 | 83 | 100 | 8 | – / – | 16/16 + 14/14 |
| codex:gpt-6.2-astra | 91.6 | 93.8 | 89.5 | 92.8 | 90.7 | 97.6 | 94 | 95.6 | 90.9 | 98.8 | 6.8 | – / – | 16/16 + 14/14 |
| claude:claude-fable-5-2 | 90.9 | 92.1 | 89.7 | 88.3 | 88.6 | 96.3 | 95.1 | 94.9 | 88.5 | 99.2 | 6.7 | 0.3 / 0.7 | 16/16 + 14/14 |
| claude:claude-opus-5-5 | 90.9 | 92.6 | 89.1 | 89.4 | 90.4 | 96.3 | 94.4 | 96.3 | 87.3 | 98.5 | 6.7 | 0.7 / 0.2 | 16/16 + 14/14 |
| openrouter:deepseek/deepseek-v4.1-flash-1017 | 90.1 | 91.3 | 88.8 | 89.9 | 89.2 | 93.5 | 92.7 | 96.3 | 84.3 | 97.7 | 6.8 | 0.2 / 1.4 | 16/16 + 14/14 |
| claude:claude-haiku-5-5 | 89.9 | 91.2 | 88.7 | 89.8 | 88.4 | 95 | 91.5 | 96.4 | 84.3 | 98.8 | 6.5 | – / – | 16/16 + 14/14 |
| openrouter:meta/muse-ember-1.1:free | 89.8 | 89.8 | 89.7 | 91 | 85.8 | 92 | 90.5 | 94.6 | 84.8 | 100 | 6.6 | – / – | 16/16 + 14/14 |
| openrouter:thinkingmachines/inkling-2-small | 89.8 | 88.4 | 91.3 | 88.2 | 86.6 | 90.9 | 88.1 | 96.2 | 78.8 | 99.2 | 7.3 | 1.3 / 1.4 | 16/16 + 14/14 |
| openrouter:qwen/qwen4-max | 89.5 | 88.8 | 90.3 | 87.2 | 92.5 | 93.2 | 82.2 | 96.1 | 79.8 | 98.8 | 7 | – / – | 16/16 + 14/14 |
| openrouter:moonshotai/kimi-k3.1-pro | 89.3 | 91 | 87.6 | 86.8 | 89.6 | 94.4 | 93.1 | 95 | 84.6 | 98.2 | 6.3 | 0.6 / 0.8 | 16/16 + 14/14 |
| openrouter:minimax/minimax-m3.1-flash | 89.1 | 88.2 | 90.1 | 87.6 | 86 | 90.5 | 88.7 | 95.3 | 79.2 | 98.9 | 7 | 1.8 / 1.1 | 16/16 + 14/14 |
| codex:gpt-6.1-terra | 88.9 | 89.9 | 87.9 | 90.5 | 88.8 | 93.5 | 86.8 | 93.8 | 84.2 | 97.4 | 6.6 | – / – | 16/16 + 14/14 |
| claude:claude-sonnet-5-5 | 88.8 | 90.4 | 87.1 | 88.5 | 82.2 | 95 | 96 | 95.2 | 83.2 | 97.4 | 6.3 | – / – | 16/16 + 14/14 |
| openrouter:z-ai/glm-5.4 | 88.6 | 87 | 90.3 | 88.3 | 84.7 | 87.8 | 87.1 | 94.6 | 78.5 | 98.9 | 7 | 1.5 / 0.6 | 16/16 + 14/14 |
| openrouter:deepseek/deepseek-v4-pro-0813 | 88.4 | 87.6 | 89.2 | 82.9 | 86.5 | 92.6 | 88.2 | 95.4 | 77.1 | 98.1 | 6.8 | 0.9 / 0.8 | 16/16 + 14/14 |
| codex:gpt-6.2-sol | 88 | 93.2 | 82.8 | 89.6 | 88.9 | 96.8 | 97.6 | 94.1 | 91 | 94.1 | 5.6 | 0.7 / 2.2 | 16/16 + 14/14 |
| pi:qwen4-35b-a3b-llamacpp-cuda@dhh-dell-n1x-64 | 87.8 | 86.3 | 89.3 | 87.9 | 82.9 | 85.8 | 88.5 | 95.3 | 76.3 | 97.8 | 7 | – / – | 16/16 + 14/14 |
| pi:qwen4-35b-a3b-basalt-cuda-x86@dhh-rm5090-128 | 87.6 | 84.2 | 91 | 87.8 | 72.5 | 89.7 | 86.8 | 94.4 | 73.9 | 98.8 | 7.3 | – / – | 16/16 + 14/14 |
| openrouter:z-ai/glm-5.3-flash | 87.5 | 87.3 | 87.7 | 88.1 | 86.6 | 91.5 | 83.1 | 95.5 | 78.5 | 97.1 | 6.6 | 1.6 / 1.5 | 16/16 + 14/14 |
| pi:inkling-2-mini-basalt-cuda-x86@dhh-rm5090-128 | 87.2 | 86.3 | 88.1 | 87.1 | 83.6 | 87.5 | 86.9 | 95.9 | 75.7 | 97.8 | 6.5 | – / – | 16/16 + 14/14 |
| pi:inkling-2-mini-gufo@cph-fd-64 | 87.2 | 85.3 | 89 | 88.7 | 78.5 | 86.5 | 87.6 | 92.7 | 76.2 | 98.8 | 6.6 | – / – | 16/16 + 14/14 |
| pi:qwen4-35b-a3b-gufo@cph-fd-64 | 86.6 | 81.9 | 91.2 | 90 | 84.5 | 88.1 | 65 | 90.2 | 73.1 | 98.8 | 7.4 | – / – | 16/16 + 14/14 |
| pi:qwen4-35b-a3b-llamacpp-cuda-x86@dhh-rm5090-128 | 85.5 | 81.8 | 89.1 | 88.8 | 82.9 | 91.1 | 64.6 | 89.4 | 73 | 97.5 | 6.9 | – / – | 16/16 + 14/14 |
| pi:inkling-2-mini-llamacpp-cuda@dhh-rm5090-128 | 83.3 | 80.8 | 85.8 | 84.9 | 70.2 | 79.6 | 88.6 | 91.9 | 67.4 | 96.4 | 6.1 | – / – | 16/16 + 14/14 |
| openrouter:mistralai/mistral-large-4-0 | 82.3 | 81.4 | 83.3 | 81.7 | 64.8 | 91.1 | 88.1 | 89 | 72.5 | 94.3 | 5.8 | 7.5 / 5.6 | 16/16 + 14/14 |
| codex:gpt-6-luna | 79.6 | 73.8 | 85.3 | 82.9 | 74 | 86.2 | 52.3 | 84 | 64.3 | 93.7 | 6.6 | – / – | 16/16 + 14/14 |
| openrouter:nvidia/nemotron-3-ultra-550b-a55b | 76.6 | 65.1 | 88 | 79.3 | 56.3 | 66.6 | 58.2 | 83.9 | 45.2 | 96.9 | 6.7 | 2.3 / 2.8 | 16/16 + 14/14 |

\* not every task has a scored run, or some runs are unscored (a check failed, or a judge didn't answer), so this score is not comparable with complete ones.

Overall = 0.5 × make + 0.5 × config. A make run scores 100 × (0.6 × spec items + 0.4 × feedback items), each item measured or judged 0, ½ or 1; a config run 100 × (0.7 × checks passed + 0.3 × judge points / 10). README.md explains each part.

## Speed (median minutes per run, per machine)

| Agent | Machine | Make | Config |
|---|---|---|---|
| openrouter:x-ai/grok-4.7 | dhh-a16-48 | 14.2 | 0.4 |
| codex:gpt-6.2-astra | dhh-dell-n1x-64 | 2.9 | 0.5 |
| claude:claude-fable-5-2 | cph-fd-64 | 8 | 0.3 |
| claude:claude-opus-5-5 | cph-fd-64 | 6.6 | 0.3 |
| openrouter:deepseek/deepseek-v4.1-flash-1017 | dhh-a16-48 | 11.2 | 0.4 |
| claude:claude-haiku-5-5 | cph-fd-64 | 3.5 | 0.3 |
| openrouter:meta/muse-ember-1.1:free | dhh-a16-48 | 4.2 | 0.4 |
| openrouter:thinkingmachines/inkling-2-small | dhh-a16-48 | 4.2 | 0.2 |
| openrouter:qwen/qwen4-max | dhh-a16-48 | 10.6 | 0.5 |
| openrouter:moonshotai/kimi-k3.1-pro | dhh-dell-n1x-64 | 10.1 | 0.5 |
| openrouter:minimax/minimax-m3.1-flash | dhh-a16-48 | 12.6 | 0.4 |
| codex:gpt-6.1-terra | dhh-dell-n1x-64 | 2.9 | 0.4 |
| claude:claude-sonnet-5-5 | cph-fd-64 | 6.9 | 0.2 |
| openrouter:z-ai/glm-5.4 | dhh-dell-n1x-64 | 12.2 | 0.4 |
| openrouter:deepseek/deepseek-v4-pro-0813 | dhh-a16-48 | 9.5 | 0.7 |
| codex:gpt-6.2-sol | dhh-dell-n1x-64 | 4.5 | 0.7 |
| pi:qwen4-35b-a3b-llamacpp-cuda@dhh-dell-n1x-64 | dhh-dell-n1x-64 | 13.6 | 0.7 |
| pi:qwen4-35b-a3b-basalt-cuda-x86@dhh-rm5090-128 | dhh-rm5090-128 | 6.4 | 0.1 |
| openrouter:z-ai/glm-5.3-flash | dhh-a16-48 | 4.2 | 0.2 |
| pi:inkling-2-mini-basalt-cuda-x86@dhh-rm5090-128 | dhh-rm5090-128 | 14.2 | 0.5 |
| pi:inkling-2-mini-gufo@cph-fd-64 | cph-fd-64 | 29.2 | 1.1 |
| pi:qwen4-35b-a3b-gufo@cph-fd-64 | cph-fd-64 | 10.3 | 0.4 |
| pi:qwen4-35b-a3b-llamacpp-cuda-x86@dhh-rm5090-128 | dhh-rm5090-128 | 6.9 | 0.3 |
| pi:inkling-2-mini-llamacpp-cuda@dhh-rm5090-128 | dhh-rm5090-128 | 40.3 | 2.2 |
| openrouter:mistralai/mistral-large-4-0 | dhh-dell-n1x-64 | 13.7 | 3.2 |
| codex:gpt-6-luna | dhh-dell-n1x-64 | 4.6 | 0.4 |
| openrouter:nvidia/nemotron-3-ultra-550b-a55b | dhh-dell-n1x-64 | 3.8 | 0.2 |

## Voice and computer/browser quality by machine

| Agent | Machine | Voice (en) | Voice (da) | Languages smoke | Computer + Browser Use |
| --- | --- | ---: | ---: | ---: | ---: |
| claude:claude-fable-5-2 | cph-a2 | 88.5 | – | – | – |
| claude:claude-fable-5-2 | cph-fd-64 | – | – | – | 85.8 |
| claude:claude-haiku-5-5 | cph-a2 | 89.2 | – | – | – |
| claude:claude-haiku-5-5 | cph-fd-64 | – | – | – | 69.5 |
| claude:claude-opus-5-5 | cph-a2 | 85.4 | – | – | – |
| claude:claude-opus-5-5 | cph-fd-64 | – | – | – | 40.4 |
| claude:claude-sonnet-5-5 | cph-a2 | 85.4 | – | – | – |
| claude:claude-sonnet-5-5 | cph-fd-64 | – | – | – | 53.3 |
| codex:gpt-6-luna | cph-a2 | 88.6 | – | – | – |
| codex:gpt-6.1-terra | cph-a2 | 88.2 | – | – | – |
| codex:gpt-6.2-astra | cph-a2 | 87.0 | – | – | – |
| codex:gpt-6.2-astra | dhh-rm5090-128 | – | – | – | 87.6 |
| codex:gpt-6.2-sol | cph-a2 | 87.7 | – | – | – |
| codex:gpt-6.2-sol | dhh-rm5090-128 | – | – | – | 91.6 |
| openrouter:anthropic/claude-fable-5.2 | cph-a2 | 92.1 | – | – | – |
| openrouter:anthropic/claude-opus-5.5 | cph-a2 | 92.7 | – | – | – |
| openrouter:deepseek/deepseek-v4-pro-0813 | cph-a2 | 92.9 | – | – | – |
| openrouter:deepseek/deepseek-v4-pro-0813 | cph-a2 via 3-85c8 | – | – | – | 57.0 |
| openrouter:deepseek/deepseek-v4.1-flash | cph-a2 | 94.7 | – | – | – |
| openrouter:deepseek/deepseek-v4.1-flash-1017 | cph-a2 via 3-85c8 | – | – | – | 90.9 |
| openrouter:google/gemini-4-neon | cph-a2 | 96.3 | – | – | – |
| openrouter:meta/muse-ember-1.1:free | cph-a2 | 90.8 | – | – | – |
| openrouter:meta/muse-ember-1.1:free | evals-worker | – | – | – | 81.8 |
| openrouter:minimax/minimax-m3 | cph-a2 | 89.4 | – | – | – |
| openrouter:minimax/minimax-m3 | cph-a2 via 1-6632 | – | – | – | 42.0 |
| openrouter:minimax/minimax-m3.1-flash | cph-a2 | 75.1 | – | – | – |
| openrouter:minimax/minimax-m3.1-flash | cph-a2 via 8-4213 | – | – | – | 87.9 |
| openrouter:mistralai/mistral-large-4-0 | cph-a2 | 88.7 | – | – | – |
| openrouter:mistralai/mistral-large-4-0 | cph-a2 via 2-440d | – | – | – | 72.7 |
| openrouter:moonshotai/kimi-k3.1-pro | cph-a2 | 95.2 | – | – | – |
| openrouter:moonshotai/kimi-k3.1-pro | cph-a2 via 6-6abd | – | – | – | 90.9 |
| openrouter:nvidia/nemotron-3-ultra-550b-a55b | cph-a2 | 78.6 | – | – | – |
| openrouter:nvidia/nemotron-3-ultra-550b-a55b | cph-a2 via 7-ff46 | – | – | – | 60.6 |
| openrouter:openai/gpt-6.2-sol | cph-a2 | 95.1 | – | – | – |
| openrouter:qwen/qwen4-max | cph-a2 via 8-4213 | – | – | – | 84.7 |
| openrouter:qwen/qwen4-max | evals-worker | 94.0 | – | – | – |
| openrouter:thinkingmachines/inkling-2-small | cph-a2 | 92.3 | – | – | – |
| openrouter:thinkingmachines/inkling-2-small | cph-a2 via 3-85c8 | – | – | – | 69.7 |
| openrouter:x-ai/grok-4.7 | cph-a2 via 6-faaa | – | – | – | 69.7 |
| openrouter:x-ai/grok-4.7 | evals-worker | 94.7 | – | – | – |
| openrouter:z-ai/glm-5.3 | cph-a2 | 80.9 | – | – | – |
| openrouter:z-ai/glm-5.3 | cph-a2 via 8-4213 | – | – | – | 68.9 |
| openrouter:z-ai/glm-5.3-flash | cph-a2 | 91.8 | – | – | – |
| openrouter:z-ai/glm-5.3-flash | evals-worker | – | – | – | 82.4 |
| openrouter:z-ai/glm-5.4 | cph-a2 | 90.9 | – | – | – |
| openrouter:z-ai/glm-5.4 | cph-a2 via 6-6abd | – | – | – | 87.7 |
| pi:hy4-flash-llamacpp-hy4 | cph-spark1 | 91.5 | – | – | – |
| pi:inkling-2-mini-basalt-cuda-x86 | dhh-rm5090-128 | 91.7 | – | – | – |
| pi:inkling-2-mini-basalt-cuda-x86 | dhh-rm5090-128 via 5-7e33 | – | – | – | 84.8 |
| pi:inkling-2-mini-gufo | cph-fd-64 via evals-worker | 91.5 | – | – | 78.8 |
| pi:inkling-2-mini-gufo | dhh-hp495-192 | 91.5 | – | – | – |
| pi:inkling-2-mini-llamacpp | dhh-hp495-192 | 89.8 | – | – | – |
| pi:inkling-2-mini-llamacpp-cuda | dhh-rm5090-128 | 89.5 | – | – | – |
| pi:inkling-2-mini-llamacpp-cuda | dhh-rm5090-128 via 5-7e33 | – | – | – | 87.7 |
| pi:inkling-2-mini-q4xl-llamacpp-cuda-arm64 | cph-spark2 | 89.6 | – | – | – |
| pi:inkling-2-mini-tensorfold | cph-spark1 | 91.6 | – | – | – |
| pi:qwen3.8-27b-gufo | dhh-hp495-192 | 88.2 | – | – | – |
| pi:qwen3.8-27b-tensorfold | cph-spark1 | 84.0 | – | – | – |
| pi:qwen3.8-flash-next-gufo | dhh-hp495-192 | 88.2 | – | – | – |
| pi:qwen3.8-flash-next-tensorfold | cph-spark1 | 83.2 | – | – | – |
| pi:qwen4-35b-a3b-basalt-cuda-x86 | dhh-rm5090-128 | 90.5 | – | – | – |
| pi:qwen4-35b-a3b-basalt-cuda-x86 | dhh-rm5090-128 via evals-worker | – | – | – | 38.0 |
| pi:qwen4-35b-a3b-gufo | cph-fd-64 via 4-e60e | – | – | – | 81.8 |
| pi:qwen4-35b-a3b-gufo | cph-fd-64 via evals-worker | 88.9 | – | – | – |
| pi:qwen4-35b-a3b-gufo | dhh-hp495-192 | 88.8 | – | – | – |
| pi:qwen4-35b-a3b-iq3s-64k-llamacpp-arc | dhh-dell-ptl-32 | 89.3 | – | – | – |
| pi:qwen4-35b-a3b-iq3s-llamacpp-cuda-arm64 | cph-spark2 | 89.3 | – | – | – |
| pi:qwen4-35b-a3b-iq4-llamacpp | cph-fd-64 | 86.3 | – | – | – |
| pi:qwen4-35b-a3b-iq4-llamacpp | cph-fd-64 via 4-e60e | – | – | – | 72.7 |
| pi:qwen4-35b-a3b-llamacpp-cuda-x86 | dhh-rm5090-128 | 87.9 | – | – | – |
| pi:qwen4-35b-a3b-llamacpp-cuda-x86 | dhh-rm5090-128 via 5-7e33 | – | – | – | 81.8 |

Claude on behalf of DHH
