"""Limit background offline shell preparation while preserving the completed prior Demo cache."""
from pathlib import Path
import runpy
import sys


BASE = Path(__file__).resolve().parent
PARENT = '42b580fd769c944161b56ce85c259d6ee258434f54ee1183adc4e486b065169f'

if __name__ == "__main__":
    apply = runpy.run_path(str(BASE / "apply_editor_exit.py"))["apply"]
    apply(Path(sys.argv[1]), parent=PARENT, overlays=('apply_demo_bounded_precache.py',),
          previous_cache='ui162-demo-integrated-audit', cache='ui162-demo-integrated-cold-cache',
          suffix='demo-integrated-cold-cache', scope='Limit background offline shell preparation while preserving the completed prior Demo cache.')
