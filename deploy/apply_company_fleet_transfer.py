"""Register company Fleet measurements and their posting grants for project transfer."""


def once(source, anchor, replacement):
    if source.count(anchor) != 1:
        raise ValueError(f"Unexpected project transfer source near {anchor!r}")
    return source.replace(anchor, replacement, 1)


def project_modules(source):
    source = once(source, "\nMODULES = {", """\nFLEET_READING_TABLES = (
    'fleet_tank_readings', 'fleet_consumption', 'fleet_position_reports',
    'fleet_consumption_grants',
)

MODULES = {""")
    source = once(source, "'Site custody, manifests, original shipping files, dispatch/receipt and return history', ('fleet_manifests','fleet_custody','fleet_files')",
                  "'Custody, manifests, shipping files, tank readings, daily balances, reported positions and vessel posting grants', "
                  "('fleet_manifests','fleet_custody','fleet_files', *FLEET_READING_TABLES)")
    source = once(source, "'fleet_custody','fleet_manifests','fleet_audit','fleet_files')",
                  "'fleet_custody','fleet_manifests','fleet_audit','fleet_files', *FLEET_READING_TABLES)")
    source = once(source, "        if 'handovers' not in chosen and 'ops_department_audit' in names:", """        if 'fleet' not in chosen and names.intersection(FLEET_READING_TABLES):
            # Fleet access changes also copy the free-text logistics reason into
            # account history. Retain the account event and mode in this detached
            # copy. Its duplicate Fleet detail belongs with the omitted workspace.
            if 'user_audit' in names:
                c.execute("UPDATE user_audit SET detail=json_remove(detail, '$.reason') "
                          "WHERE action='site_access_changed' AND json_type(detail, '$.reason') IS NOT NULL")
            if 'logs' in chosen and 'fleet_log_audit' in names:
                c.execute("UPDATE fleet_log_audit SET reason='' WHERE action='vessel_log_grant_removed'")
        if 'handovers' not in chosen and 'ops_department_audit' in names:""")
    source = once(source, "It retains ALL project users, password hashes, memberships and permissions.",
                  "It retains project users, password hashes, memberships, site identity and ordinary site access. "
                  "Fleet selection, including automatic dependencies, includes all vessels' tank readings, daily balances, "
                  "reported positions, consumption posting grants and Fleet access reasons. Omitting Fleet excludes these records.")
    source = once(source, "Mantém TODAS as contas da empresa, hashes de senhas, associações e permissões.",
                  "Mantém as contas da empresa, hashes de senhas, associações, identificação dos locais e acessos básicos a eles. "
                  "Ao incluir Frota, diretamente ou por dependência, o pacote inclui leituras de tanques, balanços diários, "
                  "posições informadas, permissões para lançar consumo e justificativas de acesso de todas as embarcações. "
                  "Ao omitir Frota, esses registros ficam de fora.")
    return source


def export_policy(source):
    """Recheck both the current company's Fleet data and the exact downloadable copy."""
    source = once(source, "def has_professional_contacts(c: sqlite3.Connection) -> bool:", """def has_fleet_readings(c: sqlite3.Connection) -> bool:
    from .project_modules import FLEET_READING_TABLES
    tables = {row[0] for row in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    return any(table in tables and c.execute(f'SELECT 1 FROM {table} LIMIT 1').fetchone()
               for table in FLEET_READING_TABLES)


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
    return once(source, "    'A database containing IT requests",
                "    'Vessel positions, tank readings, consumption and posting grants require a project administrator for a full copy. '\n"
                "    'A database containing IT requests")


def localize(source):
    return once(source, "\nMESSAGES_PT_BR = {", """\nMESSAGES_PT_BR = {
    "Full backups containing vessel positions, readings, consumption or posting grants require a project administrator.": "Somente um administrador do projeto pode baixar o backup completo que contém posições de embarcações, medições, consumo ou permissões de lançamento.",""")


def browser_catalogue(source):
    source = once(source, "timesheets, expenses and receipts, including retained history. Private IT requests",
                  "timesheets, expenses, receipts and reporting positions, including retained history. Private IT requests")
    source = once(source, "despesas, comprovantes e históricos. Os chamados privados de TI",
                  "despesas, comprovantes, cargos do organograma e históricos. Os chamados privados de TI")
    source = once(source, "A database containing IT requests is restricted",
                  "Vessel positions, tank readings, consumption and posting grants require a project administrator for a full copy. "
                  "A database containing IT requests is restricted")
    return once(source, "Um banco com dados de RH, chamados de TI ou contatos profissionais",
                "Um banco com posições de embarcações, medições de tanques, consumo, permissões de lançamento, "
                "dados de RH, chamados de TI ou contatos profissionais")


def keep_newlines(transform):
    def run(source):
        newline = "\r\n" if "\r\n" in source else "\n"
        return transform(source.replace("\r\n", "\n")).replace("\n", newline)
    return run


def transforms():
    return {
        "app/project_modules.py": keep_newlines(project_modules),
        "app/export_policy.py": keep_newlines(export_policy),
        "app/localization.py": keep_newlines(localize),
        "app/static/locale_pt_br.js": keep_newlines(browser_catalogue),
    }
