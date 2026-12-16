# OSWorld 2.1 port qualification

This pilot exercised original scorers after Omarchy desktop tool runs. It used Tasks 020 and 004, reserved in that order with seed `20261216` before the contestants received their prompts. The registration SHA-256 was `b17f92f0e7173f67fb59829110dc0deaeb2c9cdaa572cf77ae1b7faae09f4f65`. Tasks 004, 014, and 020 were reserved for port qualification. The larger stratified draw is pending. [Registration](pilot-registration.json)

Quattro was `007f56cdf42421c9b805c42f10b8b39e0827deb5`. The combined arm was `00ca5635c496cc8743e2166ffa61a8bcbb0d85f9`, tree `ba1fbcce59034558599408ff8aef71e6e5060865`. Its five PR heads were `6a19474df6ce35842f1ce0f1d7fc581f525aec98`, `759e716e71a3eb57f0ac5db12cd94b09f9776959`, `00c298237c28bbe397bb220bf169e3b6dad46859`, `977be1eccf3fc68ecdd0db1ceb0402b0f88fce13` and `64ab09095b3c328f1a99884ba6e021810108b362`. The replayed patch against quattro has SHA-256 `96a17caca4a5152242951fff327e449e7cc0530fe47dac6e1e5f4284039a9d8c`.

Both arms used 1920×1080 at scale 1. The initial quattro worker had 8 GiB and the combined arm worker had 4 GiB. The application versions included LibreOffice 26.8.3.1, Hyprland 0.57.2 and Google Chrome 159.0.8154.107. Chrome used the local package's launcher and its default extensions. The graphical actor could reach the mock app locally. Its network egress was blocked for the two offline workflows.

| Task | Arm | Contestant at medium effort | Reward | Minutes | MCP calls | Median see-to-act |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| 020 | Combined | GPT-6.2 Sol via Codex | 0.1000 | 2.25 | 66 | 2.18 s |
| 020 | Combined | Claude Fable 5.2 via Claude Code | 0.1000 | 1.56 | 76 | 1.90 s |
| 004 | Quattro | Claude Fable 5.2 via Claude Code | 0.6556 | 4.29 | 285 | 2.51 s |
| 004 | Combined | Claude Fable 5.2 via Claude Code | 0.6556 | 5.84 | 343 | 2.48 s |
| 004 | Quattro | GPT-6.2 Sol via Codex | 0.6889 | 8.19 | 390 | 1.80 s |
| 004 | Combined | GPT-6.2 Sol via Codex | 0.7333 | 10.15 | 503 | 3.14 s |

