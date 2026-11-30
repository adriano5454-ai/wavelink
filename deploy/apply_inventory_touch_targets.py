"""Give Inventory card selection and opening independent touch targets."""
from pathlib import Path
import runpy
import sys

BASE = Path(__file__).resolve().parent
PARENT = '5117596a4c5358ccf5ed118486c4439b166b81dca2353cb697604682a5e6c88b'

if __name__ == "__main__":
    apply = runpy.run_path(str(BASE / "apply_editor_exit.py"))["apply"]
    apply(Path(sys.argv[1]), parent=PARENT, overlays=("inventory_touch_targets.py",),
          previous_cache='ui162-demo-fleet-comparison-fallback', cache="ui162-demo-inventory-touch",
          suffix="demo-inventory-touch", scope="Separate selection and opening on narrow inventory cards.")
