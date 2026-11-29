"""Local COMPANY recovery fixtures; use a fresh in-process release-69 TestClient."""
import base64
import copy
from hashlib import sha256
from types import SimpleNamespace
import uuid

from fastapi.testclient import TestClient


def pdf(line):
    """Deterministic one-page, readable PDF from synthetic text alone."""
    stream = b"BT /F1 11 Tf 26 120 Td (" + line.encode("ascii") + b") Tj ET"
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 500 200] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        b"<< /Length " + str(len(stream)).encode() + b" >>\nstream\n" + stream + b"\nendstream",
    ]
    output = bytearray(b"%PDF-1.4\n")
    offsets = []
    for index, value in enumerate(objects, 1):
        offsets.append(len(output))
        output.extend(f"{index} 0 obj\n".encode() + value + b"\nendobj\n")
    start = len(output)
    output.extend(b"xref\n0 6\n0000000000 65535 f \n")
    for offset in offsets:
        output.extend(f"{offset:010d} 00000 n \n".encode())
    output.extend(f"trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n{start}\n%%EOF\n".encode())
    return bytes(output)


def byte_info(content):
    return {"size": len(content), "sha256": sha256(content).hexdigest()}


def good(response, operation):
    assert response.status_code == 200, (operation, response.status_code, response.text[:200])
    return response.json()


def seed(h, identities):
    from tests.ui61_originals.support import add
    from tests.browser_templates.test_templates import ready, replace_native_draft, publish

    assert isinstance(h.client, TestClient), "Only in-process COMPANY fixture is supported"
    actor = identities["facilitator"]
    original_title = "Fictional sensor register"
    first, second, cert_file = (
        pdf("Fictional register - bench unit Alpha, baseline test."),
        pdf("Fictional register - bench unit Alpha, added recovery check."),
        pdf("Fictional calibration workshop - training-only attendance record."),
    )
    assert len({sha256(blob).digest() for blob in (first, second, cert_file)}) == 3
    common = dict(title=original_title, code="REC-069-REF", notes="Synthetic recovery exercise.")
    # The upload test helper sets the request content type on its headers dict.
    # Give each upload its own copy; other API operations use JSON.
    uploads = SimpleNamespace(client=h.client, headers=lambda _=None: dict(h.headers()))

    def upload_original(raw, revision, parent=None):
        filename = f"fictional-sensor-register-{revision}.pdf"
        output, _, _ = add(uploads, raw=raw, filename=filename, revision=revision,
                           parent_document_id=parent, **common)
        row = output["document"]
        assert row["sha256"] == byte_info(raw)["sha256"] and row["size"] == len(raw)
        return row

    old = upload_original(first, "v1")
    definition = ready(h)
    contents = copy.deepcopy(definition["template"])
    contents["title"] = "Fictional sensor receipt verification"
    contents["source_documents"] = [old]
    definition = publish(h, replace_native_draft(h, definition, contents))
    meta = dict(company="Fictional recovery workspace", project="Fictional sensor checks",
                vessel="Fictional training base", vehicle="Bench Alpha", client="Fictional test team",
                dive_number="REC-069-OPS", date="2026-11-25", time="09:15", time_basis="UTC",
                technicians="", supervisor="", include_winch=False, notes="Disposable test record.")
    op = good(h.client.post("/api/records", headers=h.headers(), json={
        "id": str(uuid.uuid4()), "meta": meta, "template_id": definition["id"],
        "template_revision": definition["template"]["revision"], "live_mode": True,
    }), "create fictional checklist")
    new = upload_original(second, "v2", old["id"])
    assert old["id"] != new["id"] and new["family_id"] == old["family_id"]

    def hr(action, payload):
        return good(h.client.post("/api/hr/action", headers=h.headers(), json={
            "op_id": str(uuid.uuid4()), "action": action, "payload": payload,
        }), action)

    document = hr("save_document", dict(id="", version=0, user_id=actor["id"],
        type="training", title="Fictional calibration workshop", reference="REC-069-HR",
        issuer="Fictional training desk", issued_on="2026-10-01", expiry_mode="dated",
        expires_on="2028-10-01", reminder_days=30, notes="Synthetic recovery exercise."))
    document = hr("add_attachment", dict(kind="documents", id=document["id"],
        version=document["version"], filename="fictional-workshop-certificate.pdf",
        data=base64.b64encode(cert_file).decode()))
    attachment, = document["attachments"]
    revisions = [{k: row[k] for k in ("id", "revision", "filename", "sha256", "size")}
                 for row in (old, new)]
    expected = {
        "originals": {"code": common["code"], "title": original_title,
                      "family_id": old["family_id"], "revisions": revisions},
        "checklist": {"id": op["id"], "reference": meta["dive_number"],
                      "title": contents["title"], "template_id": definition["id"],
                      "template_revision": definition["template"]["revision"], "original_id": old["id"]},
        "hr": {"id": document["id"], "title": document["title"], "reference": document["reference"],
               "user_id": actor["id"], "user_name": actor["name"], "type": "training",
               "version": document["version"], "attachment": {
                   "id": attachment["id"], "filename": attachment["filename"], **byte_info(cert_file)}},
    }
    expected["observed"] = verify(h, identities, expected)
    return expected


