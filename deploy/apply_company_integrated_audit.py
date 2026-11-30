"""Filter org positions by registered locations, apply scoped PDF branding and clarify HR and manifest report fields."""
from pathlib import Path
import runpy
import sys


BASE = Path(__file__).resolve().parent
PARENT = 'ab65844fa90d13a4327a7fc4437c84250d6aae674b65b9dff78b8cbf3710873f'

if __name__ == "__main__":
    apply = runpy.run_path(str(BASE / "apply_editor_exit.py"))["apply"]
    apply(Path(sys.argv[1]), parent=PARENT, overlays=('apply_org_base_filter.py', 'apply_company_scoped_pdf_branding.py', 'apply_hr_report_scope_labels.py', 'apply_manifest_report_language.py'),
          previous_cache='ui162-company-roster-evidence', cache='ui162-company-integrated-audit',
          suffix='company-integrated-audit', scope='Filter org positions by registered locations, apply scoped PDF branding and clarify HR and manifest report fields.')
