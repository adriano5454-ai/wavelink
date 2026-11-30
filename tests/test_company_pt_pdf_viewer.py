"""Check both Company shells load the same pinned, local PDF viewer before use."""
from hashlib import sha256
from html.parser import HTMLParser
import os
from pathlib import Path
from urllib.parse import urlsplit
import unittest

from deploy.apply_company_pt_pdf_viewer import portuguese_shell


class Dependencies(HTMLParser):
    def __init__(self):
        super().__init__()
        self.viewer = []

    def handle_starttag(self, tag, attributes):
        attrs = dict(attributes)
        url = attrs.get("src") or attrs.get("href") or ""
        path = urlsplit(url).path
        if path.endswith(("/wl_pdf_viewer.css", "/wl_pdf_viewer.js")):
            self.viewer.append((tag, attrs.get("rel"), "defer" in attrs, url))


def dependencies(shell):
    reader = Dependencies()
    reader.feed(shell)
    return reader.viewer


class PortugueseOriginalPdf(unittest.TestCase):
    def test_same_first_party_hashed_dependencies_in_both_shells(self):
        runtime = os.environ.get("WAVELINK_TEST_SOURCE")
        if not runtime:
            self.skipTest("Set WAVELINK_TEST_SOURCE to the materialized Company runtime")
        root = Path(runtime) / "app" / "static"
        for name in ("index.html", "fleet.html"):
            with self.subTest(shell=name):
                en = (root / name).read_text(encoding="utf-8")
                pt = (root / "pt-BR" / name).read_text(encoding="utf-8")
                self.assertEqual(dependencies(pt), dependencies(en))
                refs = dependencies(pt)
                self.assertEqual([(tag, rel, defer) for tag, rel, defer, _ in refs],
                                 [("link", "stylesheet", False), ("script", None, True)])
                for _, _, _, asset in refs:
                    parts = urlsplit(asset)
                    self.assertFalse(parts.netloc)
                    path = parts.path.removeprefix("/static/")
                    digest = sha256((root / path).read_bytes()).hexdigest()
                    self.assertTrue(parts.query.endswith("-" + digest[:12]))
                with self.assertRaises(ValueError):
                    portuguese_shell(pt)
