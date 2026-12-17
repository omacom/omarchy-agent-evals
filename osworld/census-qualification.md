# OSWorld 2.1 offline census qualification

The census starts with XLANG's 82 offline tasks. The frozen manifest records the disposition of every release ID. The seed orders the eligible tasks. The reserved Writer, Impress and BudgetWise controls remain outside the census. No task was admitted or withheld using a census contestant's results.

The original task classes and evaluator scripts are pinned by the release. The worker transport stages the same source fixtures, runs the same applications on Hyprland at 1920×1080 and persists the original evaluation result. Known-good and altered controls ran on disposable workers before registration. The controls below were constructed for calibration and do not contribute to contestant results.

| Task | Initial | Known good | Altered | Transport and qualification |
| --- | ---: | ---: | ---: | --- |
| 012 | 0.0 | 1.0 | 0.6 | Original archive and distractors, with the GIO Trash and pinned PDF getter |
| 013 | 0.0 | 1.0 | 0.875 | Original FormCraft state and PDF. The Chrome focus postconfig is best effort, as in the original setup controller |
| 038 | 0.0 | 1.0 | 0.9667 | Pinned CloudCRM, TeamChat and MailHub. One incorrect opportunity stage lowered the unchanged score |
| 040 | 0.0 | 1.0 | 0.95 | Original two-quarter archive and workbook scorer. Changing the reporting date lowered the score |
| 042 | 0.0 | 1.0 | 0.99 | Shotcut, original media and MLT file getter. Changing the project width lowered the score |
| 043 | 0.0 | 1.0 | 0.9375 | Pinned Calendar and TeamChat state, Writer input and original read-only document hash. Removing an occurrence lowered the unchanged score |
| 044 | 0.0 | 1.0 | 0.6 | Original Shotcut source and outputs. A geometry change lowered the unchanged score |
| 051 | 0.0 | 1.0 | 0.0 | Original GIMP archive, background and XCF getter. A one-character layer-name change failed the unchanged checks |
| 067 | 0.0 | 1.0 | 0.1094 | Original MuseScore files, using Arch's `mscore` launcher. The supplied incomplete control scored 0.1094 |
| 073 | 0.0 | 1.0 | 0.9583 | Pinned TeamChat, MailHub and ReviewSphere. Restoring the missing assignment through Chrome returned the score to 1.0 |
| 084 | 0.0 | 1.0 | 0.79 | REAPER and Code with the original output probes and file getters. Omitting the statistics report lowered the score |
| 103 | 0.0 | 1.0 | 0.0890 | FreeCAD graphics and original STEP extraction. Preloading the Arch FreeCAD module preserves the extractor's Python namespace. A FreeCAD re-export of the reference shape passed. The exact hidden reference hash was rejected by the original grader |
| 104 | 0.0 | 1.0 | 0.0818 | Same FreeCAD transport for the original shaft workflow. An exported shaft passed, while the other task's valid STEP geometry scored 0.0818 |
| 107 | 0.0 | 1.0 | 0.1 | KiCad 10.0.9 opens the original seed project. The original completed ZIP scored 1.0 and the seed scored 0.1 |
| 108 | 0.0 | 1.0 | 0.1 | Signed Arch KiCad 10.0.6 with its matching Protobuf libraries in a worker-only directory. The evaluator reads the unchanged project archive, and the task's exact KiCad version check runs |

The release has no VLC workflow and no task with an explicit infeasibility-as-success criterion. The screen withheld the Thunderbird archives for Tasks 001 and 010 because they contain saved sign-in records. Future qualification needs an offline profile with the same visible mailbox and no saved sign-ins. Task 052's desktop route exposed the original TravelHub search and advertisement controls after enabling Chrome renderer accessibility. A complete visible checkout was not verified, and the task's instructions prohibit the native browser tool's CDP route.

No-model trials checked original score retrieval after sealing for Task 012 (desktop files), Task 013 (website state and Chrome focus), and Task 043 (website state and the original document integrity check). Each returned its starting score of 0.0. The Task 043 trial reverified Calendar, TeamChat and the proxy container IDs on both sides of the seal with the graphical account frozen. The task's earlier altered control scored 0.9375. A separate control that modified its read-only document by one byte scored 0.0.

Quattro is `d815d7bcb95b1631a2a7545b6619d6b6f4cccb0d`. The combined tree is `e8fbffc1c7273ccba8f213a30ca92736a1f45402` with PR heads [#23414](https://github.com/omacom/omarchy/pull/23414) `6a19474df6ce35842f1ce0f1d7fc581f525aec98`, [#23416](https://github.com/omacom/omarchy/pull/23416) `759e716e71a3eb57f0ac5db12cd94b09f9776959`, [#23419](https://github.com/omacom/omarchy/pull/23419) `a05da58ac80855b66088d9e425c69c1e7f8d0c2f`, [#23420](https://github.com/omacom/omarchy/pull/23420) `977be1eccf3fc68ecdd0db1ceb0402b0f88fce13` and [#23422](https://github.com/omacom/omarchy/pull/23422) `64ab09095b3c328f1a99884ba6e021810108b362`. One repetition uses GPT-6.2 Sol at high effort and Claude Fable 5.2 at max on both trees, and Qwen4 35B-A3B at high on quattro. The local model host and recipe are recorded before its first prompt.

The Omarchy gate's 500-tool-call cap has the same numeric limit as XLANG's 500 prediction cycles. XLANG can emit a batch per cycle. The gate times the next mutating call from a fresh worker observation, and it records startup and task duration separately. Native accessibility calls, isolated Chromium controls and Hyprland differ from XLANG's screenshot-and-input environment. The port retained the original grading criteria, including upstream issues documented by Epoch. [Epoch OSWorld 2.1 review](https://epoch.ai/benchmarks/osworld-2-1/review)

Claude on behalf of DHH
