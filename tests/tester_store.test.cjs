"use strict";
const {test} = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const {randomUUID,createHash} = require("node:crypto");
const assets = process.env.WR_TESTER_ASSETS || path.resolve(__dirname,"../deploy/work_rest_tester");
const storePath = process.env.WR_TESTER_STORE || path.join(assets,"tester_store.js");
const {createVisit} = require(storePath);
const policy = require(process.env.WR_TESTER_POLICY || path.join(assets,"policy.js"));
const context = {structuredClone};
vm.runInNewContext(fs.readFileSync(process.env.WR_TESTER_DATA || path.join(assets,"data.js"),"utf8"),context);
const data = context.WorkRestData;
const fixture = data.workspace("meridian","2026-11-23");
function canonical(object) {
  if (Array.isArray(object)) return object.map(canonical);
  if (object && typeof object === "object")
    return Object.fromEntries(Object.keys(object).sort().map(key=>[key,canonical(object[key])]));
  return object;
}
const create = options => createVisit({data,policy,...options});
const body = (personId,action,expectedVersion,details={}) => ({vesselId:"meridian",weekStart:"2026-11-23",
  personId,action,expectedVersion,operationId:randomUUID(),...details});
const entry = (start="2026-11-26T23:30Z",end="2026-11-27T01:30Z",activity="callout") => ({start,end,activity});
const person = (view,id) => view.people.find(p=>p.id===id);
const nila = "nila-arden", oren="oren-north", mira="mira-vale", chief="party-chief";
const reject = (p,code,status) => assert.rejects(p,e=>e.code===code && e.status===status);
const storage = initial => {
  const entries = new Map(initial);
  return {entries, getItem:k=>entries.get(k)??null, setItem:(k,v)=>entries.set(k,String(v)), removeItem:k=>entries.delete(k)};
};

test("pinned Meridian data parity, real lookback, no archive signatures, scoped totals and snapshots",async()=>{
  // Independent hash of the Meridian projection of the 05990b0 fixture, excluding release-envelope metadata.
  const {vessel,people,weekStart,weekEnd,zone} = fixture;
  const projection = JSON.stringify(canonical({vessel,people,weekStart,weekEnd,zone}));
  assert.equal(createHash("sha256").update(projection).digest("hex"),"2028fe188c4ba4801c383531d46a71346e0a993b737952429756fe03117aeb76");
  const v=create(), reviewer=v.client(chief), w=await reviewer.workspace();
  assert.equal(w.source.kind,"tester-simulation");
  assert.deepEqual(w.people.map(p=>[p.id,p.workflow.workMinutes,p.workflow.restMinutes,p.workflow.unknownMinutes,p.workflow.offRosterMinutes]),[
    [mira,3000,4200,0,2880],[nila,5280,4800,0,0],[oren,4320,4320,1440,0],["vera-brook",3180,3900,120,2880]]);
  assert.equal(w.people.reduce((n,p)=>n+p.actual.length,0),99);
  for(const p of w.people) {
    assert.equal(p.revision,0); assert.equal(p.history.length,0); assert.equal(p.reviews.length,0);
    assert.equal(p.signoffs.crew,null);assert.equal(p.signoffs.master,null);
    assert.deepEqual(p.plan,fixture.people.find(f=>f.id===p.id).plan);
    assert.ok(p.actual.every(a=>!a.editable));
  }
  w.people[0].plan.length=0; w.people[0].workflow.days[0].workMinutes=12345;
  const stable=await reviewer.workspace();
  assert.ok(stable.people[0].plan.length); assert.notEqual(stable.people[0].workflow.days[0].workMinutes,12345);
  const own=await v.client(nila).workspace(); assert.deepEqual(own.people.map(p=>p.id),[nila]);
  assert.ok(own.people[0].actual.some(a=>!a.editable && a.start<"2026-11-23"));
});

