/* Run with node tests/company_mobile_toolbox_read.cjs <assembled runtime>.
   Use its actual reader and dialog guard with a deterministic fictional list. */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const runtime = process.argv[2];
if (!runtime) throw new Error('Supply the assembled WaveLink runtime directory');
const source = name => fs.readFileSync(path.join(runtime, 'app/static', name), 'utf8').replace(/\r\n/g, '\n');
const field = source('fieldwork.js');
const start = field.indexOf('async function openToolbox(');
const end = field.indexOf('async function open({', start);
assert.ok(start >= 0 && end > start, 'Toolbox reader not found');
const read = field.slice(start, end).trim();
const guard = source('toolbox_ui.js');

async function check(kind) {
  const state = {hub_id:'fixture', auth:{person:{user_id:'reader'}, token:'fictional'}};
  const location = {hash:'#toolbox'};
  const original = {id:'A', title:'Original'}, updated = {id:'A', title:'Updated'};
  const dialogs = [], sheet = {}, dlg = {open:false};
  const document = {
    body:{classList:{contains:name => name === 'wl-company-account' && kind !== 'non-company'}},
    getElementById:() => null,
    querySelector:() => dialogs[0],
    querySelectorAll:() => dialogs,
  };
  // The preview is mounted under the list, outside the body and editor nodes being observed.
  const MutationObserver = class { observe() {} takeRecords() { return [] } };
  const host = {dataset:{fwRoute:'fixture:reader|#toolbox'}};
  const selectors = {
    '.tb-workspace':host,
    '#tb-results [aria-current="true"]':{dataset:{toolboxId:'A'}},
    '.tb-preview-layout > dialog.tb-talk-preview[open]':sheet,
  };
  const root = {firstElementChild:host, querySelector:selector => selectors[selector] || null};
  const history = {state:{routeIndex:2, tbPreview:{scope:'here', id:'A'}}, replaceState(next){this.state=next}};
  const window = {history};
  const __wl118 = {t:value=>value};
  const previewScope = 'here', talkOrigin = null;
  eval('"use strict";' + guard);
  const AJToolboxUI = window.AJToolboxUI;
  const owner = AJToolboxUI.capture();
  let toolboxViewKey = AJToolboxUI.key(), toolboxEpoch = 0;
  let lastResponse = toolboxViewKey + location.hash + JSON.stringify({talks:[original]});
  const pageBusy = () => false, permission = () => true, message = error => error.message;
  const painted = [], notices = [];
  const toolboxHome = data => painted.push(data.talks);
  const toolboxReadNotice = () => false;
  const toolboxNotice = (value, denied=false) => {if(value)notices.push(denied ? 'denied' : 'interrupted')};
  async function api(endpoint) {
    assert.equal(endpoint, '/api/toolbox');
    dialogs.push(sheet);
    if (kind === 'editor') dlg.open = true;
    if (kind === 'other-dialog') dialogs.push({});
    if (kind === 'different-history') history.state.tbPreview.scope = 'elsewhere';
    if (kind === 'denied') throw Object.assign(new Error('Access denied'), {status:403});
    return {talks:kind === 'removed' ? [] : [kind === 'updated' ? updated : original]};
  }
  await eval('(' + read + ')')();
  assert.equal(history.state.routeIndex, 2, kind);
  assert.throws(() => owner.before(), /Toolbox view changed/, kind+' must still protect edits');
  if (kind === 'same' || kind === 'updated' || kind === 'removed') {
    assert.deepEqual(notices, [], kind);
    assert.deepEqual(painted, kind === 'same' ? [] : [kind === 'updated' ? [updated] : []], kind);
    assert.equal(!!history.state.tbPreview, kind !== 'removed', kind);
  } else if (kind === 'denied') {
    assert.deepEqual(notices, ['denied'], kind);
    assert.deepEqual(painted, [], kind);
    assert.equal(history.state.tbPreview, undefined, kind);
  } else {
    assert.deepEqual(notices, ['interrupted'], kind);
    assert.deepEqual(painted, [], kind);
    assert.ok(history.state.tbPreview, kind);
  }
}
(async()=>{
  const cases = ['updated','same','removed','denied','editor','other-dialog','different-history','non-company'];
  for (const kind of cases) await check(kind);
  console.log(cases.length+' fictional Toolbox read cases passed');
})().catch(error=>{console.error(error);process.exitCode=1});
