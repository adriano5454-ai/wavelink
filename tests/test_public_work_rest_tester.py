"""Normal admission and delivery of the fictional public tester, with a controlled clock."""
import secrets

import pytest
from starlette.applications import Starlette
from starlette.testclient import TestClient

from deploy.gate import COOKIE, PUBLIC_COOKIE, TTL, Gate
from deploy import work_rest_tester_routes as tester


SITE = "https://demo.example.test"


@pytest.fixture
def setup(monkeypatch, tmp_path):
    clock = [1900000000]
    gate = Gate(SITE, secrets.token_urlsafe(24), secrets.token_bytes(32),
                "fictional.demo", secrets.token_urlsafe(24), public_entry=True, clock=lambda: clock[0])
    gate.showcase = object()
    monkeypatch.setenv("WAVELINK_DEPLOYMENT_MODE", "DEMO")
    monkeypatch.setenv("WAVELINK_WORK_REST_TESTER", "1")
    monkeypatch.setattr(tester, "ASSET_ROOT", tmp_path)
    for name in tester.ASSETS:
        (tmp_path / name).write_bytes(tester.EXPIRY_MARKER if name == "index.html" else (b"/* fixture */"))
    (tmp_path / "operator-notes.txt").write_text("Fictional operator notes.", encoding="utf-8")
    with TestClient(Starlette(routes=tester.public_tester_routes(gate, PUBLIC_COOKIE)),
                    base_url=SITE, follow_redirects=False) as client:
        yield gate, client, clock, tmp_path


def admit(gate, client):
    token = gate.token("public-session", TTL)
    client.cookies.set(PUBLIC_COOKIE, token)
    return token


def test_public_admission_required_without_creating_a_visit(setup):
    gate, client, _, _ = setup
    for name in ("", "policy.js"):
        result = client.get(tester.PUBLIC_PATH + name)
        assert result.status_code == 401
        assert "set-cookie" not in result.headers and "location" not in result.headers
    assert "/__demo/public?area=hr&amp;tester=work-rest" in client.get(tester.PUBLIC_PATH).text
    client.cookies.set(COOKIE, gate.token("session", TTL))
    assert client.get(tester.PUBLIC_PATH).status_code == 401
    assert len(gate.public_attempts) == len(gate.attempts) == 0


def test_static_allowlist_get_head_and_page_deadline(setup):
    gate, client, clock, folder = setup
    token = admit(gate, client)
    for name, mime in tester.ASSETS.items():
        path = tester.PUBLIC_PATH + ("" if name == "index.html" else name)
        result = client.get(path, params={"lang":"pt-BR", "visit":"fictional-browser-id"})
        head = client.head(path)
        assert result.status_code == head.status_code == 200
        assert head.content == b"" and head.headers["content-length"] == str(len(result.content))
        assert result.headers["content-type"].startswith(mime)
        assert "no-store" in result.headers["cache-control"]
        assert result.headers["referrer-policy"] == "no-referrer"
        assert "noindex" in result.headers["x-robots-tag"]
        assert "connect-src 'none'" in result.headers["content-security-policy"]
        assert "form-action 'none'" in result.headers["content-security-policy"]
        assert "set-cookie" not in result.headers
        if name == "index.html":
            assert result.text == f'<meta name="wavelink-visit-expires" content="{clock[0]+TTL}">'
            assert token not in result.text and "fictional-browser-id" not in result.text
        else:
            assert result.content == (folder / name).read_bytes()
    assert client.get(tester.PUBLIC_PATH+"index.html").content == client.get(tester.PUBLIC_PATH).content
    assert len(gate.public_attempts) == len(gate.attempts) == 0
    clock[0] += TTL
    assert client.get(tester.PUBLIC_PATH).status_code == client.head(tester.PUBLIC_PATH+"host.js").status_code == 401


def test_host_never_delivers_unlisted_files_or_writes(setup):
    gate, client, _, folder = setup
    admit(gate, client)
    assert client.get(tester.PUBLIC_PATH+"operator-notes.txt").status_code == 404
    assert client.get(tester.PUBLIC_PATH+"drafts/").status_code == 404
    for method in ("POST","PUT","PATCH","DELETE"):
        res = client.request(method, tester.PUBLIC_PATH+"host.js")
        assert res.status_code == 405 and res.headers["allow"] == "GET, HEAD"
        assert "no-store" in res.headers["cache-control"]
    assert (folder/"host.js").read_bytes() == b"/* fixture */"
    bare = client.get(tester.PUBLIC_PATH.rstrip("/"),params={"lang":"pt-BR", "visit":"fictional-browser-id"})
    assert bare.status_code == 307 and bare.headers["location"] == tester.PUBLIC_PATH


def test_broken_or_missing_static_package_returns_unavailable(setup):
    gate, client, _, folder = setup
    admit(gate, client)
    (folder/"index.html").write_text("<html></html>", encoding="utf-8")
    assert client.get(tester.PUBLIC_PATH).status_code == 503
    (folder/"host.css").unlink()
    assert client.get(tester.PUBLIC_PATH+"host.css").status_code == 503


@pytest.mark.parametrize("mode,public,showcase", [
    ("COMPANY",True,True),("DEMO",False,True),("DEMO",True,False),("UNKNOWN",True,True)
])
def test_company_private_or_non_native_gate_has_no_tester(setup, monkeypatch, mode, public, showcase):
    gate, client, _, _ = setup
    admit(gate, client)
    monkeypatch.setenv("WAVELINK_DEPLOYMENT_MODE", mode)
    gate.public_entry = public
    gate.showcase = object() if showcase else None
    assert tester.public_tester_routes(gate, PUBLIC_COOKIE) == []
    assert client.get(tester.PUBLIC_PATH).status_code == 404


def test_tester_reuses_normal_guest_admission_and_does_not_start_a_second_visit(setup):
    from starlette.routing import Route

    gate, _, _, _ = setup

    class NativeFixture:
        admissions = 0

        def admission(self):
            self.admissions += 1
            return {"hub_id":"fictional-hub", "token":"fictional-native-token",
                    "person":{"user_id":"fictional-person","device_id":"fictional-device"}}

    native = NativeFixture()
    gate.showcase = native
    routes = [Route("/__demo/public", gate.public), *tester.public_tester_routes(gate, PUBLIC_COOKIE)]
    with TestClient(Starlette(routes=routes), base_url=SITE, follow_redirects=False) as client:
        assert client.get(tester.PUBLIC_PATH).status_code == 401
        assert native.admissions == 0
        start = client.get("/__demo/public?area=hr&tester=work-rest")
        assert start.status_code == 200 and PUBLIC_COOKIE in start.cookies
        for asset in ("","host.js","pilot_pdf.js"):
            response = client.get(tester.PUBLIC_PATH + asset)
            assert response.status_code == 200 and "set-cookie" not in response.headers
        assert native.admissions == 1 and len(gate.public_attempts) == 1

@pytest.mark.parametrize("switch",[None,"0","yes",""])
def test_tester_needs_explicit_scope_switch(setup, monkeypatch, switch):
    gate, client, _, _ = setup
    admit(gate, client)
    if switch is None:
        monkeypatch.delenv("WAVELINK_WORK_REST_TESTER", raising=False)
    else:
        monkeypatch.setenv("WAVELINK_WORK_REST_TESTER", switch)
    assert not tester.enabled(gate)
    assert tester.public_tester_routes(gate, PUBLIC_COOKIE) == []
    assert client.get(tester.PUBLIC_PATH).status_code == 404
