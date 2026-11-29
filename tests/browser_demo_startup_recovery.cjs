'use strict';
const assert = require('node:assert/strict');
const {chromium} = require('playwright-core');

const origin = new URL(process.argv[2]);
assert.equal(origin.protocol, 'https:');
assert.equal(origin.hostname, '127.0.0.1');
const entry = new URL('/__demo/public?area=home', origin).href;

async function visitFingerprint(page) {
    // Compare only a digest of this test visit. Never print or persist its bearer.
    return page.evaluate(async () => {
        const id = new URLSearchParams(location.search).get('browser_workspace');
        const db = await new Promise((resolve, reject) => {
            const request = indexedDB.open('pxgeo-dive-check-1', 1);
            request.onsuccess = () => resolve(request.result);
            request.onerror = () => reject(request.error);
        });
        try {
            const saved = await new Promise((resolve, reject) => {
                const request = db.transaction('state').objectStore('state').get('window:' + id + ':main');
                request.onsuccess = () => resolve(request.result);
                request.onerror = () => reject(request.error);
            });
            if (!saved?.auth?.token) throw new Error('Fictional visit missing');
            const data = [id, saved.publicDemoUserId, saved.device_id, saved.auth.token];
            const digest = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(JSON.stringify(data)));
            return Array.from(new Uint8Array(digest));
        } finally { db.close(); }
    });
}

async function exercise(browser, {width = 390, mode}) {
    const ctx = await browser.newContext({viewport:{width,height:860}, serviceWorkers:'block', ignoreHTTPSErrors:true});
    const page = await ctx.newPage();
    page.setDefaultTimeout(30000);
    let failures = new Set();
    let entries = 0;
    let navigations = 0;
    page.on('request', r => {
        if (!r.isNavigationRequest() || r.frame() !== page.mainFrame()) return;
        navigations++;
        if (new URL(r.url()).pathname === '/__demo/public') entries++;
    });
    await ctx.route('**/*', route => {
        const uri = new URL(route.request().url());
        if (uri.origin !== origin.origin) return route.abort();
        const name = uri.pathname.split('/').pop();
        if (failures.has(name)) {
            const status = name === 'me' ? 429 : 503;
            return route.fulfill({status, contentType:'text/plain', headers:{'Cache-Control':'no-store'}, body:'Temporarily unavailable'});
        }
        return route.continue();
    });
    try {
        if (mode === 'cold-assets') failures = new Set(['personal_home.js', 'home_workspace.js', 'app.js']);
        if (mode === 'lost-first-guard') failures = new Set(['profile_language.js', 'app.js']);
        if (mode === 'late-init') failures = new Set(['me']);
        await page.goto(entry, {waitUntil:'commit'});
        const home = lang => page.locator('html[lang="' + lang + '"] #personal-home .ph-footer');
        if (mode === 'healthy' || mode === 'portuguese') {
            await home('en').waitFor();
            const before = await visitFingerprint(page);
            if (mode === 'portuguese') failures = new Set(['personal_home.js']);
            await home('en').locator('a[hreflang="pt-BR"]').click();
            if (mode === 'healthy') {
                await home('pt-BR').waitFor();
                await home('pt-BR').locator('a[hreflang="en"]').click();
                await home('en').waitFor();
                assert.deepEqual(await visitFingerprint(page), before);
                assert.equal(await page.locator('#wl-demo-startup-recovery').count(), 0);
                assert.equal(entries, 1);
                console.log('PASS healthy EN/PT/EN',width);
                return;
            }
        }
        const pt = mode === 'portuguese';
        const panel = page.locator('#wl-demo-startup-recovery');
        const retry = panel.getByRole('button', {name:pt ? 'Tentar novamente' : 'Retry',exact:true});
        await retry.waitFor();
        assert.equal(await panel.getByRole('alert').innerText(), pt ? 'Não foi possível abrir a demonstração.' : 'The Demo could not finish opening.');
        const previous = page.url();
        const fingerprint = await visitFingerprint(page);
        const buttons = await retry.boundingBox();
        assert.ok(buttons.height >= 44 && buttons.width >= 44);
        // Persistent failure gets one fresh attempt per activation, without readmission.
        const count = navigations;
        if (mode === 'late-init') {
            await page.waitForTimeout(2200);
            assert.equal(navigations, count, 'a persistent 429 must wait for manual retry');
            assert.equal(entries, 1);
        }
        await retry.focus();
        await retry.press('Enter');
        await page.waitForFunction(() => document.readyState === 'complete');
        await retry.waitFor();
        assert.equal(navigations,count+1);
        assert.equal(page.url(),previous);
        failures.clear();
        await retry.click();
        await home(pt ? 'pt-BR' : 'en').waitFor();
        // The existing language switch removes its one-time handoff after saving.
        const canonical = new URL(previous);
        canonical.searchParams.delete('visit_language');
        assert.equal(page.url(),canonical.href);
        assert.deepEqual(await visitFingerprint(page), fingerprint);
        assert.equal(entries,1);
        assert.equal(navigations,count+2);
        assert.equal(await panel.count(),0);
        console.log('PASS',mode,width,'retained visit, route and language');
    } finally {await ctx.close();}
}

(async () => {
    const guard = require('node:fs').readFileSync(require('node:path').join(__dirname,'../deploy/demo_startup_recovery.js'),'utf8');
    for (const path of ['/', '/?browser_workspace=example', '/?public_demo=1', '/?wl_lang=pt-BR',
        '/__demo/login', '/__demo/login?browser_workspace=example&public_demo=1', '/fleet?browser_workspace=example&public_demo=1']) {
        const url = new URL(path, origin);
        const globals = {window:{}, location:url, URLSearchParams};
        require('node:vm').runInNewContext(guard, globals);
        assert.equal(globals.window.WavelinkDemoStartup, undefined);
    }
    console.log('PASS private, staff login and embedded contexts do not register the public guard');
    const browser = await chromium.launch({executablePath:process.env.WAVELINK_TEST_CHROMIUM,headless:true});
    try {
        for (const opts of [{mode:'healthy',width:1360},{mode:'healthy',width:390},{mode:'cold-assets'},
            {mode:'portuguese'},{mode:'lost-first-guard',width:1360},{mode:'late-init'}]) await exercise(browser,opts);
    } finally {await browser.close();}
})().catch(e => {console.error(e);process.exitCode=1;});
