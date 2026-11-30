"""The public Work & Rest pane uses native HR controls and the signed Demo capability."""
import json
import os
from hashlib import sha256
from pathlib import Path
import subprocess
import unittest

from deploy.apply_demo_work_rest_hr_tab import hr_tab, PARENT
from deploy.apply_demo_work_rest_readonly import hr_workspace


HERE = Path(__file__).resolve().parents[1]
HELPER = HERE / "deploy" / "demo_work_rest_hr_tab.js"


class PublicHrTab(unittest.TestCase):
    def test_native_hr_tab_contract(self):
        # Exercise the shipped helper with browser primitives and the same local
        # bindings as the real classic HR script. No simulation asset is loaded.
        script = r"""
const assert = require('node:assert/strict'), vm = require('node:vm');
const source = require('node:fs').readFileSync(0, 'utf8');
const visit = '67db5a99-a91b-4df4-a9f8-cac02f2dc64b';
const foreign = '3c965fc7-b51d-4d96-aea3-722a33ac41e0';
const html = (tag='div') => ({
  tag, children:[], dataset:{}, attrs:{}, append(...kids){this.children.push(...kids);},
  replaceChildren(...kids){this.children=kids;}, setAttribute(k,v){this.attrs[k]=v;}
});
function shell({locale='en', path='/', marker='', cap=true, native=true, current=visit, urlId=visit,
                publicMode='1', extra='', direct=false}={}) {
  const nodes={'hr-records':html(), 'hr-pages':html(), 'hr-workspace':{dataset:{},isConnected:true}};
  const lang = (pt,en) => locale==='pt-BR' ? pt : en;
  const q=new URLSearchParams({public_demo:publicMode,browser_workspace:urlId});
  if(marker)q.set('tester',marker);
  const ctx=vm.createContext({window:{WavelinkNativeDemo:{active:()=>native},WavelinkI18n:{locale}},
    Promise, state:{info:{capabilities:{work_rest_tester:cap}}}, location:{pathname:path,search:'?'+q+extra,hash:direct?'#hr/work-rest':'#hr'},
    browserWorkspace:{id:()=>current},URLSearchParams, wtext:lang,
    document:{createElement:html},el:key=>nodes[key],reads:0,draws:0,
    host:nodes['hr-workspace'],view:'calendar',query:'retained filter',page:3,lastHash:direct?'':'#hr',
    directory:direct?null:{},overview:direct?null:{},reading:false,renderOverview(){ctx.draws++;}});
  vm.runInContext(source,ctx);
  vm.runInContext("loadWorkRestSample=()=>new Promise(()=>{});", ctx);
  return {ctx,nodes,run:expr=>vm.runInContext(expr,ctx)};
}
for (const [locale,path] of [['en','/'],['pt-BR','/__demo/native/pt']]) {
  const {run,ctx,nodes}=shell({locale,path});
  assert.equal(run('workRestLabel()'), locale==='en'?'Work & Rest':'Trabalho e descanso');
  assert.equal(run("selectWorkRestSection('work-rest')"),true);
  assert.equal(ctx.location.hash,'#hr/work-rest');
  assert.equal(run('syncWorkRestSection(location.hash,false)'),true);
  assert.equal(ctx.view,'work-rest');assert.equal(ctx.draws,1);
  run('renderWorkRestPanel()');
  const [section]=nodes['hr-records'].children;
  assert.equal('hrWorkRestPanel' in section.dataset,true);
  assert.equal(section.attrs['aria-labelledby'],section.children[0].id);
  const [anchor]=section.children.filter(n=>n.tag==='a');
  assert.equal(anchor.className,'btn secondary');
  assert.equal(anchor.textContent,locale==='en'?'Practice with a separate copy in this tab':'Praticar com uma cópia separada nesta aba');
  assert.ok(section.children.find(n=>'wrsRoot' in n.dataset));
  const url=new URL(anchor.href,'https://demo.example');
  assert.equal(url.pathname,'/__demo/work-rest-test/');
  assert.deepEqual(Array.from(url.searchParams.keys()),['lang','visit','start']);
  assert.equal(url.searchParams.get('lang'),locale);assert.equal(url.searchParams.get('visit'),visit);assert.equal(url.searchParams.get('start'),'1');
  assert.ok(section.children.some(n=>/Unofficial|sem validade oficial/.test(n.textContent)));
  ctx.location.hash='#hr';
  assert.equal(run('syncWorkRestSection(location.hash,false)'),false);
  assert.deepEqual([ctx.view,ctx.query,ctx.page],['calendar','retained filter',3]);
  run("selectWorkRestSection('work-rest')");run('syncWorkRestSection(location.hash,false)');
  assert.equal(run("selectWorkRestSection('reports')"),true);
  assert.equal(ctx.location.hash,'#hr');run('syncWorkRestSection(location.hash,false)');
  assert.deepEqual([ctx.view,ctx.query,ctx.page],['reports','',0]);
}
const direct=shell({direct:true});
assert.equal(direct.run('syncWorkRestSection(location.hash,false)'),false);
assert.equal(direct.ctx.view,'work-rest');
assert.ok(shell({marker:'work-rest'}).run('workRestDestination()'));
for(const bad of [{cap:false},{cap:1},{cap:'true'},{native:false},{path:'/company'},
    {publicMode:'0'},{current:foreign},{urlId:'primary',current:'primary'},
    {extra:'&public_demo=1'},{extra:'&browser_workspace='+foreign}]) {
  const {run,nodes}=shell(bad);assert.equal(run('workRestDestination()'),'');
  run('renderWorkRestPanel()');assert.equal(nodes['hr-records'].children.length,0);
}
const missing=shell();delete missing.ctx.state;assert.equal(missing.run('workRestDestination()'),'');
"""
        subprocess.run([os.environ.get("WAVELINK_TEST_NODE", "node"), "-e", script],
                       input=hr_workspace(HELPER.read_text(encoding="utf-8")).encode(), check=True)

    def test_materialization_against_shipped_hr(self):
        baseline = os.environ.get("WAVELINK_HR_TAB_BASELINE")
        if not baseline:
            self.skipTest("Set WAVELINK_HR_TAB_BASELINE to the materialized parent Demo runtime")
        root = Path(baseline)
        manifest = (root / "RELEASE_FILES.json").read_bytes()
        self.assertEqual(sha256(manifest).hexdigest(), PARENT)
        original = (root / "app/static/hr_workspace.js").read_bytes()
        self.assertEqual(sha256(original).hexdigest(), json.loads(manifest)["files"]["app/static/hr_workspace.js"])
        shell = hr_tab(original.decode("utf-8"))
        self.assertEqual(shell.count("['work-rest',workRestLabel(),Boolean(workRestDestination())]"), 1)
        self.assertIn("available.map(t=>'<option value=", shell)
        self.assertEqual(shell.count("['dashboard','calendar','work-rest','org','people','reports','reviews'].includes(t[0])"), 2)
        self.assertIn("if(selectWorkRestSection(b.dataset.hrTab)||employeeSectionRoute(b.dataset.hrTab))", shell)
        self.assertIn("if(selectWorkRestSection(e.target.value)||employeeSectionRoute(e.target.value))", shell)
        self.assertIn("hash!==workRestHash&&!await readWorkspace", shell)
        self.assertNotIn('workRestTesterLink()', shell)
        self.assertNotIn('tester_store.js', shell)
        self.assertNotIn('<iframe', HELPER.read_text(encoding="utf-8"))
        subprocess.run([os.environ.get("WAVELINK_TEST_NODE", "node"), "--check"],
                       input=shell.encode(), check=True)
