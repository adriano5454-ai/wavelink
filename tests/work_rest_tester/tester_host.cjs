/* Browser acceptance for the public simulation host. A loopback fixture supplies the signed gate's expiry marker. */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const http = require('node:http');
const path = require('node:path');
const {randomUUID} = require('node:crypto');
const {chromium} = require('playwright-core');
const base = '/__demo/work-rest-test/';
const files = ['index.html','host.css','work_rest.css','pilot.css','host.js','data.js','policy.js','pilot.js','pilot_pdf.js','tester_store.js'];
const assets = path.resolve(process.argv[2] || path.join(__dirname,'../../deploy/work_rest_tester'));
const read = name => fs.readFileSync(path.join(assets,name),'utf8');
const source = Object.fromEntries(files.map(name=>[name,read(name)]));
const marker = '<meta name="wavelink-visit-expires" content="0">';
assert.equal(source['index.html'].split(marker).length,2);
const seen=[], expiring=new Set();
const server=http.createServer((req,res)=>{
  const u=new URL(req.url,'http://127.0.0.1');
  const file=u.pathname.slice(base.length)||'index.html';
  seen.push([req.method,u.pathname]);
  if((req.method==='GET'||req.method==='HEAD')&&u.pathname.startsWith(base)&&files.includes(file)){
    const expiry=Math.floor(Date.now()/1000)+(expiring.has(u.searchParams.get('visit'))?4:3600);
    res.writeHead(200,{'Content-Type':(file.endsWith('.js')?'text/javascript':file.endsWith('.css')?'text/css':'text/html')+'; charset=utf-8',
      'Cache-Control':'no-store','Content-Security-Policy':"default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src data:; connect-src 'none'; object-src 'none'; base-uri 'none'; form-action 'none'"});
    res.end(req.method==='HEAD'?'':file==='index.html'?source[file].replace(marker,marker.replace('"0"','"'+expiry+'"')):source[file]);return;
  }
  if(['/', '/__demo/native/pt','/__demo/public'].includes(u.pathname)){
    const params=new URLSearchParams({lang:u.pathname==='/__demo/native/pt'?'pt-BR':'en',visit:u.searchParams.get('browser_workspace')||randomUUID()});
    params.set('start','1');
    res.writeHead(200,{'Content-Type':'text/html','Referrer-Policy':'same-origin'});
    res.end('<a id="launch" href="'+base+'?'+params+'">Enter</a>');return;
  }
  res.writeHead(404);res.end();
});
const listen=()=>new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));
(async()=>{
  await listen();
  const origin='http://127.0.0.1:'+server.address().port;
  const browser=await chromium.launch({headless:true,executablePath:process.env.WAVELINK_TEST_CHROMIUM});
  try{
    function assertReturn(href,lang,visit){
      const u=new URL(href);
      assert.equal(u.origin,origin);
      assert.equal(u.pathname,lang==='pt-BR'?'/__demo/native/pt':'/');
      assert.equal(u.hash,'#hr/work-rest');
      assert.deepEqual([...u.searchParams].sort(),[['browser_workspace',visit],['public_demo','1'],['visit_language',lang]]);
    }
    for(const [lang,width] of [['en',1280],['pt-BR',390]]){
      const ctx=await browser.newContext({viewport:{width,height:900},serviceWorkers:'block'});
      const page=await ctx.newPage(), external=[],errors=[];
      await ctx.route('**/*',r=>{
        const u=new URL(r.request().url());
        if(u.origin!==origin){external.push(u.origin);return r.abort();}
        return r.continue();
      });
      page.on('pageerror',e=>errors.push(e.message));
      page.setDefaultTimeout(4500);
      const h=(key,pg=page)=>pg.locator('[data-wrt-'+key+']');
      const pilot=(key,val)=>page.locator('[data-wrp-'+key+(val===undefined?'':'="'+val+'"')+']');
      const onceDialog=(accept)=>page.once('dialog',d=>accept?d.accept():d.dismiss());
      const role=async id=>{await h('role').selectOption(id);await h('switch').click();await h('actor').filter({hasText:id==='party-chief'?'Alba Reis':id==='oren-north'?'Oren North':'Nila Arden'}).waitFor();};
      const id=randomUUID(),entry=origin+base+'?lang='+lang+'&visit='+id;
      await page.goto(entry);assert.equal(await h('start').isVisible(),true);
      assert.equal(await pilot('add').count(),0);assert.equal(await h('controls').isVisible(),false);
      assert.equal(await page.locator('html').getAttribute('lang'),lang);
      assert.equal(await page.locator('input[type=password]').count(),0);
      await h('start').click();assert.equal(await h('switch').isDisabled(),true);
      await role('oren-north');assert.equal(await pilot('member').count(),1);
      assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true);
      await pilot('day').selectOption('2026-11-26');await pilot('add').click();
      await pilot('activity').selectOption('callout');await pilot('start').fill('2026-11-26T23:30');await pilot('end').fill('2026-11-27T00:30');
      await pilot('note').fill('Local visit only');
      await page.reload();await pilot('form','add').waitFor();
      assert.equal(await pilot('start').inputValue(),'2026-11-26T23:30');
      assert.equal(await pilot('end').inputValue(),'2026-11-27T00:30');
      assert.equal(await pilot('note').inputValue(),'Local visit only');
      const cloneEvent=ctx.waitForEvent('page');await page.evaluate(url=>window.open(url,'_blank'),entry);
      const clone=await cloneEvent;await h('start',clone).click();await h('role',clone).selectOption('oren-north');await h('switch',clone).click();
      await clone.locator('[data-wrp-revision="0"]').waitFor();assert.equal(await clone.locator('[data-wrp-form]').count(),0);
      await clone.close();assert.equal(await pilot('note').inputValue(),'Local visit only');
      await h('role').selectOption('party-chief');onceDialog(false);await h('switch').click();
      assert.equal(await pilot('note').inputValue(),'Local visit only');assert.equal(await h('role').inputValue(),'oren-north');
      await pilot('save').click();await pilot('revision','1').waitFor();
      await pilot('day').selectOption('2026-11-26');
      const original=page.locator('.wrp-source-list li').filter({hasText:'Local visit only'}).locator('[data-wrp-correct]');
      const eventId=await original.getAttribute('data-wrp-correct');await original.click();
      await pilot('end').fill('2026-11-27T00:45');await pilot('note').fill('Updated local note');
      await pilot('reason').fill('Checked the fictional watch record');
      await page.reload();await pilot('form','correct').waitFor();
      assert.equal(await pilot('end').inputValue(),'2026-11-27T00:45');assert.equal(await pilot('note').inputValue(),'Updated local note');
      assert.equal(await pilot('reason').inputValue(),'Checked the fictional watch record');
      await pilot('save').click();await pilot('revision','2').waitFor();assert.equal(await pilot('correct',eventId).count(),1);
      await pilot('add').click();await pilot('note').fill('Clear on role switch');
      onceDialog(true);await role('party-chief');await role('oren-north');await page.reload();await pilot('revision','2').waitFor();
      assert.equal(await pilot('form').count(),0);
      await h('language').click();assert.equal(await pilot('revision').getAttribute('data-wrp-revision'),'2');
      await h('language').click();
      await page.reload();await pilot('revision','2').waitFor();
      assert.equal(await h('role').inputValue(),'oren-north');
      await pilot('submit').click();await pilot('ack').check();await pilot('save').click();await pilot('revision','3').waitFor();
      await role('party-chief');assert.equal(await pilot('member').count(),4);await pilot('member','oren-north').click();
      await pilot('approve').click();await pilot('save').click();await pilot('revision','4').waitFor();
      const pdf=page.waitForEvent('download');await pilot('pdf').click();const doc=await pdf;
      assert.equal(fs.readFileSync(await doc.path()).subarray(0,4).toString(),'%PDF');
      const childEvent=ctx.waitForEvent('page');
      await page.evaluate(url=>window.open(url,'_blank'),entry);
      const child=await childEvent;await h('start',child).waitFor();assert.equal(await h('actor',child).isVisible(),false);
      await child.close();
      await h('role').selectOption('oren-north');await h('switch').click();await pilot('revision','4').waitFor();
      onceDialog(false);await h('reset').click();assert.equal(await pilot('revision').getAttribute('data-wrp-revision'),'4');
      onceDialog(true);await h('reset').click();await h('start').waitFor();await h('start').click();await role('oren-north');
      await pilot('revision','0').waitFor();assert.equal(await pilot('history-action').count(),0);
      await pilot('add').click();await pilot('note').fill('Discard this draft on reset');
      onceDialog(false);await h('reset').click();assert.equal(await pilot('note').inputValue(),'Discard this draft on reset');
      onceDialog(true);await h('reset').click();await h('start').click();await role('oren-north');await page.reload();
      await pilot('revision','0').waitFor();assert.equal(await pilot('form').count(),0);
      await pilot('add').click();await pilot('note').fill('Discard this draft on leaving');
      onceDialog(false);await h('back').click();assert.equal(await pilot('note').inputValue(),'Discard this draft on leaving');assert.equal(new URL(page.url()).pathname,base);
      const admissionCount=seen.filter(([,p])=>p==='/__demo/public').length;
      assertReturn(await h('back').evaluate(link=>link.href),lang,id);
      onceDialog(true);await h('back').click();assertReturn(page.url(),lang,id);
      assert.equal(seen.filter(([,p])=>p==='/__demo/public').length,admissionCount);
      assert.equal(await page.evaluate(()=>sessionStorage.getItem('wavelink.work-rest-tester.draft.v1')),null);
      // Both the normal HR pane and existing tester-marked entry lead back to the same native visit.
      for(const legacy of [false,true]){
        const native=origin+(lang==='pt-BR'?'/__demo/native/pt':'/')+'?public_demo=1&browser_workspace='+id+(legacy?'&tester=work-rest#hr':'#hr/work-rest');
        await page.goto(native);await page.locator('#launch').click();await h('role').waitFor();
        assert.equal(await h('start').isVisible(),false);assert.equal(await h('role').inputValue(),'');assert.equal(await h('switch').isDisabled(),true);
        assert.equal(await pilot('member').count(),0);assert.equal(new URL(page.url()).searchParams.has('start'),false);
        await h('language').click();
        const switched=lang==='en'?'pt-BR':'en';
        assertReturn(await h('back').evaluate(link=>link.href),switched,id);
        await h('back').click();assertReturn(page.url(),switched,id);
      }
      assert.equal(seen.filter(([,p])=>p==='/__demo/public').length,admissionCount);
      await page.goto(entry+'&start=1');await h('role').waitFor();
      await page.reload();await h('start').waitFor();
      for(const malformed of ['&start=1&start=1','&start=0']){
        await page.goto(entry+malformed);await h('start').waitFor();assert.equal(await h('role').isVisible(),false);
      }
      assert.deepEqual(external,[]);assert.deepEqual(errors,[]);
      await ctx.close();console.log('PASS',lang,width,'opt-in, scoped fiction, overnight entry, draft protection, approval, PDF, language, same-tab reload, cloned-tab isolation, reset, HR links.');
    }
    const ctx=await browser.newContext();
    const expiredPage=await ctx.newPage(), id=randomUUID();
    expiring.add(id);
    await expiredPage.goto(origin+base+'?visit='+id);
    await expiredPage.locator('[data-wrt-start]').click();
    await expiredPage.locator('[data-wrt-role]').selectOption('oren-north');
    await expiredPage.locator('[data-wrt-switch]').click();
    await expiredPage.locator('[data-wrp-add]').click();await expiredPage.locator('[data-wrp-note]').fill('Discard at expiry');
    assert(await expiredPage.evaluate(()=>Boolean(sessionStorage.getItem('wavelink.work-rest-tester.draft.v1'))));
    await expiredPage.locator('[data-wrt-status]').filter({hasText:'visit has ended'}).waitFor({timeout:6000});
    assert.equal(await expiredPage.locator('[data-wrt-start]').isVisible(),false);
    assert.equal(await expiredPage.locator('[data-wrp-member]').count(),0);
    assert.equal(await expiredPage.evaluate(()=>sessionStorage.length),0);
    await expiredPage.locator('[data-wrt-back]').click();
    assert.equal(expiredPage.url(),origin+'/__demo/public?area=hr');
    for(const query of ['?visit=bad','?visit='+id+'&visit='+randomUUID(),'?visit=00000000-0000-0000-0000-000000000000']){
      await expiredPage.goto(origin+base+query);await expiredPage.locator('[data-wrt-back]').click();
      assert.equal(expiredPage.url(),origin+'/__demo/public?area=hr');
    }
    await ctx.close();
    const limited=await browser.newContext();await limited.addInitScript(()=>{Object.defineProperty(window,'sessionStorage',{get(){throw new Error('disabled in fixture');}});});
    const memory=await limited.newPage();await memory.goto(origin+base+'?lang=pt-BR&visit='+randomUUID());
    await memory.locator('[data-wrt-storage]').filter({hasText:'enquanto a página está aberta'}).waitFor();
    await memory.locator('[data-wrt-start]').click();await memory.locator('[data-wrt-role]').selectOption('nila-arden');await memory.locator('[data-wrt-switch]').click();
    await memory.locator('[data-wrp-member]').waitFor();await memory.reload();await memory.locator('[data-wrt-start]').waitFor();
    await limited.close();assert(seen.every(([method])=>method==='GET'||method==='HEAD'));
    assert(seen.every(([,p])=>p==='/'||p==='/__demo/native/pt'||p==='/__demo/public'||p.startsWith(base)||p==='/favicon.ico'));
    // Simulate the browser losing the result of a local command, once before and once after the actual adapter applies it.
    for(const committed of [false,true]){
      const isolated=await browser.newContext(),p=await isolated.newPage();
      const interruption=`
        (()=>{const original=window.WorkRestTesterStore;
          window.WorkRestTesterStore={createVisit(options){const visit=original.createVisit(options);return {...visit,
            client(id){const client=visit.client(id);return {...client,async command(body){
              if(${committed})await client.command(body);
              throw Object.assign(new Error('Interrupted fixture'),{status:503});
            }};}
          };}};
        })();`;
      await p.route('**/tester_store.js',r=>r.fulfill({contentType:'text/javascript',body:source['tester_store.js']+interruption}),{times:1});
      await p.goto(origin+base+'?visit='+randomUUID());
      await p.locator('[data-wrt-start]').click();await p.locator('[data-wrt-role]').selectOption('oren-north');await p.locator('[data-wrt-switch]').click();
      await p.locator('[data-wrp-add]').click();await p.locator('[data-wrp-activity]').selectOption('callout');
      await p.locator('[data-wrp-start]').fill('2026-11-26T23:30');await p.locator('[data-wrp-end]').fill('2026-11-27T00:30');
      await p.locator('[data-wrp-note]').fill('Interrupted fictional entry');await p.locator('[data-wrp-save]').click();
      await p.locator('[data-wrp-retry]').waitFor();
      const key=()=>p.evaluate(()=>JSON.parse(sessionStorage.getItem('wavelink.work-rest-tester.draft.v1')).state.uncertain.operationId);
      const original=await key();await p.reload();await p.locator('[data-wrp-retry]').waitFor();assert.equal(await key(),original);
      assert.equal(await p.locator('[data-wrp-add]').count(),0);
      assert.equal(await p.locator('[data-wrp-revision]').getAttribute('data-wrp-revision'),committed?'1':'0');
      assert.equal(await p.locator('[data-wrp-note]').inputValue(),'Interrupted fictional entry');
      await p.locator('[data-wrp-retry]').click();await p.locator('[data-wrp-form]').waitFor({state:'detached'});
      assert.equal(await p.locator('[data-wrp-revision]').getAttribute('data-wrp-revision'),'1');
      assert.equal(await p.locator('[data-wrp-history-action="add"]').count(),1);await isolated.close();
    }
    const partial=await browser.newContext();
    await partial.addInitScript(()=>{const put=Storage.prototype.setItem;Storage.prototype.setItem=function(k,v){
      if(k==='wavelink.work-rest-tester.draft.v1')throw new DOMException('Draft quota','QuotaExceededError');
      return put.call(this,k,v);
    };});
    const noDraft=await partial.newPage();await noDraft.goto(origin+base+'?visit='+randomUUID());
    await noDraft.locator('[data-wrt-start]').click();await noDraft.locator('[data-wrt-role]').selectOption('oren-north');await noDraft.locator('[data-wrt-switch]').click();
    await noDraft.locator('[data-wrp-add]').click();await noDraft.locator('[data-wrp-note]').fill('Still editable in memory');
    await noDraft.locator('[data-wrt-storage]').filter({hasText:'could not keep a copy of your draft'}).waitFor();
    assert.equal(await noDraft.locator('[data-wrp-note]').inputValue(),'Still editable in memory');
    await partial.close();
    console.log('PASS typed and corrected drafts, copy/role/reset/leave/expiry clearance, lost command delivery and acknowledgment, draft-storage quota and sessionStorage-disabled fallbacks, asset-only GET/HEAD.');
  }finally{await browser.close();await new Promise(resolve=>server.close(resolve));}
})().catch(err=>{console.error(err);process.exitCode=1;});
