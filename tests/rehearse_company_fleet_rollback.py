"""Rehearse company Fleet upgrade, code rollback and roll-forward on generated data.

Usage: python tests/rehearse_company_fleet_rollback.py all SPEC.json NEW_OUTPUT_DIR
SPEC keys historical, previous, candidate each contain repository, runtime and commit.
Supply local Git and built runtime paths and a full immutable commit for each.
The interpreter must have the release's runtime and test dependencies. Only the
sanitized receipt.json is shareable; other generated files contain fictional secrets.
"""
import collections
import hashlib
import io
import json
import os
import re
from pathlib import Path
import secrets
import sqlite3
import shutil
import subprocess
import sys
import uuid
import zipfile
from contextlib import closing
from types import SimpleNamespace

NEW_TABLES = {"fleet_position_reports","fleet_tank_readings","fleet_consumption","fleet_consumption_grants"}
PHASES = ("seed","prior","upgrade","post","restart","rollback","oldwrite","forward")
ORIGIN = "https://private-recovery.example.test"
NAMES = ("admin","facilitator","viewer","stableposter","editedposter","historicscope","backupsteward")
ORIGINAL_ROLES = ("admin","facilitator","viewer")
DAY = "2026-10-10"

def sha(value):
    return hashlib.sha256(value).hexdigest()

def read(path):
    return json.loads(path.read_bytes())

def write(path, value):
    path.write_text(json.dumps(value,indent=2,sort_keys=True),encoding="utf-8")

def assert_runtime(repo,runtime,oid,cache):
    def git(*args):
        return subprocess.check_output(["git","-c","core.autocrlf=false","-c","safe.directory="+repo.as_posix(),"-C",str(repo),*args])
    source=oid
    assert len(source)==40 and all(c in "0123456789abcdef" for c in source)
    assert git("rev-parse",source+"^{commit}").decode().strip()==source
    manifest=(runtime/"RELEASE_FILES.json").read_bytes()
    deployment=json.loads(git("show",source+":DEPLOYMENT_FILES.json"))
    assert sha(manifest)==deployment["runtime_manifest_sha256"]
    operator=cache/("operator-"+source)
    if not operator.exists():
        archive=cache/("operator-"+source+".zip")
        git("archive","--format=zip","--output="+str(archive),source)
        with zipfile.ZipFile(archive) as z:
            for name,want in deployment["files"].items():
                assert sha(z.read(name))==want, "immutable Git delivery hash mismatch "+name
            for name in z.namelist():
                assert (operator/name).resolve().is_relative_to(operator)
            z.extractall(operator)
    for name,want in deployment["files"].items():
        assert sha((operator/name).read_bytes())==want,"operator content mismatch "+name
    files=json.loads(manifest)["files"]
    for name,want in files.items():
        assert sha((runtime/name).read_bytes())==want, "runtime mismatch "+name
    return {"commit":source,"runtime_manifest_sha256":sha(manifest),"verified_runtime_files":len(files),"verified_deployment_files":len(deployment["files"])}

def snapshot(run):
    root=run/"disk"
    db=root/"project/dives.sqlite3"
    assert all(not Path(str(db)+x).exists() or not Path(str(db)+x).stat().st_size for x in ("-wal","-journal"))
    with closing(sqlite3.connect(db.as_uri()+"?mode=ro&immutable=1",uri=True)) as c:
        assert c.execute("PRAGMA integrity_check").fetchall()==[("ok",)]
        assert not c.execute("PRAGMA foreign_key_check").fetchall()
        schema={}; rows={}
        accounts={}
        for u in c.execute('SELECT id,login_id,credential_version,updated_at FROM users'):
            uid,login,version,updated=u
            cols=tuple(x[1] for x in c.execute('PRAGMA table_info(users)') if x[1] not in ('credential_version','updated_at'))
            content=c.execute('SELECT '+','.join(cols)+' FROM users WHERE id=?',(uid,)).fetchone()
            accounts[login]=[sha(json.dumps(content).encode()),version]
        scope={r[0]:list(r[1:]) for r in c.execute('SELECT u.login_id,s.mode,s.version FROM fleet_account_scope s JOIN users u ON s.user_id=u.id')}
        site_grants={r[0]:list(r[1:]) for r in c.execute('SELECT u.login_id,g.site_id,g.role FROM fleet_site_grants g JOIN users u ON g.user_id=u.id')}
        for typ,n,owner,sql in c.execute("SELECT type,name,tbl_name,sql FROM sqlite_master ORDER BY type,name"):
            schema[n]=[typ,owner,sql]
            if typ=="table":
                table='"'+n.replace('"','""')+'"'
                rows[n]=sorted(sha(json.dumps(row,default=lambda b:{"bytes_sha":sha(b)},ensure_ascii=False).encode()) for row in c.execute("SELECT * FROM "+table))
    files={p.relative_to(root).as_posix():sha(p.read_bytes()) for p in root.rglob("*") if p.is_file() and not p.name.startswith("dives.sqlite3")}
    return {"schema":schema,"rows":rows,"files":files,"accounts":accounts,"scope":scope,"site_grants":site_grants}