test("persona, actor, command, vessel and week scope stay in the fictional workspace",async()=>{
  const v=create(); assert.throws(()=>v.client("guest"),{code:"named-pilot-session-required"});
  const c=v.client(nila);
  await reject(c.workspace("other","2026-11-23"),"pilot-scope-not-found",404);
  await reject(c.command(body(oren,"submit",0)),"pilot-person-not-found",404);
  await reject(c.command(body(nila,"approve",0)),"pilot-action-forbidden",403);
  await reject(c.command(body(nila,"submit",0,{actor:"party-chief"})),"invalid-command-fields",422);
  await reject(c.command(body(nila,"submit",0,{operationId:"local"})),"invalid-operation-id",422);
  const r=v.client(chief); await reject(c.command(body(nila,"submit",0)),"inactive-tester-persona",403);
  await reject(r.command(body(nila,"add",0,entry())),"pilot-action-forbidden",403);
  await reject(r.command(body(nila,"approve",0)),"invalid-transition",409);
  v.end(); await reject(r.workspace(),"tester-visit-ended",410);
});

test("one cross-midnight interruption; independent conflict, no-op, and retry protection",async()=>{
  const v=create(), c=v.client(nila), initial=person(await c.workspace(),nila);
  const add=body(nila,"add",0,{...entry(),note:"Practice"});
  const first=person(await c.command(add),nila), inserted=first.history[0].after;
  assert.equal(inserted.source,"tester-simulation");assert.equal(inserted.revision,1);
  assert.equal(first.actual.length,initial.actual.length+1);
  assert.equal(first.workflow.restMinutes,4680);assert.equal(first.workflow.workMinutes,5400);
  assert.deepEqual(first.workflow.days.slice(3,5).map(d=>d.restMinutes),
    initial.workflow.days.slice(3,5).map((d,i)=>d.restMinutes-[30,90][i]));
  assert.deepEqual(person(await c.command({...add}),nila).history,first.history);
  await reject(c.command({...add,note:"Changed"}),"operation-id-reused",409);
  await reject(c.command(body(nila,"add",1,entry())),"overlapping-actual",409);
  const revise=body(nila,"correct",1,{...entry("2026-11-26T23:45Z","2026-11-27T01:15Z"),eventId:inserted.id,reason:"Practice correction"});
  await reject(c.command({...revise,reason:" "}),"reason-required",422);
  const p=person(await c.command(revise),nila);
  assert.deepEqual(p.history[1].before,inserted);assert.equal(p.history[1].after.id,inserted.id);
  assert.equal(p.history[1].after.note,"Practice");assert.equal(p.history[1].after.revision,2);
  assert.equal(p.workflow.restMinutes,4710);assert.equal(p.workflow.workMinutes,5370);
  const unchanged={...revise,start:"2026-11-26T23:45:00.000Z",operationId:randomUUID(),expectedVersion:2};
  await reject(c.command(unchanged),"unchanged-actual",409);
  await reject(c.command({...unchanged,reason:"different reason",operationId:randomUUID()}),"unchanged-actual",409);
  assert.equal(person(await c.command(add),nila).revision,2);
  p.history[1].before.note="Overwritten in returned view";
  assert.equal(person(await c.workspace(),nila).history[1].before.note,"Practice");
});

