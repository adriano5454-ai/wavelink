/* Render the actual Company Toolbox cards with the shipped EN/PT translation adapter. */
'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const runtime = process.argv[2];
if (!runtime) throw new Error('Supply the materialized Company candidate directory');
const load = name => fs.readFileSync(path.join(runtime,'app','static',name),'utf8').replace(/\r\n/g,'\n');
const src = load('fieldwork.js');
const marker = '  function cards(rows){';
const begin = src.indexOf(marker);
const end = src.indexOf('\n  }\n', begin);
assert(begin >= 0 && begin === src.lastIndexOf(marker) && end > begin);
const renderer = src.slice(begin, end + '\n  }'.length);

for (const locale of ['en','pt-BR']) {
    const window = {WAVELINK_LOCALE:locale};
    const context = vm.createContext({window, esc:String, projectOf:()=>'', state:{auth:{person:{user_id:'fixture-reader'}}},
        words:(en,pt)=>locale === 'pt-BR' ? pt : en, data:{talks:[]}});
    vm.runInContext(load('locale_pt_br.js'),context);
    vm.runInContext(load('i18n_pt_br.js'),context);
    context.__wl118 = window.WavelinkI18n;
    const cards = vm.runInContext('(' + renderer + ')', context);
    for (const [state,pt] of [['open','Em aberto'],['finalised','Finalizado']]) {
        const row = {id:'fictional-talk',status:state,meta:{event_utc:'2026-11-23',work_description:'Saved open title',site:'Fixture'},
            attendees:[],guests:['a','b'],acknowledgements:{},guest_acknowledgements:{a:true},template:{definition:{name:'Fixture'}}};
        const html = cards([row]);
        assert(html.includes('<p class="eyebrow">' + (locale==='en' ? state[0].toUpperCase() + state.slice(1) : pt) + ' '));
        assert(html.includes((locale==='en' ? 'Guests: ' : 'Visitantes: ') + '1/2'));
        assert(html.includes('<h2>Saved open title</h2>'));
    }
}
console.log('4 bilingual Toolbox status and attendance rows passed');