def summary_compare(run,phase,now):
    if phase=="seed":
        return {"historical_rows":sum(map(len,now["rows"].values()))}
    prev=read(run/(PHASES[PHASES.index(phase)-1]+"-snapshot.json"))
    old,new=prev["schema"],now["schema"]
    assert all(new.get(k)==v for k,v in old.items()), "altered/removed previous schema"
    extra={k:new[k][:2] for k in new.keys()-old.keys()}
    if phase=="upgrade":
        assert {k for k,v in extra.items() if v[0]=="table"}==NEW_TABLES, extra
        assert all(v[1] in NEW_TABLES for v in extra.values()),extra
    else:
        assert not extra,extra
    assert all(now["files"].get(k)==v for k,v in prev["files"].items()), "preexisting project file changed"
    added_files=now["files"].keys()-prev["files"].keys()
    sidecars={}
    if added_files:
        assert phase in ("prior","rollback","forward"), "unexpected new project file"
        groups=set()
        for name in added_files:
            match=re.fullmatch(r"project/backup-([0-9a-f]{32})\.sqlite3-(wal|shm)",name)
            assert match, "unexpected file left by a read-only backup"
            groups.add(match[1])
            size=(run/"disk"/name).stat().st_size
            assert size=={"wal":0,"shm":32768}[match[2]], "backup sidecar contains an unexpected journal payload"
            sidecars[match[2]]=size
        assert len(groups)==1, "more than one temporary database per acknowledged download"
    if phase in ("post","oldwrite"):
        changed={"stableposter":1,"editedposter":1} if phase=="post" else {"editedposter":2}
        assert {k:[sig,rev+changed.get(k,0)] for k,(sig,rev) in prev["accounts"].items()}==now["accounts"], "user data changed beyond explicit scope version increments"
        scope=dict(prev["scope"]); grants=dict(prev["site_grants"])
        sid=read(run/"expectations.json")["vessel"]["id"]
        for login,step in changed.items():
            scope[login]=["vessel_only",scope.get(login,["",0])[1]+step]
            grants[login]=[sid,"viewer"]
        assert now["scope"]==scope and now["site_grants"]==grants
    deltas={}
    for k in sorted(prev["rows"].keys()|now["rows"].keys()):
        a=collections.Counter(prev["rows"].get(k,[])); b=collections.Counter(now["rows"].get(k,[]))
        if a!=b:
            deltas[k]={"removed":sum((a-b).values()),"added":sum((b-a).values())}
    if phase in ("prior","upgrade","restart","rollback","forward"):
        assert not deltas,(phase,deltas)
    else:
        allowed={"fleet_account_scope","fleet_site_grants","fleet_audit","fleet_operations","users","user_audit","fieldwork_operations","fieldwork_audit","inventory_lists","sqlite_sequence"}
        if phase=="oldwrite":
            allowed.add("recognition_outbox")
            assert deltas.get("recognition_outbox")=={"removed":0,"added":1}
            expected=read(run/"expectations.json")
            db=run/"disk/project/dives.sqlite3"
            with closing(sqlite3.connect(db.as_uri()+"?mode=ro",uri=True)) as c:
                generated=c.execute("SELECT action,actor_id FROM recognition_outbox WHERE source_kind=? AND source_id=?",("inventory",expected["rollback_list"])).fetchall()
                assert generated==[("create_list",expected["identity"]["user_ids"]["admin"])]
        if phase=="post":
            allowed |= NEW_TABLES
        assert not set(deltas)-allowed,(phase,deltas)
        replaceable={"sqlite_sequence","users"}
        if phase=="oldwrite":
            replaceable.add("fleet_account_scope")
        assert all(not d["removed"] or k in replaceable for k,d in deltas.items()),(phase,deltas)
    return {"added_schema_objects":extra,"changes_by_table":deltas,"preexisting_project_files_verified":len(prev["files"]),"new_backup_sidecars_bytes":sidecars,"integrity_check":"ok","foreign_key_violations":0}

