# Judging and repeatability

## Blind judging

The judges are GPT-6.2 Sol (`codex`, high effort) and Gemini 4 Neon High (`agy`), pinned in `pins.json`. Claude Opus 5.5 judged the earlier rounds, and those judgments are kept as a cross-check of the new pair and never feed a score. A run is scored only when every judge the campaign uses has answered every item; a partial answer is a failed session that is judged again, and a run whose checks crashed is unscored, never zero. `judge-loop` tallies every round, retries service limits in the final round and gives other judge failures one more round before archiving and scoring with those runs left unscored. Every judgment is stamped with the rubric version it was made under — a digest of the judge prompt, the rubrics, the task specs, how a run is laid out for the judges (`judge-prep`) and the judge models — and each campaign record carries the whole benchmark version: the Omarchy pin, the rubric versions, a digest of the checkers (`probe`, `playtest`, `check-make`, `check-config`, the stubs) and the weights. Changing a checker re-measures every run on the next `campaign` (or `bench`) from the runs themselves, except the state before a feedback turn, which is gone: its row names the probe that measured it (`pre_checks_version`). `scores` never averages records of different versions: it leaves them out and names them, and they come back by re-measuring or re-judging their [archived runs](running.md#archives).

## Repeatability

Everything that decides a score is pinned and recorded:

- the Omarchy under test: `pins.json` names a quattro commit, `setup` clones it to `$OMARCHY_CLONE`, and `run` refuses any other;
- the home every run starts in: the pinned Omarchy's configs, its pinned theme set headless the way the installer sets it, English, a neutral git identity, and Omarchy's skills and pi extension linked by Omarchy's own commands. Nothing is copied from the test machine's desktop, so which theme or language the machine is on doesn't matter;
- the tasks, rubrics, judge prompt and judge models (the rubric version), the judging seed, and the 30-minute task limit;
- per run (`provenance.json`, carried into the results): the agent and model, the CLI's version, a local model's recipe, runtime and image digest, the machine, and the harness commit.

Anchors and open-weight API models run each task three times. Other native agents, closed API models, and local models start with one run per task. `scores` reports the spread between repetitions when available, the gap between the judges, and each campaign's score. The overall 90% interval resamples tasks within each track and runs within each task. With one run per task, the interval reflects variation across tasks. `PASS=2 judge <judge>` scores every run a second time to measure a judge's own noise.

## Judging on a separate machine

Judging doesn't have to wait for a campaign, or happen on its machine. Codex judges with approvals off and a home that holds only its bind-mounted `auth.json`, under a permission profile that lets its commands read everything but that home, and write and reach nothing. Should a reply or log still contain a token from that file, the token is blanked and the session fails. Agy judges in plan mode in its own sandbox with its own sign-in. So the judging can run on a machine that holds credentials and never runs what the models wrote: start the campaign with `JUDGE_HERE=""`, and on the judging machine `harness/judge-loop <host> <campaign>` lays out, every 15 minutes (`EVAL_JUDGE_EVERY`), the runs measured so far there, judges them here (`judge-from`, which copies the layout without keys or logs and sends back only the judgments) and tallies there, until the campaign is done. Codex judge sessions share a usage limit with whatever else runs on the judging machine: with `EVAL_CODEX_JUDGE_SEM` naming a directory, at most `EVAL_CODEX_JUDGE_MAX` (8) run at once across every loop using it.

## The anchors

The four cloud anchors in `pins.json` are Claude Fable 5.2 (`claude:claude-fable-5-2`), Gemini 4 Neon High (`agy:gemini-4-neon-high`), Claude Opus 5.5 (`claude:claude-opus-5-5`) and GPT-6.2 Sol (`codex:gpt-6.2-sol`). Each anchor runs three repetitions per task when its native CLI is available. Its campaign record serves as a reference for later models. Changes to the rubric, tasks, or judges call for a fresh judgment from the retained runs. Use `harness/restore <archive>` if the runs are archived, then run `judge-prep`, `judge codex`, `judge agy`, and `tally` with `CAMPAIGN=<name>`. Moving the Omarchy pin starts a new benchmark version and requires new anchor runs.