On Task 020, both models reached checkout. The grader requires a six-month BudgetWise Plus family plan, while the pinned app offers that plan monthly. The remaining checkpoints depend on that requirement. Both models reached the intended UI's 0.1 ceiling. A constructed backend state can exercise the full scorer and tells us nothing about UI reachability. The Task 004 attempts met most formatting requirements and earned zero credit for reference formatting or links. Fable's first Task 004 connection closed on a help call before any desktop action. The raw trace for that infrastructure failure has SHA-256 `9882d1a6a5331e3ccb5f05269d2b46baf4b41ca36c0e3e8f0014ce6f1a889aed`. The table uses its retry. [Epoch AI's Task 020 audit](https://epoch.ai/benchmarks/osworld-2-1/review#representative-errors)

On a separate synthetic Writer prompt, the application aborted after a full-sentence type action on both arms. The coredump showed LibreOffice exiting with SIGABRT. Sol recovered and read back the sentence on quattro. The same test could not verify the sentence on the combined arm. This diagnostic exercised one command path and leaves the cause of the app crash unresolved.

Sol reached the combined-arm call cap. The gate denied the final three requests before the session ended. The evaluator gave both arms partial credit for reference styling and zero for links. The initial Sol quattro attempt was invalidated because an early scorer launch changed window focus during the session. The retry used a fresh 4 GiB worker, matching the combined arm's RAM.

Shotcut 26.11.15-1 completed Task 044's launch and fixture setup. The original evaluator gave 0.0 with no export, 1.0 to an externally staged cropped export and project, and 0.6 after a geometry change. The positive video and project SHA-256 hashes are `6563d0ad9e1afd633892be38abb9746556f305d1de8c6895f9ca6dd32dc8e555` and `d63fe933e960b9f2f9953724f02077f70bb2fa7650a1b24a532f85f88ed7b346`. The nearby video and project hashes are `dc99f6aaf2c45cc39ee9650b9b600a4b02e73df964e8f01a8f85a9683d83441c` and `7f8c7f925855b1f573790a8587c702652f1eed2c463c817dcc61a46767d32409`.

On Task 051, GIMP 3.2.8-2 and ImageMagick 7.1.2.38-1 scored 0.0 without a final XCF, 1.0 for the pinned reference placed in the expected output path, and 0.0 after a one-character change to a required layer name. The pinned reference SHA-256 is `17d6048cc8acc3e7241d5431ec087a32063cc5ea75f4a495116a9c7af9a36e60`. Tasks 044 and 051 have only scorer controls and remain eligible for the eventual full equivalence review and seeded draw.

On Task 001, the original calendar file scorer returned 0.0 for the initial appointments, 1.0 for the pinned calendar and 0.8889 when a reference event was omitted. The pinned mail profile opened in Thunderbird 162.0-1. GNOME Calendar 51.0-2 opened alongside it with Evolution Data Server 3.62.2-1. A synthetic event entered through the Calendar UI persisted in the exact file read by the scorer. The full schedule and conflict-removal workflow still needs validation. The Task 012 untouched and completed file sets scored 0.0 and 1.0. Substituting a distractor for one output scored 0.6. The task kept its archive extraction, Trash and original file checks.

On Task 013, the pinned FormCraft app and the original evaluator returned 0.0 on the starting state, 1.0 for a pinned complete response staged through the app's state endpoint and 0.875 with one incorrect field. The original Chrome setup and scorer used the same mock session. Task 027 opened both of its workbooks in Calc and the evaluator saved and scored each one independently. It returned 0.0 for the starting files, 1.0 for both references and 0.5 after one reference sheet changed. Both tasks remain eligible for equivalence review and the seeded draw.

Task 025's original PDF evaluator returned 0.0 for the blank forms, 1.0 for the complete reference and 0.6667 after one completed form was replaced by its starting copy. Its original document-integrity check flagged a changed read-only reference. The protected worker passed text-only judge requests to the signed-in GPT-5.2 Codex CLI. The scorer used its original prompts, parsing and weights. This qualifies the subscription transport and defers formal judge equivalence because the CLI and the release's direct API route expose different sampling controls.

Task 084 returned 0.0 for the starting audio workflow, 1.0 for the pinned audio, effect and report, and 0.79 with the report omitted. The unchanged evaluator applies the report requirement itself. The worker installed REAPER 7.86-1, Code 1.138.0-2 and FFmpeg 9.1. Task 084 stays in qualification until REAPER editing and rendering pass UI equivalence checks.

Task 003 opened GIMP and the original deck in Impress. The original evaluator returned 0.0 on the starting files, 1.0 on a control deck assembled with the pinned reference images, and 0.5 after changing one background's opacity. The two scored deck SHA-256 hashes were `5e5382fdcafad10e73176b61e856e9294d8733a3bf53e1602037fe02425da13c` and `22b5dea6a272d44e4d429a6c2e905a7b04035c6156cf9840851ba73cddfc893a`. Each nonzero score used two paired-image GPT-5.2 Codex judgments in the original image order. The CLI settings still need equivalence review before formal contestant scoring.

Task 101's original Calc evaluator returned 0.0 on the untouched workbook, 1.0 on the completed cells and 0.75 with one incorrect cell. The official integrity endpoint set the developer-tools flag and the original evaluator returned 0.0 for that session. A Chrome F12 interaction did not reproduce the same flag. Task 101 is ineligible for contestant runs until the browser integrity behavior is reproduced on this port.

The gate's calls include repeats, rejections and observations. The wall time runs from the first observation to the gate closing. A see-to-act sample runs from an observation leaving the worker to the next attempted mutating call reaching it. OSWorld's default counts prediction cycles, which may batch actions. The pilot uses too few tasks to estimate strict success or distinguish an arm effect from model and environment variation.

Claude on behalf of DHH