def require(response,want=200):
    assert response.status_code==want, (response.request.method,response.request.url.path,response.status_code,response.text[:220])
    return response.json()

def exercise(run, phase, repo, runtime):
    sys.path[:0]=[str(repo),str(runtime),str(runtime/"tests")]
    os.environ.update(WAVELINK_DEPLOYMENT_MODE="COMPANY",COMPANY_ID="corcovado",WAVELINK_MEMBERSHIP_MODE="OFF",WAVELINK_ALERT_EMAIL="OFF")
    from fastapi.testclient import TestClient
    from deploy.company_provision import prepare_company,read_marker
    from deploy.company_runtime import create_company_app,ActivationService
    from app.hosted_config import HostedSettings
    from app.hosted_storage import PreparedProject
    from app import access
    from tests.test_ui139_fleet_http import setup,manifest
    import company_fleet_rollback_records as synthetic_records
    root=run/"disk"; fresh=phase=="seed"
    env=dict(COMPANY_ID="corcovado",COMPANY_NAME="Corcovado",PUBLIC_URL=ORIGIN,INITIALISE_COMPANY="NO",DEMO_PUBLIC_ENTRY="NO",INITIALISE_FICTIONAL_DEMO="NO")
    if fresh:
        assert not root.exists()
        pws={k:secrets.token_urlsafe(32) for k in NAMES}
        write(run/"disposable-logins.json",pws)
        initial,key=secrets.token_urlsafe(32),secrets.token_urlsafe(40)
        env.update(INITIALISE_COMPANY="YES_FIRST_DEPLOY_ONLY",COMPANY_ADMIN_LOGIN="admin",COMPANY_INITIAL_PASSWORD=initial,COMPANY_SETUP_KEY=key)
    else:
        assert root.is_dir()
        pws=read(run/"disposable-logins.json")
    cfg=prepare_company(root,runtime,env)
    st=HostedSettings.from_file(cfg["config"],environ={})
    assert st.project_dir.resolve()==(root/"project").resolve()
    marker=read_marker(root)
    if fresh:
        ActivationService(PreparedProject(st),marker).complete(key,dict(request_id=str(uuid.uuid4()),login_id="admin",temporary_password=initial,new_password=pws["admin"],confirm_password=pws["admin"]))
    else:
        assert cfg["active"]
    app=create_company_app(st,root)
    evidence={}
    with TestClient(app,base_url=ORIGIN,headers={"Host":st.authority,"Origin":ORIGIN,"X-Forwarded-Proto":"https","X-Forwarded-For":"192.0.2.100"},client=("127.0.0.1",35000)) as c:
        assert c.get("/readyz").status_code==200 and c.get("/healthz").status_code==200
        assert c.get("/__demo/public").status_code==404
        store=app.state.core.state.store; accounts=app.state.core.state.accounts
        def login(k):
            r=require(c.post("/api/login",json={"login_id":k,"password":pws[k],"device_id":"fictional-upgrade-"+k}))
            actor=store.session(r["token"])
            return dict(id=actor["user_id"],actor=actor,name=actor["name"],login_id=k,headers={"Authorization":"Bearer "+r["token"],"X-AJ-Hub-ID":st.expected_hub_id})
        roles={"admin":login("admin")}
        admin=roles["admin"]["actor"]
        if fresh:
            for k in NAMES[1:]:
                role="supervisor" if k=="backupsteward" else "technician"
                uid=accounts.create(k,"Fictional "+k,pws[k],role,admin)["id"]
                rights={"toolbox.view","hr.view_own"}
                if k=="backupsteward":
                    rights.add("backups.export")
                if k=="facilitator":
                    rights.add("toolbox.conduct")
                acl=access.read(store,admin,uid)
                access.save(store,admin,uid,{s:s in rights for s in access.KEYS},acl["version"],"Fictional compatibility fixture")
        for k in NAMES[1:]:
            roles[k]=login(k)
        def get(path,who="admin",want=200):
            return require(c.get(path,headers=roles[who]["headers"]),want)
        def action(name,data,who="admin",want=200,area="fleet"):
            return require(c.post("/api/"+area+"/action",headers=roles[who]["headers"],json={"action":name,"op_id":str(uuid.uuid4()),"payload":data}),want)
        def grant(who,mode,grants,revision):
            return action("set_access",dict(user_id=roles[who]["id"],mode=mode,grants=grants,version=revision,confirmed=True,reason="Fictional role continuity check"))
        original={k:roles[k] for k in ORIGINAL_ROLES}
        h=SimpleNamespace(client=c,headers=lambda *args: dict(roles["admin"]["headers"]),admin=admin,accounts=accounts,store=store,project=root/"project",root=root)
        identity={"hub":st.expected_hub_id,"installation":marker["installation_id"],"user_ids":{k:r["id"] for k,r in roles.items()},"approval_proof":store.handovers.digest({"fictional":"approval record","revision":1}),"rights":{k:sorted(s for s,v in access.read(store,admin,roles[k]["id"])["effective_permissions"].items() if v) for k in ("viewer","facilitator")}}
        if fresh:
            e={"history":synthetic_records.seed(h,original),"identity":identity}
            s=setup(h)
            m=manifest(h,s)
            e.update(vessel=s["destination"],manifest_id=m["id"],asset_id=s["box"]["id"])
            grant("historicscope","vessel_only",[{"site_id":e["vessel"]["id"],"role":"viewer"}],0)
        else:
            e=read(run/"expectations.json")
        assert identity==e["identity"],"historical identity or permissions changed"
        assert identity["approval_proof"]!=store.handovers.digest({"fictional":"approval record","revision":2})
        evidence["historical_document_role_checks"]=synthetic_records.verify(h,original,e["history"])
        assert get("/api/fleet/manifests/"+e["manifest_id"])["id"]==e["manifest_id"]
        assert get("/api/fleet/assets/"+e["asset_id"])["item"]["id"]==e["asset_id"]
        sid=e["vessel"]["id"]; ver=e["vessel"]["version"]
        q="?period=custom&start="+DAY+"&end="+DAY
        day_path="/api/fleet/tank-readings"+q+"&site_id="+sid
        balance=dict(site_id=sid,version=ver,day=DAY,contents="fresh_water",unit="m3",opening=20,closing=19,received=4,produced=1,transfer_in=2,transfer_out=1,other_out=0)
        if phase in ("prior","rollback","forward"):
            evidence["generic_backup"]=check_generic_backup(c,roles,phase)
        if phase=="post":
            action("report_position",dict(id=sid,version=ver,revision=0,lat=-19.25,lon=-38.75,observed=DAY+"T12:30Z",source="Fictional bridge report"))
            action("record_tank_reading",dict(site_id=sid,version=ver,tank="Fictional aft tank",contents="fresh_water",quantity=19,unit="m3",method="sounding",observed=DAY+"T12:45Z"))
            for k in ("stableposter","editedposter"):
                grant(k,"vessel_only",[dict(site_id=sid,role="viewer",consumption=True)],0)
                roles[k]=login(k)
            assert action("record_consumption",balance,"stableposter")["used"]==7
            assert action("record_consumption",dict(balance,contents="diesel",unit="L",opening=100,closing=110,received=25,produced=0,transfer_in=0,transfer_out=0,other_out=0),"editedposter")["used"]==15
            assert action("record_consumption",dict(balance,day="2026-10-09"),"historicscope",want=403)
        if phase in ("post","restart","forward"):
            position=next(x for x in get("/api/fleet/positions")["sites"] if x["id"]==sid)["position"]
            result=get(day_path)
            assert position["revision"]==1 and position["lat"]==-19.25 and position["lon"]==-38.75
            assert len(result["history"])==1 and result["history"][0]["quantity"]==19
            assert [result["consumption"][k][0]["used"] for k in ("fresh_water","diesel")]==[7,15]
            aggregate=get("/api/fleet/tank-readings"+q+"&comparison=true")["comparison"][sid]
            assert aggregate=={"fresh_water":{"days":1,"total":7},"diesel":{"days":1,"total":15}}
            saved={"position":position,"reading":result["history"],"consumption":result["consumption"],"comparison":aggregate}
            if phase=="post":
                e["fleet"]=saved
            else:
                assert e["fleet"]==saved
            for k,expected in (("historicscope",False),("stableposter",True),("editedposter",phase!="forward")):
                assert get(day_path,k)["can_record_consumption"] is expected,(phase,k)
            if phase=="forward":
                duplicate=action("record_consumption",balance,"stableposter",want=409)
                assert_expected_error(duplicate,"A balance already exists for this vessel, date and contents.")
                action("record_consumption",dict(balance,day="2026-10-09"),"editedposter",want=403)
                verify_legacy_list(c,roles["admin"]["headers"],e["rollback_list"])
            evidence["fleet_readback"]={"fresh_water_m3":7,"diesel_L":15,"tank_m3":19,"position_revision":1,"stable_posting":True,"edited_posting":phase!="forward"}
        if phase in ("rollback","oldwrite"):
            for path in ("/api/fleet/positions",day_path):
                assert c.get(path,headers=roles["admin"]["headers"]).status_code==404
        if phase=="oldwrite":
            item=action("create_list",dict(name="Fictional rollback inventory",locations=["Fictional base"]),area="inventory")
            e["rollback_list"]=item["id"]
            verify_legacy_list(c,roles["admin"]["headers"],item["id"])
            grant("editedposter","project_user",[],1)
            grant("editedposter","vessel_only",[dict(site_id=sid,role="viewer")],2)
            evidence["old_workflow_write"]="created and read inventory list, revoked and regranted vessel viewing"
        # Scope updates invalidate sessions; a 401 on logout is expected only for that account.
        for k,r in roles.items():
            resp=c.post("/api/logout",headers=r["headers"])
            assert resp.status_code==200 or (resp.status_code==401 and ((phase=="seed" and k=="historicscope") or (phase=="oldwrite" and k=="editedposter"))),(k,resp.status_code)
    if phase in ("seed","post","oldwrite"):
        write(run/"expectations.json",e)
    return evidence

