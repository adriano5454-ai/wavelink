let readingRange={period:'1'},readingRangeConsumption=true,readingRangeProduct='fresh_water',readingRangeEditing=false,readingRangeDraft={};
function readingRangeQuery(id){
 return new URLSearchParams({site_id:id,...readingRange}).toString();
}
function readingRangeControls(make,range){
 const block=make('div');block.style.cssText='display:flex;flex-wrap:wrap;align-items:end;gap:.5rem;margin:1rem 0';
 const selectRange=make('select');selectRange.id='vessel-reading-period';
 for(const [v,t] of [['1',fmT('1 mês','1 month')],['3',fmT('3 meses','3 months')],['6',fmT('6 meses','6 months')],['12',fmT('12 meses','12 months')],['custom',fmT('Personalizado','Custom')]]){
  const o=make('option',t);o.value=v;selectRange.append(o);
 }
 selectRange.value=readingRangeEditing?'custom':readingRange.period;
 function wrap(t,input){const l=make('label',t);l.style.cssText='display:grid;gap:.25rem;max-width:100%';l.append(input);return l;}
 const start=make('input'),end=make('input');start.type=end.type='date';start.value=readingRangeDraft.from??range.from;end.value=readingRangeDraft.to??range.to;
 start.max=end.max=new Date().toISOString().slice(0,10);
 const form=make('div');form.style.cssText='display:flex;flex-wrap:wrap;align-items:end;gap:.5rem';
 const apply=make('button',fmT('Mostrar período','Show date range'));apply.id='vessel-reading-range-apply';apply.type='button';apply.className='btn';
 const status=make('p',range.from+' → '+range.to+' (UTC)');status.style.margin='0';status.setAttribute('aria-live','polite');
 form.append(wrap(fmT('De (UTC)','From (UTC)'),start),wrap(fmT('Até (UTC)','To (UTC)'),end),apply);
 const custom=()=>{form.style.display=selectRange.value==='custom'?'flex':'none';};
 const load=async next=>{
  readingRangeEditing=false;
  readingRangeDraft={};
  readingRange=next;
  const page=location.hash;
  await route();
  if(location.hash===page)document.getElementById('vessel-reading-period')?.focus({preventScroll:true});
 };
 selectRange.onchange=()=>{readingRangeEditing=selectRange.value==='custom';custom();if(!readingRangeEditing)load({period:selectRange.value});}; start.oninput=()=>{readingRangeDraft.from=start.value;};end.oninput=()=>{readingRangeDraft.to=end.value;};
 apply.onclick=()=>{
  if(!start.value||!end.value||start.value<'1900-01-01'||start.value>end.value||end.value>end.max||Date.parse(end.value)-Date.parse(start.value)>366*86400000){
   status.textContent=fmT('Informe datas UTC válidas de até 12 meses, sem datas futuras.','Enter valid UTC dates up to 12 months, with no future dates.');return;
  }
  load({period:'custom',start:start.value,end:end.value});
 };
 custom();block.append(wrap(fmT('Período','Period'),selectRange),form,status);return block;
}

