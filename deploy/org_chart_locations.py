"""Work locations for visible reporting positions, using registered sites and permitted current shifts."""
from collections import Counter, defaultdict
import json

from . import work_locations
from .hr import HR, utc_date


def attach_locations(c, actor, user, caps, chart):
    today = utc_date().isoformat()
    sites = {s["id"]: {k: s[k] for k in ("id", "kind", "name")}
             for s in work_locations.catalog(c, actor) if s["active"] and s["kind"] in ("vessel", "shore_base")}
    charts_by_person = Counter(row["person"] for row in chart["positions"] if row.get("person"))
    people = [uid for uid in charts_by_person if uid == user["id"] or caps["hr.shifts_manage"]]
    assignments = defaultdict(set)
    for offset in range(0, len(people), 400):
        batch = people[offset:offset + 400]
        placeholders = ",".join("?" for _ in batch)
        # The registered ID is the saved relationship. The label snapshot can be
        # stale after a rename, or identical to text on an unrelated assignment.
        rows = c.execute(f"""SELECT body FROM hr_records WHERE kind='shifts' AND user_id IN ({placeholders})
                             AND json_extract(body, '$.start_on') <= ? AND json_extract(body, '$.end_on') >= ?""",
                         [*batch, today, today])
        for row in rows:
            shift = json.loads(row[0])
            if (shift.get("status") not in ("planned", "confirmed")
                    or shift.get("assignment_type", "offshore") not in ("offshore", "onshore")
                    or not HR._read_allowed(shift, user, caps)):
                continue
            identifier = (shift.get("work_site") or {}).get("id")
            if identifier in sites:
                assignments[shift["user_id"], shift.get("department_id") or ""].add(identifier)

    for row in chart["positions"]:
        ids = set()
        if chart.get("example") and row.get("vessel_id"):
            # Existing illustrative vessel positions can also be vacant.
            identifier = row["vessel_id"]
            if sites.get(identifier, {}).get("kind") == "vessel":
                ids.add(identifier)
        if row.get("person"):
            person = row["person"]
            ids.update(assignments.get((person, row["department"]), ()))
            # A shift with no recorded department cannot select between two positions.
            if charts_by_person[person] == 1:
                ids.update(assignments.get((person, ""), ()))
        row["locations"] = [sites[ident] for ident in sorted(ids)]
    chart["locations"] = list(sites.values())
    chart["location_date"] = today
