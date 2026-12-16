# Task 084 scoring transport amendment

Task 084's original render-report scorer probes the supplied music bed to establish the expected output duration. The registered worker transport initially allowed the same read-only probes for the rendered output. The first contestant to leave a report reached the missing reference probe and the transport raised before the original scorer could return a reward.

Copy this directory into `census/recovery` inside the private worker directory. Invoke `score_audio_084.py` with the usual `trial.py score 084` arguments on the same sealed attempt. If an earlier score invocation created a `score` directory without a canonical result, preserve that directory and its error beside the recovered score. The amendment allows exactly the original fixed file-existence and FFprobe commands for the supplied music bed. The existing runner checks registration, release bytes, fixtures, client outcome and seal before invoking the grader. The original scorer still determines timing and reward. The successful trial record adds the amendment and amended transport SHA-256 values. The frozen subset manifest and the existing adapters retain their registered bytes.

## Graphical account package privileges

One Task 043 attempt changed the worker's package database through Omarchy's curated application installer. The scorer refused the attempt as infrastructure. The selected workflow stays in the census and gets a fresh worker.

Install `00-osworld-actor.rules` as root under `/etc/polkit-1/rules.d/` on fresh workers before the graphical login. It denies Omarchy administrative actions, PackageKit and generic `pkexec` to the graphical account named `user`. Install the assigned workflow's packages through the worker collector before setup. Package fingerprints remain checked from setup to score.
