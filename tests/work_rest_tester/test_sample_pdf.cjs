'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm'),path=require('node:path'),{createHash}=require('node:crypto');
const dir=process.argv[2]?path.resolve(process.argv[2]):path.resolve(__dirname,'../../deploy/work_rest_tester');
function load(){
 const fake={globalThis:null,structuredClone,Date,Intl,Map,Set,Uint8Array};fake.globalThis=fake;
 for(const f of ['data.js','policy.js','sample_data.js','pilot_pdf.js'])vm.runInNewContext(fs.readFileSync(path.join(dir,f),'utf8'),fake,{filename:f});
 const {WorkRestSampleData:model,WorkRestPilotPdf:pdf}=fake;const w=model.workspace('meridian','2026-11-23');
 assert.equal(w.actor,undefined);assert.deepEqual([...model.weeks],['2026-11-23','2026-11-16']);
 assert.throws(()=>model.workspace('meridian','2026-11-30'));assert.equal(model.workspace('horizon','2026-11-23').people.length,0);
 const checksum=[],median=w.people.find(p=>p.id==='nila-arden');
 assert.deepEqual([median.workflow.workMinutes,median.workflow.restMinutes,median.workflow.unknownMinutes],[5280,4800,0]);
 for(const language of ['en','pt-BR']){
  const options={workspace:w,weekStart:w.weekStart,personId:median.id,vessel:w.vessel.id,revision:1,language};
  const built=pdf.buildSample(options);assert.match(built.filename,/^wavelink-work-rest-sample-meridian-nila-arden-2026-11-23-r1\.pdf$/);
  assert.throws(()=>pdf.build(options));for(const change of [{vessel:'horizon'},{personId:'unauthorized'},{weekStart:'2026-11-16'},{revision:0}])assert.throws(()=>pdf.buildSample({...options,...change}));
  const other=structuredClone(w);other.people.find(p=>p.id===median.id).workflow.workMinutes++;assert.throws(()=>pdf.buildSample({...options,workspace:other}));
  assert.throws(()=>pdf.buildSample({...options,workspace:{...w,actor:{role:'party-chief',id:'party-chief'}}}));
  checksum.push(createHash('sha256').update(built.bytes).digest('hex'));
 }
 const earlier=model.workspace('meridian','2026-11-16').people.find(p=>p.id==='nila-arden');assert.equal(earlier.workflow.days.filter(d=>d.previousRotation).length,4);
 return checksum;
}
const original=process.env.TZ,results=[];
try{for(const z of ['Pacific/Kiritimati','Pacific/Honolulu','UTC']){process.env.TZ=z;results.push(load());}
 assert.deepEqual(results[0],results[1]);assert.deepEqual(results[0],results[2]);console.log('UTC sample stable in three time zones; source, date, person, vessel, provenance, totals and revision verified.');
}finally{if(original===undefined)delete process.env.TZ;else process.env.TZ=original;}
