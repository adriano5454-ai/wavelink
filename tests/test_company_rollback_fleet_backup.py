"""Verify code-only rollback with an activated, disposable private company and real backup downloads."""
from contextlib import closing
from io import BytesIO
import os
from pathlib import Path
import secrets
import sqlite3
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from uuid import uuid4
from zipfile import ZipFile

from fastapi.testclient import TestClient
from app.hosted_config import HostedSettings
from app.project_modules import prune_snapshot
from app.store import Problem
from deploy.company_provision import prepare_company
from deploy.company_runtime import CompanyAccess, create_company_app


# Match the four additive table shapes in the Fleet release, without importing its runtime.
SCHEMAS = (
    """CREATE TABLE IF NOT EXISTS fleet_position_reports(site_id TEXT NOT NULL, revision INTEGER NOT NULL, lat REAL NOT NULL, lon REAL NOT NULL, observed TEXT NOT NULL, source TEXT NOT NULL, reporter TEXT NOT NULL, recorded TEXT NOT NULL, PRIMARY KEY(site_id,revision))""",
    """CREATE TABLE IF NOT EXISTS fleet_tank_readings (
        id TEXT PRIMARY KEY,site_id TEXT NOT NULL,tank TEXT NOT NULL,tank_key TEXT NOT NULL,
        contents TEXT NOT NULL,quantity REAL NOT NULL,unit TEXT NOT NULL,method TEXT NOT NULL,
        observed TEXT NOT NULL,recorded TEXT NOT NULL,reporter TEXT NOT NULL)""",
    """CREATE TABLE IF NOT EXISTS fleet_consumption (
        id TEXT PRIMARY KEY, site_id TEXT NOT NULL, day TEXT NOT NULL,
        contents TEXT NOT NULL, unit TEXT NOT NULL, opening REAL NOT NULL, closing REAL NOT NULL,
        received REAL NOT NULL, produced REAL NOT NULL, transfer_in REAL NOT NULL,
        transfer_out REAL NOT NULL, other_out REAL NOT NULL, used REAL NOT NULL,
        reporter TEXT NOT NULL, recorded TEXT NOT NULL, UNIQUE(site_id,day,contents))""",
    """CREATE TABLE IF NOT EXISTS fleet_consumption_grants (
        user_id TEXT NOT NULL, site_id TEXT NOT NULL, scope_version INTEGER NOT NULL,
        PRIMARY KEY(user_id, site_id))""",
)
ROWS = {
    'fleet_position_reports': ('vessel', 1, 0, 0, '2026-11-01T00:00:00Z', 'Fictional source',
                              'fixture', '2026-11-01T00:02:00Z'),
    'fleet_tank_readings': ('reading', 'vessel', 'Fictional tank', 'fictional tank', 'fresh_water',
                           2, 'm3', 'manual', '2026-11-01T00:00:00Z', '2026-11-01T00:02:00Z', 'fixture'),
    'fleet_consumption': ('balance', 'vessel', '2026-11-01', 'diesel', 'L', 4, 3, 1, 0, 0, 0, 0, 2,
                         'fixture', '2026-11-02T00:02:00Z'),
    'fleet_consumption_grants': ('fixture', 'vessel', 1),
}


def insert_row(connection, table):
    values = ROWS[table]
    connection.execute(f"INSERT INTO {table} VALUES ({','.join('?' for _ in values)})", values)


