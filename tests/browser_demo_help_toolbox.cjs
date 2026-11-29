'use strict';
const assert = require('node:assert/strict');
const {chromium} = require('playwright-core');

async function verify(page, origin) {
    await page.goto(origin + '/__demo/public?area=profile');
    await page.locator('html[lang=en] #wl-language-select').waitFor();
    for (const locale of ['en', 'pt-BR']) {
        if (locale === 'pt-BR') {
            await page.evaluate(() => { location.hash = 'profile'; });
            await page.locator('#wl-language-select').selectOption(locale);
            await page.locator('#profile-language button').click();
            await page.locator('html[lang="pt-BR"] #wl-language-select').waitFor();
        }
        await page.evaluate(() => { location.hash = 'toolbox'; });
        const rows = page.locator('#tb-results [data-toolbox-id]');
        await rows.first().waitFor();
        const statuses = await rows.locator('.eyebrow').allInnerTexts();
        for (const status of locale === 'en' ? ['open', 'finalised'] : ['Em aberto', 'Finalizado']) {
            assert(statuses.some(value => value.toLowerCase().startsWith(status.toLowerCase() + ' ')), status);
        }
        for (const label of await rows.locator('b').allInnerTexts()) {
            assert.match(label, locale === 'en' ? /Guests:\s*\d+\/\d+/ : /Visitantes:\s*\d+\/\d+/);
        }

        const checked = await page.evaluate(async language => {
            const base = '/static/' + (language === 'pt-BR' ? 'pt-BR/' : '');
            const response = await fetch(base + 'help_catalogue.json');
            if (!response.ok) throw Error('Help catalogue HTTP ' + response.status);
            const catalogue = await response.json();
            const normalize = value => value.replace(/\s+/gu, ' ').trim();
            const parser = new DOMParser();
            for (const topic of catalogue.topics) {
                const result = await fetch(base + 'help_topics/' + encodeURIComponent(topic.id) + '.html');
                if (!result.ok) throw Error('Missing article ' + topic.id);
                const document = parser.parseFromString(await result.text(), 'text/html');
                const article = document.querySelector('article');
                article.querySelectorAll('script,style,template').forEach(node => node.remove());
                const walker = document.createTreeWalker(article, NodeFilter.SHOW_TEXT);
                const parts = [];
                for (let node = walker.nextNode(); node; node = walker.nextNode()) parts.push(node.nodeValue);
                if (topic.text !== normalize(parts.join(' ')) ||
                    topic.heading !== normalize(article.querySelector('h1').textContent)) {
                    throw Error('Help index differs from ' + language + '/' + topic.id);
                }
            }
            return catalogue.topics.length;
        }, locale);
        assert(checked > 0);
        console.log('PASS', locale, statuses.length, 'Toolbox rows and', checked, 'indexed Help articles');
    }
}

(async () => {
    const origin = new URL(process.argv[2]);
    assert(['localhost', '127.0.0.1'].includes(origin.hostname), 'Use a fictional localhost Demo');
    const browser = await chromium.launch({executablePath:process.env.WAVELINK_TEST_CHROMIUM, headless:true});
    try {
        const context = await browser.newContext({viewport:{width:389, height:844}, ignoreHTTPSErrors:true, serviceWorkers:'block'});
        await context.route('**/*', route => new URL(route.request().url()).origin === origin.origin ? route.continue() : route.abort());
        await verify(await context.newPage(), origin.origin);
    } finally {
        await browser.close();
    }
})().catch(error => { console.error(error.message); process.exitCode = 1; });
