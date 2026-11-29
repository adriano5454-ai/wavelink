"""Exercise real Company archive export, filtering and new-project import using invented data."""
import json
import secrets
import sqlite3
from contextlib import closing
import uuid

import pytest

from app import fleet_access, fleet_consumption_access, fleet_positions, hub_manager
from app.export_policy import require_backup
from app.hub_manager import HubManager
from app.localization import translate_message
from app.project_modules import export_workspaces, import_workspaces, preview_import
from app.project_transfer import inspect_project
from app.store import Problem
from app.template_schema import DEFAULT_ID
from app.vessel_logs import KEYS


DATA_TABLES = (
    "fleet_tank_readings", "fleet_consumption", "fleet_position_reports", "fleet_consumption_grants",
)
TANK = "fictional-tank-private-marker"
POSITION = "fictional-position-private-marker"
GRANT_REASON = "fictional-posting-scope-private-marker"
LOG_REASON = "fictional-independent-log-permission"


def run(manager, actor, action, **payload):
    return manager.store.fleet.run(action, payload, actor, str(uuid.uuid4()))


def rows(connection):
    return {
        table: [tuple(row) for row in connection.execute(f"SELECT * FROM {table} ORDER BY rowid")]
        for table in DATA_TABLES
    }


@pytest.fixture
def manager_and_credentials(tmp_path, monkeypatch):
    # HubManager opens its bundled checklist on construction, including during import.
    # Supply a fictional checklist for every open made in this test.
    fixture = tmp_path / "fictional-app" / "templates" / "sabertooth_rev1.json"
    fixture.parent.mkdir(parents=True)
    fixture.write_text(json.dumps({
        "id": DEFAULT_ID, "revision": "1", "version": "1.0", "system": "Training",
        "title": "Fictional checklist", "source": "Synthetic fixture", "tools": [],
        "defaults": {"company": "", "vessel": "", "client": "", "vehicle": ""},
        "sections": [{"id": "readiness", "number": "1", "title": "Readiness", "short": "Ready",
                      "items": [{"id": "verify", "number": "1.1", "text": "Review fictional fixture",
                                 "phases": ["pre", "post"], "fields": [], "group": "Training"}]}],
    }), encoding="utf-8")
    monkeypatch.setattr(hub_manager, "BASE", fixture.parent.parent)
    monkeypatch.setenv("WAVELINK_DEPLOYMENT_MODE", "COMPANY")
    manager = HubManager(tmp_path / "fictional-source")
    password = secrets.token_urlsafe(24)
    manager.accounts.create("fixture.admin", "Fictional administrator", password, "admin")
    token, admin = manager.accounts.login("fixture.admin", password, "fixture-admin-device")
    member = manager.accounts.create("fixture.member", "Fictional viewer", password, "supervisor", admin)
    return manager, token, admin, member["id"], password


def seed(manager, admin, member_id, password):
    grant_site = run(manager, admin, "save_site", name="Fictional vessel A", kind="vessel")
    other = run(manager, admin, "save_site", name="Fictional vessel B", kind="vessel")
    granted = {"site_id": grant_site["id"], "role": "viewer", "consumption": True}
    revoked = {"site_id": other["id"], "role": "viewer", "consumption": False}
    run(manager, admin, "set_access", user_id=member_id, version=0, mode="vessel_only",
        grants=[granted, revoked], confirmed=True, reason="Fictional initial scope")
    manager.store.vessel_logs.save_permissions(admin, member_id, other["id"],
                                              {key: key == "logs.view" for key in KEYS}, 0, LOG_REASON)
    run(manager, admin, "set_access", user_id=member_id, version=1, mode="vessel_only",
        grants=[granted], confirmed=True, reason=GRANT_REASON)
    _, member = manager.accounts.login("fixture.member", password, "fixture-source-member")
    for site in (grant_site, other):
        for revision in range(2):
            run(manager, admin, "report_position", id=site["id"], version=site["version"], revision=revision,
                lat=revision, lon=2.5, observed=f"2025-06-0{revision + 1}T10:00Z", source=POSITION)
    run(manager, admin, "record_tank_reading", site_id=grant_site["id"], version=grant_site["version"],
        tank=TANK, contents="fresh_water", quantity=0, unit="m3", method="gauge", observed="2025-06-02T10:00Z")
    run(manager, member, "record_consumption", **balance(grant_site, "2025-06-02"))
    return grant_site, other


def balance(site, day):
    return dict(site_id=site["id"], version=site["version"], day=day, contents="diesel", unit="L",
                opening=12, closing=15, received=3, produced=0, transfer_in=0, transfer_out=0, other_out=0)


