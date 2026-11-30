"""Add a scoped source action to the existing bilingual HR calendar and warnings."""
from pathlib import Path


def replace_one(source, old, new):
    if source.count(old) != 1:
        raise ValueError("Unexpected HR calendar source near " + old[:60])
    return source.replace(old, new, 1)


def calendar(source):
    helpers = Path(__file__).with_name("roster_window_ui.js").read_text(encoding="utf-8").rstrip()
    source = replace_one(source, " function warningHtml(w){const tag=",
                         helpers + "\n function warningHtml(w){if(w.requirement_state)return rotationWarning(w);const tag=")
    source = replace_one(source, "window.AJHRInsights.summary(filtered)+(planningView",
                         "window.AJHRInsights.summary(filtered)+rotationPanel(filtered)+(planningView")
    source = replace_one(source, "  bindPlanningFilters();\n", "  bindRotationPanel(body);\n  bindPlanningFilters();\n")
    source = replace_one(source, "__hr121.t('Vencimentos'),count('document_expiry')",
                         "wtext('Documentos vencidos ou a vencer','Expired or expiring documents'),count('document_expiry')")
    return source


def transforms():
    return {"app/static/hr_workspace.js": calendar}
