"""Exercise candidate Company HR authorization and browser interactions over fictional loopback HTTPS."""
import argparse
import asyncio
import hashlib
import os
from pathlib import Path
import secrets
import socket
import subprocess
import sys
import tempfile
import threading
import time
from uuid import uuid4
from fastapi.testclient import TestClient
import uvicorn
from company_startup_fixture import HOST, tls_files


def run(runtime):
    if sys.platform == 'win32':
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    repo = Path(__file__).resolve().parents[1]
    sys.path[:0] = [str(repo), str(runtime.resolve(strict=True))]
    from deploy.company_provision import prepare_company, read_marker
    from deploy.company_runtime import ActivationService, create_company_app
    from app.hosted_config import HostedSettings
    from app.hosted_storage import PreparedProject
    with tempfile.TemporaryDirectory(prefix='private-training-') as tmp, socket.socket() as sock:
        folder = Path(tmp).resolve()
        sock.bind(('127.0.0.1', 0))
        port = sock.getsockname()[1]
        origin = f'https://{HOST}:{port}'
        env = dict(WAVELINK_DEPLOYMENT_MODE='COMPANY', COMPANY_ID='fictional-company', COMPANY_NAME='Fictional Company',
                   INITIALISE_COMPANY='YES_FIRST_DEPLOY_ONLY', COMPANY_ADMIN_LOGIN='admin', PUBLIC_URL=origin,
                   WAVELINK_MEMBERSHIP_MODE='OFF', WAVELINK_ALERT_EMAIL='OFF')
        os.environ.update(env)
        setup, initial, pw = [secrets.token_urlsafe(35) for _ in range(3)]
        project = folder / 'company'
        configuration = prepare_company(project, runtime, {**env,'COMPANY_SETUP_KEY':setup,'COMPANY_INITIAL_PASSWORD':initial}, app_port=port)
        settings = HostedSettings.from_file(configuration['config'], environ={})
        ActivationService(PreparedProject(settings), read_marker(project)).complete(setup, dict(
            request_id=str(uuid4()), login_id='admin', temporary_password=initial,new_password=pw, confirm_password=pw))
        app = create_company_app(settings, project)
        hub = configuration['hub_id']
        proxy = {'Host': settings.authority,'X-Forwarded-For':'192.0.2.1','Origin':origin,'X-Forwarded-Proto':'https'}
        route = '/api/hr/work-rest-simulation'
        with TestClient(app,base_url=origin,headers=proxy,client=('127.0.0.1',4567)) as api:
            def login(name,password):
                result = api.post('/api/login',json=dict(login_id=name,password=password,device_id='fictional-hr-exercise'))
                assert result.status_code == 200
                return {'Authorization':'Bearer '+result.json()['token'],'X-AJ-Hub-ID':hub}
            admin = login('admin',pw)
            for endpoint in (route,route+'/access'):
                assert api.get(endpoint).status_code == 401
                assert api.get(endpoint,headers={**admin,'X-AJ-Hub-ID':str(uuid4())}).status_code == 409
                result=api.get(endpoint,headers=admin)
                assert result.status_code == 200 and 'no-store' in result.headers['cache-control']
            projected=api.get(route,headers=admin).json()
            import json
            fixture=repo/'deploy/company_work_rest/meridian.json'
            assert hashlib.sha256(fixture.read_bytes()).hexdigest()=='159b94e81f40b83b34905fadc2c2e3b2d1a7a097b7c968e06f6365ac876ca7ca'
            assert projected=={'fixture':json.loads(fixture.read_bytes()),'reviewer':{'id':'party-chief','name':'Alba Reis'}}
            store=app.state.core.state.store
            actor=store.session(admin['Authorization'].split()[1])
            user_pw=secrets.token_urlsafe(35)
            person=app.state.core.state.accounts.create('fixture.crew','Test Crew',user_pw,'technician',actor)
            member=login('fixture.crew',user_pw)
            site=api.post('/api/fleet/action',headers=admin,json={'op_id':str(uuid4()),'action':'save_site','payload':{'name':'Fixture workplace','kind':'vessel','active':True}}).json()
            permission=api.post('/api/fleet/action',headers=admin,json={'op_id':str(uuid4()),'action':'set_access','payload':{'user_id':person['id'],'version':0,'grants':[{'site_id':site['id'],'role':'viewer'}],'mode':'vessel_only','reason':'Synthetic scope check','confirmed':True}})
            assert permission.status_code==200
            member=login('fixture.crew',user_pw)
            for endpoint in (route,route+'/access'):
                assert api.get(endpoint,headers=member).status_code==403
            def hr_counts():
                with store.connection() as c:
                    return tuple(c.execute('SELECT count(*) FROM '+table).fetchone()[0] for table in ('hr_records','hr_operations','hr_files','hr_audit'))
            from app import access
            phone_pw=secrets.token_urlsafe(34)
            phone=app.state.core.state.accounts.create('fixture.mobile','Fictional Mobile Crew',phone_pw,'technician',actor)
            phone_headers=login('fixture.mobile',phone_pw)
            assert api.get(route,headers=phone_headers).status_code==200
            request_file=folder/'test-withdraw-hr';done_file=folder/'test-withdrawn'
            stopped=threading.Event()
            def revoke_hr():
                while not stopped.wait(.05):
                    if request_file.is_file():
                        access_state=access.read(store,actor,phone['id'])
                        changed={key:(False if key.startswith('hr.') else allow) for key,allow in access_state['permissions'].items()}
                        access.save(store,actor,phone['id'],changed,access_state['version'],'Fictional HR eligibility withdrawal')
                        done_file.touch();return
            watcher=threading.Thread(target=revoke_hr,daemon=True);watcher.start()
            counts=hr_counts()
            print('PASS protected GET/access 200, anonymous 401, wrong hub 409, named vessel-only 403, exact synthetic fixture and no-store',flush=True)
            async def local(scope,receive,send):
                if scope['type'] in ('http','websocket'):
                    assert scope['client'][0]=='127.0.0.1'
                    headers=[(k,v) for k,v in scope['headers'] if k not in (b'x-forwarded-for',b'x-forwarded-proto')]
                    scope={**scope,'headers':[*headers,(b'x-forwarded-for',b'192.0.2.1'),(b'x-forwarded-proto',b'https')]}
                await app(scope,receive,send)
            cert,key=tls_files(folder)
            server=uvicorn.Server(uvicorn.Config(local,lifespan='off',ssl_certfile=cert,ssl_keyfile=key,proxy_headers=False,access_log=False,log_level='warning',timeout_graceful_shutdown=2))
            thread=threading.Thread(target=server.run,kwargs={'sockets':[sock]},daemon=True)
            thread.start()
            try:
                for _ in range(100):
                    if server.started: break
                    time.sleep(.1)
                assert server.started
                result=subprocess.run(['node',str(repo/'tests/browser_company_work_rest.cjs'),origin],env={**os.environ,'WL_FIXTURE_LOGIN_PASSWORD':pw,'WL_FIXTURE_MOBILE_PASSWORD':phone_pw,'WL_FIXTURE_REVOKE':str(request_file),'WL_FIXTURE_DONE':str(done_file)},timeout=190)
                assert result.returncode==0
                assert hr_counts()==counts
                fresh=login('fixture.mobile',phone_pw)
                assert all(api.get(endpoint,headers=fresh).status_code==403 for endpoint in (route,route+'/access'))
                print('PASS actual HR permission withdrawal; new named session with revoked permission receives 403',flush=True)
                print('PASS native HR records, operations, files and audit row counts unchanged',flush=True)
            finally:
                stopped.set();watcher.join(3)
                server.should_exit=True
                thread.join(15)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('runtime',type=Path)
    run(parser.parse_args().runtime.resolve())