test("ordinary overlap versus valid interruption; atomic UTC/assignment/week boundaries",async()=>{
  const v=create(), c=v.client(mira);
  for(const [a,err] of [
    [entry("2026-11-22T23:30Z","2026-11-23T00:30Z"),"outside-pilot-week"],
    [entry("2026-11-29T23:30Z","2026-11-30T00:30Z"),"outside-pilot-week"],
    [entry("2026-11-27T23:30Z","2026-11-28T00:30Z"),"outside-vessel-assignment"],
    [entry("2026-11-31T00:00Z","2026-11-31T00:30Z"),"invalid-utc-minute"],
    [entry("2026-11-24T00:00:10Z","2026-11-24T00:30Z"),"invalid-utc-minute"],
    [entry("2026-11-24T00:30Z","2026-11-24T00:00Z"),"invalid-interval"],
  ]) await reject(c.command(body(mira,"add",0,a)),err,422);
  await reject(c.command(body(mira,"add",0,entry("2026-11-23T01:00Z","2026-11-23T01:30Z","routine"))),"overlapping-actual",409);
  assert.equal(person(await c.workspace(),mira).history.length,0);
  assert.equal(person(await c.command(body(mira,"add",0,entry("2026-11-27T23:30Z","2026-11-28T00:00Z"))),mira).revision,1);
  const c2=v.client(nila);
  const end=person(await c2.command(body(nila,"add",0,entry("2026-11-29T23:30Z","2026-11-30T00:00Z"))),nila);
  assert.equal(end.history[0].after.end,"2026-11-30T00:00:00Z");
  const prev=end.actual.find(e=>e.start<"2026-11-23");
  await reject(c2.command(body(nila,"correct",1,{...entry(),eventId:prev.id,reason:"Practice"})),"pilot-event-not-found",404);
});

test("serialized concurrent writes, independent idempotency and recoverable stale draft",async()=>{
  const v=create(), c=v.client(oren);
  const choose=body(oren,"add",0,entry("2026-11-26T01:00Z","2026-11-26T02:00Z","rest"));
  const next=body(oren,"add",0,entry("2026-11-26T02:00Z","2026-11-26T03:00Z","rest"));
  const attempts=await Promise.allSettled([c.command(choose),c.command(next)]);
  assert.equal(attempts[0].status,"fulfilled");assert.equal(attempts[1].reason.code,"stale-version");
  assert.equal(person(await c.command(choose),oren).history.length,1);
  const retried=person(await c.command({...next,expectedVersion:1}),oren);
  assert.equal(retried.workflow.unknownMinutes,1320);assert.equal(retried.revision,2);
});

test("incomplete submission, return, reapproval and auditable simulated marks",async()=>{
  const v=create(); let c=v.client(oren);
  await reject(c.command(body(oren,"submit",0)),"acknowledge-missing-required",422);
  await reject(c.command(body(oren,"submit",0,{acknowledgeMissing:"yes"})),"invalid-missing-acknowledgement",422);
  const submit=body(oren,"submit",0,{acknowledgeMissing:true});
  const submitted=person(await c.command(submit),oren);
  assert.equal(submitted.history[0].unknownMinutes,1440);assert.equal(submitted.signoffs.crew.source,"tester-simulation");
  assert.equal(submitted.workflow.unknownMinutes,1440);
  await reject(c.command(body(oren,"add",1,entry())),"week-is-locked",409);
  let r=v.client(chief);
  await reject(r.command(body(oren,"return",1,{reason:" "})),"reason-required",422);
  const returned=person(await r.command(body(oren,"return",1,{reason:"Recheck missing records"})),oren);
  assert.equal(returned.workflow.status,"returned");assert.equal(returned.signoffs.crew,null);
  c=v.client(oren); await c.command(body(oren,"submit",2,{acknowledgeMissing:true}));
  r=v.client(chief); const approved=person(await r.command(body(oren,"approve",3)),oren);
  assert.deepEqual(approved.reviews.map(mark=>[mark.revision,mark.current]),[[1,false],[3,true],[4,true]]);
  assert.equal(approved.workflow.unknownMinutes,1440);
  assert.equal(approved.signoffs["party-chief"].reviewerName,"Alba Reis");
  const reopened=person(await r.command(body(oren,"reopen",4,{reason:"Practice recheck"})),oren);
  assert.ok(reopened.reviews.every(mark=>!mark.current));
  c=v.client(oren); const p=person(await c.command(submit),oren);
  assert.equal(p.history.length,5);assert.equal(p.workflow.status,"returned");
});

