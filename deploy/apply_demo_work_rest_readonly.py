"""Replace the archived Demo HR call-to-action with its read-only fictional sample."""
from pathlib import Path
import runpy
import sys

BASE = Path(__file__).resolve().parent
PARENT = "0f8d450bd8ca9ac5b03ff0ed27c57ec3ad72f9fd8bbd4491b23902e7e7d0136b"


def hr_workspace(source):
    archived = (BASE / "demo_work_rest_hr_tab.js").read_text(encoding="utf-8").strip()
    old_panel = archived[archived.index("function renderWorkRestPanel()"):].strip()
    if source.count(old_panel) != 1:
        raise ValueError("Unexpected native Demo Work & Rest section")
    panel = (BASE / "demo_work_rest_sample_panel.js").read_text(encoding="utf-8").strip()
    return source.replace(old_panel, panel, 1)


def transforms():
    return {"app/static/hr_workspace.js": hr_workspace}


if __name__ == "__main__":
    runpy.run_path(str(BASE / "apply_editor_exit.py"))["apply"](
        Path(sys.argv[1]), parent=PARENT, overlays=(Path(__file__).name,),
        previous_cache="ui162-demo-hr-report-selection", cache="ui162-demo-report-selection-readonly-work-rest",
        suffix="demo-readonly-work-rest", scope="Open a read-only fictional work and rest sample in public Demo HR.")
