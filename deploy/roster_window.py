"""Read-only assignment window checks against accessible, canonical HR documents."""
import json
from collections import defaultdict

from .localization import company_locale


# A current finding selects one source. A pending renewal cannot displace an
# already verified certificate that still covers the whole assignment.
PRIORITY = {
    "covered": 0,
    "expires_during_assignment": 1,
    "needs_verification": 2,
    "unknown_validity": 3,
    "starts_after_joining": 4,
    "expired_before_joining": 5,
}

LABELS = {
    "passport": ("Passport", "Passaporte"),
    "seaman_book": ("Seaman's book", "Caderneta de inscrição e registro (CIR)"),
    "medical": ("Occupational health document", "Documento de saúde ocupacional"),
    "training": ("Training certificate", "Certificado de capacitação"),
    "visa": ("Visa / work permit", "Visto / autorização de trabalho"),
    "cbsp": ("CBSP", "CBSP"),
    "huet": ("HUET", "HUET"),
    "other": ("Other document", "Outro documento"),
}

MESSAGES = {
    "missing": ("No active record for this requirement. Contact HR.",
                "Nenhum registro ativo para este requisito. Consulte o RH."),
    "needs_verification": ("Evidence needs an attachment or independent verification. Contact HR.",
                           "A evidência precisa de anexo ou conferência independente. Consulte o RH."),
    "unknown_validity": ("The recorded dates do not establish coverage for this assignment. Ask HR to verify them.",
                         "As datas registradas não comprovam a cobertura da escala. Peça ao RH para conferi-las."),
    "starts_after_joining": ("Issued after joining on {start}. Ask HR to check coverage from joining.",
                             "Emissão posterior ao embarque em {start}. Peça ao RH para conferir a cobertura desde o embarque."),
    "expired_before_joining": ("Expired on {expiry}, before joining on {start}. Ask HR for current evidence.",
                               "Venceu em {expiry}, antes do embarque em {start}. Solicite ao RH a evidência atualizada."),
    "expires_during_assignment": ("Expires on {expiry}, before the planned return on {end}. Ask HR to verify a renewal.",
                                  "Vence em {expiry}, antes do desembarque previsto em {end}. Peça ao RH para conferir a renovação."),
    "restricted": ("Ask authorised HR to check the required documents for this assignment.",
                   "Solicite ao RH autorizado a conferência dos documentos exigidos para esta escala."),
}


def scoped_documents(connection, hr, user, caps, shifts, public_demo):
    """Load evidence only for people with a visible, active shift and a readable document scope."""
    required = defaultdict(set)
    for shift in shifts:
        if (not public_demo and (shift["user_id"] == user["id"] or caps["hr.documents_manage"])
                and shift.get("assignment_type", "offshore") in ("offshore", "onshore")
                and shift["status"] not in ("completed", "cancelled") and shift.get("required_documents")):
            required[shift["user_id"]].update(shift["required_documents"])
    people = sorted(required)
    documents = defaultdict(list)
    for offset in range(0, len(people), 400):
        batch = people[offset:offset + 400]
        placeholders = ",".join("?" for _ in batch)
        for row in connection.execute(
                f"SELECT body FROM hr_records WHERE kind='documents' AND user_id IN ({placeholders})", batch):
            doc = json.loads(row[0])
            if (doc.get("archived") or doc.get("type") not in required.get(doc["user_id"], ())
                    or not hr._read_allowed(doc, user, caps)):
                continue
            documents[doc["user_id"], doc["type"]].append({
                "id": doc["id"],
                "issued_on": doc.get("issued_on") or "",
                "expires_on": doc.get("expires_on") or "",
                "expiry_mode": doc.get("expiry_mode"),
                "verified": doc.get("verification_status") == "verified" and bool(doc.get("attachments")),
                "updated_at": doc.get("updated_at") or "",
            })
    return documents


def window_state(doc, start, end):
    expiry = doc["expires_on"] if doc["expiry_mode"] == "dated" else ""
    if expiry and expiry < start:
        return "expired_before_joining"
    if doc["issued_on"] > start:
        return "starts_after_joining"
    if not doc["verified"]:
        return "needs_verification"
    if not doc["issued_on"] or not (expiry or doc["expiry_mode"] == "no_expiry"):
        return "unknown_validity"
    if expiry and expiry < end:
        return "expires_during_assignment"
    return "covered"


def evaluate_requirement(shift, requirement, candidates):
    check = {"requirement": requirement, "state": "missing"}
    if not candidates:
        return check
    # Stable ties prefer later expiry (explicit no-expiry sorts last), then newer
    # issuance/update and id. Output is independent of database insertion order.
    ranked = sorted(candidates, key=lambda d: (d["expiry_mode"] == "no_expiry", d["expires_on"],
                                              d["issued_on"], d["updated_at"], d["id"]), reverse=True)
    start, end = shift["start_on"], shift["end_on"]
    doc = min(ranked, key=lambda d: PRIORITY[window_state(d, start, end)])
    check.update(state=window_state(doc, start, end), evidence_id=doc["id"])
    if doc["issued_on"]:
        check["issued_on"] = doc["issued_on"]
    if doc["expiry_mode"] == "dated" and doc["expires_on"]:
        check["expires_on"] = doc["expires_on"]
    return check


def apply_checks(shift, documents, user, caps, public_demo, warnings):
    required = shift.get("required_documents", [])
    if not required:
        shift["document_checks"] = []
        return
    if public_demo or (shift["user_id"] != user["id"] and not caps["hr.documents_manage"]):
        checks = [{"state": "restricted"}]
    else:
        checks = [evaluate_requirement(shift, kind, documents.get((shift["user_id"], kind), ()))
                  for kind in dict.fromkeys(required)]
    shift["document_checks"] = checks
    lang = int(company_locale() == "pt-BR")
    for check in checks:
        state = check["state"]
        if state == "covered":
            continue
        code = "document_requirement"
        dates = dict(start=shift["start_on"], end=shift["end_on"], expiry=check.get("expires_on", ""))
        message = MESSAGES[state][lang].format(**dates)
        if state == "restricted":
            code = "document_review_restricted"
        else:
            message = LABELS[check["requirement"]][lang] + ": " + message
            if state == "expires_during_assignment":
                code = "expires_during_assignment"
            elif state == "needs_verification" and dates["start"] <= dates["expiry"] < dates["end"]:
                # A pending original can have a recorded expiry inside the shift.
                # Keep a single finding, with both the date and the verification caveat.
                code = "expires_during_assignment"
                message += " " + MESSAGES["expires_during_assignment"][lang].format(**dates)
        warning = dict(code=code, kind="shifts", id=shift["id"], other_id="",
                       user_id=shift["user_id"], user_name=shift["user_name"],
                       requirement_state=state, message=message)
        warning.update({k: v for k, v in check.items() if k != "state"})
        warnings.append(warning)
