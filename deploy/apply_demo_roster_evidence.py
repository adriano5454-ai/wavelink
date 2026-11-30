"""Apply the scoped assignment document check to the verified demo runtime."""
from pathlib import Path
import runpy
import sys


BASE = Path(__file__).resolve().parent
PARENT = 'b317e690c69b4c190db85e660aec0f9c15b0497d43b4ece168b31b4ed0a279d9'

if __name__ == "__main__":
    apply = runpy.run_path(str(BASE / "apply_editor_exit.py"))["apply"]
    apply(Path(sys.argv[1]), parent=PARENT, overlays=("apply_roster_window.py", "apply_roster_window_ui.py"),
          previous_cache='ui162-demo-original-pdf-pt', cache="ui162-demo-roster-evidence",
          suffix="demo-roster-evidence", scope='Evaluate required certificates for the full saved assignment and open authorized evidence from the same calendar.')
