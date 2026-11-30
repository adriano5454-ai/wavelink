"""Check the HR selector's allowed focus against genuine busy reasons in the shipped guard."""
from pathlib import Path
import os
import runpy
import subprocess
import unittest

OVERLAY = runpy.run_path(str(Path(__file__).resolve().parents[1] / "deploy" / "apply_hr_report_selection.py"))


class ReportSelection(unittest.TestCase):
    def test_exact_element_and_existing_busy_reasons(self):
        guard = OVERLAY["BUSY_AFTER"]
        runtime = os.environ.get("WAVELINK_TEST_SOURCE")
        if runtime:
            actual = (Path(runtime) / "app" / "static" / "app.js").read_text(encoding="utf-8")
            self.assertEqual(actual.count(guard), 1)
        checks = """
const assert = require('node:assert/strict');
const chooser = {matches: () => true}, other = {matches: () => true};
let editingMeta = false, dialogOpen = false;
const document = {activeElement: chooser, querySelector: () => dialogOpen};
const root = {contains: e => e === chooser || e === other};
assert.equal(pageBusy(), true);
assert.equal(pageBusy({type:'change',currentTarget:chooser}), true);
assert.equal(pageBusy(other), true);
assert.equal(pageBusy(chooser), false);
document.activeElement = other;
assert.equal(pageBusy(chooser), true);
document.activeElement = chooser;
editingMeta = true;
assert.equal(pageBusy(chooser), true);
editingMeta = false;
dialogOpen = true;
assert.equal(pageBusy(chooser), true);
"""
        subprocess.run(["node", "-e", guard + "\n" + checks], check=True)

    def test_transform_fails_closed_on_unexpected_input(self):
        for transform in OVERLAY["transforms"]().values():
            with self.assertRaises(ValueError):
                transform("unrecognized program")


if __name__ == "__main__":
    unittest.main()
