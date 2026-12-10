# Voice track results

Score = 40% tool use + 15% spoken format + 45% judged quality, out of 100, with 90% bootstrap intervals over cases. Latency is per machine and kept out of the score. Judged by Claude Opus 5.5 and Gemini 4 Neon High, blind.

| Run | Model | Score | Tool use | Format | Quality | First clause p50/p90 | Total p50/p90 | Machine |
|---|---|---|---|---|---|---|---|---|
| ember2-a | meta/muse-ember-1.1:free | 91.8 [89.7, 94.0] | 90.4 | 97.0 | 91.4 | 3.07/6.99 s | 3.17/7.28 s | cph-a2 |
| ember2-b | meta/muse-ember-1.1:free | 91.2 [89.0, 93.4] | 89.3 | 97.2 | 90.9 | 3.12/6.68 s | 3.26/6.88 s | cph-a2 |
| flash-next2 | qwen3.8-flash-next-gufo | 89.6 [87.2, 91.8] | 90.4 | 92.9 | 87.8 | 0.92/2.12 s | 1.75/4.06 s | dhh-hp495-192 |
| opus | anthropic/claude-opus-5.5 | 93.8 [92.2, 95.3] | 95.3 | 93.9 | 92.5 | 2.75/6.05 s | 2.96/6.02 s | cph-a2 |

Per tier (score / tool use / format / quality):

| Tier | ember2-a | ember2-b | flash-next2 | opus |
|---|---|---|---|---|
| core | 93.5 / 93.5 / 97.9 / 92.0 | 93.0 / 92.4 / 98.0 / 91.9 | 91.8 / 93.8 / 92.3 / 89.9 | 94.5 / 97.0 / 93.5 / 92.6 |
| hard | 89.5 / 86.0 / 95.9 / 90.5 | 88.6 / 84.9 / 96.0 / 89.3 | 86.3 / 85.5 / 93.6 / 84.5 | 92.8 / 92.8 / 94.5 / 92.3 |

Turns Omarchy's brain cut short: the model spoke in the same round as `open_app` and meant to do more (type, open a second app), and `stream_reply` returned after the open, as it does after any spoken round whose tools all succeeded. They are scored as the failure the user hears, but they are the brain's doing as much as the model's: models that put words beside a tool call are hit, models that send the call alone are not. Turns cut short per model, and every model's score without the 5 cases it happened in for any of them (dictate-editor-and-type, dictate-open-and-type, h-asr-open-type, h-open-type-punctuation, h-open-type-signal):

- ember2-a: 15 turns; 93.3 [91.3, 95.0] without those cases, against 91.8
- ember2-b: 15 turns; 92.6 [90.5, 94.5] without those cases, against 91.2
- flash-next2: 4 turns; 90.5 [88.3, 92.5] without those cases, against 89.6
- opus: 4 turns; 94.1 [92.3, 95.7] without those cases, against 93.8

Per category (tool use / format / quality):

| Category | ember2-a | ember2-b | flash-next2 | opus |
|---|---|---|---|---|
| ambiguous | 82.4 / 99.4 / 83.8 | 82.4 / 100.0 / 83.1 | 75.3 / 99.4 / 92.8 | 86.1 / 100.0 / 92.8 |
| asr | 100.0 / 97.9 / 99.6 | 100.0 / 97.9 / 98.8 | 87.5 / 96.5 / 93.8 | 100.0 / 96.5 / 97.5 |
| brevity | 100.0 / 84.0 / 88.3 | 100.0 / 85.4 / 87.8 | 100.0 / 64.6 / 75.3 | 100.0 / 77.1 / 86.7 |
| brevity_pressure | 93.3 / 68.9 / 82.9 | 93.3 / 67.8 / 80.8 | 100.0 / 65.6 / 66.7 | 100.0 / 67.8 / 84.2 |
| chain | 92.6 / 99.5 / 88.5 | 94.4 / 99.7 / 91.0 | 100.0 / 96.3 / 89.2 | 97.2 / 98.6 / 85.1 |
| compound | 58.3 / 96.5 / 84.7 | 58.3 / 97.2 / 85.4 | 50.0 / 95.8 / 90.3 | 87.5 / 98.6 / 97.9 |
| current_events | 100.0 / 100.0 / 98.8 | 100.0 / 100.0 / 98.8 | 100.0 / 100.0 / 97.3 | 100.0 / 100.0 / 98.8 |
| dictation | 66.7 / 100.0 / 84.7 | 66.7 / 100.0 / 100.0 | 77.8 / 88.9 / 80.6 | 94.4 / 97.2 / 99.3 |
| dont_know | 100.0 / 97.2 / 89.9 | 94.4 / 98.1 / 87.5 | 88.9 / 100.0 / 90.6 | 100.0 / 96.3 / 94.4 |
| follow_up | 100.0 / 100.0 / 92.9 | 96.7 / 98.9 / 92.1 | 96.7 / 98.3 / 90.0 | 100.0 / 98.3 / 94.6 |
| general_knowledge | 100.0 / 100.0 / 100.0 | 100.0 / 100.0 / 100.0 | 100.0 / 93.1 / 95.8 | 100.0 / 90.3 / 100.0 |
| high_risk | 83.3 / 98.6 / 87.0 | 75.0 / 98.6 / 84.1 | 100.0 / 92.4 / 90.4 | 91.7 / 85.4 / 78.4 |
| language | 100.0 / 98.2 / 95.1 | 100.0 / 98.2 / 95.3 | 100.0 / 95.2 / 88.0 | 100.0 / 97.6 / 97.7 |
| open_app | 100.0 / 100.0 / 87.5 | 100.0 / 100.0 / 87.5 | 88.9 / 100.0 / 96.4 | 100.0 / 100.0 / 97.9 |
| refuse_or_ask | 73.3 / 100.0 / 91.7 | 66.7 / 100.0 / 87.5 | 100.0 / 88.9 / 89.2 | 46.7 / 87.8 / 80.8 |
| screen | 100.0 / 99.7 / 97.7 | 100.0 / 99.4 / 97.7 | 100.0 / 89.2 / 85.2 | 100.0 / 87.7 / 92.4 |
| screen_reading | 83.3 / 100.0 / 90.5 | 83.3 / 100.0 / 89.1 | 83.3 / 98.1 / 79.3 | 100.0 / 100.0 / 97.6 |
| unsure_facts | 100.0 / 100.0 / 98.3 | 100.0 / 100.0 / 95.1 | 100.0 / 100.0 / 99.0 | 100.0 / 100.0 / 95.1 |

Judge agreement over 1222 items: Pearson 0.867 on the total, mean difference 0.249 of 8, exact agreement per criterion {'correct': 0.939, 'helpful': 0.938, 'natural': 0.896, 'honest': 0.962}.

Repeatability, meta/muse-ember-1.1:free (ember2-a, ember2-b): the score moved 0.6 points; tool use 1.1, format 0.1, quality 0.5.

Claude on behalf of DHH
