'use strict';
const assert = require('node:assert/strict');
const {randomUUID} = require('node:crypto');
const {chromium} = require('playwright-core');
const origin = new URL(process.argv[2]);
assert.equal(origin.hostname, 'company-startup.test');
assert.equal(origin.protocol, 'https:');

async function run(browser) {
  const context = await browser.newContext({viewport:{width:320,height:760},ignoreHTTPSErrors:true,serviceWorkers:'block'});
  await context.route('**/*', route => new URL(route.request().url()).origin === origin.origin ? route.continue() : route.abort());
  const page = await context.newPage();
  page.setDefaultTimeout(15000);
  try {
    await page.goto(origin.href);
    const login = page.locator('#login-form');
    await login.locator('[name=login_id]').fill('admin');
    await login.locator('[name=password]').fill(process.env.WL_FIXTURE_LOGIN_PASSWORD);
    const logged = page.waitForResponse(r=>new URL(r.url()).pathname === '/api/login' && r.status()===200);
    await login.locator('[type=submit]').click();
    const session = await (await logged).json();
    await page.locator('#personal-home').waitFor();
    const privateTitle = 'Fictional source marker ' + randomUUID().slice(0,8);
    const created = await page.evaluate(async ({session, title, op}) => {
      const response = await fetch('/api/hr/action', {method:'POST', headers:{
        'Authorization':'Bearer '+session.token,'X-AJ-Hub-ID':session.hub_id,'Content-Type':'application/json'},
        body:JSON.stringify({op_id:op,action:'save_document',payload:{id:'',version:0,user_id:session.person.user_id,
          type:'training',title,expiry_mode:'dated',expires_on:'2020-01-01'}})});
      return response.status;
    },{session,title:privateTitle,op:randomUUID()});
    assert.equal(created,200);
    for (const [locale,width] of [['pt-BR',320],['en',1360]]) {
      await page.setViewportSize({width,height:800});
      const pt = locale === 'pt-BR';
      if(!pt){
        await page.evaluate(()=>location.hash='profile');
        await page.locator('#wl-language-select').selectOption('en');
        await page.locator('#profile-language button').click();
        await page.locator('html[lang="en"] #wl-language-select').waitFor();
      }
      await page.evaluate(()=>location.hash='home');
      const link = page.locator('#personal-home a[href="#readiness"]');
      await link.click();
      const panel = page.locator('#wl-readiness');
      await panel.getByRole('heading',{name:pt?'Prontidão operacional':'Operational readiness',exact:true}).waitFor();
      const next = panel.getByRole('link',{name:pt?'Conferir documentos no RH':'Review documents in HR',exact:true});
      await next.waitFor();
      assert.equal(await next.getAttribute('href'),'#hr/staff/'+session.person.user_id+'/documents');
      assert(!((await panel.innerText()).includes(privateTitle)));
      assert((await panel.innerText()).includes(pt?'Documento registrado vencido':'Recorded document expired'));
      const geometry = await panel.evaluate(el=>({width:el.clientWidth,scroll:el.scrollWidth,
        over:el.getBoundingClientRect().right>window.innerWidth+1}));
      assert(geometry.scroll<=geometry.width+1&&!geometry.over,JSON.stringify(geometry));
      await next.click();
      await page.getByText(privateTitle,{exact:true}).first().waitFor();
      assert.equal(new URL(page.url()).hash,'#hr/staff/'+session.person.user_id+'/documents');
      console.log(locale,width,'normal private Home > Readiness > permitted HR original passed');
    }
  } finally {await context.close();}
}
(async()=>{
  const browser=await chromium.launch({executablePath:process.env.WAVELINK_TEST_CHROMIUM,headless:true,
    args:['--no-proxy-server','--host-resolver-rules=MAP company-startup.test 127.0.0.1']});
  try {await run(browser);} finally {await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});