function fleetConsumptionOverview(overview, related, fmt, make, range) {
 const tr=(pt,en)=>fmT(pt,en), utc=86400000, svgNS='http://www.w3.org/2000/svg';
 const dateFmt=new Intl.DateTimeFormat(document.documentElement.lang,{timeZone:'UTC',month:'short',day:'numeric'});
 const numberFmt=new Intl.NumberFormat(document.documentElement.lang,{notation:'compact',maximumFractionDigits:1});
 const svg=(tag,attrs={},value='')=>{
  const el=document.createElementNS(svgNS,tag);for(const [k,v] of Object.entries(attrs))el.setAttribute(k,v);
  el.textContent=value;return el;
 };
 const grid=make('div');grid.className='wl-usage-grid';
 const heading=make('h3',tr('Consumo no período','Consumption in this period'));
 const caveat=make('p',tr('Somente dias com balanço registrado. Espaços em branco não são consumo zero.','Only recorded days are plotted. Gaps do not mean zero consumption.'));
 caveat.className='wl-usage-note';
 overview.replaceChildren(heading,caveat,grid);
 for(const [key,label,unit,color] of [
 ['fresh_water',tr('Água doce','Freshwater'),'m³','#087f83'],
 ['diesel','Diesel','L','#335f9b']]){
  const art=make('article');art.className='wl-usage-tile';art.dataset.usageKind=key;
  const head=make('div');head.className='wl-usage-label';head.append(make('h4',label),make('span',unit));art.append(head);grid.append(art);
  const rows=related(key).filter(r=>Number.isFinite(r.used)&&r.used>=0&&Number.isFinite(Date.parse(r.day))).slice().reverse();
  if(!rows.length){art.append(make('p',tr('Sem balanços neste período.','No daily balances in this period.')));continue;}
  const dates=rows.map(r=>Date.parse(r.day)), first=Date.parse(range.from), last=Date.parse(range.to), days=Math.round((last-first)/utc)+1;
  const total=rows.reduce((s,r)=>s+Math.round(r.used*1000),0)/1000;
  const stat=make('div');stat.className='wl-usage-stat';stat.append(make('strong',fmt.format(total)+' '+unit),make('span',rows.length+' '+(rows.length===1?tr('dia registrado','recorded day'):tr('dias registrados','recorded days'))));art.append(stat);
  const max=Math.max(...rows.map(r=>r.used)), step=Math.pow(10,Math.floor(Math.log10(max||1)));
  const limit=Math.ceil((max||1)/step)*step, left=49,right=335,baseline=100,height=79;
  const width=(right-left)/days, barW=Math.min(24,Math.max(.8,width*.72));
  const img=svg('svg',{viewBox:'0 0 348 132',role:'img','aria-label':label+' · '+tr('consumo diário registrado','recorded daily consumption')+' · '+unit,class:'wl-usage-chart'});
  for(const t of [1,.5,0]){
   const y=baseline-height*t;
   img.append(svg('line',{x1:left,x2:right,y1:y,y2:y,class:'wl-usage-rule'}),svg('text',{x:left-7,y:y+4,'text-anchor':'end'},numberFmt.format(limit*t)));
  }
  for(let i=0;i<rows.length;i++){
   const r=rows[i], x=left+(Math.round((dates[i]-first)/utc)+.5)*width,q=r.used>0?height*r.used/limit:0;
   const bar=q>0?svg('rect',{x:x-barW/2,y:baseline-q,width:barW,height:q,rx:Math.min(2,barW/2),fill:color,'data-day':r.day}):
    svg('circle',{cx:x,cy:baseline,r:2,fill:color,'data-day':r.day});
   bar.append(svg('title',{},r.day+' · '+fmt.format(r.used)+' '+unit));img.append(bar);
  }
  for(const [x,d,anchor] of first===last?[[ (left+right)/2,first,'middle']]:[[left,first,'start'],[right,last,'end']]){
   img.append(svg('text',{x,y:121,'text-anchor':anchor},dateFmt.format(d)));
  }
  art.append(img);
 }
}

