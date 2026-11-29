// The download controls must use the rendered UTC period and revision even if filters hold a draft.
const {test} = require('node:test');
const assert = require('node:assert/strict');
const {readFileSync} = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

function controls(site, revision, download, language='en') {
  function make(tag, label='') {
    return {
      tag, textContent: label, children: [], dataset: {}, isConnected: true,
      append(child) { this.children.push(child); },
      setAttribute(name, value) { this[name] = value; },
      addEventListener(name, fn) { this[name] = fn; }
    };
  }
  const context = vm.createContext({URLSearchParams, download, fmT: (pt, en) => language === 'en' ? en : pt});
  vm.runInContext(readFileSync(path.join(__dirname, '../deploy/company_fleet_report_actions.js'), 'utf8'), context);
  return context.companyFleetReportActions(site, {range:{from:'2020-04-02',to:'2020-04-04'},report_revision:revision}, make);
}

test('scoped file buttons keep the chart revision and block a duplicate in-flight click', async () => {
  for (const [site, index, format] of [['', 0, 'pdf'], ['fleet 1', 1, 'xlsx']]) {
    const calls = [];
    let finish;
    const panel = controls(site, 'chart-revision', (route, filename) => {
      calls.push([route, filename]);
      return new Promise(resolve => { finish = resolve; });
    });
    const button = panel.children[index];
    const started = button.click();
    await button.click();
    assert.equal(button.disabled, true);
    assert.equal(calls.length, 1);
    const url = new URL(calls[0][0], 'https://fixture.invalid');
    assert.equal(url.pathname, '/api/fleet/consumption-report/' + format);
    assert.deepEqual(Object.fromEntries(url.searchParams), {start:'2020-04-02', end:'2020-04-04', revision:'chart-revision', ...(site ? {site_id:site} : {})});
    assert.equal(calls[0][1], 'wavelink-water-fuel-2020-04-02.' + format);
    finish();
    await started;
    assert.equal(button.disabled, false);
    assert.equal(panel.children.at(-1).textContent, '');
  }
});

test('a changed scope offers a localized refresh hint, and missing revisions cannot start downloads', async () => {
  const panel = controls('site', 'previous', async () => {
    throw Object.assign(Error('conflict'), {status:409, data:{report_changed:true}, fleetHandled:true});
  }, 'pt-BR');
  await panel.children[0].click();
  assert.match(panel.children.at(-1).textContent, /Atualize o gráfico/);
  const missing = controls('site', '', () => assert.fail('download attempted without a rendered scope'));
  assert.equal(missing.children[0].disabled, true);
  assert.equal(missing.children[1].disabled, true);
});
