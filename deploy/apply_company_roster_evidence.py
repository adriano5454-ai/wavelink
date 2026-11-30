"""Apply the scoped assignment document check to the verified company runtime."""
from pathlib import Path
import runpy
import sys


BASE = Path(__file__).resolve().parent
PARENT = 'd21c73d797e81ec45a69b05d28d8efac8b8c44cb1608b725b3df77010589788b'

if __name__ == "__main__":
    apply = runpy.run_path(str(BASE / "apply_editor_exit.py"))["apply"]
    apply(Path(sys.argv[1]), parent=PARENT, overlays=("apply_roster_window.py", "apply_roster_window_ui.py"),
          previous_cache='ui162-company-hr-readiness', cache="ui162-company-roster-evidence",
          suffix="company-roster-evidence", scope='Evaluate required certificates for the full saved assignment and open authorized evidence from the same calendar.')
