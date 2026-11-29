"""Mount authenticated company Fleet operations on the existing, versioned private runtime."""
from pathlib import Path

BASE = Path(__file__).resolve().parent / 'company_fleet'


def change(source, before, after):
    if source.count(before) != 1:
        raise ValueError('Unexpected private Fleet source anchor: ' + before)
    return source.replace(before, after, 1)


def additions():
    names = ('positions', 'tank_readings', 'consumption', 'consumption_access', 'reading_range')
    result = {'app/fleet_' + name + '.py': (BASE / (name + '.py')).read_text(encoding='utf-8') for name in names}
    result['app/company_fleet.py'] = (BASE / 'company_fleet.py').read_text(encoding='utf-8')
    return result


def fleet(source):
    source = change(source, 'from . import fleet_access as access',
                    'from . import fleet_access as access\nfrom . import company_fleet, fleet_consumption_access')
    source = change(source, '    access.ensure(c)', '    access.ensure(c)\n    company_fleet.ensure(c)')
    source = change(source, "if action not in ('save_site',", "if action not in ('report_position','record_tank_reading','record_consumption','save_site',")
    source = change(source, "        if action in ('save_site','set_access','allocate'):",
                    """        if action in ('report_position', 'record_tank_reading', 'record_consumption'):
            company_fleet.require()
            if action == 'report_position':
                access.require_admin(c, a)
            elif action == 'record_tank_reading':
                from .fleet_tank_readings import vessel
                vessel(c, a, p.get('site_id'), 'prepare')
            else:
                fleet_consumption_access.require(c, a, p.get('site_id'))
        elif action in ('save_site','set_access','allocate'):""")
    source = change(source, '    def do_save_site(self,c,p,a):', """    def do_report_position(self,c,p,a):
        from .fleet_positions import save
        return save(c,p,a)

    def do_record_tank_reading(self,c,p,a):
        from .fleet_tank_readings import save
        return save(c,p,a)

    def do_record_consumption(self,c,p,a):
        from .fleet_consumption import save
        return save(c,p,a)

    def do_save_site(self,c,p,a):""")
    source = change(source, "        if kind=='site':", """        if kind=='tank_reading':
            from .fleet_tank_readings import result
            return result(c,a,eid)
        if kind=='consumption':
            from .fleet_consumption import result
            return result(c,a,eid)
        if kind=='site':""")

    for key in ("u['id']", "uid"):
        old = f"[dict(g) for g in c.execute('SELECT site_id,role FROM fleet_site_grants WHERE user_id=?',({key},))]"
        source = change(source, old, f"fleet_consumption_access.site_grants(c,{key})")
    source = change(source, '        seen=set();clean=[]', """        previous={g['site_id'] for g in fleet_consumption_access.site_grants(c,uid) if g.get('consumption')}
        seen=set();clean=[]""")
    source = change(source, "sid=ident(g.get('site_id'));_site(c,sid,active=True)",
                    "sid=ident(g.get('site_id'));site=_site(c,sid,active=True)")
    source = change(source, "            seen.add(sid);clean.append(dict(site_id=sid,role=g['role']))",
                    """            grant=dict(site_id=sid,role=g['role'])
            if company_fleet.enabled():
                grant['consumption']=fleet_consumption_access.checked(g,site,mode,previous)
            elif g.get('consumption'):
                company_fleet.require()
            seen.add(sid);clean.append(grant)""")
    mark = "        if c.execute(\"SELECT 1 FROM sqlite_master WHERE name='fleet_log_permissions'\").fetchone():"
    return change(source, mark, """        if company_fleet.enabled():
            fleet_consumption_access.replace(c,uid,p['version']+1,clean)
""" + mark)


def api(source):
    old = "    @app.get('/api/fleet/receiving')"
    return change(source, old, """    @app.get('/api/fleet/positions')
    def positions(a=Depends(logged)):
        from .fleet_positions import read
        from fastapi.responses import JSONResponse
        return JSONResponse(read(store.fleet,a), headers={'Cache-Control':'no-store'})

    @app.get('/api/fleet/tank-readings')
    def tank_readings(site_id: str='', period: str='', start: str='', end: str='',
                      comparison: bool=False, a=Depends(logged)):
        from .fleet_tank_readings import read
        from fastapi.responses import JSONResponse
        data = read(store.fleet,a,site_id,period,start,end,comparison)
        return JSONResponse(data, headers={'Cache-Control':'no-store'})

""" + old)


def transforms():
    return {'app/fleet.py': fleet, 'app/fleet_api.py': api}
