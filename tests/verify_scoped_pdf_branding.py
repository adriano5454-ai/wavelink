"""Verify saved report branding on two independent, fictional Company projects."""
import argparse
import base64
from contextlib import ExitStack
import io
import json
import os
from pathlib import Path
import secrets
import sys
import tempfile
from uuid import uuid4

from fastapi.testclient import TestClient
import fitz
from PIL import Image


def pages(data):
    with fitz.open(stream=data, filetype='pdf') as document:
        return [(page.get_text(), page.get_image_info()) for page in document]


def assert_profile(data, name, footer, *, many=False):
    checked=pages(data)
    if many:
        assert len(checked)>=3
    for text, images in checked:
        assert name in text and footer in text, (name,footer)
        assert any(15<=img['bbox'][1]<58 and img['bbox'][2]-img['bbox'][0]>40 for img in images)
        assert 'Synthetic & <tag>' in text and 'Branding r' in text
    return len(checked)


def test(repo, runtime):
    sys.path[:0]=[str(repo),str(runtime)]
    from deploy.company_provision import prepare_company, read_marker
    from deploy.company_runtime import ActivationService, create_company_app
    from app.hosted_config import HostedSettings
    from app.hosted_storage import PreparedProject
    from app.company_hr_pdf import report_pdf
    from app.company_fleet_reports import consumption_export
    from app.company_branding import default_profile
    os.environ.update(WAVELINK_DEPLOYMENT_MODE='COMPANY',COMPANY_ID='fictional-company',
                      COMPANY_NAME='Fictional Company',WAVELINK_MEMBERSHIP_MODE='OFF',WAVELINK_ALERT_EMAIL='OFF')
    brand='/api/admin/company-branding'
    scope=dict(start_on='2026-11-01',end_on='2026-11-30')

    with tempfile.TemporaryDirectory(prefix='synthetic-report-projects-') as folder, ExitStack() as stack:
        def company(code):
            root=Path(folder).resolve()/code
            origin='https://'+code+'.fixture.invalid'
            setup,initial,pw=[secrets.token_urlsafe(35) for _ in range(3)]
            cfg=prepare_company(root,runtime,dict(COMPANY_ID='fictional-company',COMPANY_NAME='Fictional Company',
                    PUBLIC_URL=origin,COMPANY_ADMIN_LOGIN='admin',INITIALISE_COMPANY='YES_FIRST_DEPLOY_ONLY',
                    COMPANY_SETUP_KEY=setup,COMPANY_INITIAL_PASSWORD=initial))
            settings=HostedSettings.from_file(cfg['config'],environ={})
            ActivationService(PreparedProject(settings),read_marker(root)).complete(setup,dict(
                request_id=str(uuid4()),login_id='admin',temporary_password=initial,new_password=pw,confirm_password=pw))
            service=create_company_app(settings,root)
            api=stack.enter_context(TestClient(service,base_url=origin,headers={'Host':settings.authority,
                'Origin':origin,'X-Forwarded-Proto':'https','X-Forwarded-For':'192.0.2.1'},client=('127.0.0.1',4567)))
            def login(login_id,password):
                result=api.post('/api/login',json=dict(login_id=login_id,password=password,device_id='fictional-branding-qa'))
                assert result.status_code==200
                return {'Authorization':'Bearer '+result.json()['token'],'X-AJ-Hub-ID':cfg['hub_id']}
            admin=login('admin',pw)
            store=service.state.core.state.store
            actor=store.session(admin['Authorization'].split()[1])
            user_pw=secrets.token_urlsafe(32)
            service.state.core.state.accounts.create('fixture.user','Fictional authorized employee',user_pw,'technician',actor)
            return api,admin,login('fixture.user',user_pw),actor,store

        left=company('copper')
        right=company('fern')
        def get_pdf(project):
            api,auth=project[:2]
            workspace=api.get('/api/hr/workspace',headers=auth,params=scope)
            assert workspace.status_code==200
            response=api.get('/api/hr/reports/documents.pdf',headers=auth,params={**scope,'token':workspace.json()['report_tokens']['documents']})
            assert response.status_code==200 and 'no-store' in response.headers['cache-control']
            return response.content

        def fleet(project):
            return consumption_export(project[4].fleet,project[3],'',scope['start_on'],scope['end_on'],'pdf')[0]

        def theme(project, name, color, categories, enabled=True):
            api,auth=project[:2]
            response=api.get(brand,headers=auth)
            assert response.status_code==200
            saved=response.json()
            out=io.BytesIO();Image.new('RGB',(120,40),color).save(out,format='PNG')
            image=api.post(brand+'/logo',headers=auth,json={'logo':base64.b64encode(out.getvalue()).decode('ascii')})
            assert image.status_code==200
            cfg={**saved['profile'],'enabled':enabled,'report_types':categories,'company_name':name,
                 'header_text':'Synthetic & <tag>','logo':image.json()['logo'],'footer_text':name+' | Fixture copy'}
            payload=dict(op_id=str(uuid4()),version=saved['version'],confirmed=True,reason='Fictional report identity check',profile=cfg)
            assert api.post(brand+'/action',headers=project[2],json=payload).status_code==403
            result=api.post(brand+'/action',headers=auth,json=payload)
            assert result.status_code==200
            return cfg

        names=['Fictional Copper & <Bay>','Fictional Fern & <Cape>']
        for project in (left,right):
            api,admin,user=project[:3]
            assert api.get(brand).status_code==401
            assert api.get(brand,headers=user).status_code==403
            assert api.get(brand,headers={**admin,'X-AJ-Hub-ID':str(uuid4())}).status_code==409
            assert api.get(brand,headers=admin).json()['profile']['enabled'] is False
            assert all('Branding r' not in text and not images for text,images in pages(get_pdf(project)))
        assert left[0].get(brand,headers={**right[1],'X-AJ-Hub-ID':left[1]['X-AJ-Hub-ID']}).status_code in (401,403)
        historical=[k for k in default_profile()['report_types'] if k not in ('hr','fleet_consumption')]
        theme(left,names[0],'red',historical)
        assert left[0].get(brand,headers=left[1]).json()['profile']['report_types']==historical
        for data in (get_pdf(left),fleet(left)):
            assert names[0] not in ''.join(text for text,_ in pages(data))
        themes=[theme(left,names[0],'red',['hr','fleet_consumption']),theme(right,names[1],'blue',['hr'])]
        for i,project in enumerate((left,right)):
            name=names[i];cfg=themes[i];brand_bytes=get_pdf(project)
            assert_profile(brand_bytes,name,cfg['footer_text'])
            assert names[1-i] not in ''.join(text for text,_ in pages(brand_bytes))
            records={'title':'Fictional vessel report','headers':['Value'],'types':['text'],
                     'rows':[['Fictional row <tag> & '+str(j)] for j in range(85)]}
            data=report_pdf('Synthetic scope',[records],False,branding=project[4].company_branding.report('hr'))
            count=assert_profile(data,name,cfg['footer_text'],many=True)
            assert 'Fictional row <tag>' in ''.join(text for text,_ in pages(data))
            print('PASS tenant',i+1,'normal project/admin route; generated',count,'pages with drawn raster and escaped header, report row and footer')
        assert_profile(fleet(left),names[0],themes[0]['footer_text'])
        assert names[1] not in ''.join(t for t,_ in pages(fleet(right)))
        theme(left,names[0],'red',['hr','fleet_consumption'],False)
        assert all(names[0] not in t for data in (get_pdf(left),fleet(left)) for t,_ in pages(data))
        assert_profile(get_pdf(right),names[1],themes[1]['footer_text'])
        print('PASS historical selection, opt-out, disabled, scoped Fleet, anonymous/staff/wrong hub/cross-tenant checks and independent tenant snapshots')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('operator',type=Path)
    parser.add_argument('runtime',type=Path)
    args=parser.parse_args()
    test(args.operator.resolve(strict=True),args.runtime.resolve(strict=True))
