"""Finish Demo wording, regenerate searchable Help, and align release regressions."""
from functools import partial
from hashlib import sha256
from html.parser import HTMLParser
import json
from pathlib import Path
import runpy
import sys

BASE = Path(__file__).resolve().parent
PARENT = "06e1a7935cefe4eab2ccf06c3b53972ba429359d20d083bba1bc5b5269e5ad0f"


def once(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f"Unexpected source while replacing {old[:70]!r}")
    return text.replace(old, new)


class Article(HTMLParser):
    """Collect visible text nodes in the article, retaining their document order."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.count = 0
        self.inside = False
        self.skip = None
        self.in_heading = False
        self.text = []
        self.heading = []

    def handle_starttag(self, tag, attrs):
        if tag == "article":
            self.count += 1
            self.inside = True
        elif self.inside and tag in ("style", "script", "template"):
            self.skip = tag
        elif self.inside and tag == "h1":
            self.in_heading = True

    def handle_endtag(self, tag):
        if tag == "article":
            self.inside = False
        elif tag == self.skip:
            self.skip = None
        elif tag == "h1":
            self.in_heading = False

    def handle_data(self, data):
        if self.inside and not self.skip and data.strip():
            self.text.append(data)
            if self.in_heading:
                self.heading.append(data)


def search_index(source, *, root, directory, hashes):
    catalogue = json.loads(source)
    ids = [entry["id"] for entry in catalogue["topics"]]
    articles = root / directory / "help_topics"
    if len(set(ids)) != len(ids) or set(ids) != {p.stem for p in articles.glob("*.html")}:
        raise ValueError(f"Help topic registry differs from published articles in {articles}")
    for entry in catalogue["topics"]:
        path = articles / (entry["id"] + ".html")
        data = path.read_bytes()
        if sha256(data).hexdigest() != hashes[path.relative_to(root).as_posix()]:
            raise ValueError(f"Unexpected Help article: {path.name}")
        parser = Article()
        parser.feed(data.decode("utf-8"))
        parser.close()
        text = " ".join(" ".join(parser.text).split())
        if parser.count != 1 or not parser.heading or parser.inside or not text or len(text) > 250000:
            raise ValueError(f"Invalid searchable article: {path.name}")
        entry["heading"] = " ".join(" ".join(parser.heading).split())
        entry["text"] = text
    return json.dumps(catalogue, ensure_ascii=False, indent=2) + "\n"


def toolbox_rows(source):
    source = once(source, 'href="#toolbox/${r.id}"><p class="eyebrow">${esc(r.status)}',
                  'href="#toolbox/${r.id}"><p class="eyebrow">${esc(__wl118.status(r.status))}')
    return once(source, ' · Guests: ${Object.keys(r.guest_acknowledgements||{}).length}',
                ' · ${esc(words("Guests","Visitantes"))}: ${Object.keys(r.guest_acknowledgements||{}).length}')


def hr_fixtures(source):
    source = once(source, "type='passport',expires_on='2026-10-20'",
                  "type='passport',issued_on='2026-09-01',expires_on='2026-10-20'")
    source = once(source, "    first=h.action('save_shift',shift(uid,title='Embarque Alfa'",
                  "    h.action('save_document',document(uid,title='Rotation evidence',type='passport',"
                  "issued_on='2026-09-01',expires_on='2026-10-21'),key='hr')\n"
                  "    first=h.action('save_shift',shift(uid,title='Embarque Alfa'")
    return once(source, "    result=ws(h,'schedule120')",
                "    employee=h.uid('alice')\n"
                "    h.action('save_shift',shift(employee,required_documents=['passport']),key='hr')\n"
                "    h.action('save_document',document(employee,type='passport'),key='hr')\n"
                "    result=ws(h,'schedule120')")


def hr_help_link(source):
    return once(source, "'/help/topics/users#ui151-hr-reports'",
                "'/help/topics/users?wl_lang='+lang+'#ui151-hr-reports'")


def refresh_checks(source):
    source = once(source, "import json,re,subprocess", "import hashlib,json,re,subprocess\nfrom html.parser import HTMLParser")
    source = once(source, "s.index(' function syncSession()')", "s.index('\\n }',s.index(' async function refreshDisplayed()'))")
    start = source.index(" target='/static/'+file+'?v=1.34.19-ui55'")
    end = source.index("\ndef test_help_and_operational", start)
    source = source[:start] + ''' class Scripts(HTMLParser):
  def __init__(self):
   super().__init__();self.urls=[]
  def handle_starttag(self,tag,attrs):
   if tag=='script':
    self.urls.append(dict(attrs).get('src',''))
 shell=Scripts()
 shell.feed((S/'index.html').read_text(encoding='utf-8'))
 path='/static/'+file+'?v='
 references=[url for url in shell.urls if url.startswith(path)]
 assert len(references)==1, (file,references)
 digest=hashlib.sha256((S/file).read_bytes()).hexdigest()
 version=references[0][len(path):]
 if file=='view_stability.js' and version=='1.34.19-ui62':
  # This unchanged release asset predates content-derived URLs. Pin its original bytes.
  assert digest=='1d505879c2ecf4d3521bf8b82a4796899430974dc973e6750d6731ae6b0a10e2'
 else:
  assert re.fullmatch(r'[0-9]+(?:\\.[0-9]+)+-'+digest[:12],version)
 worker=(S/'sw.js').read_text(encoding='utf-8')
 assert re.findall(r'"('+re.escape(path)+r'[^"]+)"',worker)==references

''' + source[end:]
    return source.replace(".read_text()", ".read_text(encoding='utf-8')")


def transforms():
    # The release overlay loader executes this module with the CLI runtime path.
    root = Path(sys.argv[1]).resolve()
    hashes = json.loads((root / "RELEASE_FILES.json").read_bytes())["files"]
    result = {
        "app/static/fieldwork.js": toolbox_rows,
        "tests/test_hr_ui120.py": hr_fixtures,
        "tests/test_hr_process_excel_ui151.cjs": hr_help_link,
        "tests/ui55_refresh/test_ui55_refresh.py": refresh_checks,
    }
    for directory in ("app/static", "app/static/pt-BR"):
        result[directory + "/help_catalogue.json"] = partial(
            search_index, root=root, directory=directory, hashes=hashes)
    return result


if __name__ == "__main__":
    runpy.run_path(str(BASE / "apply_editor_exit.py"))["apply"](
        Path(sys.argv[1]), parent=PARENT, overlays=(Path(__file__).name,),
        previous_cache="ui162-demo-startup-recovery", cache="ui162-demo-help-verification",
        suffix="demo-help-verification",
        scope="Index current English and Portuguese Help articles, translate Toolbox list labels and verify current HR and refresh behavior.")
