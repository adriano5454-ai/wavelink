"""Fictional assignment coverage through the normal roster API and exact date-boundary checks."""
import base64
from urllib.parse import urlencode

import pytest

from app.roster_window import evaluate_requirement
from tests.test_hr_ui117 import company_context, document, png, shift, op


JOIN = "2026-12-07"
RETURN = "2026-12-13"
ROTATION = {"start_on": JOIN, "end_on": RETURN}


def evidence(ident, issued=JOIN, expires=RETURN, mode="dated", verified=True):
    return dict(id=ident, issued_on=issued, expires_on=expires, expiry_mode=mode,
                verified=verified, updated_at="2026-11-30T00:00:00Z")


@pytest.mark.parametrize("row,state", [
    (evidence("equal"), "covered"),
    (evidence("no-expiry", expires="", mode="no_expiry"), "covered"),
    (evidence("unknown", expires="", mode="unknown"), "unknown_validity"),
    (evidence("no-issue", issued=""), "unknown_validity"),
    (evidence("no-attested-evidence", verified=False), "needs_verification"),
    (evidence("unverified-undated", issued="", expires="", mode="unknown", verified=False), "needs_verification"),
    (evidence("old", issued="2026-10-01", expires="2026-12-06"), "expired_before_joining"),
    (evidence("expires-joining", issued="2026-10-01", expires=JOIN), "expires_during_assignment"),
    (evidence("before-return", expires="2026-12-12"), "expires_during_assignment"),
    (evidence("new-too-late", issued="2026-12-08"), "starts_after_joining"),
    (evidence("open-too-late", issued="2026-12-08", expires="", mode="no_expiry"), "starts_after_joining"),
])
def test_full_saved_rotation(row, state):
    actual = evaluate_requirement(ROTATION, "cbsp", [row])
    assert actual["state"] == state
    assert actual["evidence_id"] == row["id"]
    assert evaluate_requirement(ROTATION, "cbsp", []) == {"requirement": "cbsp", "state": "missing"}


def test_choose_verified_covering_record_across_all_originals():
    old = evidence("old-verified", issued="2026-10-01", expires="2026-12-10")
    renewal = evidence("new-verified")
    pending = evidence("other-pending", expires="2028-01-01", verified=False)
    for candidates in ([old, renewal, pending], [pending, renewal, old]):
        assert evaluate_requirement(ROTATION, "cbsp", candidates)["evidence_id"] == "new-verified"
    check = evaluate_requirement(ROTATION, "cbsp", [old, pending])
    assert (check["state"], check["evidence_id"]) == ("expires_during_assignment", "old-verified")


def test_owner_manager_restricted_and_renewal_routes(tmp_path):
    with company_context(tmp_path) as h:
        h.add_user("planner", "Fictional schedule reviewer")
        h.grant("planner", {"hr.view_own", "hr.shifts_manage"})
        crew = h.uid("alice")

        def site(name):
            res = h.client.post("/api/fleet/action", headers=h.headers("admin"),
                                json={"action": "save_site", "op_id": op(),
                                      "payload": {"name": name, "kind": "vessel", "active": True}})
            assert res.status_code == 200
            return res.json()["id"]

        sid = site("Fictional Meridian")
        other_site = site("Fictional Second")
        rotation = h.action("save_shift", shift(crew, **ROTATION, title="Fictional rotation",
                            location="Fictional Meridian", work_site_id=sid, required_documents=["cbsp"]), key="hr")

        def workspace(role, vessel=None):
            # A board query for only part of the week must still use the whole saved assignment.
            params = {"start_on": JOIN, "end_on": "2026-12-08"}
            if vessel:
                params["vessel_id"] = vessel
            return h.get("workspace?" + urlencode(params), key=role)

        def checks(board):
            return next(s["document_checks"] for p in board["roster"] for s in p["assignments"]
                        if s["id"] == rotation["id"])

        def warnings(board):
            return [w for w in board["warnings"] if w["id"] == rotation["id"] and "requirement_state" in w]

        def make_doc(owner, kind, title, expiry, verified=True):
            row = h.action("save_document", document(h.uid(owner), type=kind, title=title,
                           issued_on="2026-10-01", expires_on=expiry, reminder_days=1), key=owner)
            row = h.action("add_attachment", {"kind":"documents", "id":row["id"], "version":row["version"],
                           "filename":"fictional.png", "data":base64.b64encode(png()).decode()}, key=owner)
            return verify(row) if verified else row

        def verify(row):
            return h.action("verify_document", {"id":row["id"], "version":row["version"],
                            "decision":"verify", "comment":"Fictional verification."}, key="docs")

        def check_views(expected, record=None):
            for role in ("alice", "hr"):
                all_view, scoped = workspace(role), workspace(role, sid)
                assert checks(all_view) == checks(scoped)
                check, = checks(scoped)
                assert (check["state"], check.get("evidence_id")) == (expected, record and record["id"])
                assert warnings(all_view) == warnings(scoped)
                if expected == "covered":
                    assert warnings(scoped) == []
                else:
                    finding, = warnings(scoped)
                    assert finding["requirement_state"] == expected
                    assert finding["kind"] == "shifts" and finding["id"] == rotation["id"]
                if record:
                    assert h.get("documents/" + check["evidence_id"], key=role)["id"] == record["id"]

        def restricted():
            board = workspace("planner", sid)
            assert checks(board) == [{"state":"restricted"}]
            finding, = warnings(board)
            assert finding["code"] == "document_review_restricted" and finding["other_id"] == ""
            assert not {"evidence_id","issued_on","expires_on","requirement"}.intersection(finding)
            return finding

        hidden = make_doc("bob", "cbsp", "Different fictional employee", RETURN)
        unrelated = make_doc("alice", "training", "Different fictional type", RETURN)
        check_views("missing")
        initial_handoff = restricted()
        original = make_doc("alice", "cbsp", "Fictional original", "2026-12-10")
        check_views("expires_during_assignment", original)
        pending = make_doc("alice", "cbsp", "Fictional renewal", RETURN, verified=False)
        check_views("expires_during_assignment", original)
        renewal = verify(pending)
        check_views("covered", renewal)
        assert restricted() == initial_handoff
        filtered = workspace("hr", sid)
        assert hidden["id"] not in str(filtered) and unrelated["id"] not in str(filtered)
        assert all(r["id"] not in (original["id"], renewal["id"]) for r in filtered["records"])
        assert rotation["id"] not in str(workspace("hr", other_site))
        assert rotation["id"] not in str(workspace("review", sid))
        assert rotation["id"] not in str(workspace("docs", sid))
        for role in ("planner", "bob", "review"):
            board = workspace(role, sid)
            assert original["id"] not in str(board) and renewal["id"] not in str(board)
            h.get("documents/"+renewal["id"], key=role, code=404)
        assert h.get("documents/"+original["id"], key="alice")["expires_on"] == "2026-12-10"
        archived = h.action("archive_document", {"id":renewal["id"], "version":renewal["version"], "archived":True}, key="docs")
        check_views("expires_during_assignment", original)
        assert h.get("documents/"+archived["id"], key="hr")["archived"]
