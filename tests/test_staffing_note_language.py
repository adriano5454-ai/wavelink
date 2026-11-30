"""Exercise the compiled HR renderer against the canonical two source captions in both locales."""
import json
import os
from pathlib import Path
import subprocess

from app.hr_text_ui121 import EN


def test_compiled_coverage_note_uses_both_canonical_captions_and_preserves_unknown_values():
    root = Path(os.environ["WAVELINK_TEST_SOURCE"])
    js = (root / "app/static/hr_workspace.js").read_text("utf8")
    start = js.index(" const coverageCaptions = ")
    end = js.index(" function reportScopeRows(){", start)
    expected = [(pt,en) for pt,en in EN.items() if pt.startswith(("Cobertura considera pessoas distintas ",
                                                                  "Sem necessidade de equipe cadastrada para estes filtros"))]
    assert len(expected) == 2
    runner = """const assert=require('node:assert/strict');
let locale='en';const wtext=(pt,en)=>locale==='pt-BR'?pt:en;
""" + js[start:end] + """
for(const [pt,en] of EXPECTED){
  for(const saved of [pt,en]){
    for(const lang of ['en','pt-BR']){
      locale=lang;
      assert.equal(visibleCoverageNote({coverage_note:saved}),lang==='pt-BR'?pt:en);
    }
  }
}
assert.equal(visibleCoverageNote({coverage_note:'Unrecognized authored note'}),'Unrecognized authored note');
""".replace("EXPECTED", json.dumps(expected,ensure_ascii=False))
    subprocess.run(["node","-"], input=runner.encode("utf8"), check=True)
    assert js.count("E(visibleCoverageNote(") == 2
    assert "'Coverage calculation'),visibleCoverageNote(workspace)]" in js
