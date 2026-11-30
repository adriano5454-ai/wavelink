'use strict';
const { strict: assert } = require('node:assert');
const { randomUUID } = require('node:crypto');
const { readFileSync, writeFileSync } = require('node:fs');
const { runInNewContext } = require('node:vm');
const path = require('node:path');
const [destination, storeFile, dataFile, policyFile, pdfFile] = process.argv.slice(2);
const { createVisit } = require(path.resolve(storeFile));
function loadData(file) {
  if (file.endsWith('.json')) {
    const fixture = require(path.resolve(file));
    return {workspace:() => ({...fixture,source:{kind:'pinned-fictional-pilot-fixture'}})};
  }
  const context = {structuredClone};
  runInNewContext(readFileSync(file,'utf8'),context);
  return context.WorkRestData;
}
const data = loadData(dataFile);
const policy = global.WorkRestPolicy = require(path.resolve(policyFile));
const pdf = require(path.resolve(pdfFile));
const personId = 'nila-arden', weekStart = '2026-11-23', vessel = 'meridian';
const scope = {vesselId:vessel, weekStart, personId};
const visit = createVisit({data,policy});
const crew = () => visit.client(personId), chief = () => visit.client('party-chief');

function produce(label, workspace) {
  const person = workspace.people.find(p => p.id === personId);
  const options = {workspace, vessel, weekStart, personId, revision:person.revision};
  for (const language of ['en','pt-BR']) {
    const file = pdf.build({...options,language});
    assert.equal(file.filename, 'wavelink-work-rest-simulation-meridian-nila-arden-2026-11-23-r'+person.revision+'.pdf');
    writeFileSync(path.join(destination,label+'-'+language+'.pdf'),file.bytes);
    for (const change of [{vessel:'other'}, {weekStart:'2026-11-16'}, {revision:person.revision+1}])
      assert.throws(() => pdf.build({...options,...change,language}));
    assert.throws(() => pdf.build({...options,workspace:{...workspace,source:{kind:'saved-fictional-pilot'}},language}));
    if (workspace.actor.role === 'crew')
      assert.throws(() => pdf.build({...options,workspace:{...workspace,actor:{...workspace.actor,id:'mira-vale'}},language}));
  }
  return {revision:person.revision,workflow:person.workflow,signoffs:person.signoffs,reviews:person.reviews};
}
function change(client, action, expectedVersion, fields = {}) {
  return client.command({...scope, action, expectedVersion, operationId:randomUUID(), ...fields});
}
async function run() {
  const samples = {};
  samples.initial = produce('initial',await crew().workspace());
  const added = await change(crew(),'add',0,{activity:'callout',start:'2026-11-23T23:15Z',end:'2026-11-24T00:15Z',note:'Simulado A'});
  const id = added.people[0].history[0].eventId;
  await change(crew(),'submit',1,{acknowledgeMissing:true});
  samples.approved = produce('approved', await change(chief(),'approve',2));
  await change(chief(),'reopen',3,{reason:'Recheck UTC crossing'});
  samples.corrected = produce('corrected',await change(crew(),'correct',4,{eventId:id,activity:'callout',start:'2026-11-23T23:45Z',end:'2026-11-24T01:15Z',note:'Simulado B',reason:'Correção do horário'}));
  samples.resubmitted = produce('resubmitted',await change(crew(),'submit',5,{acknowledgeMissing:true}));
  samples.reapproved = produce('reapproved',await change(chief(),'approve',6));
  const other = createVisit({data,policy}).client(personId);
  samples.other = produce('other',await other.workspace());
  writeFileSync(path.join(destination,'expected.json'), JSON.stringify(samples));
}
run().catch(e=>{console.error(e);process.exitCode=1;});