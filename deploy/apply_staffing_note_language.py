"""Localize the two authored staffing explanations in the HR screen using the existing HR catalog."""
import ast
import json
from pathlib import Path
import runpy
import sys


BASE = Path(__file__).resolve().parent
STAGES = {
    "85dd296adbdf8c851f97feadec6bfb0dff2ab0d36aaa335148751f285ce0a355": ("company", "ui162-company-integrated-audit"),
    "a3d88f1beed912538c9227fffd3026829107c1f0d822cd377d16e6acec7e20a7": ("demo", "ui162-demo-integrated-cold-cache"),
}


def captions(runtime):
    source = (runtime / "app/hr_text_ui121.py").read_text("utf8")
    table, = [ast.literal_eval(node.value) for node in ast.parse(source).body
              if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "EN" for t in node.targets)]
    result = []
    for start in ("Cobertura considera pessoas distintas ", "Sem necessidade de equipe cadastrada para estes filtros"):
        pair, = [(pt, en) for pt, en in table.items() if pt.startswith(start)]
        result.append(pair)
    return result


def localize(source, pairs):
    anchor = " function reportScopeRows(){"
    helper = """ const coverageCaptions = PAIRS;
 function visibleCoverageNote(workspace){
  const saved = workspace.coverage_note;
  const pair = coverageCaptions.find(([pt,en])=>saved===pt||saved===en);
  return pair?wtext(pair[0],pair[1]):saved;
 }
""".replace("PAIRS", json.dumps(pairs, ensure_ascii=False))
    for old, new in (
        ("E(ws.coverage_note)", "E(visibleCoverageNote(ws))"),
        ("E(workspace.coverage_note)", "E(visibleCoverageNote(workspace))"),
        ("'Coverage calculation'),workspace.coverage_note]", "'Coverage calculation'),visibleCoverageNote(workspace)]"),
        (anchor, helper + anchor),
    ):
        if source.count(old) != 1:
            raise ValueError("Unexpected HR coverage renderer: " + old)
        source = source.replace(old, new, 1)
    return source


def transforms():
    pairs = captions(Path(sys.argv[1]))
    return {"app/static/hr_workspace.js": lambda source: localize(source, pairs)}


if __name__ == "__main__":
    from hashlib import sha256
    runtime = Path(sys.argv[1])
    parent = sha256((runtime / "RELEASE_FILES.json").read_bytes()).hexdigest()
    product, prior = STAGES[parent]
    runpy.run_path(str(BASE / "apply_editor_exit.py"))["apply"](
        runtime, parent=parent, overlays=(Path(__file__).name,), previous_cache=prior,
        cache=f"ui162-{product}-staffing-note-language", suffix=f"{product}-staffing-note-language",
        scope="Render the original staffing coverage explanation in the selected HR screen language.")
