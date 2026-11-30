"""Assemble the Company HR, readiness, training, Fleet scale and help changes."""
from pathlib import Path
import runpy
import sys

BASE = Path(__file__).resolve().parent
PARENT = "c2e9ae2a93867aa3b3e221e81b18eb296426d7d4d2b33444489929df58419991"
OVERLAYS = (
    "apply_company_hr_pdf.py",
    "apply_company_readiness.py",
    "apply_company_work_rest.py",
    "apply_company_pt_pdf_viewer.py",
    "apply_company_fleet_chart_scale.py",
    "apply_company_help_toolbox.py",
)

if __name__ == "__main__":
    apply = runpy.run_path(str(BASE / "apply_editor_exit.py"))["apply"]
    apply(
        Path(sys.argv[1]), parent=PARENT, overlays=OVERLAYS,
        previous_cache="ui162-company-fleet-operations", cache="ui162-company-hr-readiness",
        suffix="company-hr-readiness",
        scope="Named Company HR reports, operational readiness, an isolated fictional Work & Rest exercise, Fleet charts and bilingual Help.",
    )
