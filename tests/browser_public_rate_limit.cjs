// Exercise the public admission page with browser-native navigation and no JS in the page.
const assert = require('node:assert/strict');
const { execFileSync } = require('node:child_process');
const { chromium } = require('playwright-core');

async function main() {
  const html = execFileSync(process.env.WAVELINK_TEST_PYTHON || 'python', [
    '-B', '-c', 'from deploy.gate import Gate; import sys; sys.stdout.buffer.write(Gate.public_rate_limit_page().body)'
  ], { encoding: 'utf8' });
  const browser = await chromium.launch({ executablePath: process.env.WAVELINK_TEST_CHROMIUM, headless: true });
  try {
    const url = 'https://demo.example.test/__demo/public?area=inventory';
    for (const width of [390, 1280]) {
      const page = await browser.newPage({ viewport: { width, height: 800 }, javaScriptEnabled: false });
      let requests = 0;
      await page.route('**/*', route => {
        assert.equal(route.request().url(), url);
        requests++;
        return route.fulfill(requests === 1
          ? { status: 429, contentType: 'text/html; charset=utf-8', body: html }
          : { status: 200, contentType: 'text/plain', body: 'Fictional admission succeeded' });
      });
      assert.equal((await page.goto(url)).status(), 429);
      const link = page.getByRole('link', { name: 'Try again / Tentar novamente' });
      assert(await link.isVisible());
      const bounds = await link.boundingBox();
      assert(bounds.x >= 0 && bounds.x + bounds.width <= width && bounds.height >= 44);
      await page.keyboard.press('Tab');
      assert(await link.evaluate(node => node === document.activeElement));
      const [response] = await Promise.all([
        page.waitForResponse(response => response.url() === url && response.status() === 200),
        page.keyboard.press('Enter')
      ]);
      assert.equal(response.request().method(), 'GET');
      assert.equal(page.url(), url);
      assert.equal(requests, 2);
      await page.close();
    }
  } finally {
    await browser.close();
  }
}
main().catch(error => { console.error(error); process.exitCode = 1; });
