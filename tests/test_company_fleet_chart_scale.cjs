'use strict';
// Run against a materialized candidate via WAVELINK_TEST_SOURCE, or the private Fleet source overlay.
const assert = require('node:assert/strict');
const {execFileSync} = require('node:child_process');
const fs = require('node:fs');
const path = require('node:path');
const {test} = require('node:test');
const vm = require('node:vm');

const repo = path.resolve(__dirname, '..');
function chartSource() {
  if (process.env.WAVELINK_TEST_SOURCE) {
    return fs.readFileSync(path.join(process.env.WAVELINK_TEST_SOURCE, 'app/static/fleet.js'), 'utf8');
  }
  return execFileSync(process.env.WAVELINK_TEST_PYTHON || 'python', ['-B', '-c', [
    'from pathlib import Path',
    'from deploy.apply_company_fleet_chart_scale import chart_scale',
    'import sys',
    "sys.stdout.buffer.write(chart_scale(Path('deploy/company_fleet_water.js').read_text(encoding='utf-8')).encode('utf-8'))",
  ].join('\n')], {cwd:repo,encoding:'utf8'});
}
const source = chartSource();
const first = source.indexOf('function fleetConsumptionOverview(');
const last = source.indexOf('function renderConsumption(',first);
assert.ok(first >= 0 && last > first,'materialized chart renderer');
function element(tag,text='') {
  return {tag,textContent:text,attrs:{},dataset:{},children:[],
    setAttribute(key,value) { this.attrs[key] = value; },
    append(...items) { this.children.push(...items); },
    replaceChildren(...items) { this.children = items; }};
}
function draw(locale, water, diesel = []) {
  const context = vm.createContext({Intl,document:{documentElement:{lang:locale},createElementNS:(_,name)=>element(name)},
    fmT:(pt,en)=>locale==='en'?en:pt});
  vm.runInContext(source.slice(first,last), context);
  const root = element('section'), fmt = new Intl.NumberFormat(locale,{maximumFractionDigits:3});
  context.fleetConsumptionOverview(root, kind=>kind==='fresh_water'?water:diesel, fmt, element,
    {from:'2026-11-23',to:'2026-11-25'});
  return root.children[2].children;
}
function plotted(tile) {
  const svg = tile.children.find(child=>child.tag==='svg');
  const ticks = svg.children.filter(child=>child.tag==='text' && child.attrs.x===42);
  const points = svg.children.filter(child=>Object.hasOwn(child.attrs,'data-day'));
  return {ticks:ticks.map(x=>x.textContent),points};
}
for (const locale of ['en','pt-BR']) {
  const format = new Intl.NumberFormat(locale,{maximumFractionDigits:4});
  const compact = new Intl.NumberFormat(locale,{notation:'compact',maximumFractionDigits:1});
  const row = (day,used)=>({day:'2026-11-'+day,used});
  test(locale+' shows positive sub-unit values, halfway ticks, a recorded zero and a missing date',()=>{
    const [water,diesel] = draw(locale,[row('25',0),row('23',.04)],[row('23',.001)]);
    const chart = plotted(water);
    assert.deepEqual(chart.ticks,[.04,.02,0].map(x=>format.format(x)));
    assert.deepEqual(plotted(diesel).ticks,[.001,.0005,0].map(x=>format.format(x)));
    assert.equal(water.children[1].children[0].textContent,format.format(.04)+' m³');
    assert.deepEqual(chart.points.map(p=>[p.tag,p.attrs['data-day']]),
      [['rect','2026-11-23'],['circle','2026-11-25']]);
    assert.ok(chart.points[0].children[0].textContent.includes(format.format(.04)));
  });
  test(locale+' preserves common and large range labels and no-record state',()=>{
    const [common,large] = draw(locale,[row('23',12)],[row('23',12500)]);
    assert.deepEqual(plotted(common).ticks,[20,10,0].map(x=>compact.format(x)));
    assert.deepEqual(plotted(large).ticks,[20000,10000,0].map(x=>compact.format(x)));
    for (const tile of draw(locale,[])) {
      assert.equal(tile.children.some(c=>c.tag==='svg'),false);
      assert.match(tile.children.at(-1).textContent,/no daily balances|sem balanços/i);
    }
  });
}
