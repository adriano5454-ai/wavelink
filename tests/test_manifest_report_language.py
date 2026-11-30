"""Exercise actual Company and public Demo report routes against temporary fictional data.

Run once per assembled runtime, with the release repository and its runtime on
PYTHONPATH. WAVELINK_TEST_RELEASE is optional if this test is in the release.
"""
from contextlib import contextmanager
from io import BytesIO
from pathlib import Path
from types import SimpleNamespace
import os
from uuid import uuid4

from fastapi.testclient import TestClient
from pypdf import PdfReader

from app import report_localization
from tests.browser_admin.test_admin import h as temporary_company
from tests.test_ui139_fleet_http import setup, manifest, ready, dispatch, receipt_payload, action
from tests.ui61_originals.support import add as archive_original


def text(raw):
    return " ".join(" ".join(page.extract_text() for page in PdfReader(BytesIO(raw)).pages).split())


def verify(client, header_for, prepare, source_store, *, denied=None, open_pt=None):
    sites = setup(prepare)
    draft = manifest(prepare, sites)
    sent = dispatch(prepare, ready(prepare, draft))
    url = "/api/fleet/manifests/" + sent["id"] + "/pdf"
    if open_pt:
        open_pt("en")
    original = client.get(url, headers=header_for("en"))
    assert original.status_code == 200
    stored, _, _ = archive_original(prepare, raw=original.content, filename="fictional-dispatch.pdf")
    source_url = "/api/original-documents/" + stored["document"]["id"] + "/file"
    payload = receipt_payload(sent, [sites["box"]], location="Fictional deck * received_damaged")
    payload["reason"] = "Recorded text: good / pending / dispatched"
    received = action(prepare, "receive", payload)
    before = source_store.fleet.get(received["id"], prepare.admin)
    history = source_store.fleet.history(received["id"], prepare.admin)
    assert before["status"] == "part_received"
    for lang, expected in (("pt-BR", ["Situação salva", "Recebido parcialmente", "Conforme a condição registrada",
                                     "Manifesto criado", "Expedido", "Recebimento", "Pendente"]),
                           ("en", ["Saved status", "Part Received", "good", "manifest created", "dispatched", "receipt", "pending"])):
        if open_pt:
            open_pt(lang)
        r = client.get(url, headers=header_for(lang))
        assert r.status_code == 200 and r.headers["content-type"].startswith("application/pdf")
        contents = text(r.content)
        for term in expected + ["Fictional deck * received_damaged", payload["reason"], "2026-10-18T10:00:00Z"]:
            assert term in contents, term
        assert ("Recorded shipment lines" in contents) == (lang == "en")
        assert ("manifest created" in contents) == (lang == "en")
    assert source_store.fleet.get(received["id"], prepare.admin) == before
    assert source_store.fleet.history(received["id"], prepare.admin) == history
    preserved = prepare.client.get(source_url, headers=prepare.headers())
    assert preserved.status_code == 200 and preserved.content == original.content
    assert client.get(url, headers={}).status_code in (401, 403)
    if denied:
        assert client.get(url, headers=denied()).status_code in (403,404)


def test_manifest_report_language(tmp_path, monkeypatch):
    if hasattr(report_localization, "account_report_language"):
        monkeypatch.setenv("WAVELINK_DEPLOYMENT_MODE", "COMPANY")
        monkeypatch.setenv("COMPANY_ID", "corcovado")
        with contextmanager(temporary_company.__wrapped__)(tmp_path) as h:
            def set_account(language):
                saved = h.client.post("/api/me/language", headers=h.headers(), json={"language":language})
                assert saved.status_code == 200
            def headers(language):
                return {**h.headers(), "Accept-Language":"en" if language=="pt-BR" else "pt-BR"}
            verify(h.client, headers, h, h.store, open_pt=set_account, denied=lambda: h.headers(h.wt))
        return

    monkeypatch.setenv("WAVELINK_DEPLOYMENT_MODE", "DEMO")
    monkeypatch.setenv("DEMO_PUBLIC_ENTRY", "YES")
    from deploy.gate import Gate
    from deploy.native_showcase import NativeShowcase
    root=Path(os.environ.get("WAVELINK_TEST_RELEASE", Path(__file__).resolve().parents[1]))
    gate=Gate("https://demo.invalid","fictional-only-password",b"r"*32,"guest.fictional","fictional-pass",public_entry=True)
    show=NativeShowcase(gate, root/"vendor/FICTIONAL_DEMO.ajproject")
    gate.showcase=show
    try:
        key=str(uuid4())+"Aa!"
        accounts=show.core.state.accounts
        accounts.create("fixture.manifest","Fictional preparer",key,"admin",show.manager)
        token,actor=accounts.login("fixture.manifest",key,"fixture-device")
        access={"Authorization":"Bearer "+token,"X-AJ-Hub-ID":show.hub_id}
        admission=show.admission()
        guest={"Authorization":"Bearer "+admission["token"],"X-AJ-Hub-ID":show.hub_id}
        with TestClient(show.core,base_url=gate.origin) as core, TestClient(gate.app(),base_url=gate.origin) as public:
            h=SimpleNamespace(client=core,admin=actor,headers=lambda token=None:access.copy())
            verify(public,lambda language:{**guest,"Accept-Language":language},h,show.core.state.store)
    finally:
        show.temp.cleanup()
