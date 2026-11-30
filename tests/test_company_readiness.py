"""Fictional private project exercises the ordinary Readiness/HR routes and scope."""
from datetime import date, timedelta
import json
from pathlib import Path
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def company(tmp_path, monkeypatch):
    from app.server import create_app
    from app.access import KEYS

    monkeypatch.setenv("WAVELINK_DEPLOYMENT_MODE", "COMPANY")
    monkeypatch.setenv("COMPANY_ID", "corcovado")
    app = create_app(tmp_path / "fictional-project")
    actor = None
    account_ids, sessions = {}, {}
    for persona in ("admin", "crew", "other", "supervisor", "hr", "vessel", "none"):
        password = str(uuid4()) + "Aa!"
        username = "fixture." + persona
        role = "admin" if persona == "admin" else "technician"
        result = app.state.accounts.create(username, "Fictional " + persona, password, role, actor)
        token, signed = app.state.accounts.login(username, password, "fictional-device")
        account_ids[persona] = result["id"]
        sessions[persona] = {"Authorization":"Bearer " + token, "X-AJ-Hub-ID":app.state.config["hub_id"]}
        if persona == "admin":
            actor = signed
    store = app.state.store
    def permissions(who, granted):
        policy = {key:key in granted for key in KEYS}
        with store.connection(write=True) as c:
            c.execute("INSERT OR REPLACE INTO account_permissions VALUES(?,?,1,?,?)",
                      (account_ids[who], json.dumps(policy), "2026-11-30T00:00:00Z", account_ids["admin"]))
    for who, granted in {"crew":["hr.view_own","qshe.view"], "other":["hr.view_own"],
                         "supervisor":["hr.view_own","hr.shifts_manage","qshe.view"],
                         "hr":["hr.view_own","hr.documents_manage"], "none":[]}.items():
        permissions(who, granted)
    with store.connection(write=True) as c:
        c.execute("INSERT INTO fleet_account_scope VALUES(?, 'vessel_only', 1, ?, ?)",
                  (account_ids["vessel"], "2026-11-30T00:00:00Z", account_ids["admin"]))
    with TestClient(app) as client:
        yield client, account_ids, sessions, store, permissions


def save(client, admin, action, **fields):
    result = client.post("/api/hr/action", headers=admin,
                         json={"action":action,"payload":{"id":"","version":0,**fields},"op_id":str(uuid4())})
    assert result.status_code == 200, result.text
    return result.json()


def test_private_readiness_and_rotation(company):
    client, ids, sessions, store, permissions = company
    def overview(who):
        response = client.get("/api/readiness", headers=sessions[who])
        assert response.status_code == 200, response.text
        for key, value in {"cache-control":"no-store","referrer-policy":"no-referrer","x-content-type-options":"nosniff"}.items():
            assert response.headers[key] == value
        return response.json()
    today = date.today()
    start = (today + timedelta(days=1)).isoformat()
    end = (today + timedelta(days=7)).isoformat()
    private = "fictional sensitive title"
    doc = save(client, sessions["admin"], "save_document", user_id=ids["crew"], type="training",
               title=private, notes="fictional private note", reference="fixture confidential number", expiry_mode="dated",
               expires_on=(today-timedelta(days=2)).isoformat())
    save(client, sessions["admin"], "save_shift", user_id=ids["crew"], title="Fictional rotation",
         start_on=start, end_on=end, location="Fixture vessel",status="planned", assignment_type="offshore",
         start_time="06:00",end_time="18:00",time_zone="UTC", required_documents=["training"])
    hr = client.get("/api/hr/workspace", params={"user_id":ids["crew"],"start_on":start,"end_on":end},
                    headers=sessions["crew"])
    assert hr.status_code == 200
    assert any(w["code"] == "document_requirement" for w in hr.json()["warnings"])
    initial = overview("crew")
    assert initial["sources"]["crew"]["scope"] == "own"
    assert initial["sources"]["crew"]["findings"] == {"urgent":1,"review":0,"upcoming":0}
    item, = [r for r in initial["items"] if r["kind"] == "crew"]
    assert item == {"kind":"crew","severity":"urgent","reason":"crew_expired","title":"","due":"",
                    "href":"#hr/staff/"+ids["crew"]+"/documents"}
    sensitive = (private, "fictional private note","fixture confidential number",doc["id"],
                 "Fictional crew", "Fictional rotation", "Fictional other", "attachments", "salary", "expense")
    assert all(term not in json.dumps(initial) for term in sensitive)
    source = client.get("/api/hr/overview", params={"user_id":ids["crew"]}, headers=sessions["crew"])
    assert source.status_code == 200 and private in source.text
    supervisor = overview("supervisor")
    assert supervisor["sources"]["crew"]["records"] == 0
    assert not supervisor["items"]
    save(client,sessions["admin"],"save_document",user_id=ids["other"],type="medical",
         title="Private unrelated medical",expiry_mode="unknown")
    report_id = str(uuid4())
    restricted_report = {"id":report_id,"title":"Restricted HSE sample","status":"open","priority":"critical",
                         "archived":False,"department_id":"","created_by":{"user_id":ids["other"]},"owner_id":ids["other"]}
    with store.connection(write=True) as c:
        c.execute("INSERT INTO qshe_reports(id,body) VALUES(?,?)",(report_id,json.dumps(restricted_report)))
    later = overview("crew")
    for field in ("sources","items","counts","total"):
        assert later[field] == initial[field]
    assert report_id not in json.dumps(later) and "medical" not in json.dumps(later)
    managed = overview("hr")
    assert set(managed["sources"]) == {"crew"} and managed["sources"]["crew"]["records"] == 2
    assert all(r["title"] == "" and not r["due"] for r in managed["items"])
    assert {r["href"] for r in managed["items"]} == {"#hr/staff/"+ids[p]+"/documents" for p in ("crew","other")}
    admin = overview("admin")
    assert admin["sources"]["qshe"]["findings"]["urgent"] == 1
    assert report_id in json.dumps(admin)
    permissions("hr", ["hr.view_own"])
    assert overview("hr")["sources"]["crew"]["records"] == 0


def test_readiness_denials_and_read_only(company):
    client, ids, sessions, store, _ = company
    assert client.get("/api/readiness").status_code in (401,403)
    for who in ("none", "vessel"):
        assert client.get("/api/readiness",headers=sessions[who]).status_code == 403
    headers = sessions["crew"]
    assert client.get("/api/readiness", headers={**headers,"X-AJ-Hub-ID":str(uuid4())}).status_code == 409
    assert client.get("/api/readiness", headers=[*headers.items(),("X-AJ-Hub-ID",headers["X-AJ-Hub-ID"])]).status_code == 409
    assert client.get("/api/readiness", headers=[*headers.items(),("Authorization",headers["Authorization"])]).status_code == 401
    assert client.post("/api/readiness",headers=headers,json={}).status_code == 405
    with store.connection(write=True) as c:
        c.execute("UPDATE users SET credential_version=credential_version+1 WHERE id=?", (ids["crew"],))
    assert client.get("/api/readiness",headers=headers).status_code == 401