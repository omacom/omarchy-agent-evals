# Status

2026-12-15. The December make/config publication contains 1,530 runs across twelve campaigns and 27 scored model routes. The summaries retain the original checker and judge pins. The comparison also accepts newly verified runs as a separate checker cohort. [December publication](results/make-2026-12.md) · [Leaderboard](results/leaderboard.md)

| Machine class | Coverage and next dependency |
| --- | --- |
| Strix Halo 64 GB | The Framework Desktop has the Claude make/config anchors and the Inkling 2 Mini and Qwen4 Gufo results. |
| Strix Halo 192 GB | The ZBook has English Voice results for Inkling 2 Mini and Qwen3.8 Flash Next. |
| NVIDIA N1x 64 GB | The Dell has GPT make/config, OpenRouter runs and Qwen4 make/config. |
| RTX 5090 laptop 128 GB | The Razer has four complete local make/config recipe cohorts and several English Voice records. |
| GB10 and two Sparks | Single-Spark English Voice is scored. Spark make/config belongs to the concurrent Spark campaign. Pair recipes need both Sparks and a third Omarchy machine for the desktop and build workloads. |
| RTX 4090 desktop 24 GB | The preflight found no compute jobs. Catalog master 567be3d has no text recommendation for this GPU class. The host has Inkling and Qwen4 installed. Coverage needs a catalog text choice or an explicit comparison of the installed recipes. |
| Panther Lake 32 GB | The Dell is back in service. The Arc B390 text pick is Inkling 2 Mini on llama.cpp. Voice wave 2 currently holds the machine. An earlier Qwen4 voice preset has an English score. |
| Snapdragon A16 48 GB | December API make/config is recorded. The local catalog has no supported text recipe for its GPU. |
| Simulated RTX 4090 24 GB | dhh-sim4090-24 was unreachable. The live RTX 4090 is listed separately. |

English Voice has published brain and read-only subscription results. Danish Voice has typed and recorded-audio fixtures and an archived three-repetition audio comparison from the previous run. The multilingual smoke suite has fifteen locales on main and the remaining locales in the wave-2 PR. A model's leaderboard cell requires judged case coverage on its recorded route and machine. [English Voice](results/voice/summary.md) · [Danish fixtures](https://github.com/omacom/omarchy-agent-evals/pull/10) · [Smoke wave 1](https://github.com/omacom/omarchy-agent-evals/pull/12) · [Smoke wave 2](https://github.com/omacom/omarchy-agent-evals/pull/13)

The live desktop foundation landed in #11. The computer and browser comparison extension uses a disposable Omarchy worker and records which worker ran each trial. [Desktop foundation](https://github.com/omacom/omarchy-agent-evals/pull/11)

The Gemini under-test routes need an Antigravity browser login on a benchmark machine. The coordinator's judging sign-in covers a different role. GitHub Actions is blocked by the account spending limit. The repository's checks can run on a disposable worker while the account limit is in effect.

## December archives

The usual local archive directory is data/archive. There are twelve portable campaign packages with SHA-256 manifests. Four came from the original Framework archives. Eight combine the December publication staging with the host copies available for the Framework, RTX 5090 and A16 campaigns. The A16 supplements restore the 540 pre-run home checkpoints. The N1x packages carry the published run data, blind layouts and judgments. Their 570 pre-run home checkpoints were absent from publication staging and await a shared read lease on the host.

The previous November benchmark is retained in [history](results/history/2026-11-28/). Its raw runs were lost before a second copy and used a different scoring scale.

Claude on behalf of DHH
