"""Exercise Company Help indexing against fixture articles and the assembled release."""
from hashlib import sha256
from html import unescape
import json
import os
from pathlib import Path
import re

import pytest

from deploy.apply_company_help_toolbox import search_index


@pytest.mark.parametrize("directory, title, next_item", [
    ("app/static", "Vessel receipts", "Open the manifest"),
    ("app/static/pt-BR", "Recebimentos a bordo", "Abrir o manifesto"),
])
def test_source_text_heading_and_menu_identity(tmp_path, directory, title, next_item):
    articles = tmp_path / directory / "help_topics"
    articles.mkdir(parents=True)
    path = articles / "shipments.html"
    path.write_text(
        f"<title>Help</title><nav>outside</nav><article><h1>{title}</h1><p>{next_item}</p>"
        "<script>script sample</script><template>hidden</template><style>.unused{}</style></article>",
        encoding="utf-8")
    original = {"id":"shipments", "title":"Menu wording", "group":"logistics",
                "group_title":"Section", "heading":"before", "text":"old", "url":"/help/topics/shipments"}
    raw = json.dumps({"topics":[original]})
    hashes = {path.relative_to(tmp_path).as_posix():sha256(path.read_bytes()).hexdigest()}
    args = dict(root=tmp_path, directory=directory, hashes=hashes)
    first = search_index(raw, **args)
    assert first == search_index(first, **args)
    assert json.loads(first)["topics"] == [{**original, "heading":title, "text":title + " " + next_item}]
    path.write_text("<article><h1>Changed</h1></article>", encoding="utf-8")
    with pytest.raises(ValueError, match="Unexpected Help article"):
        search_index(raw, **args)


def test_published_help_matches_its_own_articles():
    configured = os.environ.get("WAVELINK_TEST_SOURCE")
    if not configured:
        pytest.skip("Set WAVELINK_TEST_SOURCE to the materialized Company candidate.")
    runtime = Path(configured).resolve()
    hashes = json.loads((runtime / "RELEASE_FILES.json").read_bytes())["files"]
    for directory in ("app/static", "app/static/pt-BR"):
        path = runtime / directory / "help_catalogue.json"
        catalogue = path.read_text(encoding="utf-8")
        assert catalogue == search_index(catalogue, root=runtime, directory=directory, hashes=hashes)
        topics = json.loads(catalogue)["topics"]
        assert len(topics) == len({entry["id"] for entry in topics})
        for entry in topics:
            assert entry["url"] == "/help/topics/" + entry["id"]
            html = (path.parent / "help_topics" / (entry["id"] + ".html")).read_text(encoding="utf-8")
            h1 = re.search(r"<article\b[^>]*>.*?<h1\b[^>]*>(.*?)</h1>", html, re.S | re.I)
            assert h1, entry["id"]
            heading = " ".join(unescape(re.sub(r"<[^>]+>", " ", h1[1])).split())
            assert entry["heading"] == heading
            assert heading in entry["text"]
