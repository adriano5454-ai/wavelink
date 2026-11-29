"""Run the company Fleet API through a local activated hub with exclusively fictional accounts."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
import os
from pathlib import Path
import secrets
import sqlite3
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from uuid import uuid4

from fastapi.testclient import TestClient
from app.hosted_config import HostedSettings
from deploy.company_provision import prepare_company
from deploy.company_runtime import CompanyAccess, create_company_app


class CompanyFleetBackend(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        settings_env = patch.dict(os.environ, {'WAVELINK_DEPLOYMENT_MODE': 'COMPANY', 'COMPANY_ID': 'corcovado'})
        settings_env.start()
        cls.addClassCleanup(settings_env.stop)
        temp = TemporaryDirectory(prefix='company-fleet-backend-')
        cls.addClassCleanup(temp.cleanup)
        env = dict(COMPANY_ID='corcovado', COMPANY_NAME='Corcovado', PUBLIC_URL='https://fleet.fixture.invalid',
                   INITIALISE_COMPANY='YES_FIRST_DEPLOY_ONLY', COMPANY_ADMIN_LOGIN='admin',
                   COMPANY_INITIAL_PASSWORD=secrets.token_urlsafe(25), COMPANY_SETUP_KEY=secrets.token_urlsafe(35))
        root = Path(temp.name).resolve() / 'fake-company'
        config = prepare_company(root, Path(os.environ['WAVELINK_TEST_SOURCE']), env)
        settings = HostedSettings.from_file(config['config'], environ={})
        cls.hub = config['hub_id']
        cls.service = create_company_app(settings, root)
        assert any(m.cls is CompanyAccess for m in cls.service.user_middleware)
        proxy = {'Host': settings.authority, 'X-Forwarded-Proto': 'https',
                 'X-Forwarded-For': '192.0.2.9', 'Origin': settings.external_origin}
        cls.browser = cls.enterClassContext(TestClient(cls.service, base_url=settings.external_origin, headers=proxy,
                                                      client=('127.0.0.1', 4202)))
        password = secrets.token_urlsafe(28)
        activated = cls.browser.post('/company-setup/activate',
                                     json=dict(request_id=str(uuid4()), login_id='admin',
                                               temporary_password=env['COMPANY_INITIAL_PASSWORD'],
                                               new_password=password, confirm_password=password),
                                     headers={'Authorization': 'Bearer '+env['COMPANY_SETUP_KEY']})
        assert activated.status_code == 200
        cls.admin = cls.login('admin', password)

    @classmethod
    def login(cls, name, password):
        response = cls.browser.post('/api/login', json=dict(login_id=name, password=password,
                                                             device_id='fictional-test-device'))
        assert response.status_code == 200
        return {'X-AJ-Hub-ID': cls.hub, 'Authorization': 'Bearer '+response.json()['token']}

    def action(self, who, action, data, status=200, op=None):
        response = self.browser.post('/api/fleet/action', headers=who,
                                     json={'action':action, 'payload':data, 'op_id':op or str(uuid4())})
        self.assertEqual(response.status_code, status, msg=(action, response.status_code))
        return response.json()

    def get(self, who, path, status=200, **params):
        response = self.browser.get('/api/fleet/'+path, headers=who, params=params)
        self.assertEqual(response.status_code, status, msg=(path, response.status_code))
        if status == 200:
            self.assertIn('no-store', response.headers.get('cache-control', ''))
        return response.json()

    def site(self, kind='vessel'):
        return self.action(self.admin, 'save_site', dict(name='Fixture '+str(uuid4()), kind=kind, active=True))

    def account(self):
        core = self.service.state.core
        admin = core.state.store.session(self.admin['Authorization'].split()[1])
        name = 'fixture.'+uuid4().hex[:10]
        password = secrets.token_urlsafe(24)
        user = core.state.accounts.create(name,'Fictional Fleet Viewer',password,'technician',admin)
        return user['id'], name, password

    def grant(self, uid, version, grants, mode='vessel_only', status=200):
        return self.action(self.admin, 'set_access', dict(user_id=uid, version=version, grants=grants, mode=mode,
                           reason='Fictional access regression', confirmed=True), status)

    def daily(self, site, day, kind='diesel', **fields):
        data = {k:0 for k in ('opening','closing','received','produced','transfer_in','transfer_out','other_out')}
        return {**data, 'site_id':site['id'], 'version':site['version'], 'day':day,
                'contents':kind, 'unit':'m3' if kind == 'fresh_water' else 'L', **fields}

    def test_validation_respects_named_account_language(self):
        from app.profile_language import error_message
        from deploy.apply_company_fleet_messages_pt import MESSAGES

        vessel = self.site()
        uid, login, password = self.account()
        self.grant(uid, 0, [dict(site_id=vessel['id'], role='viewer')], mode='project_logistics')
        viewer = self.login(login, password)
        yesterday = (datetime.now(timezone.utc).date() - timedelta(days=1)).isoformat()
        payload = self.daily(vessel, yesterday)
        self.action(self.admin, 'record_consumption', payload)
        responses = [
            (self.admin, payload, 409, 'A balance already exists for this vessel, date and contents.'),
            (self.admin, {**payload, 'closing': 1}, 422, 'The balance is negative. Check the stocks and movements.'),
            (viewer, payload, 403, 'You can view this vessel, but do not have permission to post consumption.'),
        ]
        for lang in ('pt-BR', 'en'):
            with self.subTest(lang=lang):
                for actor in (self.admin, viewer):
                    saved = self.browser.post('/api/me/language', json={'language': lang}, headers=actor)
                    self.assertEqual(saved.status_code, 200)
                detail = self.get(viewer, 'tank-readings', site_id=vessel['id'])
                self.assertFalse(detail['can_record_consumption'])
                for actor, data, expected_status, message in responses:
                    error = self.action(actor, 'record_consumption', data, expected_status)
                    self.assertEqual(error['error'], MESSAGES[message] if lang == 'pt-BR' else message)
                for message, translated in MESSAGES.items():
                    self.assertEqual(error_message(message, lang), translated if lang == 'pt-BR' else message)
        self.browser.post('/api/me/language', json={'language':'pt-BR'}, headers=self.admin)

    def test_range_balances_scope_and_idempotence(self):
        first, second = self.site(), self.site()
        uid, name, pw = self.account()
        grant = dict(site_id=first['id'],role='operator')
        self.grant(uid,0,[grant])
        viewer = self.login(name,pw)
        today = datetime.now(timezone.utc).date()
        start, waterday, end = [str(today-timedelta(days=n)) for n in (6,5,4)]
        params = dict(period='custom',start=start,end=end)
        zero = self.daily(first,start)
        self.action(viewer,'record_consumption',zero,403)
        self.grant(uid,1,[{**grant,'consumption':True}])
        self.get(viewer,'positions',401)
        viewer = self.login(name,pw)
        op = str(uuid4())
        with ThreadPoolExecutor(max_workers=2) as workers:
            receipts = list(workers.map(lambda _: self.action(viewer,'record_consumption',zero,op=op),range(2)))
        self.assertEqual(receipts[0],receipts[1])
        self.assertEqual(receipts[0]['used'],0)
        self.action(viewer,'record_consumption',zero,409)
        self.action(viewer,'record_consumption',{**zero,'closing':1},409,op=op)
        water=self.daily(first,waterday,'fresh_water',opening=10,received=7,produced=2,
                         transfer_in=3,transfer_out=4,other_out=1,closing=11)
        self.assertEqual(self.action(viewer,'record_consumption',water)['used'],6)
        self.action(viewer,'record_consumption',self.daily(first,str(today)),422)
        self.action(viewer,'record_consumption',self.daily(first,end,produced=1),422)
        self.action(viewer,'record_consumption',self.daily(first,end,closing=5),422)
        self.action(viewer,'record_consumption',self.daily(first,end,opening=.0001),422)
        self.action(self.admin,'record_consumption',self.daily(second,end,opening=70))
        self.action(viewer,'record_consumption',self.daily(second,start),404)
        # Current tank levels are an observation. They must never increase daily consumption totals.
        reading = dict(site_id=first['id'],version=first['version'],tank='A',contents='fresh_water',
                       quantity=600,unit='m3',method='manual',observed=waterday+'T14:00Z')
        self.action(viewer,'record_tank_reading',reading)
        self.action(viewer,'record_tank_reading',{**reading,'contents':'fresh_water','unit':'kg'},422)
        self.action(viewer,'record_tank_reading',{**reading,'observed':'2999-01-01T10:00Z'},422)
        detail=self.get(viewer,'tank-readings',site_id=first['id'],**params)
        self.assertTrue(detail['can_record'] and detail['can_record_consumption'])
        self.assertEqual([r['quantity'] for r in detail['history']],[600])
        self.assertEqual(detail['latest'][0]['observed'],waterday+'T14:00:00Z')
        self.assertEqual([r['day'] for r in detail['consumption']['diesel']],[start])
        self.assertEqual([(r['day'],r['received'],r['used']) for r in detail['consumption']['fresh_water']],
                         [(waterday,7,6)])
        fleet=self.get(viewer,'tank-readings',comparison=True,**params)
        self.assertEqual(fleet['comparison'],{first['id']:{'diesel':{'total':0,'days':1},
                                                          'fresh_water':{'total':6,'days':1}}})
        self.assertEqual(fleet['range'],{'from':start,'to':end})
        missing=self.get(viewer,'tank-readings',period='custom',start=end,end=end,comparison=True)
        self.assertEqual(missing['comparison'],{first['id']:{}})
        for period in ('1','3','6','12'):
            self.assertEqual(self.get(viewer,'tank-readings',comparison=True,period=period)['range']['to'],str(today))
        self.get(viewer,'tank-readings',422,comparison=True,period='custom',start=end,end=start)
        self.get(viewer,'tank-readings',404,site_id=second['id'],**params)

    def test_manual_positions_and_current_permissions(self):
        vessel, other = self.site(), self.site()
        uid, name, pw = self.account()
        self.grant(uid,0,[dict(site_id=vessel['id'],role='viewer')])
        viewer = self.login(name,pw)
        payload = dict(id=vessel['id'],version=vessel['version'],revision=0,lat=0,lon=0,
                       observed='2026-01-01T00:00Z',source='Fictional manual reading')
        self.action(viewer,'report_position',payload,403)
        self.action(self.admin,'report_position',{**payload,'lat':91},422)
        self.action(self.admin,'report_position',{**payload,'observed':'2999-01-01T00:00Z'},422)
        self.action(self.admin,'report_position',{**payload,'source':''},422)
        self.assertIsNone(self.get(viewer,'positions')['sites'][0]['position'])
        op=str(uuid4())
        self.action(self.admin,'report_position',payload,op=op)
        self.action(self.admin,'report_position',payload,op=op)
        self.action(self.admin,'report_position',payload,409)
        self.action(self.admin,'report_position',{**payload,'revision':1,'observed':'2025-12-31T23:00Z'},409)
        rows=self.get(viewer,'positions')
        self.assertFalse(rows['admin'])
        self.assertEqual([s['id'] for s in rows['sites']],[vessel['id']])
        self.assertEqual(rows['sites'][0]['position'],dict(revision=1,lat=0,lon=0,
                         observed='2026-01-01T00:00:00Z',source='Fictional manual reading'))
        self.assertNotIn(other['id'],str(rows))
        self.get(viewer,'tank-readings',404,site_id=other['id'])
        self.get({**viewer,'X-AJ-Hub-ID':'different-project'},'positions',409)
        self.get({},'positions',401)
        reading=dict(site_id=vessel['id'],version=vessel['version'],tank='B',contents='diesel',
                     quantity=0,unit='L',method='gauge',observed=payload['observed'])
        self.action(viewer,'record_tank_reading',reading,404)

    def test_old_scope_edits_do_not_resurrect_posting(self):
        site = self.site()
        shore = self.site('shore_base')
        uid, name, pw = self.account()
        other_uid, other_name, other_pw = self.account()
        grant=dict(site_id=site['id'],role='viewer',consumption=True)
        self.grant(uid,0,[{**grant,'site_id':shore['id']}],status=422)
        self.grant(uid,0,[{**grant,'consumption':1}],status=422)
        self.grant(uid,0,[grant],mode='project_user',status=422)
        for account in (uid,other_uid):
            self.grant(account,0,[grant])
        old_shape=dict(site_id=site['id'],role='viewer')
        # An older client on the new binary preserves an existing, current explicit posting grant.
        self.grant(uid,1,[old_shape])
        self.assertTrue(self.get(self.login(name,pw),'tank-readings',site_id=site['id'])['can_record_consumption'])
        other=self.login(other_name,other_pw)
        with patch.dict(os.environ,{'WAVELINK_DEPLOYMENT_MODE':'DEMO'}):
            from app.company_fleet import ensure
            with sqlite3.connect(':memory:') as db:
                ensure(db)
                self.assertEqual(db.execute('SELECT count(*) FROM sqlite_master').fetchone()[0],0)
                from app import fleet_access, fleet_consumption_access
                db.row_factory = sqlite3.Row
                fleet_access.ensure(db)
                db.execute('INSERT INTO fleet_site_grants VALUES(?,?,?)', ('fictional', 'vessel', 'viewer'))
                self.assertEqual(fleet_consumption_access.site_grants(db,'fictional'),
                                 [dict(site_id='vessel',role='viewer')])
            self.get(self.admin,'positions',404)
            self.get(self.admin,'tank-readings',404,site_id=site['id'])
            self.action(self.admin,'record_consumption',self.daily(site,'2026-01-01'),404)
            # Legacy permission path: edits Fleet role & scope without touching supplemental grants.
            self.grant(uid,2,[],mode='project_user')
            self.grant(uid,3,[old_shape])
        user=self.login(name,pw)
        self.assertFalse(self.get(user,'tank-readings',site_id=site['id'])['can_record_consumption'])
        self.assertTrue(self.get(other,'tank-readings',site_id=site['id'])['can_record_consumption'])
        today=datetime.now(timezone.utc).date()
        balance=self.daily(site,str(today-timedelta(days=1)),opening=2)
        self.action(user,'record_consumption',balance,403)
        self.assertEqual(self.action(other,'record_consumption',balance)['used'],2)
        self.grant(uid,4,[old_shape])
        self.assertFalse(self.get(self.login(name,pw),'tank-readings',site_id=site['id'])['can_record_consumption'])


if __name__ == '__main__':
    unittest.main()
