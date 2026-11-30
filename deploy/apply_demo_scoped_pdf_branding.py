"""Keep the public fictional report identity separate from each named project."""
from pathlib import Path
import runpy
import sys

shared = runpy.run_path(str(Path(__file__).with_name("scoped_pdf_branding_common.py")))
once = shared["once"]
PARENT = "c7b14528972304b2a87ade5273d546cfad9c9fde683a8221d89c6e62ce76cfe6"


def hr_export(source):
    anchor = "    return report_pdf(sheet['title'], [sheet], pt, demo=demo,"
    return once(source, anchor, "    branding = None if demo else hr.store.company_branding.report('hr')\n"
                + anchor + " branding=branding,")


def fleet_export(source):
    anchor = "        return report_pdf(heading,sheets,pt,demo=readonly,summary=summary),'application/pdf'"
    return once(source, anchor,
                "        branding = None if readonly else fleet.store.company_branding.report('fleet_consumption')\n"
                "        return report_pdf(heading,sheets,pt,demo=readonly,summary=summary,branding=branding),'application/pdf'")


def document(source):
    source = shared["render"](source, demo=True)
    source = once(source, 'import io\n', 'import io\nfrom pathlib import Path\n')
    source = once(source, "    def decorate(c,d):",
                  "    public_logo = Path(__file__).with_name('static') / 'icons' / 'aj-company-logo-on-white.png' if demo else None\n"
                  "    def decorate(c,d):")
    anchor = "        c.setFillColor(colors.white);c.setFont('Helvetica-Bold',11);c.drawString(margin,h-24,"
    source = once(source, anchor,
                  "        text_x = margin\n"
                  "        if public_logo is not None:\n"
                  "            c.drawImage(str(public_logo), margin,h-31,width=99,height=24,preserveAspectRatio=True,anchor='c')\n"
                  "            text_x += 111\n"
                  + anchor.replace("drawString(margin", "drawString(text_x"))
    source = once(source, "label('DEMO DATA','DADOS FICTÍCIOS')", "label('FICTIONAL DEMO DATA','DADOS FICTÍCIOS')")
    source = once(source, "        c.drawString(margin,20,label('Generated','Gerado em')+' '+generated)",
                  "        credit = 'WaveLink · AJ Offshore Solutions  |  ' if demo else ''\n"
                  "        c.drawString(margin,20,credit+label('Generated','Gerado em')+' '+generated)")
    return source


def transforms():
    return {"app/company_branding.py":shared["categories"], "app/static/company_branding.js":shared["controls"],
            "app/static/locale_pt_br.js":shared["report_labels"],
            "app/wavelink_report_document.py":document, "app/hr_report_export.py":hr_export,
            "app/wavelink_fleet_report_model.py":fleet_export}


if __name__ == "__main__":
    shared["apply_stage"](__file__, PARENT, "ui162-demo-work-rest-hr-tab", "ui162-demo-scoped-pdf-branding",
                         "demo-scoped-pdf-branding", "Identify fictional public HR and Fleet PDFs using the shipped WaveLink and AJ Offshore Solutions brand; honor selected named project profiles.", sys.argv[1])
