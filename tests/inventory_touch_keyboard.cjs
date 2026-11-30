'use strict';
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const {chromium}=require('playwright-core');
const source=fs.readFileSync(path.join(process.env.WAVELINK_TEST_SOURCE,'app/static/row_selection.js'),'utf8');
const names=['normal','keyboard','mouse','released','unchecked','held-repeat','tab-to-b','blur','blur-return','release-outside','route','replace','disable','owner','permission','rebind','change','dialog','cancel-keyup','shift','control','alt','meta','composition','other-binding'];
(async()=>{
  const browser=await chromium.launch({headless:true,executablePath:process.env.WAVELINK_TEST_CHROMIUM});
  try {
    for(const name of names){
      const p=await browser.newPage({hasTouch:true,viewport:{width:390,height:844}});
      await p.route('**/*',r=>r.abort());
      await p.setContent('<div id="table"><label class="inv-select-target"><input type="checkbox" data-inv-select="a" id="a">A</label> <input type="checkbox" data-inv-select="b" id="b"> B</div><dialog><button>Close</button></dialog>');
      await p.addScriptTag({content:source});
      await p.evaluate(name=>{
        const a=document.querySelector('#a'), root=document.querySelector('#table');
        window.events=[];window.allowed=true;window.owner='original';
        for(const type of ['click','change','keydown','keyup'])document.addEventListener(type,e=>{
          window.events.push({type,target:e.target.id||'',key:e.key||'',repeat:Boolean(e.repeat),
            trusted:e.isTrusted,checked:e.target.checked,prevented:e.defaultPrevented});
        },true);
        if(name==='cancel-keyup')root.addEventListener('keyup',e=>e.preventDefault(),true);
        window.bind=()=>{
          const key=window.owner;
          AJRowSelection.bind(root,'[data-inv-select]',name==='other-binding'?{}:
            {inventoryTouchKeyboard:()=>window.owner===key && window.allowed});
        };
        window.bind();
        window.forcedPress=null;
        // CSS.forcePseudoState can alter paint while leaving Element.matches(':active') native.
        // Control only this predicate, on these two local elements, for deterministic branch coverage.
        for (const el of [a, a.parentElement]){
          const nativeMatches=el.matches.bind(el);
          el.matches=selector=>selector===':active' && window.forcedPress!==null ? window.forcedPress : nativeMatches(selector);
        }
        if(name==='unchecked')a.checked=true;
      }, name);
      const a=p.locator('#a');
      const force=enable=>p.evaluate(value=>{window.forcedPress=value;},enable);
      const events=()=>p.evaluate(()=>window.events);
      const nativeOnly=['keyboard','mouse','released','shift','control','alt','meta','composition','other-binding'].includes(name);
      // This component fixture fixes only the pressed-state predicate to make cancellation branches deterministic.
      // The integrated browser matrix uses genuine gestures and the browser's own pressed-state timing.
      if(name==='keyboard'){await p.keyboard.press('Tab');if(!await a.evaluate(e=>e===document.activeElement))await p.keyboard.press('Tab');assert(await a.evaluate(e=>e===document.activeElement));}
      else if(name==='mouse')await a.click();
      else await a.tap();
      const initial=await a.isChecked();
      if(name==='released')await p.waitForFunction(()=>!document.querySelector(':is(#a,.inv-select-target):active'));
      else if(!['keyboard','mouse'].includes(name))await force(true);
      const mod={shift:'Shift',control:'Control',alt:'Alt',meta:'Meta'}[name];
      if(mod)await p.keyboard.down(mod);
      if(name==='composition'){
        // Real pointer/keyboard events elsewhere cover provenance. This fixture verifies a composing synthetic key cannot enter the branch.
        await p.evaluate(()=>{const e=new KeyboardEvent('keydown',{key:' ',isComposing:true,bubbles:true,cancelable:true});window.composeAllowed=document.querySelector('#a').dispatchEvent(e);});
        assert(await p.evaluate(()=>window.composeAllowed));
      }else {
        await p.keyboard.down('Space');
        if(name==='held-repeat'){await p.keyboard.down('Space');await p.keyboard.down('Space');}
        const mid=await events();
        assert(!mid.some(e=>e.type==='click'&&!e.trusted),'Changed before key release: '+name);
        if(name==='tab-to-b')await p.keyboard.press('Tab');
        if(name==='blur')await p.evaluate(()=>window.dispatchEvent(new Event('blur')));
        if(name==='blur-return')await p.evaluate(()=>{document.querySelector('#b').focus();document.querySelector('#a').focus();});
        if(name==='release-outside')await p.evaluate(()=>{const out=document.createElement('button');document.body.append(out);out.focus();});
        if(name==='route')await p.evaluate(()=>{location.hash='different-fixture-route';});
        if(name==='replace')await p.evaluate(()=>{const a=document.querySelector('#a');const n=a.cloneNode(true);a.replaceWith(n);n.focus();});
        if(name==='disable')await a.evaluate(e=>{e.disabled=true;});
        if(name==='owner')await p.evaluate(()=>{window.owner='different';});
        if(name==='permission')await p.evaluate(()=>{window.allowed=false;});
        if(name==='rebind')await p.evaluate(()=>window.bind());
        if(name==='dialog')await p.locator('dialog').evaluate(e=>e.showModal());
        if(name==='change')await a.evaluate(e=>{e.checked=!e.checked;e.dispatchEvent(new Event('change',{bubbles:true}));});
        if(name!=='replace')await force(false);
        await p.keyboard.up('Space');
      }
      if(mod)await p.keyboard.up(mod);
      const final=await a.isChecked(), all=await events(), fallback=all.filter(e=>e.type==='click'&&!e.trusted);
      if(['normal','unchecked','held-repeat'].includes(name)){
        assert.equal(fallback.length,1,'Expected exactly one keyup fallback: '+name);
        assert.equal(final,!initial);assert.equal(all.filter(e=>e.type==='change').length,2);
        assert(all.findIndex(e=>e.type==='keyup'&&e.key===' ')<all.indexOf(fallback[0]));
        assert(await a.evaluate(e=>document.activeElement===e));
      }else{
        assert.equal(fallback.length,0,'Unexpected fallback: '+name);
        if(['keyboard','mouse','released'].includes(name))assert.equal(final,!initial,name);
        if(['tab-to-b','blur','blur-return','release-outside','route','replace','disable','owner','permission','rebind','dialog','cancel-keyup'].includes(name)){
          assert.equal(final,initial,name);
          assert.equal(await p.locator('#b').isChecked(),false,name);
        }
        if(['blur','blur-return','release-outside','rebind'].includes(name)){
          await a.focus();await p.keyboard.press('Space');
          assert.equal(await a.isChecked(),!initial,'A new gesture inherited the cancelled release: '+name);
        }
        if(name==='tab-to-b'){
          await p.keyboard.press('Space');assert(await p.locator('#b').isChecked());
          await p.keyboard.press('Shift+Tab');assert(await a.evaluate(e=>document.activeElement===e));
        }
      }
      console.log('PASS',name);
      await p.close();
    }
  } finally {await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
