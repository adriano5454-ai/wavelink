"""Fictional registered-site tests through the signed Company chart and native Demo entry."""
from datetime import timedelta

from app import departments
from app.hr import utc_date
from tests.test_hr_ui117 import company_context, shift, op


def test_signed_chart_current_registered_assignments(tmp_path):
    with company_context(tmp_path) as h:
        today = utc_date()
        iso = lambda n: (today + timedelta(days=n)).isoformat()
        route = "/api/hr/org-positions"

        def chart(who="admin"):
            response = h.client.get(route, headers=h.headers(who))
            assert response.status_code == 200, response.text
            return response.json()

        def save_site(name, kind, **extra):
            response = h.client.post("/api/fleet/action", headers=h.headers("admin"), json={
                "action":"save_site", "op_id":op(), "payload":{"name":name, "kind":kind, "active":True, "reason":"Fictional site fixture.", **extra}})
            assert response.status_code == 200, response.text
            return response.json()

        base = save_site("Fictional Porto São", "shore_base")
        ship = save_site("Fictional Porto Sao", "vessel")  # Same accent-folded name.
        empty = save_site("Fictional Empty Base", "shore_base")
        inactive = save_site("Fictional Retired", "shore_base", active=False)
        warehouse = save_site("Fictional Warehouse", "warehouse")
        dept = departments.Departments(h.store)
        people = [h.uid("alice"), h.uid("bob")]
        def team(name):
            ident = dept.create(name, "Fictional test", h.admin)
            dept.set_members(ident, people, dept.details(ident, h.admin)["version"], h.admin, "Fictional chart coverage.")
            return ident
        marine, services = team("Fictional Marine"), team("Fictional Services")
        def position(department, person=None, parent=None):
            current = chart()
            payload = dict(id="", revision=current["revision"], department=department, new_department="",
                           role=current["roles"][0]["id"], new_role="", parent=parent or "", person=person or "")
            response = h.client.post(route, json=payload, headers=h.headers("admin"))
            assert response.status_code == 200, response.text
            old = {p["id"] for p in current["positions"]}
            return next(p["id"] for p in response.json()["positions"] if p["id"] not in old)
        root = position(marine)
        person = position(marine, people[0], root)
        alternate = position(services, people[0])
        second = position(marine, people[1], root)

        def assignment(owner, site, dept_id="", status="confirmed", start=0, end=0, **kwargs):
            return h.action("save_shift", shift(h.uid(owner), start_on=iso(start), end_on=iso(end),
                             department_id=dept_id, work_site_id=site["id"], location=site["name"], status=status,
                             assignment_type=kwargs.pop("assignment_type","onshore"), **kwargs), key="hr")

        assignment("alice", base, marine)  # Return day is included.
        assignment("alice", base, marine, "planned", -1, 0)
        assignment("alice", ship, services, "planned", 0, 5)
        assignment("alice", empty)  # Department-free, ambiguous between two positions.
        assignment("alice", empty, marine, start=1, end=4)
        assignment("alice", empty, marine, start=-3, end=-1)
        assignment("alice", empty, marine, status="cancelled")
        assignment("alice", empty, marine, status="completed")
        assignment("alice", empty, marine, assignment_type="rest")
        assignment("bob", ship)  # A single held position, no recorded department.
        # Legacy free text was never linked to a site; exact name text alone is insufficient.
        legacy = assignment("alice", empty, marine)
        with h.store.connection(write=True) as c:
            c.execute("UPDATE hr_records SET body=json_remove(body,'$.work_site') WHERE id=?", (legacy["id"],))

        def links(data):
            return {row["id"]:[(s["kind"],s["id"]) for s in row["locations"]] for row in data["positions"]}

        direct = chart()
        assert direct["location_date"] == today.isoformat()
        sites = {(s["kind"], s["id"]):s["name"] for s in direct["locations"]}
        assert sites["shore_base", base["id"]] == base["name"]
        assert sites["vessel", ship["id"]] == ship["name"]
        assert ("shore_base", empty["id"]) in sites
        assert not any(site["id"] in (inactive["id"], warehouse["id"]) for site in direct["locations"])
        assert links(direct) == {root:[], person:[("shore_base",base["id"])], alternate:[("vessel",ship["id"])],
                                 second:[("vessel",ship["id"])]}
        own = chart("alice")
        assert set(links(own)) == {person, alternate}
        assert links(own)[person] == links(direct)[person] and links(own)[alternate] == links(direct)[alternate]
        assert all(r["parent"] is None for r in own["positions"])
        assert all(set(s) == {"id","kind","name"} for r in own["positions"] for s in r["locations"])
        assert legacy["id"] not in str(own)
        h.add_user("directory", "Fictional directory coordinator")
        h.grant("directory", {"hr.view_own","hr.people_manage"})
        directory = chart("directory")
        assert set(links(directory)) == set(links(direct)) and not any(links(directory).values())
        assert ("shore_base", base["id"]) in {(s["kind"],s["id"]) for s in directory["locations"]}
        renamed = save_site("Fictional Updated Harbor", "shore_base", id=base["id"], version=base["version"])
        after = chart()
        assert links(after) == links(direct)
        assert next(r for r in after["positions"] if r["id"] == person)["locations"][0]["name"] == renamed["name"]
        save_site(renamed["name"], "shore_base", id=base["id"], version=renamed["version"], active=False)
        assert links(chart())[person] == []
        h.grant("directory", set())
        assert h.client.get(route, headers=h.headers("directory")).status_code == 403
