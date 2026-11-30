'use strict';
/* Run against two assembled Demo runtimes. All HTTP is fictional and loopback-only. */
const assert=require('node:assert/strict');
const fs=require('node:fs');
const http=require('node:http');
const path=require('node:path');
const vm=require('node:vm');
const {setTimeout:pause}=require('node:timers/promises');

function worker(root){
  const source=fs.readFileSync(path.join(root,'app','static','sw.js'),'utf8');
  return {source,name:source.match(/^const CACHE='([^']+)'/m)[1],
    assets:JSON.parse(source.match(/^const ASSETS=(\[.*?\]);/m)[1])};
}

async function unit(base,update){
  const root='https://offline.invalid/', old=new Map([['old','complete']]);
  async function exercise(preexisting,failure,def=update){
    const existingPath=def.assets[0],pre=preexisting?[[existingPath,'prior bytes']]:[];
    const target=new Map(pre),names=new Map([[base.name,old]]),batches=[];
    if(preexisting)names.set(def.name,target);
    let waited,skipped=false;
    const cache={
      async keys(){return [...target.keys()].map(p=>({url:new URL(p,root).href}));},
      async addAll(batch){
        batches.push([...batch]);
        if(failure&&batches.length===3)throw Error('fictional 503');
        for(const p of batch)target.set(p,'fetched');
      },
      async delete(p){return target.delete(p);}
    };
    const caches={async has(name){return names.has(name);},async open(name){assert.equal(name,def.name);names.set(name,target);return cache;},async delete(name){assert.equal(name,def.name);names.delete(name);}};
    const handlers={};
    const self={location:{href:root+'sw.js'},addEventListener(type,fn){handlers[type]=fn;},async skipWaiting(){skipped=true;}};
    vm.runInNewContext(def.source,{URL,self,caches});
    handlers.install({waitUntil(p){waited=p;}});
    if(failure)await assert.rejects(waited,/fictional 503/);else await waited;
    assert.deepEqual([...old],[['old','complete']]);
    return {pre,target,names,batches,skipped};
  }
  assert.deepEqual(update.assets,base.assets);
  assert.equal(new Set(update.assets).size,update.assets.length);
  assert.equal(update.source.split("self.addEventListener('activate'")[1],base.source.split("self.addEventListener('activate'")[1]);
  const baseline=await exercise(false,false,base);
  assert.equal(baseline.batches[0].length,base.assets.length);
  for(const exists of [false,true]){
    const failed=await exercise(exists,true);
    assert.equal(failed.skipped,false);
    assert.equal(failed.batches.length,3);
    assert.equal(failed.names.has(update.name),exists);
    if(exists)assert.deepEqual([...failed.target],failed.pre);
    const ok=await exercise(exists,false);
    assert.ok(ok.batches.every(batch=>batch.length<=4));
    assert.equal(ok.target.size,update.assets.length);
    if(exists)assert.equal(ok.target.get(update.assets[0]),'prior bytes');
    assert.equal(ok.skipped,true);
  }
  console.log('PASS exact '+base.assets.length+'-asset manifest, former single batch and new four-wide batches, failed fresh/repair cleanup, existing bytes and activation/fetch parity');
}

async function chromiumRun(base,next){
  const {chromium}=require('playwright-core');
  const failing=next.assets[10], record={mode:'old',active:0,peak:0,failed:0,seen:new Set()};
  const server=http.createServer(async(req,res)=>{
    const url=new URL(req.url,'http://127.0.0.1');
    if(url.pathname==='/sw.js'){
      res.writeHead(200,{'Content-Type':'text/javascript','Cache-Control':'no-store'});
      return res.end(record.mode==='old'?base.source:next.source);
    }
    if(url.pathname==='/fixture.html'){
      res.writeHead(200,{'Content-Type':'text/html'});
      return res.end('<!doctype html><title>Fictional offline check</title>');
    }
    if(url.pathname==='/favicon.ico'){res.writeHead(204);return res.end();}
    record.active++;record.peak=Math.max(record.active,record.peak);
    await pause(4);
    const failed=record.mode==='fail'&&req.url===failing;
    if(failed)record.failed++;
    record.seen.add(req.url);
    res.writeHead(failed?503:200,{'Content-Type':url.pathname.endsWith('.js')?'application/javascript':'text/plain','Cache-Control':'no-store'});
    res.end(failed?'fixture unavailable':'fictional '+req.url);
    record.active--;
  });
  await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));
  const origin='http://127.0.0.1:'+server.address().port;
  const browser=await chromium.launch({executablePath:process.env.WAVELINK_TEST_CHROMIUM,headless:true});
  try{
    const context=await browser.newContext();
    const page=await context.newPage();
    page.setDefaultTimeout(25000);
    await page.goto(origin+'/fixture.html');
    await page.evaluate(async()=>{await navigator.serviceWorker.register('/sw.js',{updateViaCache:'none'});await navigator.serviceWorker.ready;});
    await page.waitForFunction(()=>!!navigator.serviceWorker.controller);
    const priorCount=await page.evaluate(async name=>(await (await caches.open(name)).keys()).length,base.name);
    assert.equal(priorCount,base.assets.length);
    async function change(){
      return await page.evaluate(async()=>{
        const reg=await navigator.serviceWorker.getRegistration();
        const settled=new Promise((resolve,reject)=>{
          const timer=setTimeout(()=>reject(Error('Timed out waiting for fixture worker')),22000);
          reg.addEventListener('updatefound',()=>{
            const candidate=reg.installing;
            const state=()=>{if(['activated','redundant'].includes(candidate.state)){clearTimeout(timer);resolve(candidate.state);}};
            candidate.addEventListener('statechange',state);state();
          },{once:true});
        });
        await reg.update();return await settled;
      });
    }
    record.mode='fail';record.peak=0;record.seen.clear();
    assert.equal(await change(),'redundant');
    assert.equal(record.failed,1);assert.ok(record.peak<=4);
    assert.equal(await page.evaluate(async name=>await caches.has(name),next.name),false);
    assert.equal(await page.evaluate(async name=>(await (await caches.open(name)).keys()).length,base.name),priorCount);
    async function offline(){
      await context.setOffline(true);
      try{
        const checked=await page.evaluate(async p=>{
          const asset=await (await fetch(p)).text();
          const apiAvailable=await fetch('/api/test-private-data').then(()=>true,()=>false);
          return {asset,apiAvailable};
        },next.assets.find(p=>p.startsWith('/static/')&&p.includes('?v=')));
        assert.match(checked.asset,/^fictional \/static\//);assert.equal(checked.apiAvailable,false);
      }finally{await context.setOffline(false);}
    }
    await offline();
    record.mode='good';record.seen.clear();record.peak=0;
    assert.equal(await change(),'activated');
    assert.ok(record.peak<=4);assert.equal(record.seen.size,next.assets.length);
    assert.equal(await page.evaluate(async name=>(await (await caches.open(name)).keys()).length,next.name),next.assets.length);
    await offline();
    console.log('PASS real Chrome, failed candidate leaves complete prior worker online/offline, manual update delivers all '+record.seen.size+' assets with observed peak '+record.peak+', API stays network-only');
    await context.close();
  }finally{await browser.close();server.closeAllConnections();await new Promise(resolve=>server.close(resolve));}
}
(async()=>{
  const [base,next]=process.argv.slice(2).map(worker);
  assert.ok(base&&next&&base.name!==next.name,'Supply distinct old and new assembled runtimes');
  await unit(base,next);await chromiumRun(base,next);
})().catch(e=>{console.error(e);process.exitCode=1;});
