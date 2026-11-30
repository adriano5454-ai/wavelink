"""Exercise the materialized native selector binding in a fictional browser-only fixture."""
import os
from pathlib import Path
import shutil
import subprocess

import pytest


def test_inventory_touch_keyboard():
    node = shutil.which("node")
    if not node or not os.environ.get("WAVELINK_TEST_SOURCE"):
        pytest.skip("Requires a materialized runtime and Node")
    if subprocess.run([node, "-e", "require.resolve('playwright-core')"], capture_output=True).returncode:
        pytest.skip("Requires Playwright Core and Chromium")
    subprocess.run([node, str(Path(__file__).with_name("inventory_touch_keyboard.cjs"))],
                   check=True, timeout=120)
