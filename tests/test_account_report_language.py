"""Private named sessions against a temporary company built from the signed fictional fixture."""
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from decimal import Decimal
from io import BytesIO
from pathlib import Path
import secrets
from unittest import TestCase, main
from unittest.mock import patch
from uuid import uuid4
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from pypdf import PdfReader
from starlette.testclient import TestClient

from app.hr_report_export import TITLES
from deploy.gate import Gate
from deploy.native_showcase import NativeShowcase


def pdf_text(blob):
    return " ".join(" ".join(page.extract_text().split()) for page in PdfReader(BytesIO(blob)).pages)


def sheet(blob):
    with ZipFile(BytesIO(blob)) as book:
        doc = ET.fromstring(book.read("xl/worksheets/sheet1.xml"))
        data = [["".join(cell.itertext()) for cell in row] for row in doc.findall(".//{*}sheetData/{*}row")]
        return data, book.read("xl/styles.xml")


class AccountReportLanguage(TestCase):
    @classmethod
    def setUpClass(cls):
        company = patch.dict("os.environ", {"WAVELINK_DEPLOYMENT_MODE":"COMPANY", "COMPANY_ID":"corcovado"})
        company.start()
        cls.addClassCleanup(company.stop)
        gate = Gate("https://fixture.invalid", "fictional-demo-password", b"f"*32,
                    "guest.demo", "fictional-pass", public_entry=True)
        cls.fixture = NativeShowcase(gate, Path(__file__).resolve().parents[1]/"vendor/FICTIONAL_DEMO.ajproject")
        cls.addClassCleanup(cls.fixture.temp.cleanup)
        # This client calls the real company app; the anonymous showcase gateway is never mounted.
        cls.client = TestClient(cls.fixture.core, base_url=gate.origin)
        cls.addClassCleanup(cls.client.close)
        cls.store = cls.fixture.core.state.store
        accounts = cls.fixture.core.state.accounts
        cls.admin = cls.fixture.manager
        def session(actor):
            token, _ = accounts.issue_session(actor, str(uuid4()))
            return {"X-AJ-Hub-ID": cls.fixture.hub_id, "Authorization": "Bearer "+token}
        cls.admin_headers = session(cls.admin)
        cls.english = accounts.create("report.audit.en", "Fictional Report Reviewer", secrets.token_urlsafe(24), "admin", cls.admin)
        cls.viewer = accounts.create("report.audit.view", "Fictional Isolated Viewer", secrets.token_urlsafe(24), "technician", cls.admin)
        other = cls.store.fleet.run("save_site", {"name":"Fictional separate vessel","kind":"vessel"}, cls.admin, str(uuid4()))
        cls.store.fleet.run("set_access", dict(user_id=cls.viewer["id"],version=0,mode="vessel_only",confirmed=True,
            reason="Isolated fictional report test",grants=[dict(site_id=other["id"],role="viewer")]), cls.admin,str(uuid4()))
        with cls.store.connection() as db:
            cls.english_headers=session(accounts.session_person_in_connection(db,cls.english["id"]))
            cls.viewer_headers=session(accounts.session_person_in_connection(db,cls.viewer["id"]))
        for headers, lang in ((cls.english_headers,"en"), (cls.viewer_headers,"en")):
            r=cls.client.post("/api/me/language",headers=headers,json={"language":lang})
            assert r.status_code==200 and r.json()["preferred_language"]==lang
        # Conflicting HTTP headers must not replace an authenticated choice or the tenant default.
        cls.admin_headers["Accept-Language"]="en"
        cls.english_headers["Accept-Language"]="pt-BR"

    def test_hr_scoped_xlsx_and_unchanged_revision_token(self):
        today=date.today()
        dates={"start_on":str(today-timedelta(days=30)),"end_on":str(today+timedelta(days=20))}
        general=self.client.get("/api/hr/workspace",headers=self.admin_headers,params=dates)
        self.assertEqual(general.status_code,200)
        example=next(r for r in general.json()["records"] if r["kind"]=="expenses")
        scope={**dates,"user_id":example["user_id"]}
        ws=self.client.get("/api/hr/workspace",headers=self.admin_headers,params=scope).json()
        self.assertEqual(ws["report_tokens"],self.client.get("/api/hr/workspace",headers=self.english_headers,params=scope).json()["report_tokens"])
        for language, auth in (("pt-BR",self.admin_headers),("en",self.english_headers)):
            i=int(language=="pt-BR")
            for kind, token in ws["report_tokens"].items():
                args={**scope,"token":token}
                r=self.client.get(f"/api/hr/reports/{kind}.xlsx",headers=auth,params=args)
                self.assertEqual(r.status_code,200,(language,kind))
                rows, styles=sheet(r.content)
                self.assertIn(TITLES[kind][i],rows[0][0])
                self.assertIn(b"dd/mm/yyyy" if i else b"yyyy-mm-dd",styles)
                if kind=="expenses":
                    expected={(e["title"],Decimal(str(e["amount"])),e["currency"]) for e in ws["records"] if e["kind"]==kind}
                    actual={(row[1],Decimal(row[4]),row[5]) for row in rows if len(row)>5 and row[5] in {x[2] for x in expected}}
                    self.assertEqual(expected,actual)
                if kind=="needs":
                    self.assertIn("Ausência de escala" if i else "No recorded assignment", " ".join(row[0] for row in rows))
                url=f"/api/hr/reports/{kind}.xlsx"
                self.assertEqual(self.client.get(url,headers=auth,params={**args,"department_id":"unassigned"}).status_code,409)
                self.assertEqual(self.client.get(url,headers=auth,params={**args,"token":"obsolete"}).status_code,409)
        books=self.client.get("/api/fleet/logs/books",headers=self.admin_headers).json()
        vessel=next(b["vessel_scope"] for b in books if b["vessel_scope"])
        vessel_scope={**scope,"vessel_id":vessel["site_id"]}
        restricted=self.client.get("/api/hr/workspace",headers=self.admin_headers,params=vessel_scope)
        self.assertEqual(restricted.status_code,200)
        value=restricted.json()
        for language,auth in (("pt-BR",self.admin_headers),("en",self.english_headers)):
            url="/api/hr/reports/expenses.xlsx"
            args={**vessel_scope,"token":value["report_tokens"]["expenses"]}
            file=self.client.get(url,headers=auth,params=args)
            self.assertEqual(file.status_code,200)
            rows,_=sheet(file.content)
            meta=" ".join(row[0] for row in rows if len(row)==1)
            self.assertIn(("Embarcação" if language=="pt-BR" else "Vessel")+" · "+vessel["site_name"],meta)
            expected=sorted(e["title"] for e in value["records"] if e["kind"]=="expenses")
            self.assertEqual(sorted(row[1] for row in rows if len(row)>5 and row[0] not in ("Employee","Colaborador")),expected)
            self.assertEqual(self.client.get(url,headers=auth,params={**args,"start_on":str(today-timedelta(days=29))}).status_code,409)
            self.assertEqual(self.client.get(url,headers=auth,params={**args,"token":ws["report_tokens"]["expenses"]}).status_code,409)
        args={**scope,"token":ws["report_tokens"]["expenses"]}
        self.assertEqual(self.client.get("/api/hr/reports/expenses.xlsx",headers=self.viewer_headers,params=args).status_code,403)
        with self.store.connection(True) as db:
            db.execute("UPDATE hr_records SET body=json_set(body,'$.title','Fictional changed expense') WHERE id=?",(example["id"],))
        for auth in (self.admin_headers,self.english_headers):
            self.assertEqual(self.client.get("/api/hr/reports/expenses.xlsx",headers=auth,params=args).status_code,409)

    def test_reselect_portuguese_on_current_named_session(self):
        # Use the real private profile writer. No language header grants or redirects access.
        r=self.client.post("/api/me/language",headers=self.english_headers,json={"language":"pt-BR"})
        self.assertEqual(r.json(),{"preferred_language":"pt-BR"})
        manifest=self.client.get("/api/fleet/manifests",headers=self.english_headers).json()[0]
        url=f"/api/fleet/manifests/{manifest['id']}/pdf"
        self.assertIn("Itens registrados no envio",pdf_text(self.client.get(url,headers=self.english_headers).content))
        self.assertEqual(self.client.post("/api/me/language",headers=self.english_headers,json={"language":"en"}).status_code,200)
        self.assertIn("Recorded shipment lines",pdf_text(self.client.get(url,headers=self.english_headers).content))

    def test_manifest_pdf_access_and_overlapping_named_sessions(self):
        manifest=self.client.get("/api/fleet/manifests",headers=self.admin_headers).json()[0]
        url=f"/api/fleet/manifests/{manifest['id']}/pdf"
        def output(auth):
            r=self.client.get(url,headers=auth)
            self.assertEqual(r.status_code,200)
            return pdf_text(r.content)
        with ThreadPoolExecutor(max_workers=4) as pool:
            documents=list(pool.map(output,[self.admin_headers,self.english_headers]*3))
        for idx, doc in enumerate(documents):
            self.assertIn("Itens registrados no envio" if idx%2==0 else "Recorded shipment lines",doc)
            self.assertIn(manifest["number"],doc)
            self.assertIn(manifest["title"],doc)
        self.assertIn(self.client.get(url,headers=self.viewer_headers).status_code,(403,404))

    def test_logbook_date_search_vessel_and_locale(self):
        from app.report_localization import report_language
        self.assertEqual(report_language(),"pt-BR")
        url="/api/fleet/logs/books"
        books=self.client.get(url,headers=self.admin_headers).json()
        book=next(b for b in books if b["vessel_scope"])
        url+=f"/{book['id']}"
        detail=self.client.get(url,headers=self.admin_headers).json()
        section=detail["definitions"][0]
        kind=section["id"]
        for stamp, note in (("2026-11-04","AuditKeep"),("2026-11-05","AuditOutside"),("2026-11-04","IgnoreOther")):
            values={}
            for field in section["fields"]:
                if field.get("required"):
                    values[field["id"]]=str(field.get("options",["Survey entry"])[0] if field.get("options") else "Survey entry")
            saved=self.client.post(url+"/entries",headers=self.admin_headers,json={
                "kind":kind,"event_utc":stamp+"T11:00:00Z","op_id":str(uuid4()),"values":values,"note":note})
            self.assertEqual(saved.status_code,200,saved.text[:150])
        filters=dict(kind=kind,q="Audit",date_from="2026-11-04",date_to="2026-11-04",full="true")
        for base in (url,url.replace("/fleet","")):
            for fmt in ("pdf","xlsx"):
                route=base+"/report/"+fmt
                for auth, phrase in ((self.english_headers,"Newest first"),(self.admin_headers,"Mais recentes primeiro")):
                    r=self.client.get(route,headers=auth,params=filters)
                    self.assertEqual(r.status_code,200)
                    if fmt=="pdf": text=pdf_text(r.content)
                    else: text=" ".join(" ".join(row) for row in sheet(r.content)[0])
                    self.assertIn(phrase,text)
                    self.assertIn(book["vessel_scope"]["site_name"],text)
                    self.assertIn("AuditKeep",text)
                    self.assertNotIn("AuditOutside",text)
                    self.assertNotIn("IgnoreOther",text)
                denied=self.client.get(route,headers=self.viewer_headers,params=filters)
                self.assertIn(denied.status_code,(403,404))
            csvurl=base+"/report/csv"
            self.assertEqual(self.client.get(csvurl,headers=self.english_headers,params=filters).content,
                             self.client.get(csvurl,headers=self.admin_headers,params=filters).content)
        self.assertEqual(report_language(),"pt-BR")


    def test_hr_pdfs_match_authorized_spreadsheet_rows_and_named_locale(self):
        today = date.today()
        dates = {"start_on":str(today-timedelta(days=30)), "end_on":str(today+timedelta(days=20))}
        first = self.client.get("/api/hr/workspace", headers=self.admin_headers, params=dates)
        self.assertEqual(first.status_code, 200)
        expense = next(r for r in first.json()["records"] if r["kind"] == "expenses")
        scope = dict(dates, user_id=expense["user_id"])
        labels = {False:("Employee", "Staffing need"), True:("Colaborador", "Necessidade")}
        for headers, pt in ((self.admin_headers, True), (self.english_headers, False)):
            workspace = self.client.get("/api/hr/workspace", headers=headers, params=scope).json()
            self.assertEqual(set(workspace["report_tokens"]), set(TITLES))
            for kind, token in workspace["report_tokens"].items():
                with self.subTest(kind=kind, pt=pt):
                    query = dict(scope, token=token)
                    url = "/api/hr/reports/" + kind
                    def get(format, **extra):
                        return self.client.get(url + "." + format, headers=headers, params={**query, **extra})
                    book, pdf = get("xlsx"), get("pdf")
                    self.assertEqual((book.status_code,pdf.status_code), (200,200))
                    self.assertTrue(pdf.content.startswith(b"%PDF-"))
                    self.assertEqual(pdf.headers["Content-Type"], "application/pdf")
                    self.assertIn("no-store", pdf.headers["Cache-Control"])
                    self.assertIn(".pdf", pdf.headers["Content-Disposition"])
                    doc = pdf_text(pdf.content)
                    # A PDF layout can wrap a long token mid-word. Compare printable text without layout whitespace.
                    compact = "".join(doc.split())
                    rows, _ = sheet(book.content)
                    heading = next(i for i,row in enumerate(rows) if row and row[0] in labels[pt])
                    self.assertIn(TITLES[kind][int(pt)], doc)
                    for meta in rows[:heading]:
                        if len(meta) == 1:
                            self.assertIn("".join(meta[0].split()), compact)
                    names = [row[0 if kind=="needs" else 1] for row in rows[heading+1:] if len(row)>1]
                    for name in names:
                        self.assertIn("".join(name.split()), compact)
                    if not names:
                        self.assertIn("Nenhum registro" if pt else "No records", doc)
                    self.assertNotIn("DADOS FICTÍCIOS", doc)
                    self.assertNotIn("DEMO DATA", doc)
                    self.assertEqual(get("pdf", token="stale-fictional-token").status_code, 409)
                    self.assertEqual(get("pdf", project="different-fictional-project").status_code, 409)
        query = dict(scope, token=workspace["report_tokens"]["expenses"])
        url = "/api/hr/reports/expenses.pdf"
        self.assertEqual(self.client.get(url, headers=self.viewer_headers, params=query).status_code, 403)
        self.assertEqual(self.client.get(url, params=query).status_code, 401)
        self.assertEqual(self.client.get(url, headers={**self.admin_headers,"X-AJ-Hub-ID":"fictional-other"}, params=query).status_code, 409)


if __name__=="__main__":
    main()
