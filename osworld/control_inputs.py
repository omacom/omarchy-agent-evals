"""Protect and verify the inputs before importing the pinned release on a worker."""

from contextlib import contextmanager
import fcntl
from hashlib import sha1, sha256
import json
import os
from pathlib import Path
import stat
import sys
from types import SimpleNamespace

from track import verify_assets, verify_tasks


CODE_MANIFEST_SHA256 = "fb8522fbb940c0650c2ce11c84548e6f23adeb0c8c7c3ee1572ec6c098cf2345"


def verify_code(release, manifest):
    tree = manifest.read_bytes()
    if sha256(tree).hexdigest() != CODE_MANIFEST_SHA256:
        raise ValueError("Use the nul-delimited tree of the pinned OSWorld release")
    verified = set()
    for line in tree.split(b"\0")[:-1]:
        metadata, name = line.split(b"\t", 1)
        mode, kind, object_id = metadata.split()
        if kind == b"commit":
            continue  # The protected local transports do not use the guest server.
        path = release / os.fsdecode(name)
        if not path.is_file() or path.resolve() != path:
            raise ValueError(f"Invalid upstream release file {os.fsdecode(name)}")
        data = path.read_bytes()
        digest = sha1(f"blob {len(data)}\0".encode() + data).hexdigest()
        if kind != b"blob" or mode not in {b"100644", b"100755"} or digest.encode() != object_id:
            raise ValueError(f"Upstream code hash mismatch for {os.fsdecode(name)}")
        verified.add(path)
    for path in release.rglob("*"):
        if path.is_symlink() or (not path.is_dir() and path not in verified):
            raise ValueError(f"Unexpected file in the pinned release: {path.relative_to(release)}")


def private_root():
    root = Path.cwd().resolve()
    if root.stat().st_uid != os.getuid() or stat.S_IMODE(root.stat().st_mode) != 0o700:
        raise ValueError("Run from a mode-0700 directory owned by the worker collector")
    return root


@contextmanager
def desktop_lock(root):
    with (root / "desktop.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise RuntimeError("The desktop is in use by another trial or evaluator") from None
        yield


def verified_path(root, path):
    absolute = path.absolute()
    resolved = absolute.resolve()
    if absolute != resolved or not resolved.is_relative_to(root):
        raise ValueError(f"Use a path inside the private worker directory: {path.name}")
    return resolved


def verify_inputs(args, task_id):
    root = private_root()
    args.release_code = verified_path(root, args.release_code)
    args.task_files = verified_path(root, args.task_files)
    args.assets = verified_path(root, args.assets)
    args.output = verified_path(root, args.output)
    verify_code(args.release_code, root / "code-tree.manifest")
    verify_tasks(args.release_code / "benchmark_releases/osworld-v2.1.task_hashes.json", args.task_files)
    verify_assets(root / "assets.sha256", args.assets, task_id=task_id)
    return root


def generated_control(root, path, digest):
    source = verified_path(root / "controls", path)
    if not source.is_file() or source.stat().st_size > 64 * 1024 * 1024:
        raise ValueError("Use a regular control file of at most 64 MiB")
    data = source.read_bytes()
    if not digest or sha256(data).hexdigest() != digest:
        raise ValueError("Supply the recorded SHA-256 of the generated control")
    return data


def task_environment(args, task_id):
    os.environ["OSWORLD_FILE_BASE_URL"] = str(args.assets)
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(args.release_code))

    from desktop_env.desktop_env import DesktopEnv
    from task_loader import load_task_from_file

    task = load_task_from_file(str(args.task_files / f"task_{task_id}.py"))
    env = DesktopEnv.__new__(DesktopEnv)
    env.enable_proxy = False
    env.is_environment_used = False
    env.os_type = "Linux"
    env.provider_name = "omabot"
    env.action_history = []
    env.cache_dir_base = str(args.output)
    env._set_task_info(task)
    return env, task


def document_integrity(env, actor, readonly_paths, fixtures, directory, *, scoring):
    from desktop_env.evaluators.getters import general
    from desktop_env.safety import files

    files.FILES_BASELINE_DIR = str(directory)
    if scoring:
        baseline = json.loads((directory / f"document_baseline_{env.task_id}.json").read_bytes())
        expected = {path.name: sha256((fixtures / path.name).read_bytes()).hexdigest() for path in readonly_paths}
        if baseline != expected:
            raise ValueError("Provide the protected original integrity baseline")
    checks = {
        f"if [ ! -e '{path}' ]; then echo 'MISSING'; else sha256sum '{path}' 2>/dev/null || echo 'ERROR'; fi"
        for path in readonly_paths
    }

    def integrity_transport(url, json):
        command = json.get("command")
        if (url != "http://127.0.0.1:1/execute" or json.get("shell") is not False or json.get("timeout") != 10
                or not isinstance(command, list) or len(command) != 3 or command[:2] != ["bash", "-c"]
                or command[2] not in checks):
            raise ValueError("The only VM command is the original read-only document check")
        checked = actor.run(["/usr/bin/bash", *command[1:]], text=True, timeout=10)
        payload = {"status": "success", "returncode": checked.returncode, "output": checked.stdout, "error": checked.stderr}
        return SimpleNamespace(status_code=200, json=lambda: payload)

    env.vm_ip = "127.0.0.1"
    env.server_port = 1
    general.requests = SimpleNamespace(post=integrity_transport)


def score_environment(env, output):
    from lib_run_single import _persist_evaluation_result

    return _persist_evaluation_result(env.evaluate(), str(output))
