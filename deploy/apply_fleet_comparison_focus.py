"""Restore keyboard focus to the originating vessel comparison link."""
from pathlib import Path
import runpy
import sys

BASE = Path(__file__).resolve().parent
PARENT = 'a65342c09b0142dc699a3cc907d3e18d3caff2dac71b79199434a64d49e470b2'

if __name__ == "__main__":
    apply = runpy.run_path(str(BASE / "apply_editor_exit.py"))["apply"]
    apply(Path(sys.argv[1]), parent=PARENT, overlays=('fleet_comparison_focus.py',),
          previous_cache='ui162-demo-report-selection-readonly-work-rest', cache='ui162-demo-fleet-comparison-focus',
          suffix='demo-fleet-comparison-focus', scope='Restore keyboard focus to the originating vessel comparison link.')
