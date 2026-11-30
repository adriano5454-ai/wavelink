"""Install the named, read-only Company entry and an isolated fictional Work & Rest exercise."""
from hashlib import sha256
from pathlib import Path

ASSETS = Path(__file__).with_name("company_work_rest")
SCRIPTS = ("policy.js", "pilot.js", "pilot_pdf.js", "store.js", "frame.js")
STYLES = ("work_rest.css", "pilot.css", "frame.css")
FIXTURE_SHA = "159b94e81f40b83b34905fadc2c2e3b2d1a7a097b7c968e06f6365ac876ca7ca"


def once(text, before, after):
    if text.count(before) != 1:
        raise ValueError("Unexpected Company Work & Rest overlay anchor: " + before[:80])
    return text.replace(before, after, 1)


def hr_routes(text):
    code = '''    def simulation_access(person):
        from os import environ
        from .hr import current
        if environ.get("WAVELINK_DEPLOYMENT_MODE") != "COMPANY":
            raise Problem(404, "Not available.")
        with store.connection() as con:
            current(con, person)

    @app.get("/api/hr/work-rest-simulation")
    def work_rest_simulation(person=Depends(logged)):
        simulation_access(person)
        fixture = Path(__file__).with_name("company_work_rest_fixture.json")
        return response({"fixture": json.loads(fixture.read_bytes()), "reviewer": {"id": "party-chief", "name": "Alba Reis"}})

    @app.get("/api/hr/work-rest-simulation/access")
    def work_rest_simulation_access(person=Depends(logged)):
        simulation_access(person)
        return response({"allowed": True})

'''
    anchor = "    @app.get('/api/hr/workspace')"
    return once(text, anchor, code + anchor)


def hr_tab(text):
    script = (ASSETS / "panel.js").read_text(encoding="utf-8")
    for asset in (*SCRIPTS, *STYLES):
        name = "/static/company_work_rest/" + asset
        digest = sha256((ASSETS / asset).read_bytes()).hexdigest()[:12]
        script = once(script, name + '"', name + "?v=1.34.61-" + digest + '"')
    marker = " function init(config){"
    text = once(text, marker, script + "\n" + marker)
    text = once(text, "function handles(hash=location.hash){return ", "function handles(hash=location.hash){return hash===wrHash||")
    text = once(text, ",['calendar',__hr121.t(", ",['work-rest',wtext('Trabalho e descanso','Work & Rest'),allowed()],['calendar',__hr121.t(")
    tablist = "['dashboard','calendar','org','people','reports','reviews'].includes(t[0])"
    if text.count(tablist) != 2:
        raise ValueError("Unexpected primary and secondary HR tab lists")
    text = text.replace(tablist, tablist.replace("'calendar'", "'work-rest','calendar'"))
    text = once(text, "function employeeSectionRoute(tab){", "function employeeSectionRoute(tab){\n if(tab==='work-rest'){location.hash=wrHash;return true;}")
    text = once(text, "  if(!H)return;const next=identity(),acct=accountKey();", "  if(!H)return;if(wrPanel&&!wrPanel.active())closeWorkRest();const next=identity(),acct=accountKey();")
    marker = "  const hash=location.hash,recordRoute=hash.match(employeeRecords);"
    return once(text, marker, "  if(location.hash===wrHash){await openWorkRest();return;}\n" + marker)


def transforms():
    return {"app/hr_api.py": hr_routes, "app/static/hr_workspace.js": hr_tab}


def additions():
    fixture = (ASSETS / "meridian.json").read_bytes()
    if sha256(fixture).hexdigest() != FIXTURE_SHA:
        raise ValueError("Unexpected fictional Work & Rest roster")
    return {"app/company_work_rest_fixture.json": fixture,
            **{"app/static/company_work_rest/" + file: (ASSETS / file).read_bytes() for file in (*SCRIPTS, *STYLES)}}
