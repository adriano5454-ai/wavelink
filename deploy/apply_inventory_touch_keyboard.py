"""Keep one activation on Space keyup while a native Inventory touch press is ending."""
from pathlib import Path
import runpy
import sys

BASE = Path(__file__).resolve().parent
PARENT = 'a574d7b0189652b08ca6b4538e1694d908518a86347c26ef23b98d4ed58d4581'

if __name__ == "__main__":
    apply = runpy.run_path(str(BASE / "apply_editor_exit.py"))["apply"]
    apply(Path(sys.argv[1]), parent=PARENT, overlays=("inventory_touch_keyboard.py",),
          previous_cache='ui162-demo-inventory-touch', cache="ui162-demo-inventory-touch-keyboard",
          suffix="demo-inventory-touch-keyboard", scope="Complete a confirmed Inventory touch-to-Space handoff on keyup.")
