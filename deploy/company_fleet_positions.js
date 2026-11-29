const fmT=(pt,en)=>String(window.WavelinkI18n?.locale||document.documentElement.lang).toLowerCase().startsWith('pt')?pt:en;

function fleetPositionsElement(tag, text) {
 const node=document.createElement(tag);
 if(text!==undefined)node.textContent=text;
 return node;
}

function showPositionForm(site) {
 const send=operation((payload,op)=>action('report_position',payload,op));
 const coordinate=(input,limit)=>{
  const raw=val(input).replace(',','.');
  const value=Number(raw);
  if(!/^[+-]?(?:\d+(?:\.\d+)?|\.\d+)$/.test(raw)||!Number.isFinite(value)||Math.abs(value)>limit)
   throw Error(fmT('Confira a latitude (±90°) e a longitude (±180°).','Check the latitude (±90°) and longitude (±180°).'));
  return value;
 };
 const title=fmT('Registrar posição','Report position')+' · '+site.name;
 modal(title,field('fm-lat',fmT('Latitude (graus)','Latitude (degrees)'),'','text',true)+
  field('fm-lon',fmT('Longitude (graus)','Longitude (degrees)'),'','text',true)+
  field('fm-time',fmT('Observado em UTC','Observed at UTC'),'','datetime-local',true)+
  field('fm-source',fmT('Fonte da leitura','Reading source'),'','text',true),async()=>{
   const observed=val('fm-time')+'Z';
   if(!Number.isFinite(Date.parse(observed))||Date.parse(observed)>Date.now())
    throw Error(fmT('Informe uma observação UTC válida, sem data futura.','Enter a valid UTC observation time in the past.'));
   await send({id:site.id,version:site.version,revision:site.position?.revision||0,
    lat:coordinate('fm-lat',90),lon:coordinate('fm-lon',180),observed,source:val('fm-source')});
   lockTransition();
   await route();
  });
 $('fm-time').max=new Date().toISOString().slice(0,16);
 $('fm-source').maxLength=120;
}

async function showFleetPositions() {
 beginPage('positions');
 const make=fleetPositionsElement;
 const pending=make('p',fmT('Carregando posições.','Loading positions.'));
 pending.setAttribute('role','status');
 root.replaceChildren(pending);
 const data=await api('/api/fleet/positions');
 root.innerHTML=AJInterface.markup(heading(fmT('Mapa da frota','Fleet map'),
  fmT('Posições informadas manualmente. Não há rastreamento ao vivo.','Manually reported positions. Live tracking is unavailable.')));
 const box=make('section');
 box.className='card fleet77-card';
 const back=make('a',fmT('Voltar às embarcações','Back to vessels'));back.href='#sites';back.className='btn';
 box.append(back);root.append(box);
 if(!data.sites.length) {
  box.append(make('p',fmT('Nenhuma embarcação ativa disponível para sua conta.','No active vessels available to your account.')));
  return;
 }
 const mapBox=make('div');
 box.append(mapBox,make('h2',fmT('Posições informadas','Reported positions')));
 const list=make('ol');
 list.className='wl-position-list';
 const number=new Intl.NumberFormat(document.documentElement.lang,{maximumFractionDigits:6});
 for(const site of data.sites) {
  const row=make('li'),position=site.position;
  row.append(make('strong',site.name));
  if(position) {
   const stamp=Date.parse(position.observed);
   const status=!Number.isFinite(stamp)?fmT('Horário desconhecido','Time unknown'):
    Date.now()-stamp>86400000?fmT('Desatualizada (mais de 24 h)','Stale (over 24 h)'):
    fmT('Informada nas últimas 24 h','Reported within 24 h');
   const label=make('p',status);label.className='wl-position-status';
   const coords=make('p',fmT('Latitude','Latitude')+' '+number.format(position.lat)+'°, '+fmT('longitude','longitude')+' '+number.format(position.lon)+'°');
   coords.className='wl-fleet-coordinates';
   const when=make('p',fmT('Observação em UTC','Observed at UTC')+' · ');
   const time=make('time',Number.isFinite(stamp)?new Date(stamp).toISOString().slice(0,19).replace('T',' '):fmT('Desconhecida','Unknown'));
   if(Number.isFinite(stamp))time.dateTime=position.observed;
   when.append(time);
   row.append(label,coords,when,make('p',fmT('Fonte','Source')+' · '+position.source));
  } else {
   row.append(make('p',fmT('Nenhuma posição informada.','No reported position.')));
  }
  if(data.admin) {
   const button=make('button',fmT('Registrar posição','Report position'));
   button.type='button';button.className='btn';button.setAttribute('aria-label',button.textContent+' · '+site.name);
   button.onclick=()=>showPositionForm(site);row.append(button);
  }
  list.append(row);
 }
 box.append(list);
 const addSvg=(parent,tag,attrs,text)=>{
  const node=document.createElementNS('http://www.w3.org/2000/svg',tag);
  for(const [key,value] of Object.entries(attrs))node.setAttribute(key,value);
  if(text!==undefined)node.textContent=text;
  parent.append(node);
  return node;
 };
 try {interactiveFleetMap(mapBox,addSvg,make,data.sites);}
 catch {mapBox.replaceChildren(make('p',fmT('Mapa indisponível. Consulte as coordenadas abaixo.','Map unavailable. Coordinates are listed below.')));}
}

function companyFleetNavigation() {
 const nav=fleetPositionsElement('nav');
 nav.className='wl-company-fleet-links';
 nav.setAttribute('aria-label',fmT('Consumo e posições','Consumption and positions'));
 for(const [hash,label,id] of [
  ['waterfuel',fmT('Água e combustível','Water & fuel'),'fleet-waterfuel'],
  ['positions',fmT('Mapa da frota','Fleet map'),'fleet-positions']]) {
  const link=fleetPositionsElement('a',label);
  link.href='#'+hash;link.className='btn';link.id=id;nav.append(link);
 }
 root.querySelector('.fleet77-workspace')?.prepend(nav);
}