test("reload only restores same UUID, exact history, persona, operations and approvals",async()=>{
  const tab=storage(),visitId=randomUUID(),first=create({visitId,storage:tab,resume:false});
  assert.equal(first.restoredPersona(),null);assert.equal(tab.entries.size,0);
  const c=first.client(nila);const draft=body(nila,"add",0,entry());
  await c.command(draft);await c.command(body(nila,"submit",1));
  const author=first.client(chief);const review=body(nila,"approve",2);
  const a=await author.command(review);
  const reloaded=create({visitId,storage:tab,resume:true});
  assert.equal(reloaded.persistence(),"tab");assert.equal(reloaded.restoredPersona(),chief);
  assert.deepEqual(await reloaded.client(chief).workspace(),a);
  assert.deepEqual(await reloaded.client(chief).command(review),a);
  const copy=storage(tab.entries), other=create({visitId,storage:copy,resume:false});
  assert.equal(other.restoredPersona(),null); assert.equal(copy.entries.size,0);
  assert.equal(person(await other.client(nila).workspace(),nila).revision,0);
  const wrong=create({visitId:randomUUID(),storage:storage(tab.entries),resume:true});
  assert.equal(wrong.restoredPersona(),null);
  const foreign=storage(tab.entries);const open=create({visitId,storage:foreign,resume:false});
  assert.equal(open.restoredPersona(),null);
  // An unactivated copied tab must not resurrect its opener's checkpoint after an immediate hard reload.
  const copyReload=create({visitId,storage:foreign,resume:true});
  assert.equal(copyReload.restoredPersona(),null);
  assert.equal(person(await copyReload.client(nila).workspace(),nila).revision,0);
  const r=reloaded.client(chief);reloaded.end();assert.equal(tab.entries.size,0);
  await reject(r.workspace(),"tester-visit-ended",410);
});

test("corrupt, foreign and unavailable checkpoints never generate an endorsement or lose a current edit",async()=>{
  const store=storage(),visitId=randomUUID();const first=create({visitId,storage:store});
  await first.client(nila).command(body(nila,"submit",0));const [k,rawSnapshot]=[...store.entries][0];
  const damaged=JSON.parse(rawSnapshot);damaged.ledger.push({actorId:chief,cmd:body(nila,"approve",99),at:new Date().toISOString()});
  store.setItem(k,JSON.stringify(damaged));
  const fresh=create({visitId,storage:store,resume:true});
  assert.equal(fresh.restoredPersona(),null);assert.equal(store.entries.size,0);
  assert.equal(person(await fresh.client(chief).workspace(),nila).revision,0);
  const denied={getItem(){throw Error("blocked");},removeItem(){throw Error("blocked");},setItem(){throw Error("blocked");}};
  const memory=create({visitId,storage:denied,resume:true});
  const edit=person(await memory.client(nila).command(body(nila,"add",0,entry())),nila);
  assert.equal(edit.revision,1);assert.equal(memory.persistence(),"memory");
  const full=storage(),partial=create({visitId,storage:full});
  const c=partial.client(nila); full.setItem=()=>{throw Error("quota");};
  assert.equal(person(await c.command(body(nila,"add",0,entry())),nila).revision,1);
  assert.equal(full.entries.size,0);assert.equal(partial.persistence(),"memory");
  const noVisit=create({storage:store});assert.equal(noVisit.persistence(),"memory");
});

test("browser asset runs without network, accounts, cookies, shared storage, Node, or a DOM",async()=>{
  const context={};
  for(const key of ["fetch","XMLHttpRequest","WebSocket","localStorage","sessionStorage","document","navigator","indexedDB"])
    Object.defineProperty(context,key,{get(){throw Error("unexpected global access "+key)}});
  vm.runInNewContext(fs.readFileSync(storePath,"utf8"),context);
  const isolated=context.WorkRestTesterStore.createVisit({data,policy});
  const result=await isolated.client(nila).command(body(nila,"submit",0));
  assert.equal(result.people[0].workflow.status,"submitted");assert.equal(isolated.persistence(),"memory");
  assert.throws(()=>createVisit({data:{workspace:()=>({...fixture,source:{kind:"live"}})},policy}),{code:"wrong-fictional-seed"});
});
