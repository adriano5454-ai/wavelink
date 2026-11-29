'use strict';
const assert = require('node:assert/strict');
const {chromium} = require('playwright-core');
const origin = new URL(process.argv[2]);
assert.equal(origin.hostname, 'company-startup.test');
assert.equal(origin.protocol, 'https:');
const baseline = process.argv.includes('--baseline');
function workspaceURL(href) {
    const url = new URL(href);
    url.searchParams.delete('wl_open_retry');
    return url.href;
}

async function exercise(browser, width, normal) {
    const ctx = await browser.newContext({viewport:{width,height:870}, ignoreHTTPSErrors:true, serviceWorkers:'block'});
    const page = await ctx.newPage();
    page.setDefaultTimeout(20000);
    let blocked = normal ? '' : (width === 390 && !baseline ? 'all-scripts' : 'app.js');
    let logins = 0;
    let guestEntries = 0;
    await ctx.route('**/*', route => {
        const req = route.request(), url = new URL(req.url());
        if (url.origin !== origin.origin) return route.abort();
        if (url.pathname.startsWith('/__demo/')) guestEntries++;
        if (url.pathname === '/api/login' && req.method() === 'POST') logins++;
        if ((blocked === 'all-scripts' && req.resourceType() === 'script') || (blocked && url.pathname.endsWith('/'+blocked))) return route.fulfill({
            status:503,contentType:'text/plain',headers:{'Cache-Control':'no-store'},body:'Fixture resource unavailable'});
        return route.continue();
    });
    try {
        await page.goto(origin.href, {waitUntil:'domcontentloaded'});
        if (baseline && !normal) {
            const opening = page.locator('#app > .loading[role=status]');
            await opening.waitFor();
            await page.waitForTimeout(17500);
            assert.match(await opening.innerText(), /Abrindo/);
            assert.equal(await page.locator('#app button, #app a, #login-form').count(), 0);
            console.log('CONFIRMED baseline PT: private shell remained opening with no Retry or sign-in after app.js 503');
            return;
        }
        const login = page.locator('html[lang="pt-BR"] #login-form');
        if (!normal) {
            const retry = page.getByRole('button',{name:'Tentar novamente',exact:true});
            await retry.waitFor();
            const before = page.url();
            assert.ok((await retry.boundingBox()).height >= 44);
            if (width === 390) {
                await Promise.all([page.waitForNavigation({waitUntil:'domcontentloaded'}), retry.click()]);
                await retry.waitFor();
                assert.equal(new URL(page.url()).searchParams.get('wl_open_retry'), '1');
                assert.equal(logins, 0);
            }
            blocked = '';
            await retry.focus();
            await retry.press('Enter');
            await login.waitFor();
            assert.equal(workspaceURL(page.url()),workspaceURL(before));
        }
        await login.waitFor();
        await login.locator('[name=login_id]').fill('admin');
        await login.locator('[name=password]').fill(process.env.WL_FIXTURE_LOGIN_PASSWORD);
        await login.locator('[type=submit]').click();
        await page.locator('html[lang="pt-BR"] #personal-home').waitFor();
        await page.evaluate(()=>location.hash='profile');
        const select=page.locator('#wl-language-select');
        await select.waitFor();
        // Reset language per case by using the named account's actual preference flow.
        await select.selectOption('en');
        if (!normal) blocked='personal_home.js';
        await page.locator('#profile-language button').click();
        if (!normal) {
            const retry = page.getByRole('button',{name:'Retry',exact:true});
            await retry.waitFor();
            assert.equal(new URL(page.url()).hash,'#profile');
            const before = page.url();
            blocked='';
            await retry.click();
            await page.locator('html[lang="en"] #wl-language-select').waitFor();
            assert.equal(workspaceURL(page.url()),workspaceURL(before));
        }
        await page.locator('html[lang="en"] #wl-language-select').waitFor();
        assert.equal(await select.inputValue(),'en');
        await select.selectOption('pt-BR');
        await page.locator('#profile-language button').click();
        await page.locator('html[lang="pt-BR"] #wl-language-select').waitFor();
        assert.equal(await select.inputValue(),'pt-BR');
        assert.equal(logins,1);
        assert.equal(guestEntries,0);
        console.log('PASS', width, normal?'normal':'recovered', 'private sign-in, named session and PT/EN/PT profile');
    } finally {await ctx.close();}
}
(async()=>{
    const browser=await chromium.launch({executablePath:process.env.WAVELINK_TEST_CHROMIUM,headless:true,
        args:['--no-proxy-server','--host-resolver-rules=MAP company-startup.test 127.0.0.1']});
    try {
        for (const width of baseline ? [390] : [1360,390]) {
            await exercise(browser,width,true);
            await exercise(browser,width,false);
        }
    } finally {await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
