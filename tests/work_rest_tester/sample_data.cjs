'use strict';

const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const test = require('node:test');
const deploy = path.resolve(__dirname, '../../deploy');
const assets = path.join(deploy, 'work_rest_tester');

globalThis.WorkRestPolicy = require(path.join(assets, 'policy.js'));
require(path.join(assets, 'data.js'));
require(path.join(assets, 'sample_data.js'));
const pdf = require(path.join(assets, 'pilot_pdf.js'));
const {workspace} = globalThis.WorkRestSampleData;
const week = '2026-11-23';
const alias = id => id.split('-')[0];

test('canonical onboard minutes balance for each named week record', () => {
  const view = workspace('meridian', week);
  assert.equal(view.source.kind, 'fictional-sample');
  assert.equal(view.actor, undefined);
  assert.equal(view.zone, 'UTC');
  const totals = {};
  for (const person of view.people) {
    const {status, workMinutes, restMinutes, unknownMinutes, offRosterMinutes, days} = person.workflow;
    totals[alias(person.id)] = [status, workMinutes, restMinutes, unknownMinutes, offRosterMinutes];
    assert.equal(days.length, 7);
    for (const day of days) {
      assert.equal(day.workMinutes + day.restMinutes + day.unknownMinutes + day.offRosterMinutes, 1440);
    }
    for (const field of ['workMinutes','restMinutes','unknownMinutes','offRosterMinutes','plannedMinutes']) {
      assert.equal(days.reduce((n,day) => n + day[field], 0), person.workflow[field]);
    }
  }
  assert.deepEqual(totals, {
    mira:['recorded',3000,4200,0,2880], nila:['recorded',5280,4800,0,0],
    oren:['incomplete',4320,4320,1440,0], vera:['incomplete',3180,3900,120,2880]
  });
});

test('a confirmed call-out and drill interrupt rest once; gaps stay separate from plans and days off roster', () => {
  const people = workspace('meridian', week).people;
  const find = id => people.find(person => alias(person.id) === id);
  const nila = find('nila');
  assert.deepEqual(nila.result.segments.filter(seg => ['drill','callout'].includes(seg.kind))
    .map(seg => [seg.kind, (Date.parse(seg.end) - Date.parse(seg.start)) / 60000]), [['drill',60],['callout',180]]);
  assert.ok(nila.result.warnings.some(w => w.code === 'drill_disturbance'));
  assert.ok(nila.result.warnings.some(w => w.code === 'callout_recovery'));
  assert.ok(!nila.result.warnings.some(w => w.code === 'conflicting_records'));
  const missing = find('oren').workflow.days.find(d => d.date === '2026-11-26');
  assert.deepEqual([missing.status,missing.plannedMinutes,missing.workMinutes,missing.restMinutes,missing.unknownMinutes],
                   ['assigned',720,0,0,1440]);
  assert.equal(find('vera').workflow.days.find(d => d.date === '2026-11-28').unknownMinutes,120);
  assert.deepEqual(find('mira').workflow.days.filter(d => d.status === 'outside-assignment').map(d => d.date), ['2026-11-28','2026-11-29']);
});

test('selecting earlier week gives only archived people and exposes previous-rotation provenance', () => {
  const earlier = workspace('meridian', '2026-11-16');
  assert.deepEqual(earlier.people.map(p => p.id), ['mira-vale','nila-arden']);
  assert.equal(earlier.weekEnd, '2026-11-22');
  const nila = earlier.people.find(p => p.id === 'nila-arden');
  assert.equal(nila.workflow.restMinutes,5040);
  assert.equal(nila.workflow.unknownMinutes,0);
  assert.deepEqual(nila.workflow.days.filter(d => d.previousRotation).map(d => d.date),
    ['2026-11-16','2026-11-17','2026-11-18','2026-11-19']);
});

test('scope changes start from an independent fixture and empty scopes contain no other vessel data', () => {
  for (const start of WorkRestSampleData.weeks) assert.deepEqual(workspace('horizon',start).people, []);
  for (const invalid of [['other', week],['meridian','2026-11-30']]) assert.throws(() => workspace(...invalid),RangeError);
  const first = workspace('meridian',week);
  first.people[0].actual.length = 0;
  first.people[0].name = 'Changed in an isolated projection';
  const next = workspace('meridian',week);
  assert.ok(next.people[0].actual.length > 0);
  assert.equal(next.people[0].name, 'Mira Vale');
});

test('sample-only PDF binds source, person, calculation, dates, revision and vessel without a practice actor', () => {
  const view = workspace('meridian',week);
  const options = {workspace:view, vessel:'meridian', weekStart:week, personId:'oren-north', revision:1, language:'en'};
  for (const language of ['en','pt-BR']) {
    const file = pdf.buildSample({...options, language});
    assert.equal(Buffer.from(file.bytes).subarray(0,5).toString(), '%PDF-');
    assert.match(file.filename,/sample-meridian-oren-north-2026-11-23-r1/);
  }
  for (const patch of [{personId:'unspecified'}, {vessel:'horizon'}, {weekStart:'2026-11-16'}, {revision:2},
                       {workspace:{...view,source:{kind:'tester-simulation'}}}, {workspace:{...view,actor:{role:'party-chief'}}}]) {
    assert.throws(() => pdf.buildSample({...options, ...patch}));
  }
  assert.throws(() => pdf.build(options));
  const changed = structuredClone(view);
  changed.people.find(p => p.id === 'oren-north').workflow.unknownMinutes++;
  assert.throws(() => pdf.buildSample({...options,workspace:changed}));
});

test('lazy asset retry preserves loaded or pending siblings, including the stylesheet', async () => {
  const loads = [];
  const document = {
    createElement:() => ({remove(){this.removed=true;}}),
    head:{append(asset){loads.push(asset);}}
  };
  const ctx = vm.createContext({document});
  vm.runInContext(fs.readFileSync(path.join(deploy,'demo_work_rest_sample_panel.js'),'utf8'),ctx);
  assert.equal(loads.length,0);
  const first = ctx.loadWorkRestSample();
  assert.equal(loads.length,6);
  const failed = loads.find(x => x.src?.endsWith('/sample.js'));
  const style = loads.find(x => x.rel === 'stylesheet');
  for (const asset of loads) if (asset !== failed && asset !== style) asset.onload();
  failed.onerror();
  await assert.rejects(first);
  const retry = ctx.loadWorkRestSample();
  assert.equal(failed.removed,true);
  assert.equal(loads.length,7);
  assert.equal(loads[6].src,failed.src);
  style.onload();
  loads[6].onload();
  await retry;
  await ctx.loadWorkRestSample();
  assert.equal(loads.length,7);
});
