"""Fictional named accounts exercise chart and export routes on the same empty company."""
from datetime import date, timedelta
from decimal import Decimal
from io import BytesIO
from tempfile import TemporaryDirectory
from unittest import TestCase, main
from unittest.mock import patch
from uuid import uuid4
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from fastapi.testclient import TestClient
from pypdf import PdfReader

from app.server import create_app


def workbook_tables(content):
    with ZipFile(BytesIO(content)) as archive:
        tables = []
        for name in sorted(info for info in archive.namelist() if info.startswith("xl/worksheets/sheet") and info.endswith(".xml")):
            sheet = ET.fromstring(archive.read(name))
            rows = []
            for row in sheet.findall(".//{*}sheetData/{*}row"):
                values = []
                for cell in row:
                    raw = cell.find("{*}v")
                    values.append(Decimal(raw.text) if raw is not None else "".join(cell.itertext()))
                rows.append(values)
            tables.append(rows)
        return tables, archive.read("xl/styles.xml")


def pdf_text(content):
    return " ".join(" ".join(page.extract_text().split()) for page in PdfReader(BytesIO(content)).pages)


class CompanyFleetExport(TestCase):
    @classmethod
    def setUpClass(cls):
        from pathlib import Path

        mode = patch.dict("os.environ", {"WAVELINK_DEPLOYMENT_MODE": "COMPANY", "COMPANY_ID": "corcovado"})
        mode.start()
        cls.addClassCleanup(mode.stop)
        temporary = TemporaryDirectory()
        cls.addClassCleanup(temporary.cleanup)
        app = create_app(Path(temporary.name) / "fictional-fleet")
        cls.client = TestClient(app)
        cls.client.__enter__()
        cls.addClassCleanup(cls.client.__exit__, None, None, None)
        cls.hub = app.state.config["hub_id"]
        accounts = app.state.accounts
        for login, role in (("fictional.fleet.admin", "admin"), ("fictional.fleet.reader", "technician")):
            secret = str(uuid4()) + "Aa!"
            account = accounts.create(login, login, secret, role, getattr(cls, "admin", None))
            token, actor = accounts.login(login, secret, "fictional-export-test")
            headers = {"Authorization": "Bearer " + token, "X-AJ-Hub-ID": cls.hub}
            if role == "admin":
                cls.admin = actor
                cls.pt = dict(headers, **{"Accept-Language": "en"})
            else:
                cls.en = dict(headers, **{"Accept-Language": "pt-BR"})
                reader_id = account["id"]
        writer_password = str(uuid4()) + "Aa!"
        accounts.create("fictional.fleet.writer", "Fictional second writer", writer_password, "admin", cls.admin)
        writer_token, _ = accounts.login("fictional.fleet.writer", writer_password, "fictional-second-writer")
        cls.writer = {"Authorization": "Bearer " + writer_token, "X-AJ-Hub-ID": cls.hub}
        cls.vessel, cls.secret_vessel, cls.empty = [
            cls.action("save_site", dict(name=name, kind="vessel", active=True))
            for name in ("Alpha-Training", "Restricted-Training", "Empty-Training")]
        cls.action("set_access", dict(user_id=reader_id, version=0, mode="vessel_only", confirmed=True,
                   reason="Fictional chart access check", grants=[dict(site_id=cls.vessel["id"], role="viewer")]))
        token, _ = accounts.login("fictional.fleet.reader", secret, "fictional-scoped-export")
        cls.en["Authorization"] = "Bearer " + token
        selected = cls.client.post("/api/me/language", headers=cls.en, json={"language": "en"})
        assert selected.status_code == 200, selected.status_code
        cls.scope = dict(start="2020-04-02", end="2020-04-04")
        for vessel, kind, day, opening, closing, received, produced, tin, tout, other in [
            (cls.vessel, "fresh_water", "2020-04-02", 10, 13, 6.125, 2, 1, 1, .5),
            (cls.vessel, "fresh_water", "2020-04-04", 12, 12, 0, 0, 0, 0, 0),
            (cls.vessel, "diesel", "2020-04-03", 1000, 1049.75, 50, 0, 0, 0, 0),
            (cls.vessel, "diesel", "2020-04-01", 71, 0, 0, 0, 0, 0, 0),
            (cls.vessel, "fresh_water", "2020-04-05", 72, 0, 0, 0, 0, 0, 0),
            (cls.secret_vessel, "diesel", "2020-04-03", 81, 0, 0, 0, 0, 0, 0)]:
            cls.action("record_consumption", dict(site_id=vessel["id"], version=vessel["version"], contents=kind,
                       unit="m3" if kind == "fresh_water" else "L", day=day, opening=opening, closing=closing,
                       received=received, produced=produced, transfer_in=tin, transfer_out=tout, other_out=other))

    @classmethod
    def action(cls, name, payload, headers=None):
        response = cls.client.post("/api/fleet/action", headers=headers or cls.pt,
                                   json=dict(action=name, payload=payload, op_id=str(uuid4())))
        assert response.status_code == 200, (name, response.status_code, response.json())
        return response.json()

    def get_file(self, fmt, headers, site=None, **changes):
        params = {**self.scope, **changes}
        if site:
            params["site_id"] = site["id"]
        return self.client.get("/api/fleet/consumption-report/" + fmt, headers=headers, params=params)

    def files(self, auth, site=None):
        files = []
        for fmt in ("pdf", "xlsx"):
            response = self.get_file(fmt, auth, site)
            self.assertEqual(response.status_code, 200, response.status_code)
            self.assertEqual(response.headers["cache-control"], "no-store")
            self.assertEqual(response.headers["content-disposition"], 'attachment; filename="wavelink-water-fuel-2020-04-02.' + fmt + '"')
            self.assertIn("application/pdf" if fmt == "pdf" else "spreadsheetml.sheet", response.headers["content-type"])
            files.append(response.content)
        tables, styles = workbook_tables(files[1])
        return pdf_text(files[0]), tables, styles

    def chart(self, auth, site=None):
        params = dict(self.scope, period="custom", comparison=not site)
        if site:
            params["site_id"] = site["id"]
        response = self.client.get("/api/fleet/tank-readings", headers=auth, params=params)
        self.assertEqual(response.status_code, 200)
        return response.json()

    def test_fleet_chart_matches_both_downloads_and_role(self):
        for auth, pt in ((self.pt, True), (self.en, False)):
            chart = self.chart(auth)
            document, tables, _ = self.files(auth)
            missing = "Sem registros" if pt else "No records"
            self.assertEqual({s["name"] for s in chart["sites"]},
                             {"Alpha-Training", "Empty-Training", "Restricted-Training"} if pt else {"Alpha-Training"})
            self.assertIn("Comparação da frota" if pt else "Fleet comparison", document)
            self.assertEqual(len(tables), 1)
            for site in chart["sites"]:
                model = chart["comparison"][site["id"]]
                row = [site["name"]]
                for name in ("fresh_water", "diesel"):
                    value = model.get(name)
                    row.extend((Decimal(str(value["total"])), value["days"]) if value else (missing, 0))
                self.assertIn(row, tables[0])
                texts = [str(v).replace(".", ",") if pt and isinstance(v, Decimal) else str(v) for v in row]
                texts = [v[:-2] if v.endswith((".0", ",0")) else v for v in texts]
                self.assertIn(" ".join(texts), document)
            if not pt:
                self.assertNotIn("Restricted-Training", document)
                self.assertNotIn("Restricted-Training", str(tables))
                self.assertNotIn("Empty-Training", str(tables))

    def test_vessel_daily_rows_totals_movements_zero_and_gaps(self):
        for auth, pt in ((self.pt, True), (self.en, False)):
            chart = self.chart(auth, self.vessel)["consumption"]
            document, tables, styles = self.files(auth, self.vessel)
            summary, ledger = tables
            self.assertIn(b"dd/mm/yyyy" if pt else b"yyyy-mm-dd", styles)
            self.assertIn("Totais do período" if pt else "Period totals", document)
            self.assertIn("02/04/2020" if pt else "2020-04-02", document)
            self.assertNotIn("05/04/2020" if pt else "2020-04-05", document)
            self.assertNotIn("Restricted-Training", document)
            translations = (("fresh_water", "Água doce" if pt else "Freshwater", "m³"),
                            ("diesel", "Diesel", "L"), ("fuel_oil", "Óleo combustível" if pt else "Fuel oil", "L"),
                            ("other_fuel", "Outro combustível" if pt else "Other fuel", "L"))
            data_rows = [r for r in ledger if isinstance(r[0], Decimal)]
            self.assertEqual(len(data_rows), 3)
            for kind, label, unit in translations:
                rows = chart[kind]
                expected = sum(Decimal(str(r["used"])) for r in rows) if rows else ("Sem registros" if pt else "No records")
                self.assertIn([label, unit, expected, len(rows)], summary)
                qty = f"{expected:,.3f}".rstrip("0").rstrip(".") if isinstance(expected, Decimal) else expected
                self.assertIn(f"{label} {unit} " + (qty.replace(".", ",") if pt else qty) + f" {len(rows)}", document)
                for row in rows:
                    day = date.fromisoformat(row["day"])
                    excel_day = (day - date(1899, 12, 30)).days
                    keys = ("used", "opening", "closing", "received", "produced", "transfer_in", "transfer_out", "other_out")
                    amounts = [Decimal(str(row[k])) for k in keys]
                    self.assertIn([excel_day, label, unit, *amounts], data_rows)
                    printed = [format(n, "f").rstrip("0").rstrip(".") if "." in format(n, "f") else str(n) for n in amounts]
                    date_text = day.strftime("%d/%m/%Y") if pt else day.isoformat()
                    # The shared PDF formatter uses grouping separators for four-digit stock amounts.
                    printed = [f"{Decimal(v):,.3f}".rstrip("0").rstrip(".") for v in printed]
                    if pt:
                        printed = [v.translate(str.maketrans(".,", ",.")) for v in printed]
                    self.assertIn(" ".join([date_text, label, unit, *printed]), document)
            empty_doc, empty_book, _ = self.files(self.pt, self.empty)
            self.assertIn("Sem registros no período", empty_doc)
            self.assertFalse(any(isinstance(r[0], Decimal) for r in empty_book[1]))

    def test_scoped_revisions_and_multipage_download(self):
        many = self.action("save_site", dict(name="Multi-Training", kind="vessel", active=True))
        long_scope = dict(start="2019-09-01", end="2019-12-01")

        def get_chart(site=None):
            params = dict(long_scope, period="custom", comparison=not site)
            if site:
                params["site_id"] = site["id"]
            return self.client.get("/api/fleet/tank-readings", headers=self.pt, params=params).json()

        old_site = get_chart(many)["report_revision"]
        old_fleet = get_chart()["report_revision"]
        self.assertEqual(old_site, get_chart(many)["report_revision"])
        all_missing = self.get_file("xlsx", self.pt, **long_scope, revision=old_fleet)
        sheets, _ = workbook_tables(all_missing.content)
        for site in get_chart()["sites"]:
            self.assertIn([site["name"], "Sem registros", 0, "Sem registros", 0], sheets[0])
        all_missing_pdf = pdf_text(self.get_file("pdf", self.pt, **long_scope, revision=old_fleet).content)
        self.assertIn("Alpha-Training Sem registros 0 Sem registros 0", all_missing_pdf)
        for offset in range(48):
            day = date(2019, 9, 1) + timedelta(days=offset)
            self.action("record_consumption", dict(site_id=many["id"], version=many["version"], contents="diesel",
                        day=day.isoformat(), unit="L", opening=27, closing=26, received=0, produced=0,
                        transfer_in=0, transfer_out=0, other_out=0), headers=self.writer)
        current = get_chart(many)["report_revision"]
        self.assertNotEqual(current, old_site)
        self.assertNotEqual(get_chart()["report_revision"], old_fleet)
        for fmt in ("pdf", "xlsx"):
            for scope, revision, override in ((many, old_site, {}), (None, old_fleet, {}),
                        (self.vessel, current, {}), (many, current, {"end": "2019-11-30"})):
                response = self.get_file(fmt, self.pt, scope, **{**long_scope, **override}, revision=revision)
                self.assertEqual(response.status_code, 409)
                self.assertTrue(response.json()["report_changed"])
                self.assertIn("Atualize", response.text)
                self.assertNotIn("content-disposition", response.headers)
            response = self.get_file(fmt, self.en, self.vessel, **long_scope, revision=get_chart(self.vessel)["report_revision"])
            self.assertEqual(response.status_code, 409)
            self.assertIn("Refresh", response.text)
            self.assertIn(self.get_file(fmt, self.en, many, **long_scope, revision=current).status_code, (403, 404))
            file = self.get_file(fmt, self.pt, many, **long_scope, revision=current)
            self.assertEqual(file.status_code, 200)
            if fmt == "pdf":
                self.assertGreater(len(PdfReader(BytesIO(file.content)).pages), 1)
                text = pdf_text(file.content)
                self.assertIn("Diesel L 48 48", text)
                self.assertIn("18/10/2019", text)
                self.assertIn("01/09/2019", text)
            else:
                (totals, ledger), _ = workbook_tables(file.content)
                self.assertIn(["Diesel", "L", 48, 48], totals)
                self.assertEqual(len([r for r in ledger if isinstance(r[0], Decimal)]), 48)

    def test_auth_and_date_rejections_are_not_downloads(self):
        for fmt in ("pdf", "xlsx"):
            self.assertIn(self.get_file(fmt, self.en, self.secret_vessel).status_code, (403, 404))
            self.assertEqual(self.get_file(fmt, {"X-AJ-Hub-ID": self.hub}).status_code, 401)
            self.assertEqual(self.get_file(fmt, {**self.pt, "X-AJ-Hub-ID": str(uuid4())}).status_code, 409)
            for bad in (dict(start="2020-04-05"), dict(start="2018-01-01"), dict(end="invalid")):
                response = self.get_file(fmt, self.pt, self.vessel, **bad)
                self.assertEqual(response.status_code, 422)
                self.assertNotIn("content-disposition", response.headers)
        self.assertEqual(self.get_file("csv", self.pt).status_code, 404)


if __name__ == "__main__":
    main()