@pytest.mark.parametrize("export_mode,import_mode,fleet_included", [
    ("fleet", None, True), ("inventory", None, True), ("logs", None, False),
    ("complete", None, True), ("complete", "logs", False),
])
def test_fleet_transfer_boundaries(manager_and_credentials, tmp_path, export_mode, import_mode, fleet_included):
    source, admin_token, admin, member_id, password = manager_and_credentials
    granted, other = seed(source, admin, member_id, password)
    with source.store.connection() as c:
        original = rows(c)
        log_query = "SELECT reason FROM fleet_log_audit WHERE action='vessel_log_grant_removed'"
        assert [r[0] for r in c.execute(log_query)] == [GRANT_REASON]
    package = tmp_path / "invented.ajproject"
    export_workspaces(source, admin_token, package,
                      [export_mode] if export_mode != "complete" else None, complete=export_mode == "complete")
    preview = preview_import(package)
    assert preview["summary"]["known_tables"]
    contains_fleet = export_mode != "logs"
    assert ("fleet" in preview["manifest"]["selected_modules"]) == contains_fleet
    counts = next(m["counts"] for m in preview["summary"]["modules"] if m["key"] == "fleet")
    for table in DATA_TABLES:
        assert counts[table] == (len(original[table]) if contains_fleet else 0)
    if not contains_fleet:
        _, files = inspect_project(package)
        for marker in (TANK, POSITION, GRANT_REASON, *[r[0] for r in original["fleet_consumption"]]):
            assert marker.encode() not in files["database.sqlite3"]
        assert LOG_REASON.encode() in files["database.sqlite3"]

    target = tmp_path / "new-fictional-company"
    import_workspaces(package, target, "Fictional restore", complete=import_mode is None,
                      requested=[import_mode] if import_mode else None, expected_hash=preview["file_hash"])
    restored = HubManager(target)
    assert restored.config["hub_id"] != source.config["hub_id"]
    with restored.store.connection() as c:
        assert c.execute("SELECT count(*) FROM sessions").fetchone()[0] == 0
        assert c.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        assert not c.execute("PRAGMA foreign_key_check").fetchall()
        assert rows(c) == (original if fleet_included else {table: [] for table in DATA_TABLES})
        # The four additive tables use logical site and reporter/account references.
        for table in DATA_TABLES:
            person = "user_id" if table == "fleet_consumption_grants" else "reporter"
            assert not c.execute(f"SELECT 1 FROM {table} r LEFT JOIN fleet_sites s ON s.id=r.site_id "
                                 f"LEFT JOIN users u ON u.id=r.{person} WHERE s.id IS NULL OR u.id IS NULL").fetchall()
        event = c.execute("SELECT detail FROM user_audit WHERE action='site_access_changed' AND target_id=? "
                          "ORDER BY seq DESC LIMIT 1", (member_id,)).fetchone()
        detail = json.loads(event[0])
        assert detail["mode"] == "vessel_only" and detail.get("reason") == (GRANT_REASON if fleet_included else None)
        if not fleet_included:
            assert [r[0] for r in c.execute(log_query)] == [""]
            assert c.execute("SELECT 1 FROM fleet_log_audit WHERE reason=?", (LOG_REASON,)).fetchone()
            assert c.execute("SELECT count(*) FROM fleet_audit").fetchone()[0] == 0
        if fleet_included:
            assert c.execute("SELECT used,received FROM fleet_consumption").fetchone()[:] == (0, 3)
    _, reviewer = restored.accounts.login("fixture.member", password, "fixture-restored-member")
    assert reviewer["user_id"] == member_id
    with restored.store.connection() as c:
        assert fleet_access.allowed(c, reviewer, granted["id"])
        assert not fleet_access.allowed(c, reviewer, other["id"])
        assert fleet_consumption_access.allowed(c, reviewer, granted["id"]) == fleet_included
    mapped = fleet_positions.read(restored.store.fleet, reviewer)["sites"]
    assert [v["id"] for v in mapped] == [granted["id"]]
    assert (mapped[0]["position"] or {}).get("revision") == (2 if fleet_included else None)
    if fleet_included:
        assert run(restored, reviewer, "record_consumption", **balance(granted, "2025-06-03"))["used"] == 0
    else:
        with pytest.raises(Problem) as denied:
            run(restored, reviewer, "record_consumption", **balance(granted, "2025-06-03"))
        assert denied.value.code == 403
        # Saving ordinary site access on the imported account must not reissue the omitted grant.
        _, restored_admin = restored.accounts.login("fixture.admin", password, "fixture-restore-admin")
        run(restored, restored_admin, "set_access", user_id=member_id, version=2, mode="vessel_only",
            grants=[{"site_id": granted["id"], "role": "viewer"}], confirmed=True, reason="Fictional ordinary site access")
        _, reviewer = restored.accounts.login("fixture.member", password, "fixture-renewed-member")
        with restored.store.connection() as c:
            assert fleet_access.allowed(c, reviewer, granted["id"])
            assert not fleet_consumption_access.allowed(c, reviewer, granted["id"])
    with source.store.connection() as c:
        assert rows(c) == original
        assert [r[0] for r in c.execute(log_query)] == [GRANT_REASON]


