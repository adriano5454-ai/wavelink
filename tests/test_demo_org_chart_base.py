"""The existing read-only showcase uses the registered locations without adding fictional positions."""
from test_native_showcase import company, headers


def test_org_registered_base_on_existing_showcase(company):
    showcase, client = company
    route = "/api/hr/org-positions"
    response = client.get(route, headers=headers(showcase))
    assert response.status_code == 200
    chart = response.json()
    assert chart["example"] and not chart["editor"]
    assert {p["id"] for p in chart["positions"]} == {p["id"] for p in showcase.core.state.demo_org_example}
    sites = {(s["kind"],s["id"]):s for s in chart["locations"]}
    assert any(s["kind"] == "shore_base" for s in sites.values())
    for row in chart["positions"]:
        assert all(sites[s["kind"],s["id"]] == s for s in row["locations"])
        if row["vessel_id"]:
            assert sites["vessel",row["vessel_id"]] in row["locations"]
    assert any(not p["person"] and p["locations"] for p in chart["positions"])
    assert client.post(route, json={}, headers=headers(showcase)).status_code == 403
    base_ids = {ident for (kind, ident) in sites if kind == "shore_base"}
    matches = [r for r in chart["positions"] if any(s["id"] in base_ids for s in r["locations"])]
    print(f"Existing public chart: {len(chart['positions'])} positions, {len(base_ids)} registered shore bases, "
          f"{len(matches)} positions with current matching base.")

    # Local synthetic staff assignment only; the distributed sample seed is unchanged.
    from app.hr import utc_date
    from tests.test_hr_ui117 import shift, op
    target = next(r for r in chart["positions"] if r.get("person") and r.get("vessel_id"))
    base = next(s for s in chart["locations"] if s["kind"] == "shore_base")
    today = utc_date().isoformat()
    store = showcase.core.state.store
    store.hr.run("save_shift", shift(target["person"], department_id=target["department"], start_on=today,
                 end_on=today, title="Fictional shore liaison", status="confirmed", assignment_type="onshore",
                 work_site_id=base["id"], location=base["name"]), showcase.manager, op())
    refreshed = client.get(route, headers=headers(showcase)).json()
    choices = {r["id"]:{(s["kind"],s["id"]) for s in r["locations"]} for r in refreshed["positions"]}
    assert {("shore_base",base["id"]),("vessel",target["vessel_id"])} <= choices[target["id"]]
    assert all(("shore_base",base["id"]) not in choices[r["id"]] for r in chart["positions"] if not r["person"])
