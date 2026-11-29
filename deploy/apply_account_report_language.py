"""Honor a named company account's language for the existing HR and vessel reports."""
from pathlib import Path
import runpy
import sys

BASE = Path(__file__).resolve().parent
PARENT = "4cc01f2ea127053bf40e29ed5895958c1a478c133b98ee40dcdae4df3fb0fdb6"
once = runpy.run_path(str(BASE / "apply_org_chart_filters.py"))["replace_once"]


def report_localization(s):
    # Only the report frame/formatters use this context. Deployment identity and saved data do not.
    if s.count("company_locale()") != 4:
        raise ValueError("Unexpected report language helpers")
    s = s.replace("company_locale()", "report_language()")
    return once(s, "from .localization import PT_BR, company_locale", '''from contextlib import contextmanager
from contextvars import ContextVar
from .localization import PT_BR, company_locale

_report_language = ContextVar("wavelink_report_language", default=None)


def report_language():
    return _report_language.get() or company_locale()


@contextmanager
def account_report_language(actor, *, use_preference=True):
    """Use only the authenticated session's current preference for this render."""
    choice = actor.get("preferred_language") if use_preference and actor.get("user_id") else None
    token = _report_language.set(choice if choice in ("en", PT_BR) else company_locale())
    try:
        yield
    finally:
        _report_language.reset(token)
''')


def scoped_renderer(s, anchor, actor, *, format_switch=False):
    """Wrap one existing synchronous render call without altering its arguments or authorization."""
    lines = s.splitlines(keepends=True)
    matches = [line for line in lines if line.startswith("        "+anchor)]
    if len(matches) != 1:
        raise ValueError("Expected one report call: "+anchor)
    original = matches[0]
    # Preserve machine-readable CSV headings for existing integrations.
    options = ', use_preference=fmt in ("pdf", "xlsx")' if format_switch else ""
    return once(s, original, "        from .report_localization import account_report_language\n"
                f"        with account_report_language({actor}{options}):\n    "+original)


def hr_export(s):
    s = once(s, "from .localization import company_locale", "from .localization import company_locale\nfrom .report_localization import report_language")
    s = once(s, 'workspace = hr.workspace(actor, **scope)\n    lang = int(company_locale() == "pt-BR")',
             '''workspace = hr.workspace(actor, **scope)
    snapshot_lang = int(company_locale() == "pt-BR")
    lang = int(report_language() == "pt-BR")''')
    s = once(s, '    rows = selected_rows(workspace, kind, lang)\n    if token !=',
             '    rows = selected_rows(workspace, kind, snapshot_lang)\n    if token !=')
    s = once(s, '    title = TITLES[kind][lang]', '''    # Keep the original scope/revision token independent of how the same rows are displayed.
    if lang != snapshot_lang:
        rows = selected_rows(workspace, kind, lang)
    title = TITLES[kind][lang]''')
    return once(s, 'metadata.append(workspace["coverage_note"])', '''note = workspace["coverage_note"]
        if lang != snapshot_lang:
            # This field is a server-authored explanation with an existing reviewed translation.
            from .hr_text_ui121 import EN
            if lang:
                note = next((pt for pt, english in EN.items() if english == note), note)
            else:
                note = EN.get(note, note)
        metadata.append(note)''')


def transforms():
    return {
        "app/report_localization.py": report_localization,
        "app/workbook_export.py": lambda s: once(s, "report_localization.company_locale()", "report_localization.report_language()"),
        "app/hr_report_export.py": hr_export,
        "app/hr_api.py": lambda s: scoped_renderer(s, "content = export_workbook(", "person"),
        "app/fleet_api.py": lambda s: scoped_renderer(s, "return Response(manifest_pdf(", "a"),
        "app/vessel_logs_api.py": lambda s: scoped_renderer(s, "mime,data=export_report(", "a", format_switch=True),
        "app/log_api.py": lambda s: scoped_renderer(s, "mime,raw=export_report(", "a", format_switch=True),
    }


if __name__ == "__main__":
    runpy.run_path(str(BASE / "apply_editor_exit.py"))["apply"](
        Path(sys.argv[1]), parent=PARENT, overlays=(Path(__file__).name,), cache=None,
        suffix="account-report-language",
        scope="Use the named account's language for existing scoped HR spreadsheets, manifest PDFs and logbook reports.")
