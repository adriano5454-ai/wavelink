"""Parse PDFs produced from two real, independent, fictional tester visits."""
import argparse
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from pypdf import PdfReader


def hours(minutes):
    return f"{minutes // 60}h" + (f" {minutes % 60:02}min" if minutes % 60 else "")


def verify(folder, key, record, lang):
    pt = lang == "pt-BR"
    def tr(en, br):
        return br if pt else en
    reader = PdfReader(folder / f"{key}-{lang}.pdf", strict=True)
    pages = [page.extract_text() for page in reader.pages]
    watermark = tr("PUBLIC DEMO · TESTER SIMULATION · UNOFFICIAL RECORD",
                   "DEMO PÚBLICA · SIMULAÇÃO DE TESTE · REGISTRO NÃO OFICIAL")
    assert all(page.count(watermark) >= 2 for page in pages)
    text = " ".join(" ".join(pages).split())
    assert all(word not in text for word in ("FICTIONAL LOCAL PILOT", "PILOTO LOCAL", "Signed in as",
                                              "Mira Vale", "Vera Brook", "Oren North"))
    workflow = record["workflow"]
    row = [tr("Work", "Trabalho") + " " + hours(workflow["workMinutes"]),
           tr("Rest", "Descanso") + " " + hours(workflow["restMinutes"]),
           tr("Unrecorded", "Sem registro") + " " + hours(workflow["unknownMinutes"])]
    assert " | ".join(row) in text
    rev = tr("Revision", "Revisão")
    assert f"{rev} · {record['revision']}" in text
    stage, history = text.split(tr("Review and endorsement stages", "Etapas de revisão e endosso"), 1)[1].split(tr("Review history", "Histórico de revisões"), 1)
    by = tr("Role-played by", "Papel simulado por")
    labels = {"party-chief":tr("Party Chief review", "Revisão do chefe da equipe (Party Chief)"),
              "crew":tr("Crew acknowledgment", "Ciência do tripulante"),
              "master":tr("Master or authorized officer endorsement", "Endosso do comandante ou oficial autorizado")}
    for role, mark in record["signoffs"].items():
        status = tr("Current", "Vigente") + " · " + by + " · " + mark["reviewerName"] if mark else tr("Pending", "Pendente")
        assert labels[role] + " · " + status in stage, (key, role, stage)
    for mark in record["reviews"]:
        status = tr("Current", "Vigente") if mark["current"] else tr("Historical", "Histórico")
        entry = labels[mark["role"]] + " · " + status + " · " + by + " · " + mark["reviewerName"]
        assert entry in history
        assert rev + " " + str(mark["revision"]) in history
    assert tr("No official signatures are issued.", "Nenhuma assinatura oficial é emitida.") in stage
    for key_without_notes in ("initial", "other"):
        if key == key_without_notes:
            assert all(token not in text for token in ("Simulado A","Simulado B","Correção do horário","Recheck UTC crossing"))
    if key in ("corrected", "resubmitted", "reapproved"):
        for field in ("Simulado A", "Simulado B", "Correção do horário", "Recheck UTC crossing",
                      tr("Interval corrected · Revision 5", "Intervalo corrigido · Revisão 5"),
                      tr("2026-11-23 23:45 – 2026-11-24 01:15 UTC", "23/11/2026 23:45 – 24/11/2026 01:15 UTC"),
                      tr("2026-11-23 23:15 – 2026-11-24 00:15 UTC", "23/11/2026 23:15 – 24/11/2026 00:15 UTC")):
            assert field in text, (key,lang,field)
    return len(pages)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    assets = Path(__file__).resolve().parents[2] / "deploy" / "work_rest_tester"
    for name, filename in (("store", "tester_store.js"), ("data", "data.js"),
                           ("policy", "policy.js"), ("pdf", "pilot_pdf.js")):
        parser.add_argument("--" + name, default=assets / filename, type=Path)
    args = parser.parse_args()
    with TemporaryDirectory() as output:
        destination = Path(output)
        harness = Path(__file__).with_name("public_pdf_snapshots.cjs")
        subprocess.run(["node", str(harness), output, str(args.store), str(args.data), str(args.policy), str(args.pdf)], check=True)
        samples = json.loads((destination / "expected.json").read_text(encoding="utf-8"))
        for lang in ("en", "pt-BR"):
            pages = sum(verify(destination, key, record, lang) for key, record in samples.items())
            print(f"{lang}: {len(samples)} parsed PDFs, {pages} pages. Current and historical actions, reassignment of review, watermark, visitor separation, midnight correction and totals passed.")


if __name__ == "__main__":
    main()