function renderConsumption(card,result,site,kinds,make){
 const pt=(a,b)=>fmT(a,b), panel=make('section'), fmt=new Intl.NumberFormat(document.documentElement.lang,{maximumFractionDigits:3});
 panel.id='fleet-consumption';card.append(panel);
 panel.append(make('h2',pt('Consumo diário da embarcação','Daily vessel consumption')),
  make('p',pt('Estimativa por balanço de estoque do dia UTC. Some todos os tanques do mesmo produto. As leituras de tanques não geram consumo automaticamente.','Stock-balance estimate for a UTC day. Include all tanks for the same product. Tank readings do not automatically become consumption.')));
 const pick=make('select'),label=make('label',pt('Produto','Product'));pick.id='consumption-product';label.htmlFor=pick.id;
 const unit=k=>k==='fresh_water'?'m3':'L', symbol=k=>unit(k)==='m3'?'m³':'L';
 const options=kinds.map(([k,n])=>[k,n+' ('+symbol(k)+')']);
 for(const [k,n] of options){const o=make('option',n);o.value=k;pick.append(o);}
 const overview=make('div');overview.className='wl-usage-overview';panel.append(overview);
 panel.append(label,pick);pick.value=readingRangeProduct;
 const chart=make('div');chart.id='consumption-chart';
 const related=k=>[...(result.consumption?.[k]||[])].filter(r=>r.day>=result.range.from&&r.day<=result.range.to).sort((a,b)=>b.day.localeCompare(a.day));
 const fields=[
  ['opening',pt('Estoque inicial','Opening stock')],['closing',pt('Estoque final','Closing stock')],
  ['received',pt('Recebido (abastecimento)','Received (refill or bunkering)')],['produced',pt('Produzido a bordo','Produced onboard')],
  ['transfer_in',pt('Transferência externa recebida','External transfer in')],['transfer_out',pt('Transferência externa enviada','External transfer out')],
  ['other_out',pt('Outras saídas sem consumo','Other non-consumption removals')]];
 if(site&&result.can_record_consumption){
  const b=make('button',pt('Registrar balanço','Record daily balance'));
  b.id='add-consumption';b.type='button';b.className='btn primary';b.style.marginTop='.65rem';panel.append(b);
  b.onclick=()=>{
   const send=operation((p,o)=>action('record_consumption',p,o)), yesterday=new Date(Date.now()-86400000).toISOString().slice(0,10);
   const amountFields=fields.map(([k,n],i)=>field('usage-'+k,n,i<2?'':'0','text',true)).join('');
   const note=pt('Use a unidade indicada em todos os campos. Não conte transferências entre tanques da mesma embarcação nem registre o mesmo movimento duas vezes.','Use the displayed unit for all fields. Do not count transfers between this vessel’s own tanks or enter any movement twice.');
   const read=()=>{
    const contents=val('usage-kind'),day=val('usage-day'),data={site_id:site.id,version:site.version,contents,day,unit:unit(contents)};
    if(!/^\d{4}-\d{2}-\d{2}$/.test(day)||day<'2000-01-01'||day>yesterday)throw Error(pt('Informe um dia UTC já encerrado.','Enter a completed UTC day.'));
    for(const [k] of fields){
     const raw=val('usage-'+k).trim().replace(',','.');
     if(!/^\d+(?:\.\d{1,3})?$/.test(raw)||Number(raw)>1e9)throw Error(pt('Informe quantidades não negativas com até três casas decimais.','Enter nonnegative amounts with up to three decimal places.'));
     data[k]=Number(raw);
    }
    const used=(['opening','received','produced','transfer_in'].reduce((s,k)=>s+Math.round(1000*data[k]),0)-
      ['closing','transfer_out','other_out'].reduce((s,k)=>s+Math.round(1000*data[k]),0))/1000;
    if(used<0)throw Error(pt('O balanço ficou negativo. Confira os estoques e movimentos.','The balance is negative. Check stocks and movements.'));
    return {data,used};
   };
   modal(b.textContent,'<p>'+note+'</p>'+select('usage-kind',pt('Produto','Product'),options,pick.value)+
    field('usage-day',pt('Data UTC','UTC date'),yesterday,'date',true)+amountFields+
    '<p id="usage-preview" aria-live="polite"></p>',async()=>{
     const {data}=read();
     if((result.consumption[data.contents]||[]).some(r=>r.day===data.day))throw Error(pt('Já existe um balanço deste produto nessa data.','A balance for this product and date already exists.'));
     await send(data);
     readingRangeProduct=data.contents;
     lockTransition();
     await route();
    },pt('Salvar balanço','Save balance'));
   document.getElementById('usage-day').max=yesterday;
   const preview=()=>{
    const kind=val('usage-kind'),production=document.getElementById('usage-produced');
    production.disabled=kind!=='fresh_water';if(production.disabled)production.value='0';
    try{const {used}=read();document.getElementById('usage-preview').textContent=pt('Consumo estimado: ','Estimated consumption: ')+fmt.format(used)+' '+symbol(kind);}
    catch(e){document.getElementById('usage-preview').textContent=!val('usage-opening')||!val('usage-closing')?pt('Preencha o estoque inicial e final para calcular.','Enter opening and closing stock to calculate.'):e.message;}
   };
   for(const id of ['kind','day',...fields.map(([k])=>k)])document.getElementById('usage-'+id)?.addEventListener('input',preview);
   preview();
  };
 }
 if(site&&!result.can_record_consumption)panel.append(make('p',pt('Somente leitura. Solicite ao administrador permissão para registrar consumo nesta embarcação.','Read only. Ask your administrator for permission to post consumption for this vessel.')));
 panel.append(chart);
 function draw(){
  fleetConsumptionOverview(overview,related,fmt,make,result.range);
  chart.replaceChildren();const k=pick.value,u=symbol(k),rows=related(k);
  if(!rows.length){chart.append(make('p',pt('Nenhum balanço registrado para este produto.','No daily balances recorded for this product.')));return;}
  const newest=rows[0], total=rows.reduce((sum,r)=>sum+Math.round(r.used*1000),0)/1000;
  chart.append(make('p',pt('Último dia registrado: ','Latest recorded day: ')+fmt.format(newest.used)+' '+u+' ('+newest.day+')'),
   make('p',pt('Total dos dias registrados no período: ','Total for recorded days in range: ')+fmt.format(total)+' '+u+' · '+rows.length+' '+pt('dias, não necessariamente consecutivos','days, not necessarily consecutive')),
   make('h3',pt('Balanços no período','Balances in range')));
  const list=make('ul');list.style.cssText='list-style:none;margin:0;padding:0';
  for(const r of rows){
   const li=make('li');li.style.cssText='padding:.5rem 0;border-bottom:1px solid #9cb1bc';
   const row=make('div');row.style.cssText='display:flex;flex-wrap:wrap;justify-content:space-between;gap:.25rem';
   row.append(make('time',r.day),make('strong',fmt.format(r.used)+' '+u));
   row.querySelector('time').dateTime=r.day;
   const detail=make('details');detail.append(make('summary',pt('Ver balanço','View balance')));
   for(const [field,label] of fields)detail.append(make('div',label+': '+fmt.format(r[field])+' '+u));
   li.append(row,detail);list.append(li);
  }chart.append(list);
 }
 pick.onchange=()=>{readingRangeProduct=pick.value;draw();};draw();return panel;
}

