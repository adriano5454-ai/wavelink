"""Verify one exact Demo Git revision and optionally confirm it is live on Render."""
import argparse
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from deploy.materialize_runtime import pending_runtime, replay
from deploy.verify_runtime import release_path, sha256, verify_runtime

DEMO = "srv-daqas5k9v7es73cgjhp0"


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


def verify_inputs(files, receipt, revision):
    recorded = receipt["files"]
    for name, digest in recorded.items():
        if files.get(name) != digest:
            raise ValueError(f"Recorded deployment file mismatch: {name}")
    extra = sorted(files.keys() - recorded.keys())
    # 9b9adaf predates full coverage and omits one test from its manifest.
    if (revision == "9b9adaf509f26ada7b0c9180b569194a6d50462f"
            and extra == ["tests/test_vessel_reading_ranges.py"]):
        print("Historical receipt omits tests/test_vessel_reading_ranges.py", file=sys.stderr)
    elif extra:
        raise ValueError(f"Tracked files absent from deployment manifest: {extra[:5]}")


def live_revision(revision):
    executable = shutil.which("render")
    if not executable:
        raise ValueError("Render CLI must be on PATH to check the live release")
    result = subprocess.run([executable, "deploys", "list", DEMO, "--output", "json"],
                            check=True, stdout=subprocess.PIPE, timeout=45)
    deploys = [item.get("deploy", item) for item in json.loads(result.stdout)]
    live = [d for d in deploys if d["status"] == "live"]
    if len(live) != 1 or live[0]["commit"]["id"] != revision:
        observed = [d["commit"]["id"] for d in live]
        raise ValueError(f"Render Demo live revision {observed} differs from {revision}")
    return {"service": DEMO, "deploy": live[0]["id"], "revision": revision,
            "finished_at": live[0].get("finishedAt")}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path.cwd())
    parser.add_argument("--revision", required=True, help="Full, immutable Git commit SHA")
    parser.add_argument("--output-runtime", type=Path, help="Keep assembled runtime in a new directory")
    parser.add_argument("--write-manifest", action="store_true",
                        help="Regenerate DEPLOYMENT_FILES.json for the committed inputs at HEAD")
    parser.add_argument("--live", action="store_true",
                        help="After local verification, require the same revision live on the Demo")
    args = parser.parse_args()
    repo, revision = args.repo.resolve(), args.revision
    if not re.fullmatch("[0-9a-f]{40}", revision):
        parser.error("--revision must be a full, lowercase Git SHA")
    if git(repo, "rev-parse", "--verify", revision + "^{commit}").decode().strip() != revision:
        parser.error("Requested object is not the target commit")
    if args.write_manifest:
        if args.live:
            parser.error("Use --live on the final verified commit after deployment")
        if git(repo, "rev-parse", "HEAD").decode().strip() != revision:
            parser.error("Manifest generation requires the target commit checked out")
        if git(repo, "status", "--porcelain", "--untracked-files=no"):
            parser.error("Commit tracked changes before regenerating the manifest")
    with tempfile.TemporaryDirectory(prefix="wavelink-demo-replay-") as directory:
        source = Path(directory).resolve()
        dest = args.output_runtime.absolute() if args.output_runtime else source / "runtime"
        hashes, receipt = git_inputs(repo, revision, source)
        if not args.write_manifest:
            verify_inputs(hashes, receipt, revision)
        with pending_runtime(dest) as pending:
            count = replay(source, pending)
            expected = None if args.write_manifest else receipt["runtime_manifest_sha256"]
            result = verify_runtime(pending, expected)
    if args.write_manifest:
        receipt["runtime_manifest_sha256"] = result["manifest_sha256"]
        receipt["files"] = dict(sorted(hashes.items()))
        filename = repo / "DEPLOYMENT_FILES.json"
        data = (json.dumps(receipt, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
        with tempfile.NamedTemporaryFile(dir=repo, delete=False) as pending:
            pending.write(data)
        try:
            Path(pending.name).replace(filename)
        finally:
            Path(pending.name).unlink(missing_ok=True)
    if args.live:
        result["render"] = live_revision(revision)
    print(json.dumps({**result, "revision": revision, "source_files": len(hashes),
                      "overlays": count, "manifest_generated": args.write_manifest}))


if __name__ == "__main__":
    main()
