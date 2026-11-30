"""Verify the explicit tester admission and its one link in the shipped HR shell."""
import asyncio
from hashlib import sha256
from html import unescape
import json
import os
from pathlib import Path
import re
import secrets
import subprocess
from types import SimpleNamespace

import pytest
from starlette.requests import Request

from deploy.apply_demo_work_rest_tester_entry import hr_entry, PARENT
from deploy.gate import Gate


def fictional_gate():
    return Gate("https://demo.example.test", secrets.token_urlsafe(24), secrets.token_bytes(32),
                "fictional", secrets.token_urlsafe(24), public_entry=True)


@pytest.mark.parametrize(("query", "landing"), [
    ("area=hr&tester=work-rest", "&public_demo=1&tester=work-rest#hr/work-rest"),
    ("area=hr", "&public_demo=1#hr"),
    ("area=hr&tester=other", "&public_demo=1#hr"),
    ("area=hr&tester=work-rest&tester=other", "&public_demo=1#hr"),
    ("area=home&area=hr&tester=work-rest", "&public_demo=1#hr"),
    ("area=inventory&tester=work-rest", "&public_demo=1#inventory"),
    ("tester=work-rest", "&public_demo=1#home"),
])
def test_native_public_admission_keeps_only_the_intended_opt_in(query, landing, monkeypatch):
    monkeypatch.setenv("WAVELINK_WORK_REST_TESTER", "1")
    monkeypatch.setenv("WAVELINK_DEPLOYMENT_MODE", "DEMO")
    gate = fictional_gate()
    gate.showcase = SimpleNamespace(admission=lambda: {"person":{"user_id":"fictional"}})
    request = Request({"type":"http", "method":"GET", "path":"/__demo/public", "headers":[],
                       "query_string":query.encode("ascii")})
    response = asyncio.run(gate.public(request))
    assert response.status_code == 200
    doc = response.body.decode()
    if "area=" in query:
        assert "const landing = '" + landing + "';" in doc
    else:
        assert "'&public_demo=1#home'" in doc and "tester=work-rest#" not in doc
    assert "location.replace('/?browser_workspace=' + encodeURIComponent(id) + landing)" in doc


@pytest.mark.parametrize(("switch", "mode"), [(None, "DEMO"), ("0", "DEMO"), ("1", "COMPANY")])
def test_disabled_gate_leaves_opt_in_landing_unchanged(switch, mode, monkeypatch):
    if switch is None:
        monkeypatch.delenv("WAVELINK_WORK_REST_TESTER", raising=False)
    else:
        monkeypatch.setenv("WAVELINK_WORK_REST_TESTER", switch)
    monkeypatch.setenv("WAVELINK_DEPLOYMENT_MODE", mode)
    gate = fictional_gate()
    admission = {"person":{"user_id":"fictional"}}
    gate.showcase = SimpleNamespace(admission=lambda: admission)
    request = Request({"type":"http", "method":"GET", "path":"/__demo/public", "headers":[],
                       "query_string":b"area=hr&tester=work-rest"})
    response = asyncio.run(gate.public(request))
    assert response.body.decode() == Gate.public_bootstrap_page(admission, "hr")


def test_release_hook_updates_verified_hr_header():
    runtime = os.environ.get("WAVELINK_HR_TESTER_BASELINE")
    if not runtime:
        pytest.skip("Set WAVELINK_HR_TESTER_BASELINE to the materialized 62df8ac public Demo")
    root = Path(runtime)
    manifest = (root / "RELEASE_FILES.json").read_bytes()
    assert sha256(manifest).hexdigest() == PARENT
    original = (root / "app/static/hr_workspace.js").read_bytes()
    assert sha256(original).hexdigest() == json.loads(manifest)["files"]["app/static/hr_workspace.js"]
    shell = hr_entry(original.decode())
    assert shell.count("+workRestTesterLink()+button('hr-refresh',__wl118.t('Refresh'))+") == 1
    helper = (Path(__file__).resolve().parents[1] / "deploy/demo_hr_tester_entry.js").read_text(encoding="utf-8")
    assert shell.count(helper.rstrip()) == 1
    assert shell.count("data-work-rest-tester") == 1


def test_hr_tester_link_locale_and_visit():
    helper = (Path(__file__).resolve().parents[1] / "deploy/demo_hr_tester_entry.js").read_text(encoding="utf-8")
    node = os.environ.get("WAVELINK_TEST_NODE", "node")
    check = r"""
const vm = require('node:vm');
const helper = require('node:fs').readFileSync(0,'utf8');
const old = '6ceba1b6-6e64-4f69-8945-d6de9b938c40';
const fork = 'dea49121-c4ad-498d-b0ef-6e738af39d8a';
function render({lang='en', workspace=fork, urlId=fork, tester='work-rest', extra='', path='/', native=true, publicMode='1'}={}){
  const query=new URLSearchParams({browser_workspace:urlId,public_demo:publicMode});
  if(tester)query.set('tester',tester);
  return vm.runInNewContext(helper+'\nworkRestTesterLink()',{
    URLSearchParams, location:{pathname:path,search:'?'+query+extra},
    browserWorkspace:{id:()=>workspace}, window:{WavelinkI18n:{locale:lang},WavelinkNativeDemo:{active:()=>native}},
    E:v=>String(v).replaceAll('&','&amp;')
  });
}
const cases=[{}, {lang:'pt-BR',path:'/__demo/native/pt'}, {tester:''}, {native:false}, {publicMode:'0'},
 {workspace:old}, {urlId:'primary',workspace:'primary'}, {path:'/company'}, {tester:'wrong'},
 {extra:'&tester=work-rest'}, {extra:'&browser_workspace='+old}, {extra:'&irrelevant=fictional'}];
process.stdout.write(JSON.stringify(cases.map(render)));
"""
    rows = json.loads(subprocess.check_output([node, "-e", check], input=helper.encode()))
    def attributes(row):
        return unescape(re.search(r'href="([^"]+)"', row)[1]), unescape(re.search(r'>([^<]+)</a>', row)[1])
    visit = "dea49121-c4ad-498d-b0ef-6e738af39d8a"
    assert attributes(rows[0]) == ("/__demo/work-rest-test/?lang=en&visit=" + visit, "Test Work & Rest")
    assert attributes(rows[1]) == ("/__demo/work-rest-test/?lang=pt-BR&visit=" + visit, "Testar trabalho e descanso")
    assert all(row == "" for row in rows[2:-1])
    assert rows[-1] == rows[0]
