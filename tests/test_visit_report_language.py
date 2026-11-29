"""Paired, visit-localized report checks against the built app and fictional showcase."""
from datetime import date, timedelta
from decimal import Decimal
from io import BytesIO
from pathlib import Path
from types import SimpleNamespace
from unittest import TestCase, main
from unittest.mock import patch
from uuid import uuid4
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from pypdf import PdfReader
from starlette.testclient import TestClient

from app.hr_report_export import TITLES
from app.profile_language import report_language
from deploy.gate import Gate
from deploy.native_showcase import NativeShowcase


def pdf_text(content):
    return " ".join(" ".join(page.extract_text().split()) for page in PdfReader(BytesIO(content)).pages)


def workbook(content):
    with ZipFile(BytesIO(content)) as book:
        sheets = []
        for path in book.namelist():
            if path.startswith("xl/worksheets/sheet") and path.endswith(".xml"):
                doc = ET.fromstring(book.read(path))
                sheets.append([["".join(cell.itertext()) for cell in row]
                               for row in doc.findall(".//{*}sheetData/{*}row")])
        return sheets, book.read("xl/styles.xml"), book.read("xl/worksheets/sheet1.xml")


class VisitReportLanguage(TestCase):
    @classmethod
    def setUpClass(cls):
        root = Path(__file__).resolve().parents[1]
        gate = Gate("https://fixture.invalid", "fictional-demo-password", b"f"*32,
                    "guest.demo", "fictional-pass", public_entry=True)
        cls.showcase = NativeShowcase(gate, root/"vendor/FICTIONAL_DEMO.ajproject")
        cls.addClassCleanup(cls.showcase.temp.cleanup)
        gate.showcase = cls.showcase
        cls.client = TestClient(gate.app(), base_url=gate.origin)
        cls.addClassCleanup(cls.client.close)
        visit = cls.showcase.admission()
        cls.auth = {"Authorization": "Bearer " + visit["token"], "X-AJ-Hub-ID": visit["hub_id"]}

    def get(self, path, language, params=None):
        return self.client.get(path, headers={**self.auth, "Accept-Language": language}, params=params)

    def test_fleet_scope_dates_missing_and_recorded_zero(self):
        site = self.get("/api/fleet/tank-readings", "en").json()["sites"][0]
        day = (date.today()-timedelta(days=55)).isoformat()
        store = self.showcase.core.state.store
        for kind, unit, opening, closing, received in (
                ("fresh_water", "m3", 10, 14, 5), ("diesel", "L", 100, 120, 20)):
            store.fleet.run("record_consumption", dict(site_id=site["id"], version=site["version"], day=day,
                contents=kind, unit=unit, opening=opening, closing=closing, received=received, produced=0,
                transfer_in=0, transfer_out=0, other_out=0), self.showcase.manager, str(uuid4()))
        params = {"site_id":site["id"], "start":day, "end":day}
        for lang, water, missing, heading in (("en", "Freshwater", "No records", "Water & fuel consumption"),
                                             ("pt-BR", "Água doce", "Sem registros", "Consumo de água e combustível")):
            with self.subTest(lang=lang):
                pdf = self.get("/api/fleet/consumption-report/pdf", lang, params)
                excel = self.get("/api/fleet/consumption-report/xlsx", lang, params)
                self.assertEqual((pdf.status_code, excel.status_code), (200, 200))
                text = pdf_text(pdf.content)
                sheets, styles, footer = workbook(excel.content)
                self.assertEqual(len(sheets), 2)
                self.assertIn(heading, text)
                displayed_day = "/".join(day.split("-")[::-1]) if lang == "pt-BR" else day
                for actual in (text, " ".join(" ".join(row) for row in sheets[0])):
                    self.assertIn(displayed_day, actual)
                    self.assertIn(site["name"], actual)
                for product, unit, total in ((water, "m³", 1), ("Diesel", "L", 0)):
                    row = next(r for r in sheets[0] if r[0] == product)
                    self.assertEqual((Decimal(row[2]), int(row[3])), (total, 1))
                    self.assertIn(f"{product} {unit} {total} 1", text)
                    detail = next(r for r in sheets[1] if len(r)>1 and r[1] == product)
                    self.assertEqual(Decimal(detail[3]), total)
                    self.assertIn(f"{displayed_day} {product} {unit} {total}", text)
                self.assertIn(missing, text)
                self.assertTrue(any(missing in row and row[-1]=="0" for row in sheets[0]))
                self.assertIn(b"dd/mm/yyyy" if lang=="pt-BR" else b"yyyy-mm-dd", styles)
                self.assertIn(("Página" if lang=="pt-BR" else "Page").encode(), footer)
                for fmt in ("pdf","xlsx"):
                    forbidden = self.get("/api/fleet/consumption-report/"+fmt, lang,
                                         {**params,"site_id":str(uuid4())})
                    self.assertIn(forbidden.status_code, (403,404))

    def test_hr_same_snapshot_across_languages_and_stale_after_edit(self):
        today = date.today()
        filters = dict(start_on=str(today-timedelta(days=30)), end_on=str(today+timedelta(days=20)))
        initial = self.get("/api/hr/workspace","en",filters).json()
        expense = next(r for r in initial["records"] if r["kind"]=="expenses")
        own = {**filters,"user_id":expense["user_id"]}
        workspace = self.get("/api/hr/workspace","en",own).json()
        self.assertEqual(workspace["report_tokens"], self.get("/api/hr/workspace","pt-BR",own).json()["report_tokens"])
        token = workspace["report_tokens"]["expenses"]
        expected = {(r["title"],Decimal(str(r["amount"])),r["currency"])
                    for r in workspace["records"] if r["kind"]=="expenses"}
        for lang, pos in (("en",0),("pt-BR",1)):
            for kind in ("travel","expenses","documents","timesheets","shifts","needs"):
                if kind not in workspace["report_tokens"]:
                    continue
                with self.subTest(lang=lang,kind=kind):
                    args = {**own,"token":workspace["report_tokens"][kind]}
                    prefix = "/api/hr/reports/"+kind
                    pdf=self.get(prefix+".pdf",lang,args)
                    excel=self.get(prefix+".xlsx",lang,args)
                    self.assertEqual((pdf.status_code,excel.status_code),(200,200))
                    text=pdf_text(pdf.content)
                    sheets, _, _ = workbook(excel.content)
                    self.assertIn(TITLES[kind][pos],text)
                    self.assertIn(TITLES[kind][pos],sheets[0][0][0])
                    if kind=="expenses":
                        actual={(r[1],Decimal(r[4]),r[5]) for r in sheets[0] if len(r)>5 and r[5] in {x[2] for x in expected}}
                        self.assertEqual(actual,expected)
                        for title,_,currency in expected:
                            self.assertIn(title,text)
                            self.assertIn(currency,text)
                    for fmt in (".pdf",".xlsx"):
                        self.assertEqual(self.get(prefix+fmt,lang,{**args,"token":"stale"}).status_code,409)
        with self.showcase.core.state.store.connection(True) as db:
            db.execute("UPDATE hr_records SET body=json_set(body,'$.title','Fictional updated expense') WHERE id=?",
                       (expense["id"],))
        for lang in ("en","pt-BR"):
            for fmt in ("pdf","xlsx"):
                self.assertEqual(self.get("/api/hr/reports/expenses."+fmt,lang,{**own,"token":token}).status_code,409)

    def test_language_cannot_override_company_default_or_open_access(self):
        with patch.dict("os.environ", {"WAVELINK_DEPLOYMENT_MODE":"COMPANY","COMPANY_ID":"corcovado"}):
            request=SimpleNamespace(state=SimpleNamespace(ui_language="en", public_demo_read_only=False))
            self.assertEqual(report_language(request),"pt-BR")
            request.state.public_demo_read_only=True
            self.assertEqual(report_language(request),"en")
            request.state.ui_language="unsupported"
            self.assertEqual(report_language(request),"en")
        for path in ("/api/fleet/consumption-report/pdf","/api/hr/reports/expenses.xlsx"):
            self.assertEqual(self.client.get(path,headers={"Accept-Language":"pt-BR"}).status_code,401)


if __name__ == "__main__":
    main()
