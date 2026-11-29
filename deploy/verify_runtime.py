"""Check an assembled WaveLink runtime against the deployment receipt."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def release_path(root, name):
    relative = PurePosixPath(name)
    if (not relative.parts or relative.as_posix() != name or relative.is_absolute()
            or ".." in relative.parts or "\\" in name or ":" in name):
        raise ValueError(f"Invalid release path: {name}")
    target = root.joinpath(*relative.parts)
    if target.resolve() != target or not target.is_relative_to(root):
        raise ValueError(f"Linked or external release path: {name}")
    return target


def verify_runtime(runtime, expected_digest):
    root = Path(runtime).resolve()
    raw = release_path(root, "RELEASE_FILES.json").read_bytes()
    digest = sha256(raw)
    if expected_digest is not None and digest != expected_digest:
        raise ValueError(f"Final runtime manifest: expected {expected_digest}, got {digest}")
    manifest = json.loads(raw)
    files = manifest["files"]
    if not files or manifest.get("format") != "aj-release-files-1":
        raise ValueError("Invalid or empty runtime manifest")
    for name, expected in files.items():
        if sha256(release_path(root, name).read_bytes()) != expected:
            raise ValueError(f"Runtime resource mismatch: {name}")
    actual = {p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file() or p.is_symlink()}
    extras = actual - set(files) - {"RELEASE_FILES.json"}
    if extras:
        raise ValueError(f"Unmanifested runtime resources: {sorted(extras)[:5]}")
    return dict(variant=manifest["variant"], resources=len(files), manifest_sha256=digest)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runtime", type=Path)
    parser.add_argument("deployment_manifest", type=Path)
    args = parser.parse_args()
    expected = json.loads(args.deployment_manifest.read_bytes())["runtime_manifest_sha256"]
    print(json.dumps(verify_runtime(args.runtime, expected)))
