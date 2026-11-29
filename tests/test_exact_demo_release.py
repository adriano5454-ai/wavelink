"""Regression checks for the complete release chain and externally pinned receipt."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from deploy.materialize_runtime import build_stages, pending_runtime
from deploy.verify_runtime import release_path, sha256, verify_runtime
from ops.verify_demo_release import live_revision, verify_inputs


class ExactReleaseTests(unittest.TestCase):
    def test_recipe_includes_new_layers_in_order(self):
        recipe = ("RUN python extract_source.py vendor/source_parts.json /opt/wavelink/app "
                  "\\\n && python apply_ui93.py /opt/wavelink/app\n"
                  "RUN python deploy/apply_next.py /opt/wavelink/app\n"
                  "RUN python deploy/verify_runtime.py /opt/wavelink/app /opt/wavelink/DEPLOYMENT_FILES.json")
        self.assertEqual(build_stages(recipe), ["extract_source.py", "apply_ui93.py", "apply_next.py"])
        with self.assertRaises(ValueError):
            build_stages(recipe + "\nRUN python deploy/unknown.py /opt/wavelink/app")

    def test_runtime_requires_recorded_manifest_and_checks_every_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            data = b"canonical\n"
            (root / "asset").write_bytes(data)
            manifest = {"format": "aj-release-files-1", "files": {"asset": sha256(data)}, "variant": "test"}
            raw = json.dumps(manifest).encode()
            (root / "RELEASE_FILES.json").write_bytes(raw)
            self.assertEqual(verify_runtime(root, sha256(raw))["resources"], 1)
            with self.assertRaisesRegex(ValueError, "Final runtime manifest"):
                verify_runtime(root, "0" * 64)
            (root / "extra").touch()
            with self.assertRaisesRegex(ValueError, "Unmanifested"):
                verify_runtime(root, sha256(raw))
            (root / "extra").unlink()
            (root / "asset").write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError, "resource mismatch"):
                verify_runtime(root, sha256(raw))
            with self.assertRaises(ValueError):
                release_path(root, "../outside")

    def test_missing_tracked_input_blocks_new_release(self):
        with self.assertRaisesRegex(ValueError, "Tracked files absent"):
            verify_inputs({"new": "abc"}, {"files": {}}, "0" * 40)

    def test_failed_build_does_not_publish_partial_tree(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "runtime"
            with self.assertRaisesRegex(ValueError, "failed"):
                with pending_runtime(out) as pending:
                    pending.mkdir()
                    raise ValueError("failed")
            self.assertFalse(out.exists())

    @patch("ops.verify_demo_release.shutil.which", return_value="render")
    @patch("ops.verify_demo_release.subprocess.run")
    def test_deactivated_candidate_cannot_pass_live_check(self, run, which):
        run.return_value.stdout = json.dumps([
            {"status": "deactivated", "commit": {"id": "1" * 40}},
            {"status": "live", "commit": {"id": "2" * 40}, "id": "deployment"},
        ]).encode()
        with self.assertRaisesRegex(ValueError, "differs"):
            live_revision("1" * 40)
        self.assertEqual(live_revision("2" * 40)["deploy"], "deployment")


if __name__ == "__main__":
    unittest.main()
