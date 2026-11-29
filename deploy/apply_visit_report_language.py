"""Render scoped public Demo reports in the language selected for this visit."""
from pathlib import Path
import re
import runpy
import sys

BASE = Path(__file__).resolve().parent
PARENT = "99e2d3599d11cfcc8967374f32efc38bb508cfbb0bc8325495c6c774b96cbaec"
once = runpy.run_path(str(BASE / "apply_wavelink_scoped_reports.py"))["once"]


def profile_language(s):
    return once(s, "# Some older services", '''def report_language(request):
    """Only a validated public showcase visit overrides the company's report language."""
    from .localization import company_locale
    if getattr(request.state, 'public_demo_read_only', False) is True:
        return ui_language(getattr(request.state, 'ui_language', None), 'en')
    return company_locale()


# Some older services''')


def fleet_api(s):
    return once(s, """        data, mime = export_report(store.fleet,a,site_id,start,end,getattr(request.state,'public_demo_read_only',False),fmt)""",
                """        from .profile_language import report_language
        data, mime = export_report(store.fleet,a,site_id,start,end,getattr(request.state,'public_demo_read_only',False),fmt,
                                   locale=report_language(request))""")


def fleet_export(s):
    s = once(s, "readonly, fmt):", "readonly, fmt, *, locale=None):")
    s = once(s, "pt = company_locale() == 'pt-BR'", "pt = (locale or company_locale()) == 'pt-BR'")
    return once(s, "return workbook_bytes(sheets),", "return workbook_bytes(sheets, locale=locale),")


def hr_api(s):
    s = once(s, "from .hr_report_export import export_workbook, report_tokens",
             "from .profile_language import report_language\nfrom .hr_report_export import export_workbook, report_tokens")
    s = once(s, "def report_excel(kind:str,", "def report_excel(request:Request,kind:str,")
    s = once(s, "content = export_workbook(store.hr, person, scope, kind, token)",
             "content = export_workbook(store.hr, person, scope, kind, token, locale=report_language(request))")
    return once(s, "content = export_pdf(store.hr, person, scope, kind, token, getattr(request.state,'public_demo_read_only',False))",
                "content = export_pdf(store.hr, person, scope, kind, token, getattr(request.state,'public_demo_read_only',False),\n                             locale=report_language(request))")


def hr_text(s):
    return once(s, 'def hr_text(source):\n    return source if company_locale()=="pt-BR"',
                'def hr_text(source, locale=None):\n    return source if (locale or company_locale())=="pt-BR"')


def hr_workspace(s):
    # Extract the two already reviewed, system-authored notes. Preserve all user-entered data.
    notes = re.findall(r"(?m)^            'coverage_note':hr_text\(('.*')\) if needs else hr_text\(('.*')\),$", s)
    if len(notes) != 1:
        raise ValueError("Expected the two existing coverage messages")
    recorded, empty = notes[0]
    s = once(s, f"'coverage_note':hr_text({recorded}) if needs else hr_text({empty}),",
             "'coverage_note':coverage_note(needs),")
    return once(s, "def project_workspace(", f"""def coverage_note(needs, locale=None):
    source = ({recorded}
              if needs else {empty})
    return hr_text(source, locale)


def project_workspace(""")


def hr_export(s):
    s = once(s, "from .hr_workspace import UNASSIGNED_DEPARTMENT", "from .hr_workspace import UNASSIGNED_DEPARTMENT, coverage_note")
    s = once(s, "def report_sheet(hr, actor, scope, kind, token):", "def report_sheet(hr, actor, scope, kind, token, locale=None):")
    s = once(s, 'workspace = hr.workspace(actor, **scope)\n    lang = int(company_locale() == "pt-BR")',
             '''workspace = hr.workspace(actor, **scope)
    token_lang = int(company_locale() == "pt-BR")
    lang = token_lang if locale is None else int(locale == "pt-BR")''')
    s = once(s, "    rows = selected_rows(workspace, kind, lang)\n    if token != report_token(scope, kind, workspace, rows):",
             """    # Verify the existing scoped snapshot before translating any presentation values.
    rows = selected_rows(workspace, kind, token_lang)
    if token != report_token(scope, kind, workspace, rows):""")
    s = once(s, "    title = TITLES[kind][lang]", """    if lang != token_lang:
        rows = selected_rows(workspace, kind, lang)
    title = TITLES[kind][lang]""")
    s = once(s, 'metadata.append(workspace["coverage_note"])',
             'metadata.append(workspace["coverage_note"] if lang == token_lang else coverage_note(workspace["needs"], locale))')
    s = once(s, "def export_workbook(hr, actor, scope, kind, token):", "def export_workbook(hr, actor, scope, kind, token, *, locale=None):")
    s = once(s, "return workbook_bytes([report_sheet(hr, actor, scope, kind, token)])",
             "return workbook_bytes([report_sheet(hr, actor, scope, kind, token, locale)], locale=locale)")
    s = once(s, "def export_pdf(hr, actor, scope, kind, token, demo=False):",
             "def export_pdf(hr, actor, scope, kind, token, demo=False, *, locale=None):")
    s = once(s, "sheet = report_sheet(hr, actor, scope, kind, token)", "sheet = report_sheet(hr, actor, scope, kind, token, locale)")
    return once(s, 'pt = company_locale() == "pt-BR"', 'pt = (locale or company_locale()) == "pt-BR"')


def report_text(s):
    s = once(s, "def report_text(literal: str) -> str:", "def report_text(literal: str, *, locale=None) -> str:")
    return once(s, "if company_locale() != PT_BR:\n        return literal", "if (locale or company_locale()) != PT_BR:\n        return literal")


def workbook(s):
    s = once(s, "class _Styles:\n    def __init__(self):",
             "class _Styles:\n    def __init__(self, locale=None):\n        self.locale = locale or report_localization.company_locale()")
    s = once(s, "if report_localization.company_locale() == 'pt-BR' else", "if self.locale == 'pt-BR' else")
    for label in ("Page ", " of "):
        s = once(s, f"report_localization.report_text('{label}')", f"report_localization.report_text('{label}', locale=styles.locale)")
    s = once(s, "def workbook_bytes(sheets):", "def workbook_bytes(sheets, *, locale=None):")
    return once(s, "styles = _Styles()", "styles = _Styles(locale)")


def transforms():
    return {"app/profile_language.py": profile_language, "app/fleet_api.py": fleet_api,
            "app/wavelink_fleet_report_model.py": fleet_export, "app/hr_api.py": hr_api,
            "app/hr_report_export.py": hr_export, "app/hr_text_ui121.py": hr_text,
            "app/hr_workspace.py": hr_workspace, "app/report_localization.py": report_text,
            "app/workbook_export.py": workbook}


if __name__ == "__main__":
    runpy.run_path(str(BASE / "apply_editor_exit.py"))["apply"](
        Path(sys.argv[1]), parent=PARENT, overlays=(Path(__file__).name,),
        previous_cache="ui162-scoped-app-reports", cache=None, suffix="visit-report-language",
        scope="Render scoped HR and Fleet PDF/Excel in the public visitor's selected language.")
