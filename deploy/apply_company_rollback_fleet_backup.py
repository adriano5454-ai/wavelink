"""Restrict full backup of retained Fleet rows in the private 540 rollback interface."""
from pathlib import Path
import runpy
import sys

BASE = Path(__file__).resolve().parent
PARENT = '3217f919702dda57e814676834cd417ead6be7dc6a7e38a6752c53d66e3085aa'


def once(source, anchor, replacement):
    if source.count(anchor) != 1:
        raise ValueError(f"Unexpected project transfer source near {anchor!r}")
    return source.replace(anchor, replacement, 1)


def export_policy(source):
    """Recheck both the current company's Fleet data and the exact downloadable copy."""
    source = once(source, "def has_professional_contacts(c: sqlite3.Connection) -> bool:", """def has_fleet_readings(c: sqlite3.Connection) -> bool:
    # The rollback binary deliberately has no new module registry or tables.
    fleet_tables = ('fleet_tank_readings', 'fleet_consumption', 'fleet_position_reports', 'fleet_consumption_grants')
    tables = {row[0] for row in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    return any(table in tables and c.execute(f'SELECT 1 FROM {table} LIMIT 1').fetchone()
               for table in fleet_tables)


def has_professional_contacts(c: sqlite3.Connection) -> bool:""")
    source = once(source, "snapshot_has_contacts: bool = False) -> dict:",
                  "snapshot_has_contacts: bool = False, snapshot_has_fleet: bool = False) -> dict:")
    source = once(source, "    if role != 'admin' and (snapshot_has_contacts", """    if role != 'admin' and (snapshot_has_fleet or has_fleet_readings(c)):
        return dict(allowed=False, reason='Full backups containing vessel positions, readings, consumption or posting grants require a project administrator.')
    if role != 'admin' and (snapshot_has_contacts""")
    source = once(source, "    snapshot_contacts = False", "    snapshot_contacts = False\n    snapshot_fleet = False")
    source = once(source, "            snapshot_contacts = has_professional_contacts(saved)",
                  "            snapshot_contacts = has_professional_contacts(saved)\n            snapshot_fleet = has_fleet_readings(saved)")
    source = once(source, "snapshot_has_contacts=snapshot_contacts)",
                  "snapshot_has_contacts=snapshot_contacts, snapshot_has_fleet=snapshot_fleet)")
    return source


def localize(source):
    return once(source, "\nMESSAGES_PT_BR = {", """\nMESSAGES_PT_BR = {
    "Full backups containing vessel positions, readings, consumption or posting grants require a project administrator.": "Somente um administrador do projeto pode baixar o backup completo que contém posições de embarcações, medições, consumo ou permissões de lançamento.",""")


def keep_newlines(transform):
    def run(source):
        newline = "\r\n" if "\r\n" in source else "\n"
        return transform(source.replace("\r\n", "\n")).replace("\n", newline)
    return run


def transforms():
    return {"app/export_policy.py": keep_newlines(export_policy),
            "app/localization.py": keep_newlines(localize)}


if __name__ == "__main__":
    runpy.run_path(str(BASE / "apply_editor_exit.py"))["apply"](
        Path(sys.argv[1]), parent=PARENT, overlays=(Path(__file__).name,), cache=None,
        suffix="rollback-fleet-backup", scope=__doc__)
