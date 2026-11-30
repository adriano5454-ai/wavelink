"""Index the Company build's own Help articles and localize its Toolbox list cards."""
from functools import partial
from hashlib import sha256
from html.parser import HTMLParser
import json
from pathlib import Path
import sys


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


def once(source, old, new):
    if source.count(old) != 1:
        raise ValueError(f"Unexpected Company Toolbox source near {old[:64]!r}")
    return source.replace(old, new, 1)


def toolbox_rows(source):
    source = once(source, 'href="#toolbox/${r.id}"><p class="eyebrow">${esc(r.status)}',
                  'href="#toolbox/${r.id}"><p class="eyebrow">${esc(__wl118.status(r.status))}')
    return once(source, ' · Guests: ${Object.keys(r.guest_acknowledgements||{}).length}',
                ' · ${esc(words("Guests","Visitantes"))}: ${Object.keys(r.guest_acknowledgements||{}).length}')


def transforms():
    # The enclosing Company release stage passes its materialized runtime as argv[1].
    root = Path(sys.argv[1]).resolve()
    hashes = json.loads((root / "RELEASE_FILES.json").read_bytes())["files"]
    patches = {"app/static/fieldwork.js": toolbox_rows}
    for directory in ("app/static", "app/static/pt-BR"):
        patches[directory + "/help_catalogue.json"] = partial(
            search_index, root=root, directory=directory, hashes=hashes)
    return patches
