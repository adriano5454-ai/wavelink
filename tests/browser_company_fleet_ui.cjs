'use strict';
// Browser contract for a materialized private Fleet UI. All responses come from this fictional fixture.
const assert=require('node:assert/strict');
const fs=require('node:fs/promises');
const path=require('node:path');
const {randomUUID}=require('node:crypto');
const {chromium}=require('playwright-core');
const staticRoot=path.resolve(process.argv[2],'app','static');
const origin='http://127.0.0.1:17483';
const day=offset=>new Date(Date.now()+offset*86400000).toISOString().slice(0,10);
const mime={'.js':'text/javascript','.css':'text/css','.html':'text/html','.svg':'image/svg+xml','.jpg':'image/jpeg','.woff2':'font/woff2','.ico':'image/x-icon'};

async function run(browser,width,pt,writer){
 const locale=pt?'pt-BR':'en';
 const context=await browser.newContext({viewport:{width,height:850},locale,serviceWorkers:'block'});
 const hub=randomUUID(),user=randomUUID(),token=randomUUID(),sid=randomUUID(),sid2=randomUUID(),sid3=randomUUID();
 const person={user_id:user,name:'Fixture crew',role:writer?'admin':'viewer',fleet_mode:'project_logistics'};
 const sites=[{id:sid,name:'Fictional Amber'},{id:sid2,name:'Fictional Blue'},{id:sid3,name:'Fictional Coral'}]
  .map(site=>({...site,kind:'vessel',version:1,active:true,counts:{available:0,in_transit:0,quarantined:0,awaiting_placement:0}}));
 const positions=[{revision:1,lat:-22.1,lon:-42.1,source:'Fictional bridge',observed:day(-2)+'T12:05:00Z'},
  {revision:1,lat:-22.6,lon:-42.3,source:'Fictional bridge',observed:new Date(Date.now()-60000).toISOString()},null];
 const balances={fresh_water:[{day:day(-4),contents:'fresh_water',unit:'m3',opening:10,closing:10,used:0},
  {day:day(-2),contents:'fresh_water',unit:'m3',opening:30,closing:20,used:10}],diesel:[],fuel_oil:[],other_fuel:[]};
 const history=[],posted=[],external=[],errors=[],images=[];
 let range={from:day(-30),to:day(0)},failImagery=false,detailsReads=0;
 await context.addInitScript(({hub,person,token})=>sessionStorage.setItem('aj-fleet-session',JSON.stringify({hub_id:hub,person,token})),{hub,person,token});
 await context.route('**/*',async route=>{
  const request=route.request(),url=new URL(request.url()),p=url.pathname;
  const send=data=>route.fulfill({json:data,headers:{'Cache-Control':'no-store'}});
  if(url.origin!==origin){external.push(url.origin);return route.abort();}
  if(p==='/api/info')return send({hub_id:hub,name:'Fictional company',login_mode:'accounts',ui_locale:locale});
  if(p.startsWith('/api/fleet/')){
   assert.equal(request.headers().authorization,'Bearer '+token);
   assert.equal(request.headers()['x-aj-hub-id'],hub);
  }
  if(p==='/api/fleet/accounts')return send([{id:user,name:'Fictional recipient',enabled:true,role:'technician',mode:'project_logistics',scope_version:1,grants:[{site_id:sid,role:'viewer',consumption:true}]}]);
  if(p==='/api/fleet/directory')return send({person,admin:writer,mode:'project_logistics',sites});
  if(p==='/api/fleet/positions')return send({admin:writer,sites:sites.map((site,i)=>({...site,position:positions[i]}))});
  if(p==='/api/fleet/tank-readings'){
   if(url.searchParams.get('period')==='custom')range={from:url.searchParams.get('start'),to:url.searchParams.get('end')};
   if(!url.searchParams.has('site_id'))return send({sites,range,comparison:{[sid]:{fresh_water:{total:10,days:2},diesel:{total:0,days:1}}}});
   detailsReads++;
   return send({sites,range,can_record:writer,can_record_consumption:writer,latest:history,history,more:false,consumption:balances});
  }
  if(p==='/api/fleet/action'){
   assert(writer);
   const {action,payload,op_id}=request.postDataJSON();
   assert(op_id);posted.push({action,payload});
   if(action==='record_consumption'){
    const used=payload.opening+payload.received+payload.produced+payload.transfer_in-payload.transfer_out-payload.other_out-payload.closing;
    balances[payload.contents].push({...payload,used});
    return send({used});
   }
   if(action==='record_tank_reading'){history.push({...payload,id:randomUUID()});return send({saved:true});}
   if(action==='report_position'){positions[0]={...payload,revision:2};return send({saved:true});}
   throw Error('Unexpected fixture action');
  }
  if(p==='/static/workspace-locale.js')return route.fulfill({contentType:'text/javascript',body:'window.WAVELINK_LOCALE='+JSON.stringify(locale)+'; document.documentElement.lang=window.WAVELINK_LOCALE;'});
  if(p.includes('fleet-satellite-'))images.push(p);
  if(failImagery&&p.includes('fleet-satellite-'))return route.fulfill({status:503,body:''});
  if(p==='/fleet'||p.startsWith('/static/')){
   const relative=p==='/fleet'?(pt?'pt-BR/fleet.html':'fleet.html'):p.slice('/static/'.length);
   const actual=path.resolve(staticRoot,relative);
   assert(actual.startsWith(staticRoot+path.sep));
   try{return await route.fulfill({contentType:mime[path.extname(actual)]||'application/octet-stream',body:await fs.readFile(actual)});}
   catch{return route.fulfill({status:404,body:''});}
  }
  return route.fulfill({status:404,json:{error:'Unimplemented fictional route'}});
 });
 try{
  const page=await context.newPage();
  page.setDefaultTimeout(6000);
  page.on('pageerror',e=>errors.push(e.message));
  page.on('dialog',dialog=>dialog.accept());
  await page.goto(origin+'/fleet#sites',{waitUntil:'domcontentloaded'});
  await page.locator('#fleet-waterfuel').click();
  const compare=page.locator('#fleet-usage-compare');
  await compare.waitFor();
  assert.equal(await compare.locator('[data-compare-kind]').count(),2);
  assert.equal(await compare.locator('[data-compare-total="0"]').count(),1);
  assert.match(await compare.innerText(),pt?/Sem registros/:/No records/);
  await page.locator('#vessel-reading-period').selectOption('custom');
  const dates=page.locator('#fleet-root input[type=date]');
  await dates.nth(0).fill(day(-6));await dates.nth(1).fill(day(0));await page.locator('#vessel-reading-range-apply').click();
  await page.waitForFunction(from=>document.querySelector('#fleet-root')?.textContent.includes(from),day(-6));
  await compare.getByRole('link',{name:'Fictional Amber'}).first().click();
  const usage=page.locator('#fleet-consumption');
  await usage.waitFor();
  assert(await usage.isVisible());
  assert.equal(await page.locator('#tank-consumption-tab').getAttribute('aria-pressed'),'true');
  const tiles=usage.locator('[data-usage-kind]');
  assert.equal(await tiles.count(),2);
  assert.equal(await page.locator('#fleet-root').evaluate(el=>el.scrollWidth<=el.clientWidth+1),true);
  const water=usage.locator('[data-usage-kind="fresh_water"]');
  assert.equal(await water.locator('circle[data-day]').count(),1);
  assert.equal(await water.locator('rect[data-day]').count(),1);
  assert.equal(await tiles.nth(1).locator('[data-day]').count(),0);
  assert.match(await tiles.nth(1).innerText(),pt?/Sem balanços/:/No daily balances/);
  assert.equal(await page.locator('#add-consumption').count(),writer?1:0);
  if(writer){
   assert(await water.evaluate(tile=>!!(tile.compareDocumentPosition(document.querySelector('#add-consumption'))&Node.DOCUMENT_POSITION_FOLLOWING)));
   const before=detailsReads;
   await page.locator('#add-consumption').click();
   await page.locator('#usage-opening').fill('120');
   await page.locator('#usage-closing').fill('140');
   await page.locator('#usage-received').fill('30');
   assert.match(await page.locator('#usage-preview').innerText(),/10 m³/);
   await page.locator('#modal-save').click();
   await page.waitForFunction(selected=>document.querySelector('[data-usage-kind="fresh_water"] [data-day="'+selected+'"]'),day(-1));
   assert(detailsReads>before);
   assert.equal(posted.at(-1).payload.received,30);
  }
  await page.locator('#tank-readings-tab').click();
  assert.equal(await page.locator('#add-tank-reading').count(),writer?1:0);
  if(writer){
   await page.locator('#add-tank-reading').click();
   await page.locator('#tr-tank').fill('Fictional tank');await page.locator('#tr-qty').fill('17');
   assert(await page.locator('#tr-unit option[value=kg]').isDisabled());
   await page.locator('#tr-at').fill(day(-1)+'T12:02');await page.locator('#modal-save').click();
   await page.getByText(/Fictional tank/).first().waitFor();
   assert.equal(posted.at(-1).payload.site_id,sid);
  }
  await page.evaluate(()=>location.hash='sites');
  await page.locator('#fleet-positions').click();
  const map=page.locator('[data-fleet-basemap]'),list=page.locator('.wl-position-list');
  await map.waitFor();
  assert.equal(await list.locator('li').count(),3);
  assert.match(await list.innerText(),pt?/Desatualizada/:/Stale/);
  assert.match(await list.innerText(),pt?/últimas 24 h/:/within 24 h/);
  assert.match(await list.innerText(),pt?/Nenhuma posição/:/No reported position/);
  assert.match(await list.innerText(),/12:05:00/);
  assert.equal(await list.getByRole('button').count(),writer?3:0);
  await page.locator('[data-map-vessel]').selectOption('0');
  assert.match(await page.locator('[data-map-details]').innerText(),/Fictional Amber/);
  const original=await map.getAttribute('viewBox');
  await map.focus();await page.keyboard.press('ArrowRight');
  assert.notEqual(await map.getAttribute('viewBox'),original);
  await page.getByRole('button',{name:pt?'Mapa-múndi':'World view'}).click();
  assert.equal(await map.getAttribute('viewBox'),'-180 -90 360 180');
  failImagery=width===390;
  await page.locator('[data-map-layer=satellite]').click();
  if(failImagery){
   await page.waitForFunction(()=>document.querySelector('[data-map-layer=satellite]').disabled);
   assert.equal(await map.getAttribute('data-fleet-layer'),'coast');
   assert.match(await page.locator('#fleet-root').innerText(),pt?/Imagem local indisponível/:/Local imagery is unavailable/);
  }else{
   assert.equal(await map.getAttribute('data-fleet-layer'),'satellite');
   assert.match(await map.locator('image').first().getAttribute('href'),/^\/static\/fleet-satellite-world\.jpg\?v=/);
   await page.locator('[data-map-layer=coast]').click();
  }
  assert(images.every(p=>p==='/static/fleet-satellite-world.jpg'||p==='/static/fleet-satellite-rio.jpg'));
  if(writer){
   await list.getByRole('button').first().click();await page.locator('#fm-lat').fill('-22.2');
   await page.locator('#fm-lon').fill('-42.3');await page.locator('#fm-time').fill(day(-1)+'T12:03');
   await page.locator('#fm-source').fill('Fictional radio');await page.locator('#modal-save').click();
   await list.getByText(/Fictional radio/).waitFor();
   await page.evaluate(()=>location.hash='setup');
   await page.locator('[data-user]').click();
   const grant=page.locator('#usage-grant-'+sid);
   assert(await grant.isEnabled());assert(await grant.isChecked());
   assert(await page.locator('#usage-grant-'+sid2).isDisabled());
   await page.locator('#access-mode').selectOption('project_user');assert(await grant.isDisabled());
   await page.locator('#access-mode').selectOption('project_logistics');assert(await grant.isEnabled());
   await page.locator('#grant-'+sid2).selectOption('viewer');assert(await page.locator('#usage-grant-'+sid2).isEnabled());
   await page.locator('#modal-close').click();

  }
  assert.deepEqual(posted.map(p=>p.action),writer?['record_consumption','record_tank_reading','report_position']:[]);
  assert.equal(await page.locator('#fleet-root').evaluate(el=>el.scrollWidth<=el.clientWidth+1),true);
  assert.deepEqual(external,[]);assert.deepEqual(errors,[]);
  console.log('PASS',width,locale,writer?'named writer':'read only','charts, UTC range, modal writes, map controls and unavailable local imagery');
 }finally{await context.close();}
}

(async()=>{
 const browser=await chromium.launch({executablePath:process.env.WAVELINK_TEST_CHROMIUM,headless:true,args:['--no-proxy-server']});
 try{
  await run(browser,1360,false,true);
  await run(browser,390,true,true);
  await run(browser,390,false,false);
 }finally{await browser.close();}
})().catch(error=>{console.error(error);process.exitCode=1;});
