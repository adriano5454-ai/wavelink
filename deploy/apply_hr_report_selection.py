"""Keep the focused HR report type, its visible rows and its authorized download aligned."""
from hashlib import sha256
from pathlib import Path
import runpy
import sys

PARENTS = {
    "636edf308b58296e13ce489ca6956cf8c2b902e4a14d94d25b8c0c9820f09f30": "demo",
    "988e5c22b433857eb179262dc6090ac9cb78763d88bc6f0aaec2186e2fb07bc5": "company",
}
BUSY_BEFORE = """function pageBusy(){return !!document.querySelector('dialog[open]') || editingMeta ||
    (root.contains(document.activeElement)&&document.activeElement.matches('input,textarea,select,[contenteditable="true"]'));}"""
BUSY_AFTER = """function pageBusy(allowedFocus=null){
    const active=document.activeElement;
    return !!document.querySelector('dialog[open]') || editingMeta ||
        (root.contains(active)&&active!==allowedFocus&&active.matches('input,textarea,select,[contenteditable="true"]'));
}"""
CHANGES = (
    ("function contextBusy(){return H.dialog.open||H.busy()&&", "function contextBusy(allowedFocus=null){return H.dialog.open||H.busy(allowedFocus)&&"),
    ("function ready(){", "function ready(allowedFocus=null){"),
    ("return current()&&!form&&!contextBusy()&&", "return current()&&!form&&!contextBusy(allowedFocus)&&"),
    ("el('hr-report-kind')?.addEventListener('change',e=>{if(!ready())return;reportKind=e.target.value;",
     "el('hr-report-kind')?.addEventListener('change',e=>{const picker=e.currentTarget;if(!ready(picker)){picker.value=reportKind;return;}reportKind=picker.value;"),
)


def replace_once(source, before, after):
    if source.count(before) != 1:
        raise ValueError("Unexpected HR report selection predecessor")
    return source.replace(before, after)


def page_busy(source):
    return replace_once(source, BUSY_BEFORE, BUSY_AFTER)


def report_selection(source):
    for before, after in CHANGES:
        source = replace_once(source, before, after)
    return source


def transforms():
    return {"app/static/app.js": page_busy, "app/static/hr_workspace.js": report_selection}


if __name__ == "__main__":
    root = Path(sys.argv[1])
    parent = sha256((root / "RELEASE_FILES.json").read_bytes()).hexdigest()
    if parent not in PARENTS:
        raise ValueError("Expected a verified staffing-note-language predecessor")
    product = PARENTS[parent]
    runpy.run_path(str(Path(__file__).with_name("apply_editor_exit.py")))["apply"](
        root, parent=parent, overlays=(Path(__file__).name,),
        previous_cache=f"ui162-{product}-staffing-note-language",
        cache=f"ui162-{product}-hr-report-selection", suffix="hr-report-selection",
        scope="Keep the focused HR report type, preview and authorized export on the same process.")
