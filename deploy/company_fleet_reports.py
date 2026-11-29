"""Export the same persisted, authorized UTC balances used by the company Fleet charts."""
from decimal import Decimal
from hashlib import sha256
import json

from .fieldwork_reports import p, pdf, table
from .fleet_tank_readings import read
from .report_localization import account_report_language, report_language
from .store import Problem
from .workbook_export import XLSX_MIME, workbook_bytes


def chart_revision(result, actor, site_id):
    """Match chart values and scope across requests without saving snapshots or credentials."""
    if site_id:
        site = next(site for site in result["sites"] if site["id"] == site_id)
        payload = (site["name"], result["consumption"])
    else:
        payload = ([(site["id"], site["name"]) for site in result["sites"]], result["comparison"])
    scope = (actor["user_id"], site_id, result["range"], payload)
    return sha256(json.dumps(scope, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()


def display_day(value, pt):
    return "/".join(value.split("-")[::-1]) if pt else value


def report_sheets(result, site_id, pt):
    def tr(en, br):
        return br if pt else en

    period = result["range"]
    metadata = [
        tr("UTC period", "Período UTC") + " · " + display_day(period["from"], pt) + " – " + display_day(period["to"], pt),
        tr("Totals include recorded days only. Gaps mean no records.", "Os totais incluem apenas dias registrados. Lacunas indicam ausência de registro."),
    ]
    missing = tr("No records", "Sem registros")
    days = tr("Recorded days", "Dias registrados")
    water = tr("Freshwater", "Água doce")
    if not site_id:
        metadata.append(tr("Scope · All authorized vessels", "Escopo · Todas as embarcações autorizadas"))
        rows = []
        for site in result["sites"]:
            row = [site["name"]]
            for kind in ("fresh_water", "diesel"):
                value = result["comparison"][site["id"]].get(kind)
                row.extend((value["total"], value["days"]) if value is not None else (missing, 0))
            rows.append(row)
        return [dict(title=tr("Fleet comparison", "Comparação da frota"), metadata=metadata,
                     headers=[tr("Vessel", "Embarcação"), water + " (m³)", days, "Diesel (L)", days],
                     types=["text", "number", "integer", "number", "integer"], rows=rows)]

    vessel = next(site for site in result["sites"] if site["id"] == site_id)
    metadata.append(tr("Vessel", "Embarcação") + " · " + vessel["name"])
    products = (("fresh_water", water, "m³"), ("diesel", "Diesel", "L"),
                ("fuel_oil", tr("Fuel oil", "Óleo combustível"), "L"),
                ("other_fuel", tr("Other fuel", "Outro combustível"), "L"))
    movements = (("used", tr("Used", "Consumo")), ("opening", tr("Opening", "Inicial")),
                 ("closing", tr("Closing", "Final")), ("received", tr("Received", "Recebido")),
                 ("produced", tr("Produced", "Produzido")), ("transfer_in", tr("Transfer in", "Transf. entrada")),
                 ("transfer_out", tr("Transfer out", "Transf. saída")), ("other_out", tr("Other out", "Outras saídas")))
    totals, daily = [], []
    for kind, name, unit in products:
        entries = result["consumption"][kind]
        total = sum(Decimal(str(entry["used"])) for entry in entries) if entries else missing
        totals.append([name, unit, total, len(entries)])
        daily.extend([entry["day"], name, unit, *(entry[key] for key, _ in movements)] for entry in entries)
    return [dict(title=tr("Period totals", "Totais do período"), metadata=metadata,
                 headers=[tr("Product", "Produto"), tr("Unit", "Unidade"), tr("Consumption", "Consumo"), days],
                 types=["text", "text", "number", "integer"], rows=totals),
            dict(title=tr("Daily balances", "Balanços diários"),
                 headers=[tr("UTC day", "Dia UTC"), tr("Product", "Produto"), tr("Unit", "Unidade"),
                          *(label for _, label in movements)],
                 types=["date", "text", "text"] + ["number"] * len(movements),
                 rows=sorted(daily, key=lambda row: row[0], reverse=True))]


def pdf_cell(value, kind, pt):
    if kind == "date":
        return display_day(value, pt)
    if kind == "number" and not isinstance(value, str):
        text = f"{value:,.3f}".rstrip("0").rstrip(".")
        return text.translate(str.maketrans(".,", ",.")) if pt else text
    return value


def consumption_export(fleet, actor, site_id, start, end, fmt, revision=None):
    if fmt not in ("pdf", "xlsx"):
        raise Problem(404, "Report format not available.")
    result = read(fleet, actor, site_id, "custom", start, end, not site_id)
    with account_report_language(actor):
        pt = report_language() == "pt-BR"
        if revision is not None and revision != chart_revision(result, actor, site_id):
            message = ("Os dados mudaram. Atualize o gráfico antes de baixar o relatório." if pt else
                       "The data changed. Refresh the chart before downloading the report.")
            raise Problem(409, message, report_changed=True)
        sheets = report_sheets(result, site_id, pt)
        filename = "wavelink-water-fuel-" + result["range"]["from"] + "." + fmt
        if fmt == "xlsx":
            return workbook_bytes(sheets), XLSX_MIME, filename
        story = []
        for sheet in sheets:
            story.append(p(sheet["title"], "Heading2"))
            story.extend(p(line) for line in sheet.get("metadata", ()))
            if sheet["rows"]:
                rows = [[pdf_cell(value, kind, pt) for value, kind in zip(row, sheet["types"])]
                        for row in sheet["rows"]]
                story.append(table(sheet["headers"], rows, [None] * len(sheet["headers"])))
            else:
                story.append(p("Sem registros no período." if pt else "No records in this period."))
        title = "Consumo de água e combustível" if pt else "Water and fuel consumption"
        return pdf(title, story, wide=True), "application/pdf", filename
