"""Load the existing first-party PDF viewer in the private Portuguese shells."""
from pathlib import Path
import runpy
import sys


BASE = Path(__file__).resolve().parent
PARENT = "334766fc60d7ba2fc4565d6c355bc2a2e583dbe94f1f4b4b6a9b0d26e6d72ff4"
VIEWER = ('<link rel="stylesheet" href="/static/wl_pdf_viewer.css?v=1.34.61-18913f781b82">\n'
          '<script defer src="/static/wl_pdf_viewer.js?v=1.34.61-e8a8b40f9b65"></script>\n')


def portuguese_shell(source):
    if source.count("</head>") != 1 or "wl_pdf_viewer." in source:
        raise ValueError("Unexpected Portuguese shell before PDF viewer parity")
    return source.replace("</head>", VIEWER + "</head>", 1)


def transforms():
    return {f"app/static/pt-BR/{name}": portuguese_shell for name in ("index.html", "fleet.html")}


if __name__ == "__main__":
    runpy.run_path(str(BASE / "apply_editor_exit.py"))["apply"](
        Path(sys.argv[1]), parent=PARENT, overlays=(Path(__file__).name,),
        previous_cache="ui162-company-hr-pdf", cache="ui162-company-original-pdf-pt",
        suffix="company-original-pdf-pt", scope="Load the existing local PDF viewer in the Portuguese Company and standalone Fleet shells.")
