"""Add scoped company Fleet views to the existing named-account workspace."""
from hashlib import sha256
import json
from pathlib import Path

BASE = Path(__file__).resolve().parent
STYLE = 'company_fleet_views.css'
IMAGES = ('fleet-satellite-world.jpg', 'fleet-satellite-rio.jpg')


def once(source, old, new):
    if source.count(old) != 1:
        raise ValueError('Unexpected company Fleet UI anchor: ' + old)
    return source.replace(old, new, 1)


def asset(name):
    path = BASE / name
    if path.suffix in ('.js', '.css'):
        return path.read_text(encoding='utf-8').encode('utf-8')
    return path.read_bytes()


def scripts(source):
    land = json.loads(asset('fleet_map_land.json'))
    parts = (
        'const fleetLand=' + json.dumps({k: land[k] for k in ('world', 'rio')}, separators=(',', ':')) + ';',
        asset('company_fleet_map.js').decode('utf-8'),
        asset('company_fleet_positions.js').decode('utf-8'),
        asset('company_fleet_water.js').decode('utf-8'),
    )
    source = once(source, 'async function showSites(){', '\n'.join(parts) + '\nasync function showSites(){')
    source = once(source, "if(page==='logbooks')return await showLogbooks();",
                  "if(page==='waterfuel')return await showTankSection(id);"
                  "if(page==='positions')return await showFleetPositions();"
                  "if(page==='logbooks')return await showLogbooks();")
    source = once(source, " on('add-site',()=>siteForm());", " companyFleetNavigation();\n on('add-site',()=>siteForm());")
    source = once(source, "const check=(id,label)=>", "const check=(id,label,selected=false)=>")
    before = 'type="checkbox" id="${id}"><span>${E(label)}'
    after = '''type="checkbox" id="${id}" ${selected?'checked':''}><span>${E(label)}'''
    source = once(source, before, after)
    source = once(source, "u.grants.find(g=>g.site_id===s.id)?.role||'')).join('')",
                  "u.grants.find(g=>g.site_id===s.id)?.role||'')+(s.kind==='vessel'?"
                  "check('usage-grant-'+s.id,fmT('Pode registrar consumo','Can post consumption')+' · '+s.name,"
                  "!!u.grants.find(g=>g.site_id===s.id)?.consumption):'')).join('')")
    source = once(source, "role:val('grant-'+s.id)})),reason:",
                "role:val('grant-'+s.id),consumption:s.kind==='vessel'&&val('access-mode')!=='project_user'&&checked('usage-grant-'+s.id)})),reason:")
    start = source.index('function accessForm(u){')
    end = source.index('async function allocateForm()', start)
    editor = source[start:end]
    editor = once(editor, 'lockTransition();await route()})}', '''lockTransition();await route()});
 const syncPosting=()=>{
  const companyOnly=val('access-mode')==='project_user';
  for(const site of dir.sites.filter(s=>s.active&&s.kind==='vessel')){
   const grant=$('usage-grant-'+site.id);
   grant.disabled=companyOnly||!val('grant-'+site.id);
  }
 };
 $('access-mode').addEventListener('change',syncPosting);
 for(const site of dir.sites.filter(s=>s.active&&s.kind==='vessel'))
  $('grant-'+site.id).addEventListener('change',syncPosting);
 syncPosting();
}''')
    return source[:start] + editor + source[end:]


def fleet_page(source):
    pt = '<html lang="pt-BR">' in source
    label = 'Água e combustível' if pt else 'Water &amp; fuel'
    map_label = 'Mapa da frota' if pt else 'Fleet map'
    anchor = '<a data-workspace="manifests" href="#manifests"' if pt else '<a href="#manifests" data-workspace="manifests"'
    water = '<path d="M12 2c4 5 7 9 7 13a7 7 0 0 1-14 0c0-4 3-8 7-13Z"/>'
    position = '<circle cx="12" cy="12" r="8"/><path d="m15 8-2 6-5 2 2-6Z"/>'
    links = ''.join(f'<a href="#{key}" data-workspace="{key}"><svg viewBox="0 0 24 24" aria-hidden="true" '
                    f'focusable="false">{icon}</svg><span>{title}</span></a>\n'
                    for key, title, icon in (('waterfuel', label, water), ('positions', map_label, position)))
    source = once(source, anchor, links + anchor)
    version = sha256(asset(STYLE)).hexdigest()[:12]
    return once(source, '</head>', f'<link rel="stylesheet" href="/static/{STYLE}?v=1.34.61-{version}">\n</head>')


def additions():
    return {'app/static/' + name: asset(name) for name in (STYLE, *IMAGES)}


def transforms():
    return {'app/static/fleet.js': scripts, 'app/static/fleet.html': fleet_page,
            'app/static/pt-BR/fleet.html': fleet_page}
