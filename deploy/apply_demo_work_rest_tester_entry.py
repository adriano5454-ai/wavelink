"""Show the opt-in Work & Rest tester link in the admitted public Demo's HR header."""
from pathlib import Path
import runpy
import sys


BASE = Path(__file__).resolve().parent
PARENT = "60ed0a1ed04149febb2829f01d8b42d419cf80488db51f8ba4bbe687492a595a"


def hr_entry(source):
    header = " function hrHelpUrl(section,mode){"
    refresh = "+button('hr-refresh',__wl118.t('Refresh'))+"
    if source.count(header) != 1 or source.count(refresh) != 1:
        raise ValueError("Unexpected public Demo HR header before adding the tester entry")
    helper = (BASE / "demo_hr_tester_entry.js").read_text(encoding="utf-8").rstrip()
    return source.replace(header, helper + "\n" + header).replace(refresh, "+workRestTesterLink()" + refresh)


def transforms():
    return {"app/static/hr_workspace.js": hr_entry}


if __name__ == "__main__":
    runpy.run_path(str(BASE / "apply_editor_exit.py"))["apply"](
        Path(sys.argv[1]), parent=PARENT, overlays=(Path(__file__).name,),
        previous_cache="ui162-demo-help-verification", cache="ui162-demo-hr-work-rest-tester",
        suffix="demo-hr-work-rest-tester",
        scope="Add a bilingual, opt-in browser-only Work & Rest tester link to public Demo HR.")