def assert_expected_error(payload,english):
    from app import profile_language
    expected={english,*(profile_language.error_message(english,lang) for lang in ("en","pt-BR"))}
    assert payload.get("error") in expected, ("unexpected error reason",payload.get("error"))


def check_generic_backup(client,roles,phase):
    """Check the precise denial across the supported release languages."""
    from app import export_policy
    fleet_guard=(phase=="forward" or (phase=="rollback" and hasattr(export_policy,"has_fleet_readings")))
    classification="fleet" if fleet_guard else "hr"
    expected=("Full backups containing vessel positions, readings, consumption or posting grants require a project administrator."
              if fleet_guard else "Private HR records and retained evidence limit full database backups to project administrators. Use an authorised HR record view instead.")
    reasons={}
    for path in ("/api/backup/summary","/api/backup?confirm_sensitive=true"):
        response=client.get(path,headers=roles["backupsteward"]["headers"])
        assert response.status_code==403
        assert_expected_error(response.json(),expected)
        reasons[path]=classification
    admin=roles["admin"]["headers"]
    assert client.get("/api/backup/summary",headers=admin).status_code==200
    assert client.get("/api/backup",headers=admin).status_code==428
    archive=client.get("/api/backup?confirm_sensitive=true",headers=admin)
    assert archive.status_code==200
    with zipfile.ZipFile(io.BytesIO(archive.content)) as z:
        assert z.testzip() is None
        with z.open("dives.sqlite3") as db:
            assert db.read(16)==b"SQLite format 3"+bytes([0])
    return {"delegate_summary":403,"delegate_download":403,"reported_restriction":reasons,
            "admin_summary":200,"admin_without_acknowledgement":428,"admin_verified_zip":200}

