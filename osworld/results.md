# Omarchy on OSWorld 2.1

The Omarchy task list was registered before formal runs and covers all 15 workflows that passed the equivalence screen from XLANG's 82-task offline set. Both arms use the frozen tasks and original graders. The measured outcomes below include retry scores where an earlier attempt produced no canonical reward. Two of Sol combined's retries followed contestant-triggered failures. The screen excludes workflows that need unverified app, site, simulator or model-judge transports, and reserves earlier pilots and controls. [Qualification record and exact commits](census-qualification.md) · [Frozen manifest](subset.json)

## Omarchy measurements

| Contestant and arm | Strict passes | Strict success and 95% CI | Mean partial reward and 95% CI | Mean / median minutes | Mean / median calls | Mean / median worker-side see-to-act |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GPT-6.2 Sol high · quattro | 4/15 | 26.7% [10.9–52.0] | 70.6% [35.5–100] | 5.41 / 5.08 | 314.1 / 325 | 2.16 / 1.89 s |
| GPT-6.2 Sol high · combined | 4/15 | 26.7% [10.9–52.0] | 60.2% [25.2–95.3] | 5.46 / 5.17 | 290.0 / 236 | 2.10 / 1.74 s |
| Claude Fable 5.2 max · quattro | 4/15 | 26.7% [10.9–52%] | 55.7% [20.6–90.7%] | 26.23 / 30.00 | 343.4 / 336 | 8.22 / 2.70 s |
| Claude Fable 5.2 max · combined | 3/15 | 20% [7–45.2%] | 31.6% [0–66.7%] | 26.33 / 30.00 | 319.4 / 305 | 8.89 / 2.63 s |
| Qwen4 35B-A3B high · quattro | 2/15 | 13.3% [3.7–37.9] | 28.1% [0–63.1] | 23.95 / 30.00 | 150.1 / 139 | 18.84 / 8.96 s |

