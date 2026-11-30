"""Filter org positions by registered locations, apply scoped PDF branding and clarify HR and manifest report fields."""
from pathlib import Path
import runpy
import sys


BASE = Path(__file__).resolve().parent
PARENT = 'a0070ae17a298cdc7bec01d107bdc886bd0afffe41e30a6e1ac12823e017c87e'

if __name__ == "__main__":
    apply = runpy.run_path(str(BASE / "apply_editor_exit.py"))["apply"]
    apply(Path(sys.argv[1]), parent=PARENT, overlays=('apply_org_base_filter.py', 'apply_demo_scoped_pdf_branding.py', 'apply_hr_report_scope_labels.py', 'apply_manifest_report_language.py'),
          previous_cache='ui162-demo-roster-evidence', cache='ui162-demo-integrated-audit',
          suffix='demo-integrated-audit', scope='Filter org positions by registered locations, apply scoped PDF branding and clarify HR and manifest report fields.')
