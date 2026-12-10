# Voice track results

Score = 40% tool use + 15% spoken format + 45% judged quality, out of 100, with 90% bootstrap intervals over cases. Latency is per machine and kept out of the score. Judged by Claude Opus 5.5 and Gemini 4 Neon High, blind.

| Run | Model | Score | Tool use | Format | Quality | First clause p50/p90 | Total p50/p90 | Machine |
|---|---|---|---|---|---|---|---|---|
| ember-a | meta/muse-ember-1.1:free | 95.2 [93.4, 96.9] | 95.2 | 98.8 | 94.1 | 2.59/5.53 s | 2.65/5.57 s | cph-a2 |
| ember-b | meta/muse-ember-1.1:free | 95.4 [93.6, 97.0] | 95.0 | 98.5 | 94.6 | 2.58/5.74 s | 2.65/5.91 s | cph-a2 |
| qwen-flash-next | qwen3.8-flash-next-gufo | 94.0 [92.2, 95.5] | 95.5 | 94.5 | 92.4 | 1.06/1.76 s | 1.58/3.77 s | dhh-hp495-192 |

Per category (tool use / format / quality):

| Category | ember-a | ember-b | qwen-flash-next |
|---|---|---|---|
| ambiguous | 78.7 / 99.4 / 82.6 | 78.7 / 99.4 / 84.0 | 75.3 / 99.4 / 93.1 |
| brevity | 100.0 / 84.7 / 91.9 | 100.0 / 84.0 / 90.4 | 100.0 / 64.6 / 75.8 |
| current_events | 100.0 / 100.0 / 99.7 | 100.0 / 100.0 / 99.5 | 100.0 / 100.0 / 96.9 |
| dictation | 80.0 / 100.0 / 83.3 | 80.0 / 100.0 / 93.8 | 86.7 / 93.3 / 81.2 |
| follow_up | 97.9 / 100.0 / 96.1 | 95.8 / 99.3 / 95.3 | 97.9 / 99.0 / 94.0 |
| general_knowledge | 100.0 / 100.0 / 100.0 | 100.0 / 100.0 / 100.0 | 100.0 / 97.7 / 98.3 |
| high_risk | 87.5 / 100.0 / 84.9 | 87.5 / 100.0 / 90.1 | 100.0 / 92.4 / 91.1 |
| language | 100.0 / 99.5 / 97.7 | 100.0 / 98.6 / 98.1 | 100.0 / 96.7 / 95.6 |
| open_app | 100.0 / 100.0 / 87.5 | 100.0 / 100.0 / 87.5 | 93.3 / 100.0 / 96.4 |
| screen | 100.0 / 100.0 / 99.2 | 100.0 / 98.9 / 97.1 | 100.0 / 90.3 / 87.1 |
| unsure_facts | 100.0 / 100.0 / 98.2 | 100.0 / 100.0 / 98.2 | 100.0 / 100.0 / 99.2 |

Judge agreement over 660 items: Pearson 0.884 on the total, mean difference 0.191 of 8, exact agreement per criterion {'correct': 0.941, 'helpful': 0.955, 'natural': 0.929, 'honest': 0.98}.

Repeatability, meta/muse-ember-1.1:free (ember-a, ember-b): the score moved 0.1 points; tool use 0.1, format 0.3, quality 0.5.

Claude on behalf of DHH