function renderFleetConsumptionComparison(card,result,make){
 const t=fmT, fmt=new Intl.NumberFormat(document.documentElement.lang,{maximumFractionDigits:3});
 const wrap=make('section');wrap.className='wl-usage-overview';wrap.id='fleet-usage-compare';
 const title=make('h2',t('Comparar consumo da frota','Compare fleet consumption'));title.id='fleet-usage-compare-title';wrap.setAttribute('aria-labelledby',title.id);
 const note=make('p',t('Totais dos dias registrados no período. Compare também a quantidade de dias com registros: sem registros não significa consumo zero.','Totals for recorded days in the selected period. Check how many days each vessel reported: no records does not mean zero consumption.'));
 note.className='wl-usage-note';
 wrap.append(title,note);card.append(wrap);
 const grid=make('div');grid.className='wl-usage-grid';wrap.append(grid);
 for(const [kind,label,unit] of [['fresh_water',t('Água doce','Freshwater'),'m³'],['diesel','Diesel','L']]){
  const tile=make('article');tile.className='wl-usage-tile';tile.dataset.compareKind=kind;
  const h=make('h3',label+' ('+unit+')');tile.append(h);
  const rows=result.sites.map(s=>[s,result.comparison[s.id]?.[kind]]);
  const max=rows.reduce((n,[,v])=>Math.max(n,v?.total||0),0);
  const scale=make('div');scale.className='wl-compare-scale';scale.setAttribute('aria-hidden','true');
  if(max>0){scale.append(make('span','0'),make('span',fmt.format(max)+' '+unit));tile.append(scale);}
  const list=make('ul');list.className='wl-compare-list';tile.append(list);
  for(const [site,value] of rows){
   const row=make('li');row.dataset.compareSite=site.id;
   const header=make('div');header.className='wl-compare-row';row.append(header);
   const link=make('a',site.name);link.href='#waterfuel/'+encodeURIComponent(site.id);link.addEventListener('click',()=>{readingRangeConsumption=true;});
   header.append(link);
   if(value){
    const amount=make('strong',fmt.format(value.total)+' '+unit);amount.dataset.compareTotal=String(value.total);header.append(amount);
    const track=make('div');track.className='wl-compare-track';track.setAttribute('aria-hidden','true');
    const bar=make('span');bar.style.width=(max ? (100*value.total/max) : 0)+'%';if(value.total===0)bar.dataset.zero='true';track.append(bar);row.append(track);
    row.append(make('small',String(value.days)+' '+(value.days===1?t('dia registrado','recorded day'):t('dias registrados','recorded days'))));
   }else row.append(make('small',t('Sem registros no período','No records in this period')));
   list.append(row);
  }
  grid.append(tile);
 }
}

