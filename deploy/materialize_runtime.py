"""Materialize the application's Dockerfile release chain into a new directory."""
import argparse
from contextlib import contextmanager
import json
from pathlib import Path
import re
import runpy
import sys
import tempfile
from unittest.mock import patch

if __package__:
    from .verify_runtime import release_path, sha256, verify_runtime
else:
    from verify_runtime import release_path, sha256, verify_runtime

ROOT = Path(__file__).resolve().parents[1]
APP = "/opt/wavelink/app"


def build_stages(dockerfile):
    instructions = re.sub(r"\\\r?\n\s*", " ", dockerfile).splitlines()
    stages = []
    for line in instructions:
        if not line.startswith("RUN "):
            continue
        for command in line[4:].split("&&"):
            cmd = command.strip()
            if cmd == f"python extract_source.py vendor/source_parts.json {APP}":
                stages.append("extract_source.py")
            elif match := re.fullmatch(r"python (?:deploy/)?(apply_\w+\.py) " + re.escape(APP), cmd):
                stages.append(match[1])
            elif cmd.startswith("python deploy/verify_runtime.py ") and cmd.split() == [
                    "python", "deploy/verify_runtime.py", APP, "/opt/wavelink/DEPLOYMENT_FILES.json"]:
                continue
            elif cmd.startswith("python -m pip install ") or cmd.startswith("rm vendor/source.part"):
                continue
            elif APP in cmd or cmd.startswith("python "):
                raise ValueError(f"Unsupported runtime build instruction: {cmd}")
    if not stages or stages[0] != "extract_source.py" or len(stages) != len(set(stages)):
        raise ValueError("Invalid Dockerfile runtime stage order")
    return stages


def replay(source, dest):
    dest = Path(dest).absolute()
    if dest.exists() or dest.is_symlink():
        raise ValueError("Use a new destination; existing files will not be overwritten.")
    stages = build_stages((source / "Dockerfile").read_text(encoding="utf-8"))
    original_write_text = Path.write_text

    def write_lf(path, data, encoding=None, errors=None, newline=None):
        return original_write_text(path, data, encoding=encoding or "utf-8", errors=errors,
                                   newline="\n" if newline is None else newline)

    with patch.object(Path, "write_text", write_lf), patch.object(sys, "dont_write_bytecode", True):
        for stage in stages:
            script = source / "deploy" / stage
            args = [str(script), str(dest)]
            if stage == "extract_source.py":
                args.insert(1, str(source / "vendor/source_parts.json"))
            with patch.object(sys, "argv", args):
                runpy.run_path(str(script), run_name="__main__")
    return len(stages) - 1


@contextmanager
def pending_runtime(destination):
    dest = Path(destination).absolute()
    if dest.exists() or dest.is_symlink():
        raise ValueError("Use a new destination; existing files will not be overwritten.")
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".wavelink-build-", dir=dest.parent) as directory:
        pending = Path(directory) / "runtime"
        yield pending
        if dest.exists() or dest.is_symlink():
            raise ValueError("Destination appeared during the build")
        pending.rename(dest)


def main(destination):
    receipt = json.loads((ROOT / "DEPLOYMENT_FILES.json").read_bytes())
    with tempfile.TemporaryDirectory(prefix="wavelink-build-sources-") as directory:
        source = Path(directory).resolve()
        for name, expected in receipt["files"].items():
            if name != "Dockerfile" and not name.startswith(("deploy/", "vendor/")):
                continue
            data = release_path(ROOT, name).read_bytes()
            if sha256(data) != expected:
                # Some Windows Git checkouts expand LF to CRLF. Only accept the
                # normalization when its bytes match the pinned hash exactly.
                if b"\x00" not in data:
                    try:
                        data.decode("utf-8")
                    except UnicodeDecodeError:
                        pass
                    else:
                        data = data.replace(b"\r\n", b"\n")
                if sha256(data) != expected:
                    raise ValueError(f"Deployment source mismatch: {name}")
            path = release_path(source, name)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        with pending_runtime(destination) as pending:
            count = replay(source, pending)
            result = verify_runtime(pending, receipt["runtime_manifest_sha256"])
    print(json.dumps({**result, "overlays": count}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", metavar="NEW_DIRECTORY", type=Path)
    main(parser.parse_args().destination)