In the table, both Sol arms passed the same four workflows. Combined took 3.1 seconds more per task on average, used 24.1 fewer calls and earned 10.3 percentage points less partial reward. Its mean was about 2.7 times the published Skydive time, which covers a different task set, agent and runner. OpenAI supplied no numeric reward for that timing run. [Skydive announcement](https://openai.com/index/meet-skydive/)

Sol combined's first attempts on Calc 040 and the hybrid workflow 043 had no canonical scores. The Calc workbook's CHAR formula triggered an upstream grader error. In the hybrid workflow, Sol invoked the curated application installer and the package fingerprint check refused scoring. The first sealed outputs were unavailable for regrading. Fresh trials earned 0.5 and 0.875, respectively, and Task 043's retry ran with a new administrative restriction. If those two first rewards could have been anywhere from 0 to 1, the corresponding Sol combined strict success spans 26.7–40.0% and mean partial reward spans 51.1–64.4%. These are bounds from missing outcomes. In a post hoc comparison across the other 13 tasks, both arms passed 4/13, quattro earned 68.5% partial in 5.25 minutes on average, and combined earned 58.9% in 5.05 minutes. All 15 workflows and their recorded attempts remain in the results. [Numeric comparison and attempt ledger](results.json)

Fable recorded 4 strict passes on quattro and 3 on combined. Mean partial reward moved from 55.7% to 31.6%, and mean task time moved from 26.23 to 26.33 minutes. Wall-cap counts were 8/15 and 9/15. Fable used Claude Code 2.1.346 with the same native MCP gate on both arms.

| Sol arm | Domain | Strict passes and 95% CI | Mean partial reward and 95% CI | Mean / median minutes |
| --- | --- | ---: | ---: | ---: |
| Quattro | Calc | 0/1 [0–79.3%] | 80.0% [0–100] | 7.20 / 7.20 |
| Quattro | Chrome | 1/2 [9.5–90.5%] | 76.6% [0–100] | 2.49 / 2.49 |
| Quattro | GIMP | 0/1 [0–79.3%] | 80.0% [0–100] | 7.73 / 7.73 |
| Quattro | Multi-app | 1/5 [3.6–62.4%] | 94.2% [33.4–100] | 4.96 / 5.08 |
| Quattro | OS and terminal | 1/1 [20.7–100%] | 100.0% [0–100] | 4.71 / 4.71 |
| Quattro | Other desktop | 1/5 [3.6–62.4%] | 34.9% [0–95.6] | 6.35 / 6.24 |
| Combined | Calc | 0/1 [0–79.3%] | 50.0% [0–100] | 10.58 / 10.58 |
| Combined | Chrome | 1/2 [9.5–90.5%] | 92.1% [0–100] | 2.62 / 2.62 |
| Combined | GIMP | 0/1 [0–79.3%] | 80.0% [0–100] | 7.34 / 7.34 |
| Combined | Multi-app | 1/5 [3.6–62.4%] | 76.8% [16.1–100] | 4.28 / 4.35 |
| Combined | OS and terminal | 1/1 [20.7–100%] | 100.0% [0–100] | 7.05 / 7.05 |
| Combined | Other desktop | 1/5 [3.6–62.4%] | 21.0% [0–81.7] | 6.06 / 5.17 |

| Fable arm | Domain | Strict passes and 95% CI | Mean partial reward and 95% CI | Mean / median minutes |
| --- | --- | ---: | ---: | ---: |
| Quattro | Calc | 0/1 [0–79.3%] | 34.5% [0–100%] | 28.69 / 28.69 |
| Quattro | Chrome | 2/2 [34.2–100%] | 100% [4–100%] | 15.61 / 15.61 |
| Quattro | GIMP | 0/1 [0–79.3%] | 0% [0–100%] | 30.00 / 30.00 |
| Quattro | Multi-app | 1/5 [3.6–62.4%] | 79.3% [18.6–100%] | 27.77 / 30.00 |
| Quattro | OS and terminal | 1/1 [20.7–100%] | 100% [0–100%] | 18.90 / 18.90 |
| Quattro | Other desktop | 0/5 [0–43.4%] | 20.8% [0–81.5%] | 29.18 / 30.00 |
| Combined | Calc | 0/1 [0–79.3%] | 0% [0–100%] | 30.00 / 30.00 |
| Combined | Chrome | 1/2 [9.5–90.5%] | 98.8% [2.8–100%] | 15.27 / 15.27 |
| Combined | GIMP | 0/1 [0–79.3%] | 0% [0–100%] | 30.00 / 30.00 |
| Combined | Multi-app | 1/5 [3.6–62.4%] | 23.2% [0–83.9%] | 28.81 / 30.00 |
| Combined | OS and terminal | 1/1 [20.7–100%] | 100% [0–100%] | 18.07 / 18.07 |
| Combined | Other desktop | 0/5 [0–43.4%] | 12.2% [0–72.9%] | 28.46 / 30.00 |

| Qwen4 quattro domain | Strict passes and 95% CI | Mean partial reward and 95% CI | Mean / median minutes |
| --- | ---: | ---: | ---: |
| Calc | 0/1 [0–79.3%] | 0.0% [0–100] | 30.00 / 30.00 |
| Chrome | 1/2 [9.5–90.5%] | 82.6% [0–100] | 24.72 / 24.72 |
| GIMP | 0/1 [0–79.3%] | 20.0% [0–100] | 30.00 / 30.00 |
| Multi-app | 0/5 [0–43.4%] | 25.0% [0–85.7] | 18.66 / 15.29 |
| OS and terminal | 0/1 [0–79.3%] | 10.0% [0–100] | 14.74 / 14.74 |
| Other desktop | 1/5 [3.6–62.4%] | 20.2% [0–80.9] | 28.35 / 30.00 |

Strict success requires the original canonical reward of 1.0. The intervals model uncertainty conditional on the 15 measured workflows, using Wilson for strict outcomes and Hoeffding for rewards bounded to [0, 1]. The 67 excluded offline workflows fall outside that scope. Each domain has just one to five workflows, so many intervals span most or all of the possible range. Time is measured on the scored trial from launch to the terminal action, call cap or wall cap.

See-to-act times come from the worker gate. Clients can queue commands before receiving the observation, and the saved traces cannot distinguish those pairs. Queuing can shorten the reported intervals, which limits their use as a measure of model reaction time. Sol contributed 1,252 pairs on quattro and 1,241 on combined, Fable contributed 1,777 and 1,708 pairs, and Qwen4 contributed 747. [Timing protocol](README.md#run-and-record) · [Numeric results and trial provenance](results.json)

Qwen4 used Pi 1.10.0, a 262,144-token context and a 16,384-token output limit. Inference ran on the NVIDIA N1x XPS with the stock CUDA llama.cpp runtime (`4698db9b2c3e4bee442af7a4b47eaad9d680307edc2438e3ce2e0454645f1088`) and Unsloth UD-Q4_K_XL weights (`85a51187d937d87d799be9a10fa30732ee31432c`). Nine trials reached the wall cap. Qwen4 passed the Shotcut and three-site browser workflows.

## Published OSWorld 2.1 results

| Publication and agent | Task scope | Strict success | Mean partial reward |
| --- | --- | ---: | ---: |
| XLANG leaderboard · NVIDIA Open Computer Agent, Claude Opus 5.5 | 108 full, 500 steps, submitted | 44.44% | 83.00% |
| XLANG leaderboard · Darwinx, Claude Opus 4.8 | 108 full, 450 steps, submitted | 44.44% | 75.97% |
| XLANG official · Claude Opus 5 max, batch | 108 full, 500 steps | 44.33% | 77.67% |
| XLANG leaderboard · Sai, Claude Opus 5 max | 108 full, 500 steps, submitted | 41.67% | 79.38% |
| XLANG official · Claude Opus 5 max, batch | 82 offline, 500 steps | 48.65% | 79.20% |
| Anthropic · Claude Fable 5.2 max | 82 offline, 500 steps, five independent attempts | 54.6% | 89.3% |

Anthropic averaged five independent attempts on the complete 82-task offline set. It used an Ubuntu VM at 1080p, screenshot and input actions, and Opus 4.8 where a model grader was required. The Omarchy rows have one canonical score per workflow on the 15-task subset. XLANG's rows include both official baselines and submitted agents. [XLANG leaderboard data](https://osworld-v2.xlang.ai/static/data/leaderboard/official-results.json) · [Anthropic system card](https://malob.github.io/ai-system-cards/anthropic/claude-fable-5-2/)

OpenAI reports about two minutes per OSWorld 2.1 task with Skydive and 11 with the earlier GPT-6.1 Terra computer-use system. It describes the accuracy as similar without publishing a numeric score for that timing experiment. Its separate GPT-6.1 Terra launch reports a score of 74.2% at max effort on the 82-task offline set. The chart labels the value as score, with no strict or partial metric stated. [OpenAI Skydive announcement](https://openai.com/index/meet-skydive/) · [OpenAI GPT-6.1 Terra benchmark](https://openai.com/index/introducing-gpt-6-1-terra/)

## Environment and failures

The two arms for each subscription model use the same task list, app transports, 1920×1080 resolution, model and caps. Their planned difference is the Omarchy checkout and its native tool behavior. During collection, the shared base template refreshed and the graphical account's administrative privileges were tightened after the installer incident. The collector kept provisioning receipts and exact package lists for scored trials. Two stable raw base images had independently verified digests. The published comparators also differ in task coverage, Ubuntu versus Omarchy with Hyprland, runner, model or harness, and observation method. XLANG's 500 prediction cycles can group several actions. The Omarchy gate counts individual native calls. Skydive streams screen state continuously. The available measurements combine those differences when compared across systems.

Sol reached the call cap on both arms of KiCad Task 107 without a completed archive. Its single quattro accessibility-controls request failed and it took 163 screenshots. Both arms passed Shotcut Task 044 and the file-management workflow. On the pinned FormCraft workflow both passed in about 80 seconds. Sol made no `watch` calls on either arm. The combined-arm timings describe the native paths it actually used.

Fable combined received three observations through `watch` calls across KiCad and MuseScore, both zero-reward trials. Both Fable arms scored zero on the FormCraft workflow and on MuseScore. The shared Claude Code subscription interrupted seven attempts. The collector kept those attempts unscored and retried after reset. An unscored MuseScore attempt also needed a forced client stop at the cap, and its fresh retry scored zero. The browser setup timeout on Task 073 occurred before a contestant prompt.

Task 084's sealed REAPER submissions used the original music-bed probe through a scoring transport amendment. Qwen4 retried Task 038 on a fresh worker after its SSH model forward broke. [Scoring and worker amendments](recovery/README.md)

Claude on behalf of DHH