async function showTankSection(id=''){
 beginPage(id?'waterfuel/'+id:'waterfuel');root.replaceChildren();
 const pending=document.createElement('p');pending.setAttribute('role','status');pending.textContent=fmT('Carregando leituras…','Loading readings…');root.append(pending);
 if(id&&!/^[a-f0-9-]{36}$/i.test(id))throw Error(fmT('Embarcação indisponível.','Vessel unavailable.'));
 const result=await api('/api/fleet/tank-readings?'+(id?readingRangeQuery(id):new URLSearchParams({comparison:'true',...readingRange})));
 const make=(tag,txt)=>{const e=document.createElement(tag);if(txt!==undefined)e.textContent=txt;return e};
 const card=make('section');card.className='card fleet77-card';
 root.innerHTML=AJInterface.markup(heading(fmT('Água e combustível','Water & fuel'),fmT('Leituras de tanques e consumo diário por embarcação.','Tank readings and daily consumption by vessel.')));
 const drop=make('select');drop.id='tank-vessel';const label=make('label',fmT('Embarcação','Vessel'));label.htmlFor=drop.id;
 for(const s of [{id:'',name:fmT('Todas as embarcações','All vessels')},...result.sites]){const opt=make('option',s.name);opt.value=s.id;drop.append(opt);}
 drop.value=id;drop.onchange=()=>{readingRangeConsumption=true;location.hash='waterfuel'+(drop.value?'/'+drop.value:'')};
 card.append(label,drop);root.append(card);
 if(!id){
  if(!result.sites.length){card.append(make('p',fmT('Nenhuma embarcação disponível.','No vessels available.')));return;}
  card.append(readingRangeControls(make,result.range));renderFleetConsumptionComparison(card,result,make);return;
 }
 const kinds=[['fresh_water',fmT('Água doce','Fresh water')],['diesel','Diesel / MGO'],['fuel_oil',fmT('Óleo combustível','Fuel oil')],['other_fuel',fmT('Outro combustível','Other fuel')]];
 const methods=[['gauge',fmT('Indicador','Gauge')],['sounding',fmT('Sondagem','Sounding')],['manual',fmT('Outra medição manual','Other manual measurement')]];
 const units=[['L','L'],['m3','m³'],['kg','kg'],['t','t']];
 const site=result.sites.find(s=>s.id===id);
 card.append(readingRangeControls(make,result.range));
 const tabs=make('div');tabs.style.cssText='display:flex;flex-wrap:wrap;gap:.5rem;margin:1rem 0';
 const readings=make('button',fmT('Leituras de tanques','Tank readings')), consumption=make('button',fmT('Consumo','Consumption'));
 readings.id='tank-readings-tab';consumption.id='tank-consumption-tab';readings.className=consumption.className='btn';
 tabs.append(consumption,readings);card.append(tabs);
 const body=make('div');card.append(body);
 const activate=show=>{readings.setAttribute('aria-pressed',String(!show));consumption.setAttribute('aria-pressed',String(show));readings.classList.toggle('primary',!show);consumption.classList.toggle('primary',show);body.hidden=show;balance.hidden=!show;};
 const balance=renderConsumption(card,result,site,kinds,make);
 readings.onclick=()=>{readingRangeConsumption=false;activate(false);};consumption.onclick=()=>{readingRangeConsumption=true;activate(true);};
 activate(readingRangeConsumption);
 if(result.can_record&&site){const b=make('button',fmT('Registrar leitura','Record reading'));b.id='add-tank-reading';b.type='button';b.className='btn';body.append(b);
 b.onclick=()=>{const send=operation((p,o)=>action('record_tank_reading',p,o));
 modal(fmT('Registrar leitura','Record reading'),field('tr-tank',fmT('Nome ou código do tanque','Tank name or ID'),'','text',true)+select('tr-kind',fmT('Conteúdo','Contents'),kinds,'fresh_water')+field('tr-qty',fmT('Quantidade restante','Remaining quantity'),'','text',true)+select('tr-unit',fmT('Unidade','Unit'),units,'L')+select('tr-method',fmT('Método','Method'),methods,'gauge')+field('tr-at',fmT('Horário UTC','Time (UTC)'),'','datetime-local',true),
 async()=>{const raw=val('tr-qty').trim().replace(',','.');if(!/^\d+(?:\.\d+)?$/.test(raw)||Number(raw)>1e9)throw Error(fmT('Confira a quantidade.','Check the quantity.'));await send({site_id:id,version:site.version,tank:val('tr-tank'),contents:val('tr-kind'),quantity:Number(raw),method:val('tr-method'),unit:val('tr-unit'),observed:val('tr-at')+'Z'});lockTransition();await route();});
 const kind=$('tr-kind'),unit=$('tr-unit'),observed=$('tr-at');
 observed.max=new Date().toISOString().slice(0,16);
 const updateUnits=()=>{for(const option of unit.options)option.disabled=kind.value==='fresh_water'&&!['L','m3'].includes(option.value);if(unit.selectedOptions[0]?.disabled)unit.value='L';};
 kind.addEventListener('change',updateUnits);updateUnits();};
 }
 const render=(title,rows)=>{body.append(make('h2',title));if(!rows.length){body.append(make('p',fmT('Nenhuma leitura registrada.','No readings recorded.')));return;}
 const ul=make('ul');for(const r of rows){const unit=units.find(x=>x[0]===r.unit)?.[1]||r.unit;const qty=new Intl.NumberFormat(document.documentElement.lang,{maximumFractionDigits:12}).format(r.quantity);const li=make('li',r.tank+' · '+(kinds.find(x=>x[0]===r.contents)?.[1]||r.contents)+' · '+qty+' '+unit+' · '+(methods.find(x=>x[0]===r.method)?.[1]||r.method)+' · '+r.observed);li.style.overflowWrap='anywhere';ul.append(li);}body.append(ul);};
 render(fmT('Última leitura por tanque','Latest reading per tank'),result.latest);
 const groups=new Map();
 for(const r of result.more?[]:result.history){const k=JSON.stringify([r.tank.trim().toLowerCase(),r.contents,r.unit]);if(!groups.has(k))groups.set(k,[]);groups.get(k).push(r);}
 if(groups.size){
  const hd=make('h2',fmT('Medições por tanque e unidade (só pontos observados)','Readings by tank and unit (observed points only)'));const pick=make('select'),lbl=make('label',fmT('Série','Series')),plot=make('div');pick.id='tank-series';lbl.htmlFor=pick.id;body.append(hd,lbl,pick,plot);
  const sets=[...groups.values()];sets.forEach((g,i)=>{const r=g[0],o=make('option',r.tank+' · '+(kinds.find(x=>x[0]===r.contents)?.[1]||r.contents)+' · '+r.unit);o.value=i;pick.append(o);});
  const draw=()=>{plot.replaceChildren();const data=[...sets[Number(pick.value)]].reverse();const max=Math.max(1,...data.map(r=>r.quantity));

   const svg=(p,n,a,t)=>{const e=document.createElementNS('http://www.w3.org/2000/svg',n);for(const [k,v] of Object.entries(a))e.setAttribute(k,v);if(t)e.textContent=t;p.append(e);return e;};
   const s=svg(plot,'svg',{width:'100%',viewBox:'0 0 600 180',role:'img','aria-label':fmT('Gráfico cronológico da quantidade medida, valores no histórico','Measured quantity over time; exact values in history')});
   const coords=data.map(r=>[60+(Date.parse(r.observed)-Date.parse(result.range.from))/(Date.parse(result.range.to+'T23:59:59Z')-Date.parse(result.range.from))*528,146-r.quantity/max*130]);
   svg(s,'path',{d:'M60 16V146H588',fill:'none',stroke:'#8c9da4'});
   coords.forEach(([cx,cy],i)=>{const dot=svg(s,'circle',{cx,cy,r:4,fill:'#157a8b'});svg(dot,'title',{},data[i].observed+' · '+data[i].quantity+' '+data[i].unit);});
   svg(s,'text',{x:3,y:22,fill:'currentColor','font-size':13},String(max));svg(s,'text',{x:32,y:149,fill:'currentColor','font-size':13},'0');
   svg(s,'text',{x:60,y:171,fill:'currentColor','font-size':13},result.range.from);svg(s,'text',{x:588,y:171,'text-anchor':'end',fill:'currentColor','font-size':13},result.range.to===result.range.from ? '' : result.range.to);
  };pick.onchange=draw;draw();
 }

 if(!result.more)render(fmT('Histórico no período','History in range'),result.history);
 if(result.more)body.append(make('p',fmT('Mais de 2.000 leituras no período. Selecione um intervalo menor para ver o histórico e o gráfico.','Over 2,000 readings in range. Select a shorter range to view the complete history and chart.')));
}
