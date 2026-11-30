'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const {spawnSync} = require('node:child_process');

async function exercise(page, {gesture, python, expectFixed}) {
  const hr = page.locator('#hr-workspace');
  const section = hr.locator('button[data-hr-tab=reports]:visible');
  await section.click();
  const picker = hr.locator('#hr-report-kind');
  await picker.waitFor();
  const choices = await picker.locator('option').evaluateAll(
    opts => opts.map(o => ({value:o.value, name:o.textContent.trim()})));
  const original = await picker.inputValue();
  const target = choices.at(-1);
  assert(target.value && original !== target.value, 'Fixture should begin on a different report type');
  const beforeCaption = await hr.locator('.hr-data-table caption').innerText();
  const beforeCount = Number((await hr.locator('.hr-report-count').innerText()).match(/\d+/)[0]);

  if (gesture === 'keyboard') { await picker.focus(); await picker.press('End'); }
  else if (gesture === 'pointer') {
    await picker.click();
    await page.keyboard.press('End');
    await page.keyboard.press('Enter');
  } else { throw Error('Expected keyboard or pointer'); }

  assert.equal(await picker.inputValue(), target.value);
  const caption = await hr.locator('.hr-data-table caption').innerText();
  const count = Number((await hr.locator('.hr-report-count').innerText()).match(/\d+/)[0]);
  const button = hr.locator('#hr-export-pdf');
  const matchPdf = r => /^\/api\/hr\/reports\/[a-z]+\.pdf$/.test(new URL(r.url()).pathname);
  const [response, download] = await Promise.all([
    page.waitForResponse(matchPdf), page.waitForEvent('download'), button.click()
  ]);
  assert.equal(await download.failure(), null);
  assert.equal(response.status(), 200);
  assert.equal(response.headers()['content-type'], 'application/pdf');
  const buf = fs.readFileSync(await download.path());
  assert(buf.equals(await response.body()));
  const pdf = spawnSync(python, ['-B', '-X', 'utf8', '-c',
    'from io import BytesIO\n' +
    'from pypdf import PdfReader\nimport sys,re,json\n' +
    't=" ".join(PdfReader(BytesIO(sys.stdin.buffer.read())).pages[0].extract_text().split())\n' +
    'print(json.dumps({"count":int(re.search(r"Records\\s*·\\s*(\\d+)",t).group(1)), ' +
    '"process":re.search(r"HR process report\\s*·\\s*(.+?)\\s+Period\\s*·",t).group(1)}))'
  ], {input:buf,encoding:'utf8'});
  assert.equal(pdf.status, 0, 'PDF process and count should be readable');
  const actual = JSON.parse(pdf.stdout);
  const route = new URL(response.url()).pathname;
  const result = {gesture, before:original, selected:target.value, targetCaption:target.name,
    beforeCaption:beforeCaption.split(' · ')[0], caption:caption.split(' · ')[0],
    beforeCount, visibleCount:count, actualDownloadPath:route, pdf:actual};
  if (expectFixed) {
    assert(caption.startsWith(target.name), 'Visible report title differs from the selected process');
    assert.equal(route, '/api/hr/reports/' + target.value + '.pdf');
    assert.equal(actual.process, target.name);
  } else {
    assert.equal(caption, beforeCaption);
    assert.equal(route, '/api/hr/reports/' + original + '.pdf');
    assert.equal(actual.process, choices.find(c => c.value === original).name);
  }
  assert.equal(actual.count, count);

  // A script-generated change while a real modal is open must preserve the accepted selection.
  const rejected = await picker.evaluate((select, requested) => {
    const modal = document.getElementById('dialog');
    if (!(modal instanceof HTMLDialogElement) || modal.open) throw Error('Expected the closed application dialog');
    try {
      modal.showModal();
      select.value = requested;
      select.dispatchEvent(new Event('change', {bubbles:true}));
      return select.value;
    } finally { modal.close(); }
  }, original);
  result.blockedModalSelection = rejected;
  if (expectFixed) assert.equal(rejected, target.value);
  return result;
}
module.exports = {exercise};
