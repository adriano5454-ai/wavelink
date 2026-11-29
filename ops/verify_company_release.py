"""Verify an exact company release using only local Git blobs and the recorded runtime manifest."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from deploy.materialize_runtime import pending_runtime, replay
from deploy.verify_runtime import release_path, sha256, verify_runtime

def git(repo, *args):
    return subprocess.check_output(["git", "-c", f"safe.directory={repo.as_posix()}",
                                    "-C", str(repo), *args])


def git_inputs(repo, revision, source):
    """Read canonical Git blobs, independent of checkout filters and line endings."""
    entries = git(repo, "ls-tree", "-rz", revision).split(b"\0")
    hashes = {}
    manifest = None
    command = ["git", "-c", f"safe.directory={repo.as_posix()}", "-C", str(repo),
               "cat-file", "--batch"]
    with subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE) as proc:
        try:
            for entry in filter(None, entries):
                record, path = entry.split(b"\t", 1)
                mode, kind, oid = record.split()
                name = path.decode("utf-8")
                if kind != b"blob" or mode not in (b"100644", b"100755"):
                    raise ValueError(f"Unsupported Git tree entry: {name}")
                proc.stdin.write(oid + b"\n")
                proc.stdin.flush()
                head = proc.stdout.readline().split()
                if len(head) != 3 or head[:2] != [oid, b"blob"]:
                    raise ValueError(f"Unexpected Git blob for {name}")
                data = proc.stdout.read(int(head[2]))
                if len(data) != int(head[2]) or proc.stdout.read(1) != b"\n":
                    raise ValueError(f"Incomplete Git blob: {name}")
                if name == "DEPLOYMENT_FILES.json":
                    manifest = json.loads(data)
                else:
                    hashes[name] = sha256(data)
                if name == "Dockerfile" or name.startswith(("deploy/", "vendor/")):
                    path = release_path(source, name)
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_bytes(data)
        finally:
            proc.stdin.close()
        if proc.wait() != 0:
            raise ValueError("Git blob enumeration failed")
    if not manifest or manifest.get("format") != "wavelink-repository-delivery-1":
        raise ValueError("Missing or invalid deployment manifest")
    return hashes, manifest


def verify_inputs(files, receipt):
    recorded = receipt["files"]
    for name, expected in recorded.items():
        if files.get(name) != expected:
            raise ValueError(f"Recorded deployment file mismatch: {name}")
    extras = sorted(files.keys() - recorded.keys())
    if extras:
        raise ValueError(f"Tracked files absent from deployment manifest: {extras[:5]}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path.cwd())
    parser.add_argument("--revision", required=True, help="Full, immutable local Git commit SHA")
    parser.add_argument("--output-runtime", type=Path, help="Keep verified runtime in a new directory")
    args = parser.parse_args()
    repo, revision = args.repo.resolve(), args.revision
    if not re.fullmatch("[0-9a-f]{40}", revision):
        parser.error("--revision must be a full, lowercase Git SHA")
    if git(repo, "rev-parse", "--verify", revision + "^{commit}").decode().strip() != revision:
        parser.error("Requested object is not the target commit")
    with tempfile.TemporaryDirectory(prefix="wavelink-company-replay-") as directory:
        source = Path(directory).resolve()
        hashes, receipt = git_inputs(repo, revision, source)
        verify_inputs(hashes, receipt)
        dest = args.output_runtime.absolute() if args.output_runtime else source / "runtime"
        with pending_runtime(dest) as pending:
            count = replay(source, pending)
            result = verify_runtime(pending, receipt["runtime_manifest_sha256"])
    print(json.dumps({**result, "revision": revision, "source_files": len(hashes), "overlays": count}))


if __name__ == "__main__":
    main()
