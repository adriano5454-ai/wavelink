"""Run the real inventory row controls against a temporary synthetic project."""
import json
import os
import secrets
import shutil
import subprocess
import threading
from http.server import ThreadingHTTPServer
from pathlib import Path

import pytest

from tests.qshe.evidence_chromium_ui147 import bridge
from tests.rebrand.test_inherited_review import hub


@pytest.mark.parametrize("company,locale", [("training", "en"), ("corcovado", "pt-BR")])
def test_inventory_touch_targets(request, monkeypatch, company, locale):
    monkeypatch.setenv("WAVELINK_DEPLOYMENT_MODE", "COMPANY")
    monkeypatch.setenv("COMPANY_ID", company)
    fixture = request.getfixturevalue("hub")
    node = shutil.which("node")
    if not node or subprocess.run([node, "-e", "require.resolve('playwright-core')"], capture_output=True).returncode:
        pytest.skip("Requires Playwright Core and Chromium")

    service = fixture.store.inventory
    book_name = "Fictional touch inventory"
    book = fixture.action(service, "create_list", {"name": book_name})["id"]
    box_name = "Fictional survey case for positioning equipment and calibration checks " + "CASE0123456789" * 4
    item_name = "Fictional survey instrument for isolated equipment checks " + "SENSOR0123456789" * 4

    def add(name, box=False, parent=""):
        values = {"name": name, "is_container": box, "container_id": parent, "quantity": 1}
        return fixture.action(service, "save_item", {"list_id": book, "values": values})["id"]

    box = add(box_name, box=True)
    ids = {"book": book, "bookName": book_name, "box": box, "boxName": box_name, "loose": add(item_name),
           "child": add("Fictional child item", parent=box)}
    password = secrets.token_urlsafe(24)
    fixture.accounts.create("inventory.touch", "Fictional inventory reader", password, "admin", fixture.admin)
    snapshot = service.get(book, fixture.admin)
    with ThreadingHTTPServer(("127.0.0.1", 0), bridge(fixture.client)) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            subprocess.run([node, str(Path(__file__).with_name("inventory_touch_targets.cjs")),
                            f"http://127.0.0.1:{server.server_port}", locale, json.dumps(ids)],
                           check=True, timeout=150, env={**os.environ, "INVENTORY_FIXTURE_PASSWORD": password})
        finally:
            server.shutdown()
            thread.join()
    assert service.get(book, fixture.admin)["items"] == snapshot["items"]
    assert service.get(book, fixture.admin)["version"] == snapshot["version"]