def verify(h, identities, expected):
    """Read original bytes, operational snapshot, HR link, and observed role boundaries."""
    assert isinstance(h.client, TestClient)
    originals, checklist, hr = (expected[k] for k in ("originals", "checklist", "hr"))
    revisions = originals["revisions"]
    original_file = lambda r: "/api/original-documents/" + r["id"] + "/file"
    hr_url = "/api/hr/documents/" + hr["id"]
    file_url = hr_url + "/files/" + hr["attachment"]["id"]
    evidence = {}
    for r in revisions:
        response = h.client.get(original_file(r), headers=h.headers())
        assert response.status_code == 200 and response.content.startswith(b"%PDF-1.4")
        evidence[r["revision"]] = byte_info(response.content)
        assert all(evidence[r["revision"]][k] == r[k] for k in ("size", "sha256"))
    library = good(h.client.get("/api/original-documents/library", headers=h.headers()), "read library")
    matching = {r["id"] for r in library["documents"] if r["family_id"] == originals["family_id"]}
    assert matching == {r["id"] for r in revisions}
    record = good(h.client.get("/api/records/" + checklist["id"], headers=h.headers()), "read checklist")
    assert record["meta"]["dive_number"] == checklist["reference"] and record["template"]["title"] == checklist["title"]
    source, = record["template"]["source_documents"]
    assert source["id"] == checklist["original_id"] == revisions[0]["id"]
    assert source["sha256"] == revisions[0]["sha256"] and source["family_id"] == originals["family_id"]
    entry = good(h.client.get(hr_url, headers=h.headers()), "read certificate")
    assert all(entry[k] == hr[k] for k in ("id", "title", "reference", "user_id", "type", "version"))
    attached, = entry["attachments"]
    assert attached["id"] == hr["attachment"]["id"] and attached["filename"] == hr["attachment"]["filename"]
    response = h.client.get(file_url, headers=h.headers())
    assert response.status_code == 200 and response.content.startswith(b"%PDF-1.4")
    evidence["hr"] = byte_info(response.content)
    assert all(evidence["hr"][k] == hr["attachment"][k] for k in ("size", "sha256"))

    role_reads = {}
    for name, identity in identities.items():
        paths = {"original_v1": original_file(revisions[0]), "original_v2": original_file(revisions[1]),
                 "checklist": "/api/records/" + checklist["id"], "hr_document": hr_url, "hr_attachment": file_url}
        states = {key: h.client.get(path, headers=identity["headers"]).status_code for key, path in paths.items()}
        assert all(s in (200, 403, 404) for s in states.values()), (name, states)
        role_reads[name] = states
    assert all(s == 200 for s in role_reads["admin"].values())
    assert all(role_reads["viewer"][k] in (403, 404) for k in ("hr_document", "hr_attachment"))
    result = {"bytes": evidence, "pinned_revision": revisions[0]["revision"], "role_status": role_reads}
    if "observed" in expected:
        assert result == expected["observed"], "Restored content, pinned revision or access differs from initial state"
    return result