def test_unfiltered_recovery_download_checks_each_live_and_saved_fleet_table(manager_and_credentials, tmp_path):
    manager, _, admin, member_id, password = manager_and_credentials
    manager.accounts.create("fixture.recovery", "Fictional recovery operator", password, "supervisor", admin)
    _, recovery = manager.accounts.login("fixture.recovery", password, "fixture-backup-device")
    # Isolate the existing non-admin full-backup control from unrelated HR activation data.
    with manager.store.connection(True) as c:
        c.execute("DELETE FROM hr_meta WHERE key='expiry_reminders_started_on'")
    assert require_backup(manager.store, recovery)["kind"] == "full_database_backup"
    seed(manager, admin, member_id, password)
    saved = tmp_path / "fictional-entire-snapshot.sqlite3"
    manager.store.backup(saved)
    with manager.store.connection() as c:
        original = rows(c)
    with manager.store.connection(True) as c:
        for table in DATA_TABLES:
            c.execute(f"DELETE FROM {table}")
    assert require_backup(manager.store, recovery)["kind"] == "full_database_backup"

    for table in DATA_TABLES:
        # Ordinary full-archive policy checks: one live table at a time, then only in an archive.
        with manager.store.connection(True) as c:
            fields = ",".join("?" for _ in original[table][0])
            c.executemany(f"INSERT INTO {table} VALUES({fields})", original[table])
        with pytest.raises(Problem) as current:
            require_backup(manager.store, recovery)
        assert current.value.code == 403 and "vessel positions" in str(current.value)
        assert translate_message(str(current.value), "pt-BR").startswith("Somente um administrador")
        assert translate_message(str(current.value), "en") == str(current.value)
        assert require_backup(manager.store, admin)["kind"] == "full_database_backup"
        with manager.store.connection(True) as c:
            c.execute(f"DELETE FROM {table}")
        isolated = tmp_path / (table + ".sqlite3")
        with closing(sqlite3.connect(saved)) as all_data, closing(sqlite3.connect(isolated)) as archive:
            all_data.backup(archive)
            for excluded in DATA_TABLES:
                if excluded != table:
                    archive.execute(f"DELETE FROM {excluded}")
            archive.commit()
        with pytest.raises(Problem) as from_snapshot:
            require_backup(manager.store, recovery, snapshot=isolated)
        assert from_snapshot.value.code == 403 and str(from_snapshot.value) == str(current.value)
        assert require_backup(manager.store, admin, snapshot=isolated)["kind"] == "full_database_backup"
    assert require_backup(manager.store, recovery)["kind"] == "full_database_backup"


def test_archive_without_additive_fleet_schema(manager_and_credentials, tmp_path, monkeypatch):
    _, _, _, _, password = manager_and_credentials
    # The non-Company entry point retains the legacy schema lacking all four additive tables.
    monkeypatch.delenv("WAVELINK_DEPLOYMENT_MODE")
    legacy = HubManager(tmp_path / "fictional-legacy-schema")
    legacy.accounts.create("fixture.legacy", "Fictional legacy administrator", password, "admin")
    token, actor = legacy.accounts.login("fixture.legacy", password, "fictional-legacy-device")
    site = run(legacy, actor, "save_site", name="Fictional historical vessel", kind="vessel")
    with legacy.store.connection() as c:
        tables = {row[0] for row in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        assert not tables.intersection(DATA_TABLES)
    package = tmp_path / "fictional-pre-fleet.ajproject"
    export_workspaces(legacy, token, package, ["fleet"])
    preview = preview_import(package)
    assert preview["summary"]["known_tables"]
    counts = next(module["counts"] for module in preview["summary"]["modules"] if module["key"] == "fleet")
    assert all(counts[table] == 0 for table in DATA_TABLES)
    monkeypatch.setenv("WAVELINK_DEPLOYMENT_MODE", "COMPANY")
    target = tmp_path / "upgraded-fictional-copy"
    import_workspaces(package, target, "Fictional upgrade", expected_hash=preview["file_hash"])
    upgraded = HubManager(target)
    _, administrator = upgraded.accounts.login("fixture.legacy", password, "fictional-upgrade-device")
    assert administrator["user_id"] == actor["user_id"]
    with upgraded.store.connection() as c:
        assert not any(rows(c).values())
        assert c.execute("SELECT 1 FROM fleet_sites WHERE id=?", (site["id"],)).fetchone()
        assert not c.execute("PRAGMA foreign_key_check").fetchall()
