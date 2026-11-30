'use strict';
const assert = require('node:assert/strict');

async function checkInventoryTouch(page, ids, locale, width, options = {}) {
  const phone = width <= 760;
  const baseline = Boolean(options.baseline);
  const record = id => page.locator('#inv-rows tr[data-select-row="' + id + '"]');
  const checkbox = id => record(id).locator('input[data-inv-select]');
  const open = id => record(id).locator('button[data-inv-item]');
  const touch = async locator => phone ? locator.tap() : locator.click();
  const receipt = {width, locale, baseline, rows: []};
  await page.setViewportSize({width, height: phone ? 844 : 900});
  await record(ids.box).waitFor();
  assert.equal(await page.locator('html').getAttribute('lang'),locale);

  for (const id of [ids.box, ids.loose]) {
    const row = record(id), input = checkbox(id), button = open(id);
    const name = await button.innerText();
    assert(name.length >= 85);
    assert.equal(await input.getAttribute('aria-label'), (locale === 'pt-BR' ? 'Selecionar ' : 'Select ') + name);
    if (id === ids.box) assert.equal(await button.getAttribute('aria-label'),(locale === 'pt-BR'?'Abrir caixa ':'Open box ') + name);
    await input.scrollIntoViewIfNeeded();
    const hit = await row.evaluate(el => {
      const cb=el.querySelector('[data-inv-select]'), primary=el.querySelector('[data-inv-item]');
      const lab=cb.closest('label'), chosen=lab && lab.getBoundingClientRect().width ? lab : cb;
      const rect=e=>{const r=e.getBoundingClientRect();return {x:r.x,y:r.y,w:r.width,h:r.height,right:r.right,bottom:r.bottom};};
      const a=rect(chosen), b=rect(primary);
      const distance=Math.hypot(Math.max(a.x-b.right,b.x-a.right,0),Math.max(a.y-b.bottom,b.y-a.bottom,0));
      return {target:a,native:rect(cb),open:b,spacing:distance,openLines:Math.round(b.h/parseFloat(getComputedStyle(primary).lineHeight)),
              tableWidth:el.closest('table').getBoundingClientRect().width,rootWidth:document.documentElement.clientWidth,scrollWidth:document.documentElement.scrollWidth};
    });
    receipt.rows.push({record:id===ids.box?'box':'item',...hit});
    assert(hit.scrollWidth<=hit.rootWidth+1,'Page has horizontal scroll');
    if (baseline) continue;
    if (phone) {
      assert(hit.target.w>=44 && hit.target.h>=44,'Checkbox target is smaller than 44');
      assert(hit.open.h>=44 && hit.open.w>=44,'Open target is smaller than 44');
      assert(hit.spacing>=4,'Touch targets overlap or have no gap');
      assert(hit.openLines>=2,'Long name did not wrap');
      const label=row.locator('label.inv-select-target');
      const ownsPoint = element => {
        const rect = element.getBoundingClientRect();
        const hit = document.elementFromPoint(rect.left + 3, rect.top + 22);
        return Boolean(hit && (element === hit || element.contains(hit)));
      };
      const center = e => e.scrollIntoView({block:'center',inline:'nearest',behavior:'instant'});
      await button.evaluate(center);
      assert(await button.evaluate(ownsPoint), 'Open name does not own its touch point');
      await label.evaluate(center);
      assert(await label.evaluate(ownsPoint), 'Checkbox label does not own its touch point');
      await label.tap({position:{x:3,y:22}});
      receipt.rows.at(-1).bothHitPoints = true;
    } else await input.click();
    assert(await input.isChecked());
    assert.equal(await row.getAttribute('aria-selected'),'true');
    assert.equal(await page.locator('dialog[open]').count(),0);
    assert.equal(await page.locator('#inv-folder-title').innerText(),ids.bookName);
    // Enter keyboard mode through the normal sequential tab order after a pointer or touch action.
    await button.focus();
    await page.keyboard.press('Shift+Tab');
    assert(await input.evaluate(e=>e===document.activeElement),'Shift+Tab missed the native checkbox');
    await page.keyboard.press('Space');
    await page.waitForFunction(id => {
      const checkbox = document.querySelector('[data-inv-select="' + id + '"]');
      return checkbox && !checkbox.checked && checkbox.closest('tr').getAttribute('aria-selected') === 'false';
    }, id, {timeout:3000});
    assert(await input.evaluate(e=>e===document.activeElement),'Native checkbox lost focus after Space');
    await page.keyboard.press('Tab');
    assert(await button.evaluate(e=>e===document.activeElement),'Tab did not reach the matching Open button');
  }
  if (baseline) return receipt;
  await touch(open(ids.box));
  await record(ids.child).waitFor();
  await page.waitForFunction(()=>document.activeElement?.id==='inv-folder-title');
  assert.equal(await page.locator('#inv-folder-title').innerText(),ids.boxName);
  await touch(page.locator('#inv-back'));
  await record(ids.box).waitFor();
  await page.waitForFunction(()=>document.activeElement?.matches('.iw-table'));
  if (phone) {
    await open(ids.loose).tap({position:{x:3,y:22}});
    const touchDialog = page.locator('dialog[open]');
    await touchDialog.waitFor();
    await page.keyboard.press('Escape');
    await touchDialog.waitFor({state:'hidden'});
    assert(await open(ids.loose).evaluate(e=>e===document.activeElement), 'Tapping the item lost its return focus');
  }
  await open(ids.loose).press('Enter');
  const dialog=page.locator('dialog[open]');await dialog.waitFor();
  assert(await dialog.evaluate(e=>e.contains(document.activeElement)));
  await page.keyboard.press('Escape');
  await dialog.waitFor({state:'hidden'});
  assert(await open(ids.loose).evaluate(e=>e===document.activeElement),'Item dialog did not return focus to its Open button');
  assert.equal(await page.locator('#inv-rows input[data-inv-select]:checked').count(),0);
  receipt.openedBoxAndReturned=true;receipt.dialogAndReturn=true;receipt.keyboardAndSelection=true;
  return receipt;
}
module.exports={checkInventoryTouch};

if (require.main === module) {
  (async () => {
    const {chromium} = require('playwright-core');
    const [origin, locale, payload] = process.argv.slice(2);
    assert.equal(new URL(origin).hostname, '127.0.0.1');
    const ids = JSON.parse(payload);
    const browser = await chromium.launch({headless:true, executablePath:process.env.WAVELINK_TEST_CHROMIUM});
    try {
      const page = await browser.newPage({hasTouch:true, locale, serviceWorkers:'block'});
      await page.route('**/*', route => new URL(route.request().url()).origin === origin ? route.continue() : route.abort());
      await page.goto(origin + '/#inventory');
      const form = page.locator('#login-form');
      await form.locator('[name=login_id]').fill('inventory.touch');
      await form.locator('[name=password]').fill(process.env.INVENTORY_FIXTURE_PASSWORD);
      await form.locator('[type=submit]').click();
      await form.waitFor({state:'hidden'});
      await page.goto(origin + '/#inventory');
      await page.locator('[data-inventory-id="'+ids.book+'"]').click();
      for (const width of [1440, 390, 320]) await checkInventoryTouch(page, ids, locale, width);
    } finally { await browser.close(); }
  })().catch(error => {console.error(error);process.exitCode=1;});
}
