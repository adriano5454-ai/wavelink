"""Apply the selected Company report identity to authorized HR and Fleet PDFs."""
from pathlib import Path
import runpy
import sys

shared = runpy.run_path(str(Path(__file__).with_name("scoped_pdf_branding_common.py")))
once = shared["once"]
PARENT = "d21c73d797e81ec45a69b05d28d8efac8b8c44cb1608b725b3df77010589788b"


def hr_export(source):
    return once(source, '    return report_pdf(sheet["title"], [sheet], pt, summary=summary)',
                '    branding = hr.store.company_branding.report("hr")\n'
                '    return report_pdf(sheet["title"], [sheet], pt, summary=summary, branding=branding)')


def fleet_export(source):
    return once(source, 'return pdf(title, story, wide=True), "application/pdf", filename',
                'return pdf(title, story, wide=True, store=fleet.store, category="fleet_consumption"), "application/pdf", filename')


def transforms():
    return {"app/company_branding.py":shared["categories"], "app/static/company_branding.js":shared["controls"],
            "app/static/locale_pt_br.js":shared["report_labels"],
            "app/company_hr_pdf.py":lambda src:shared["render"](src, demo=False),
            "app/hr_report_export.py":hr_export, "app/company_fleet_reports.py":fleet_export}


if __name__ == "__main__":
    shared["apply_stage"](__file__, PARENT, "ui162-company-hr-readiness", "ui162-company-scoped-pdf-branding",
                         "company-scoped-pdf-branding", "Apply the saved project report profile to selected HR and Fleet consumption PDF exports.", sys.argv[1])
