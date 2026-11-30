"""Verify HR report scope metadata and its actual source rows with a fresh fictional project."""
from datetime import date, timedelta
from io import BytesIO
import os
import secrets
from pathlib import Path
from unittest import TestCase
from uuid import uuid4
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from pypdf import PdfReader
from starlette.testclient import TestClient
from deploy.gate import Gate
from deploy.native_showcase import NativeShowcase


def text_pdf(raw):
    return " ".join(" ".join(page.extract_text().split()) for page in PdfReader(BytesIO(raw)).pages)


def text_sheet(raw):
    with ZipFile(BytesIO(raw)) as book:
        xml = ET.fromstring(book.read("xl/worksheets/sheet1.xml"))
    return " ".join("".join(cell.itertext()) for row in xml.findall(".//{*}sheetData/{*}row") for cell in row)


class ReportScopeLabels(TestCase):
    def test_assignment_cohort_actual_records_and_direct_vessel_scope(self):
        repo = Path(os.environ.get("WAVELINK_TEST_REPO", Path(__file__).resolve().parents[1])).resolve()
        gate = Gate("https://fixture.invalid", secrets.token_urlsafe(24), secrets.token_bytes(32), "fictional", secrets.token_urlsafe(24), public_entry=True)
        host = NativeShowcase(gate, repo / "vendor/FICTIONAL_DEMO.ajproject")
        self.addCleanup(host.temp.cleanup)
        gate.showcase = host
        public = os.environ.get("WAVELINK_DEPLOYMENT_MODE") == "DEMO"
        api = TestClient(gate.app() if public else host.core, base_url=gate.origin)
        self.addCleanup(api.close)
        token = host.admission()["token"] if public else host.reader_token()
        auth = {"Authorization":"Bearer "+token, "X-AJ-Hub-ID":host.hub_id}
        store = host.core.state.store
        crew_a, crew_b = host.team[0]["user_id"], host.team[1]["user_id"]
        def run(action, values, actor=None):
            return store.hr.run(action, values, actor or host.manager, str(uuid4()))
        def vessel(name):
            return store.fleet.run("save_site", dict(name=name, kind="vessel", active=True), host.manager, str(uuid4()))
        def project(name):
            return run("save_timesheet_project", dict(version=0, name=name, active=True,
                                                      approver_ids=[host.manager["user_id"]]))
        a,b = vessel("Fictional Scope Vessel A"), vessel("Fictional Scope Vessel B")
        base = date.today()+timedelta(days=120)
        scope = {"start_on":str(base), "end_on":str(base+timedelta(days=6))}
        for uid,site,assignment,claim in ((crew_a,a,"Fictional Alpha A","Fictional receipt A"),(crew_b,b,"Fictional Beta B","Fictional receipt B")):
            project(assignment)
            run("save_shift",dict(id="",version=0,user_id=uid,title=assignment,start_on=scope["start_on"],
                end_on=scope["end_on"],shift_name="Day",start_time="06:00",end_time="18:00",time_zone="UTC",
                location=site["name"],work_site_id=site["id"],project=assignment,department_id="",status="confirmed",notes=""))
            with store.connection() as c:
                employee = host.core.state.accounts.session_person_in_connection(c,uid)
            run("save_expense",dict(id="",version=0,user_id=uid,title=claim,date=scope["start_on"],category="travel",
                merchant="Fictional",amount="19.00",currency="BRL",project="Fictional invoice code",description="Crew transfer",notes=""),employee)
        def values(kind,filters):
            query = {**scope,**filters}
            ws=api.get("/api/hr/workspace",headers=auth,params=query)
            self.assertEqual(ws.status_code,200)
            exported=[]
            for fmt,read in (("pdf",text_pdf),("xlsx",text_sheet)):
                r=api.get("/api/hr/reports/"+kind+"."+fmt,headers=auth,
                          params={**query,"token":ws.json()["report_tokens"][kind]})
                self.assertEqual(r.status_code,200)
                exported.append(read(r.content))
            return exported
        for language in (("en","pt-BR") if public else ("pt-BR",)):
            auth["Accept-Language"]=language
            if not public:
                self.assertEqual(api.post("/api/me/language",headers=auth,json={"language":language}).status_code,200)
            pt=language=="pt-BR"
            group="Pessoas com escala no projeto" if pt else "Staff assigned to project"
            place="Pessoas com escala no local" if pt else "Staff assigned to work location"
            clause="Os filtros de escala selecionam pessoas" if pt else "Assignment filters select employees"
            for text in values("expenses",{"project":"Fictional Alpha A","location":a["name"]}):
                for expected in (group,place,clause,"Fictional receipt A","Fictional invoice code"):
                    self.assertIn(expected,text)
                self.assertNotIn("Fictional receipt B",text)
            for text in values("expenses",{"project":"Fictional invoice code"}):
                self.assertNotIn("Fictional receipt A",text)
                self.assertNotIn("Fictional receipt B",text)
                self.assertIn(group,text)
            for kind in ("needs","shifts"):
                for text in values(kind,{"project":"Fictional Alpha A","vessel_id":a["id"]}):
                    self.assertIn(("Embarcação" if pt else "Vessel")+" · "+a["name"],text)
                    self.assertNotIn(group,text)
                    self.assertNotIn(clause,text)
            for text in values("documents",{}):
                self.assertIn("Os documentos ativos são incluídos" if pt else "Active documents are included",text)
