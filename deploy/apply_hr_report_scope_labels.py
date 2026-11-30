"""Clarify existing HR project and location filters, shared by PDF and Excel."""
from hashlib import sha256
from pathlib import Path
import runpy
import sys

BASE = Path(__file__).resolve().parent
PARENTS = {
    "bb127eb44252013f0764baa97879e918487f825771c5f023fbb3df8882841f88": "company",
    "f33f35286cffa30f682ebb5ce53853c3ac3989bccebf2b0f2fa893248f920d7d": "demo",
}
BEFORE = '''    for key, label in (("location", ("Vessel / work location", "Embarcação / local de trabalho")), ("project", ("Project", "Projeto"))):
        if scope[key]:
            qualifiers.append(label[lang] + " · " + scope[key])'''
AFTER = '''    if kind in ("needs", "shifts"):
        fields = (("location", ("Vessel / work location", "Embarcação / local de trabalho")), ("project", ("Project", "Projeto")))
    else:
        fields = (("location", ("Staff assigned to work location", "Pessoas com escala no local")),
                  ("project", ("Staff assigned to project", "Pessoas com escala no projeto")))
    for key, label in fields:
        if scope[key]:
            qualifiers.append(label[lang] + " · " + scope[key])'''
NOTE_ANCHOR = '    if workspace["truncated"]:'
NOTE = '''    if kind not in ("needs", "shifts") and (scope["project"] or scope["location"]):
        metadata.append(("Assignment filters select employees by their shifts in this period. Their listed records can refer to other projects or locations.",
                         "Os filtros de escala selecionam pessoas com escala no período. Os registros listados podem se referir a outros projetos ou locais.")[lang])
    if kind == "documents":
        metadata.append(("Active documents are included regardless of issue or expiry date.",
                         "Os documentos ativos são incluídos independentemente da data de emissão ou de vencimento.")[lang])
'''


def scope_labels(source):
    if source.count(BEFORE) != 1 or source.count(NOTE_ANCHOR) != 1:
        raise ValueError("Unexpected HR report scope metadata")
    return source.replace(BEFORE, AFTER).replace(NOTE_ANCHOR, NOTE + NOTE_ANCHOR)


def transforms():
    return {"app/hr_report_export.py": scope_labels}


if __name__ == "__main__":
    root = Path(sys.argv[1])
    parent = sha256((root / "RELEASE_FILES.json").read_bytes()).hexdigest()
    if parent not in PARENTS:
        raise ValueError("Expected a verified scoped-report branding predecessor")
    product = PARENTS[parent]
    runpy.run_path(str(BASE / "apply_editor_exit.py"))["apply"](
        root, parent=parent, overlays=(Path(__file__).name,),
        previous_cache=f"ui162-{product}-scoped-pdf-branding", cache=f"ui162-{product}-hr-report-scope",
        suffix="hr-report-scope", scope="Describe saved assignment, vessel and date scope consistently in HR process exports.")