def verify_legacy_list(c,headers,identifier):
    r=require(c.get("/api/inventory/lists/"+identifier,headers=headers))
    assert r["id"]==identifier and r["name"]=="Fictional rollback inventory"

def selective_guard(run,runtime):
    from app import project_modules
    from app.store import Problem
    db=run/"disk/project/dives.sqlite3"; scratch=run/"old-selective-test.sqlite3"
    assert not scratch.exists()
    with closing(sqlite3.connect(db.as_uri()+"?mode=ro",uri=True)) as src, closing(sqlite3.connect(scratch)) as dst:
        src.backup(dst)
    before=sha(scratch.read_bytes())
    try:
        project_modules.prune_snapshot(scratch,["fleet"])
    except Problem as err:
        assert err.code==409 and "selective export" in str(err),str(err)
    else:
        raise AssertionError("Prior binary accepted unknown tables")
    assert sha(scratch.read_bytes())==before
    return "409, disposable SQLite snapshot unchanged"

def main():
    if len(sys.argv) not in (4,5) or sys.flags.optimize:
        raise SystemExit(__doc__)
    cmd,spec_path,out_dir,*args=sys.argv[1:]
    if cmd not in ("all","baseline","finish","_stage") or (cmd=="_stage")!=bool(args):
        raise SystemExit(__doc__)
    spec_path=Path(spec_path).resolve(strict=True)
    run=Path(out_dir).resolve()
    spec=read(spec_path)
    cache=run/"operator-sources"
    if cmd in ("all","baseline"):
        run.mkdir(parents=True,exist_ok=False)
        cache.mkdir()
        write(run/"fictional-rehearsal.json",{"format":"wavelink-local-fictional-fleet-1"})
    else:
        assert read(run/"fictional-rehearsal.json")=={"format":"wavelink-local-fictional-fleet-1"}
    if cmd=="_stage":
        phase,=args
        version="historical" if phase=="seed" else "previous" if phase in ("prior","rollback","oldwrite") else "candidate"
        revision=spec[version]
        repo=Path(revision["repository"]).resolve(strict=True)
        runtime=Path(revision["runtime"]).resolve(strict=True)
        oid=revision["commit"]
        assert all(not p.is_relative_to(run) and not run.is_relative_to(p) for p in (repo,runtime))
        previous=PHASES.index(phase)-1
        assert not (run/(phase+".json")).exists()
        if previous>=0:
            assert (run/(PHASES[previous]+".json")).exists()
        if phase=="upgrade":
            # Cold copy is a fallback point, never used as the disk for code rollback.
            checkpoint=run/"pre-upgrade-checkpoint"
            assert not checkpoint.exists()
            src=run/"disk"
            shutil.copytree(src,checkpoint)
            digest_files=lambda d:{p.relative_to(d).as_posix():sha(p.read_bytes()) for p in d.rglob("*") if p.is_file()}
            assert digest_files(src)==digest_files(checkpoint)
            write(run/"checkpoint-digests.json",digest_files(checkpoint))
        binary=assert_runtime(repo,runtime,oid,cache)
        evidence=exercise(run,phase,cache/("operator-"+binary["commit"]),runtime)
        if phase=="forward":
            checkpoint=run/"pre-upgrade-checkpoint"
            assert read(run/"checkpoint-digests.json")=={p.relative_to(checkpoint).as_posix():sha(p.read_bytes()) for p in checkpoint.rglob("*") if p.is_file()}
            evidence["cold_preupgrade_fallback"]="unchanged verified checkpoint throughout code rollback; forward path used retained upgraded disk"
        if phase=="rollback":
            evidence["older_selective_export"]=selective_guard(run,runtime)
        after=snapshot(run)
        assert not after["rows"]["sessions"]
        compare=summary_compare(run,phase,after)
        write(run/(phase+"-snapshot.json"),after)
        write(run/(phase+".json"),{"phase":phase,**binary,**compare,"checks":evidence,"sessions_after_logout":0,"status":"pass"})
        print("PASS",phase,oid[:12],len(after["schema"]),"schema objects",flush=True)
        return
    assert cmd in ("all","baseline","finish")
    if cmd=="finish":
        assert (run/"prior.json").exists()
    phases=PHASES if cmd=="all" else PHASES[:2] if cmd=="baseline" else PHASES[2:]
    for phase in phases:
        subprocess.run([sys.executable,"-B",__file__,"_stage",str(spec_path),str(run),phase],check=True)
    if cmd in ("all","finish"):
        write(run/"receipt.json",{"scope":"fresh fictional company, retained SQLite and project files, same host, isolated ASGI processes","phases":[read(run/(phase+".json")) for phase in PHASES]})
if __name__=="__main__":
    main()
