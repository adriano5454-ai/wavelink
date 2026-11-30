"""Add shore bases to the existing organization chart on Company and Demo."""
from pathlib import Path


def once(text, old, new):
    if text.count(old) != 1:
        raise ValueError("Unexpected organization chart source: " + old.splitlines()[0])
    return text.replace(old, new, 1)


def positions(text):
    text = once(text, "def snapshot(c, actor, public):", "def snapshot(c, actor, public, *, example=None):")
    return once(text, "    result = dict(positions=rows, editor=editor)", """    result = dict(positions=rows, editor=editor)
    if public and not rows and example:
        result.update(positions=[dict(position) for position in example], example=True)
    from .org_chart_locations import attach_locations
    attach_locations(c, actor, user, caps, result)""")


def route(text):
    return once(text, """            chart = org_positions.snapshot(c,person,public)
            if public and not chart['positions'] and getattr(app.state,'demo_org_example',None):
                chart.update(positions=app.state.demo_org_example, example=True)""",
                """            chart = org_positions.snapshot(c,person,public,example=getattr(app.state,'demo_org_example',None))""")


def controls(text):
    text = once(text, "     for(const [id,name] of options)input.add(new Option(name,id));", """     if(key==='location')input.dataset.orgLocation='';
     const groups=new Map();
     for(const [id,name,group] of options){
       if(!group){input.add(new Option(name,id));continue}
       if(!groups.has(group)){const optgroup=document.createElement('optgroup');optgroup.label=group;input.append(optgroup);groups.set(group,optgroup)}
       groups.get(group).append(new Option(name,id));
     }""")
    start = " const vessels=options('vessel_id','vessel_name');"
    stop = " field('status',text("
    if text.count(start) != 1 or text.count(stop) != 1:
        raise ValueError("Unexpected chart vessel filter")
    i = text.index(start)
    j = text.index(stop, i)
    text = text[:i] + """ const groups={vessel:text('Embarcações','Vessels'),shore_base:text('Bases em terra','Shore bases')};
 const typed=site=>site.kind+':'+site.id;
 const locations=row=>row.locations||(row.vessel_id?[{id:row.vessel_id,kind:'vessel',name:row.vessel_name}]:[]);
 const catalogue=new Map((data.locations||rows.flatMap(locations)).filter(site=>Object.hasOwn(groups,site.kind)).map(site=>[typed(site),site]));
 const locationOptions=Array.from(catalogue.values()).sort((a,b)=>a.name.localeCompare(b.name)||a.id.localeCompare(b.id));
 if(locationOptions.length){
   field('location',text('Embarcação ou base em terra','Vessel or shore base'),[all,...Object.keys(groups).flatMap(kind=>
     locationOptions.filter(site=>site.kind===kind).map(site=>[typed(site),site.name,groups[kind]]))]);
 }else delete chartFilters.location;
 const locationNote=document.createElement('small');locationNote.className='muted';jump.after(locationNote);
 locationNote.textContent=data.location_date?text('Escalas visíveis de','Visible assignments on')+' '+data.location_date+' UTC'+
     (data.example?' · '+text('Embarcações ilustrativas na estrutura de exemplo','Illustrated vessel positions in the example chart'):''):'';
""" + text[j:]
    text = once(text, "terms.length||f.department||f.vessel||f.status", "terms.length||f.department||f.location||f.status")
    text = once(text, "f.vessel&&row.vessel_id!==f.vessel", "f.location&&!locations(row).some(site=>typed(site)===f.location)")
    return once(text, "   const matches=new Set(), visible=new Set();",
                "   locationNote.hidden=!f.location||!data.location_date;\n   const matches=new Set(), visible=new Set();")


def additions():
    return {"app/org_chart_locations.py": Path(__file__).with_name("org_chart_locations.py").read_bytes()}


def transforms():
    return {"app/org_positions.py": positions, "app/hr_api.py": route, "app/static/hr_workspace.js": controls}
