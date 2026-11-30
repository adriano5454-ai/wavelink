"""Apply the shared roster source fix to either pinned runtime without replacing variant features."""
from pathlib import Path

BASE = Path(__file__).resolve().parent


def once(text, old, new):
    if text.count(old) != 1:
        raise ValueError("Unexpected HR roster source: " + old.splitlines()[0])
    return text.replace(old, new, 1)


def workspace(text):
    text = once(text, "from .store import Problem", "from .store import Problem\nfrom .roster_window import apply_checks, scoped_documents")
    text = once(text, "department_id='', vessel_id=''):", "department_id='', vessel_id='', *, public_demo=False):")
    text = once(text, "        warnings=[]; events=[]", """        documents = scoped_documents(c, hr, user, caps, shifts, public_demo)
        warnings=[]; events=[]""")
    start = "            if r['user_id']!=user['id'] and not caps['hr.documents_manage']:"
    stop = "        for r in rows:\n            k=r['kind']"
    if text.count(start) != 1 or text.count(stop) != 1:
        raise ValueError("Unexpected assignment verification block")
    first = text.index(start)
    last = text.index(stop, first)
    if "warn('expires_during_assignment'" not in text[first:last]:
        raise ValueError("Unexpected assignment expiry projection")
    return text[:first] + "            apply_checks(r, documents, user, caps, public_demo, warnings)\n" + text[last:]


def service(text):
    text = once(text, "def workspace(self, actor, start_on, end_on, user_id='', location='', project='', department_id='', vessel_id=''):",
                "def workspace(self, actor, start_on, end_on, user_id='', location='', project='', department_id='', vessel_id='', *, public_demo=False):")
    return once(text, "return project_workspace(self, actor, start_on, end_on, user_id, location, project, department_id, vessel_id)",
                "return project_workspace(self, actor, start_on, end_on, user_id, location, project, department_id, vessel_id, public_demo=public_demo)")


def route(text):
    text = once(text, "def workspace(start_on:str,end_on:str,", "def workspace(request:Request,start_on:str,end_on:str,")
    return once(text, "data = store.hr.workspace(person, **scope)",
                "data = store.hr.workspace(person, **scope, public_demo=getattr(request.state, 'public_demo_read_only', False))")


def additions():
    return {"app/roster_window.py": (BASE / "roster_window.py").read_bytes()}


def transforms():
    return {"app/hr_workspace.py": workspace, "app/hr.py": service, "app/hr_api.py": route}
