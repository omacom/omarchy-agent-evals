#!/usr/bin/env python3
"""Run the original audio grader on the sealed output with its reference probe restored."""

from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory


RUNNER = Path(__file__).resolve().parents[1]


ORIGINAL_CHECKS = '    checks.update(f"cat \'{path}\' 2>/dev/null || true" for path in outputs)\n'
ORIGINAL_PROBE = '               f"\'{task.RESULT_AUDIO}\' 2>/dev/null || true")\n'
REFERENCE_CHECK = '    checks.add(f"test -f \'{task.MUSIC_BED}\' && echo OK || echo NO")\n'
REFERENCE_PROBE = ('    checks.add("ffprobe -v error -print_format json -show_streams -show_format "\n'
                   '               f"\'{task.MUSIC_BED}\' 2>/dev/null || true")\n')


def amended_source():
    source = (RUNNER / "audio_control.py").read_text()
    if source.count(ORIGINAL_CHECKS) != 1 or source.count(ORIGINAL_PROBE) != 1:
        raise ValueError("Use the registered audio transport")
    return source.replace(ORIGINAL_CHECKS, ORIGINAL_CHECKS + REFERENCE_CHECK).replace(
        ORIGINAL_PROBE, ORIGINAL_PROBE + REFERENCE_PROBE)


def score_adapter(args, operation, output):
    if operation != "score" or args.task != "084":
        raise ValueError("This transport amendment only scores Task 084")
    with TemporaryDirectory(dir=Path.cwd()) as temporary:
        source = Path(temporary) / "audio_control.py"
        source.write_text(amended_source())
        env = {**os.environ, "PYTHONPATH": str(RUNNER)}
        subprocess.run([sys.executable, "-s", "-B", str(source), operation, str(args.release_code),
                        str(args.task_files), str(args.assets), str(output), "--task", args.task],
                       env=env, check=True)


def main():
    if sys.argv[1:3] != ["score", "084"] or len(sys.argv) < 5:
        raise SystemExit("Use the registered Task 084 scoring command")
    sys.path.insert(0, str(RUNNER))
    import trial

    trial.run_adapter = score_adapter
    trial.main()
    attempt = Path(sys.argv[4])
    record = attempt / "trial.json"
    evidence = json.loads(record.read_bytes())
    if evidence["status"] == "scored":
        evidence["scoring_amendment_sha256"] = sha256(Path(__file__).read_bytes()).hexdigest()
        evidence["amended_audio_adapter_sha256"] = sha256(amended_source().encode()).hexdigest()
        record.write_text(json.dumps(evidence, indent=2) + "\n")


if __name__ == "__main__":
    main()
