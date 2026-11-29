"""Bind scoped consumption downloads to the company Fleet API and chart views."""
from pathlib import Path

BASE = Path(__file__).resolve().parent


def replace_once(source, anchor, replacement):
    if source.count(anchor) != 1:
        raise ValueError(f"Unexpected Fleet reports source: {anchor}")
    return source.replace(anchor, replacement, 1)


def fleet_api(source):
    chart = "        data = read(store.fleet,a,site_id,period,start,end,comparison)"
    source = replace_once(source, chart, chart + '''
        if 'range' in data:
            from .company_fleet_reports import chart_revision
            data['report_revision'] = chart_revision(data, a, site_id)''')
    anchor = "    @app.get('/api/fleet/receiving')"
    route = '''    @app.get('/api/fleet/consumption-report/{fmt}')
    def consumption_report(fmt: str, start: str, end: str, site_id: str = '', revision: str | None = None, a=Depends(logged)):
        from .company_fleet_reports import consumption_export
        data, mime, filename = consumption_export(store.fleet, a, site_id, start, end, fmt, revision)
        return Response(data, media_type=mime, headers={
            'Content-Disposition': f'attachment; filename="{filename}"',
            'Cache-Control': 'no-store', 'X-Content-Type-Options': 'nosniff',
            'Referrer-Policy': 'no-referrer'})

'''
    return replace_once(source, anchor, route + anchor)


def fleet_ui(source):
    chart = "function renderFleetConsumptionComparison(card,result,make){"
    controls = (BASE / "company_fleet_report_actions.js").read_text(encoding="utf-8")
    source = replace_once(source, chart, controls + "\n" + chart)
    end_comparison = "renderFleetConsumptionComparison(card,result,make);return;"
    source = replace_once(source, end_comparison, "renderFleetConsumptionComparison(card,result,make);"
                          "card.append(companyFleetReportActions('',result,make));return;")
    per_vessel = "const balance=renderConsumption(card,result,site,kinds,make);"
    return replace_once(source, per_vessel, per_vessel + "\n balance.append(companyFleetReportActions(id,result,make));")


def transforms():
    return {"app/fleet_api.py": fleet_api, "app/static/fleet.js": fleet_ui}


def additions():
    return {"app/company_fleet_reports.py": (BASE / "company_fleet_reports.py").read_text(encoding="utf-8")}
