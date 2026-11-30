"""Retain keyboard position and the selected UTC period when a comparison row leaves the permitted scope."""
from pathlib import Path
import runpy
import sys

BASE = Path(__file__).resolve().parent
PARENT = 'ad6683c9ab0c7173771544038008dd2f7ed7c566d0c818e5b7c0ab9b9a103725'

if __name__ == "__main__":
    apply = runpy.run_path(str(BASE / "apply_editor_exit.py"))["apply"]
    apply(Path(sys.argv[1]), parent=PARENT, overlays=('fleet_comparison_fallback.py',),
          previous_cache='ui162-demo-fleet-comparison-focus', cache='ui162-demo-fleet-comparison-fallback',
          suffix='demo-fleet-comparison-fallback', scope='Retain keyboard position and the selected UTC period when a comparison row leaves the permitted scope.')
