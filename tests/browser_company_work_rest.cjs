'use strict';
const assert=require('node:assert/strict');
const fs=require('node:fs');
const {setTimeout:delay}=require('node:timers/promises');
const {chromium}=require('playwright-core');
const origin=new URL(process.argv[2]);
assert.equal(origin.hostname,'company-startup.test');
const credential=process.env.WL_FIXTURE_LOGIN_PASSWORD;
const route='/api/hr/work-rest-simulation';
async function run(browser,width,lang){
  const ctx=await browser.newContext({viewport:{width,height:880},ignoreHTTPSErrors:true});
  const page=await ctx.newPage();
  page.setDefaultTimeout(12000);
  const traffic=[],errors=[];
  page.on('pageerror',e=>errors.push(e.name+': '+e.message.slice(0,140)));
  let headers;
  await ctx.route('**/*',async r=>{
    const req=r.request(),url=new URL(req.url());
    if(url.origin!==origin.origin)return r.abort();
    traffic.push([req.method(),url.pathname]);
    if(url.pathname===route)headers=await req.allHeaders();
    return r.continue();
  });
  try{
    await page.goto(origin.href);
    const login=page.locator('#login-form');
    await login.locator('[name=login_id]').fill(width===390?'fixture.mobile':'admin');await login.locator('[name=password]').fill(width===390?process.env.WL_FIXTURE_MOBILE_PASSWORD:credential);
    await login.locator('[type=submit]').click();await page.locator('#personal-home').waitFor();
    await page.evaluate(()=>location.hash='profile');
    const language=page.locator('#wl-language-select');await language.waitFor();
    if(await language.inputValue()!==lang){await language.selectOption(lang);await page.locator('#profile-language button').click();await page.locator('html[lang="'+lang+'"] #wl-language-select').waitFor();}
    await page.evaluate(()=>location.hash='hr');
    async function enter(){
      const select=page.locator('#hr-section-select'),desktop=page.locator('[data-hr-tab="work-rest"]');
      await desktop.waitFor({state:'attached'});
      if(await select.isVisible())await select.selectOption('work-rest');else await desktop.click();
      await page.locator('#company-wr-pane iframe').waitFor();
      const frame=page.frameLocator('#company-wr-pane iframe');
      await frame.locator('#wr-training-start').waitFor();
      return frame;
    }
    let frame=await enter();
    const chooser=()=>frame.locator('#wr-training-persona');
    const item=key=>frame.locator('[data-wrp-'+key+']');
    const detail=()=>frame.locator('[data-wrp-detail]');
    const status=v=>detail().locator('[data-wrp-status="'+v+'"]').waitFor();
    async function act(action,reason){
      await item(action).click();
      if(reason)await item('reason').fill(reason);
      if(await item('ack').count())await item('ack').check();
      await item('save').click();
      await item('form').waitFor({state:'detached'});
    }
    assert.equal(await frame.locator('html').getAttribute('lang'),lang);
    assert.equal(await frame.locator('html').evaluate(()=>{try{void parent.document;return false;}catch(e){return e.name==='SecurityError';}}),true);
    const starting=traffic.length;
    await chooser().selectOption('oren-north');await frame.locator('#wr-training-start').click();
    await status('draft');assert.equal(await item('member').count(),1);
    assert.equal(await frame.locator('html').evaluate(e=>e.scrollWidth<=e.clientWidth+1),true);
    await item('add').click();await item('activity').selectOption('callout');
    await item('start').fill('2026-11-26T23:30');await item('end').fill('2026-11-27T00:30');
    await item('note').fill('Fictional watch');await item('save').click();
    await frame.locator('[data-wrp-history-action="add"]').waitFor();
    await act('submit');await status('submitted');assert.equal(await item('add').count(),0);
    await chooser().selectOption('party-chief');
    await frame.locator('[data-wrp-member="oren-north"]').click();
    await act('approve');await status('approved');
    const download=page.waitForEvent('download');await item('pdf').click();assert.match((await download).suggestedFilename(),/\.pdf$/i);
    await act('reopen','Fictional late report');await status('returned');
    await chooser().selectOption('oren-north');await status('returned');
    await item('day').selectOption('2026-11-26');
    const edited=frame.locator('li').filter({hasText:'Fictional watch'}).locator('[data-wrp-correct]').last();
    await edited.click();await item('end').fill('2026-11-27T00:45');
    await item('reason').fill('Fictional late correction');await item('save').click();
    await frame.locator('[data-wrp-history-action="correct"]').waitFor();
    await act('submit');await status('submitted');
    assert.equal(traffic.slice(starting).filter(([method,url])=>url.startsWith(route)&&method!=='GET').length,0);
    assert.ok(traffic.slice(starting).filter(([,url])=>url===route+'/access').length>=8);
    await page.locator('#company-wr-pane a[href="#hr"]').click();
    frame=await enter();
    await chooser().selectOption('oren-north');await frame.locator('#wr-training-start').click();await status('draft');
    assert.equal(await item('history-action').count(),0);
    assert.ok(headers.authorization&&headers['x-aj-hub-id']);
    if(width===390){
      fs.writeFileSync(process.env.WL_FIXTURE_REVOKE,'withdraw fictional HR access');
      for(let i=0;i<150&&!fs.existsSync(process.env.WL_FIXTURE_DONE);i++)await delay(50);
      assert.ok(fs.existsSync(process.env.WL_FIXTURE_DONE));
    }else{
      const status=await page.evaluate(async h=>(await fetch('/api/logout',{method:'POST',headers:h})).status,
        {authorization:headers.authorization,'x-aj-hub-id':headers['x-aj-hub-id']});
      assert.equal(status,200);
    }
    await item('pdf').click();
    await page.locator('#company-wr-pane iframe').waitFor({state:'detached'});
    assert.equal(traffic.filter(([,url])=>url.startsWith('/__demo')).length,0);
    assert.equal(errors.length,0,errors.join(' | '));
    console.log('PASS',width,lang,'native HR entry; opaque sandbox; scoped role, overnight callout, submit, approve, PDF, reopen, correction and resubmit; route exit cleared; actual logout / permission withdrawal disposed before export');
  }catch(e){console.error('Browser stage',width,lang,'#'+new URL(page.url()).hash.slice(1),errors,traffic.slice(-5).map(x=>x.join(' ')));throw e;}
  finally{await ctx.close();}
}
(async()=>{
  const browser=await chromium.launch({headless:true,executablePath:process.env.WAVELINK_TEST_CHROMIUM,args:['--no-proxy-server','--host-resolver-rules=MAP company-startup.test 127.0.0.1']});
  try{await run(browser,1360,'en');await run(browser,390,'pt-BR');}finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
