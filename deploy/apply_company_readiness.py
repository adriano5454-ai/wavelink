"""Integrate the permission-filtered operational readiness view in Company navigation."""
from hashlib import sha256
from pathlib import Path

BASE = Path(__file__).resolve().parent / "company_readiness"
STATIC = "app/static/"

def once(s,a,b):
    if s.count(a)!=1:raise ValueError(a)
    return s.replace(a,b,1)
def additions():
    return {'app/readiness.py':(BASE/'readiness.py').read_bytes(), **{
        STATIC+name:(BASE/name).read_bytes() for name in ('readiness_workspace.js','readiness_workspace.css')}}
def private_route(s):
    anchor = "    @app.get('/api/hr/workspace')"
    return once(s, anchor, """    @app.get('/api/readiness')
    def company_readiness(person=Depends(logged)):
        from .readiness import snapshot
        return response(snapshot(store, person, config['hub_id']))

""" + anchor)
def app(s):
    s=once(s,"if(originalLibrary.handles(hash)){","if(hash==='#readiness'){AJLogs.cleanup();window.AJReadiness.open({root,can:canUse,person:()=>state.auth?.person,api,session:connectionSession,hub:()=>state.hub_id});return;}if(originalLibrary.handles(hash)){")
    return once(s,'|profile|qshe|tasks|','|profile|qshe|readiness|tasks|')
def catalogue(s):
    anchor="  ['qshe','safety',"
    line="""  ['readiness','safety','Operational readiness','#readiness','@readiness','Review authorised findings across crew documents, equipment certificates, maintenance and HSE.','readiness compliance expiry inspection prontidão conformidade pendências'],
"""
    s=once(s,anchor,line+anchor)
    s=once(s,"r.permission==='@fleet'?","r.permission==='@readiness'?window.AJReadiness?.allowed(can,person):r.permission==='@fleet'?")
    return once(s,"get:()=>T(r[index])","get:()=>r[0]==='readiness'&&window.WavelinkI18n?.locale==='pt-BR'?(index===2?'Prontidão operacional':'Confira pendências autorizadas em documentos da equipe, certificados, manutenção e HSE.'):T(r[index])")
def homepage(s):
    anchor='<a href="#workspaces" class="btn">Open Workspaces</a>'
    line="""${window.AJReadiness?.allowed(H.can,H.person())?__wl118.html`<a href="#readiness" class="btn secondary">${E(window.WavelinkUX.text('Prontidão operacional','Operational readiness'))}</a>`:''}"""
    # The global app can() is passed to the Home workspace.
    return once(s,anchor,anchor+line)
def shells(s):
    v=lambda name:sha256((BASE/name).read_bytes()).hexdigest()[:12]
    return once(s,'</head>',
      f'<link rel="stylesheet" href="/static/readiness_workspace.css?v=1.34.61-{v("readiness_workspace.css")}">\n'
      f'<script defer src="/static/readiness_workspace.js?v=1.34.61-{v("readiness_workspace.js")}"></script>\n</head>')
def transforms():
    return {'app/hr_api.py':private_route,STATIC+'app.js':lambda text:router(app(text)),STATIC+'workspace_catalogue.js':catalogue,
            STATIC+'personal_home.js':homepage,STATIC+'index.html':lambda text:shell(shells(text)),STATIC+'pt-BR/index.html':lambda text:shell(shells(text),True)}

def shell(s,pt=False):
    mark='<a data-workspace="qshe" href="#qshe">' if pt else '<a href="#qshe" data-workspace="qshe" >'
    label='Prontidão operacional' if pt else 'Operational readiness'
    tag=(f'<a href="#readiness" data-workspace="readiness" id="nav-readiness" hidden>'
         '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="M4 4v16h16M8 15v-4m5 4V7m5 8V4"/></svg>'
         f'<span>{label}</span></a>\n')
    return once(s,mark,tag+mark)

def router(s):
    s=once(s,"hash.startsWith('#qshe')?'qshe':","hash==='#readiness'?'readiness':hash.startsWith('#qshe')?'qshe':")
    old="else if(a.dataset.workspace==='it')a.hidden="
    return once(s,old,"else if(a.dataset.workspace==='readiness')a.hidden=!window.AJReadiness?.allowed(canUse,state.auth?.person);"+old)