class CompanyRollbackBackup(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        mode = patch.dict(os.environ, {'WAVELINK_DEPLOYMENT_MODE': 'COMPANY', 'COMPANY_ID': 'corcovado'})
        mode.start()
        cls.addClassCleanup(mode.stop)
        temp = TemporaryDirectory(prefix='company-backup-rollback-')
        cls.addClassCleanup(temp.cleanup)
        cls.scratch = Path(temp.name).resolve()
        company = cls.scratch / 'fictional-company'
        origin = 'https://private-backup.fixture.invalid'
        env = dict(COMPANY_ID='corcovado', COMPANY_NAME='Corcovado', PUBLIC_URL=origin,
                   INITIALISE_COMPANY='YES_FIRST_DEPLOY_ONLY', COMPANY_ADMIN_LOGIN='admin',
                   COMPANY_INITIAL_PASSWORD=secrets.token_urlsafe(26), COMPANY_SETUP_KEY=secrets.token_urlsafe(34))
        cfg = prepare_company(company, Path(os.environ['WAVELINK_TEST_SOURCE']), env)
        settings = HostedSettings.from_file(cfg['config'], environ={})
        service = create_company_app(settings, company)
        assert any(m.cls is CompanyAccess for m in service.user_middleware)
        proxy = {'Host': settings.authority, 'X-Forwarded-Proto': 'https',
                 'X-Forwarded-For': '192.0.2.14', 'Origin': origin}
        cls.client = cls.enterClassContext(TestClient(service, base_url=origin, headers=proxy,
                                                      client=('127.0.0.1', 4208)))
        pw = secrets.token_urlsafe(29)
        response = cls.client.post('/company-setup/activate', headers={'Authorization':'Bearer '+env['COMPANY_SETUP_KEY']},
                                   json=dict(request_id=str(uuid4()),login_id='admin',
                                             temporary_password=env['COMPANY_INITIAL_PASSWORD'],new_password=pw,confirm_password=pw))
        assert response.status_code == 200

        def login(name, password):
            response = cls.client.post('/api/login', json=dict(login_id=name, password=password, device_id='fixture-auth-device'))
            assert response.status_code == 200
            return {'Authorization':'Bearer '+response.json()['token'], 'X-AJ-Hub-ID':cfg['hub_id']}

        cls.store = service.state.core.state.store
        cls.admin = login('admin', pw)
        admin_actor = cls.store.session(cls.admin['Authorization'].split()[1])
        delegated_pw = secrets.token_urlsafe(24)
        service.state.core.state.accounts.create('fixture.recovery', 'Fictional backup supervisor',
                                                 delegated_pw, 'supervisor', admin_actor)
        cls.member = login('fixture.recovery', delegated_pw)
        with cls.store.connection(True) as db:
            # Remove the synthetic HR scheduler-start marker so the Fleet check is the only reason for denial.
            db.execute("DELETE FROM hr_meta WHERE key='expiry_reminders_started_on'")
            actual = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            assert not actual.intersection(ROWS), '540 rollback startup must preserve the legacy schema'

    def get(self, actor, path, expected, **query):
        response = self.client.get(path, headers=actor, params=query)
        self.assertEqual(response.status_code, expected, msg=(path, response.status_code))
        return response

    def permission_denied(self, actor, path, **query):
        response = self.get(actor, path, 403, **query)
        self.assertIn('json', response.headers['content-type'])
        reason = response.json()['error']
        self.assertTrue(any(s in reason.lower() for s in ('vessel positions', 'posições de embarcações')), reason)
        return reason

    def inspect_download(self, actor, expected=None):
        response = self.get(actor, '/api/backup', 200, confirm_sensitive=True)
        self.assertEqual(response.headers['content-type'],'application/zip')
        with ZipFile(BytesIO(response.content)) as archive:
            self.assertTrue({'dives.sqlite3','RESTORE.txt'} <= set(archive.namelist()))
            saved = self.scratch / (str(uuid4())+'.sqlite3')
            saved.write_bytes(archive.read('dives.sqlite3'))
        with closing(sqlite3.connect(saved)) as db:
            self.assertEqual(db.execute('PRAGMA integrity_check').fetchone()[0],'ok')
            if expected:
                self.assertEqual(db.execute(f'SELECT * FROM {expected}').fetchall(), [ROWS[expected]])
        return saved

    def test_legacy_flows_and_separate_current_and_saved_fleet_rows(self):
        self.get(self.member,'/api/backup/summary',200)
        self.get(self.member,'/api/backup',428)
        self.inspect_download(self.member)
        # Legacy Fleet site actions remain available and do not synthesize any new table.
        site = self.client.post('/api/fleet/action', headers=self.admin,
                                json={'action':'save_site','op_id':str(uuid4()),
                                      'payload':{'name':'Fictional vessel','kind':'vessel','active':True}})
        self.assertEqual(site.status_code,200)
        self.assertIn(site.json()['id'],[r['id'] for r in self.get(self.admin,'/api/fleet/directory',200).json()['sites']])
        for route in ('positions','tank-readings','consumption-report/pdf','consumption-report/xlsx'):
            self.get(self.admin,'/api/fleet/'+route,404)
        legacy=self.inspect_download(self.admin)
        prune_snapshot(legacy,['fleet'])

        with self.store.connection(True) as db:
            for schema in SCHEMAS:
                db.execute(schema)
        # Merely having the new empty tables on disk does not revoke an ordinary delegated full backup.
        self.get(self.member,'/api/backup/summary',200)
        self.inspect_download(self.member)
        for table in ROWS:
            with self.subTest(table=table,source='current'):
                with self.store.connection(True) as db:
                    insert_row(db,table)
                self.permission_denied(self.member,'/api/backup/summary')
                self.permission_denied(self.member,'/api/backup',confirm_sensitive=True)
                self.get(self.admin,'/api/backup/summary',200)
                archive=self.inspect_download(self.admin,table)
                with self.assertRaises(Problem) as selective:
                    prune_snapshot(archive,['fleet'])
                self.assertEqual(selective.exception.code,409)
                with self.store.connection(True) as db:
                    db.execute('DELETE FROM '+table)
            with self.subTest(table=table,source='download-copy'):
                # The live DB is genuinely eligible. Insert a fictional retained row only into the freshly
                # generated download copy, before the existing route performs its snapshot checks.
                self.get(self.member,'/api/backup/summary',200)
                save = self.store.backup
                def make_snapshot(path):
                    save(path)
                    with closing(sqlite3.connect(path)) as saved, saved:
                        insert_row(saved,table)
                with patch.object(self.store,'backup',side_effect=make_snapshot):
                    self.permission_denied(self.member,'/api/backup',confirm_sensitive=True)
                    self.inspect_download(self.admin,table)
        self.inspect_download(self.member)
        with self.store.connection() as db:
            self.assertTrue(all(db.execute('SELECT count(*) FROM '+table).fetchone()[0]==0 for table in ROWS))


if __name__ == '__main__':
    unittest.main()
