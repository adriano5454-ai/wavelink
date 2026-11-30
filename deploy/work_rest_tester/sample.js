/* Public fictional sample. The only actions here change the displayed scope or export its PDF. */
(() => {
  'use strict';
  const words={
    vessel:['Vessel','Embarcação'],week:['Sample week (UTC)','Semana de exemplo (UTC)'],person:['Crew member','Tripulante'],
    summary:['Crew records','Registros da tripulação'],days:['Daily record','Registro diário'],status:['Coverage','Cobertura'],
    work:['Work','Trabalho'],rest:['Rest','Descanso'],unknown:['Unrecorded','Sem registro'],planned:['Planned','Previsto'],
    off:['Off roster','Fora da escala'],recorded:['Recorded','Registrado'],incomplete:['Incomplete','Incompleto'],unrecorded:['Unrecorded','Sem registro'],
    empty:['No sample records for this vessel and week.','Nenhum registro de exemplo para esta embarcação e semana.'],
    pdf:['Download personal PDF','Baixar PDF individual'],pdfIssue:['The personal PDF could not be prepared.','Não foi possível preparar o PDF individual.'],
    checks:['Rolling rest checks','Verificações de descanso em janelas móveis'],
    case:['Illustrative minimum rest: 10 hours in 24 hours and 77 hours in 7 days. Rolling windows may include earlier records and days outside the assignment.','Descanso mínimo ilustrativo de 10 horas em 24 horas e 77 horas em 7 dias. As janelas móveis podem incluir registros anteriores e dias fora da escala.'],
    noFlags:['No alerts in the sample calculation.','Sem alertas no cálculo de exemplo.'],
    drill:['Drill','Exercício'],callout:['Call-out','Chamado'],routine:['Work','Trabalho'],phase:['Recorded intervals','Períodos registrados'],
    duty:['Planned shifts','Turnos previstos'],noPlan:['No planned shift','Sem turno previsto'],history:['Previous rotation log','Registro da rotação anterior'],
    day:['Day (UTC)','Dia (UTC)'],periods:['Rest periods','Períodos de descanso'],maximum:['Maximum','Máximo'],minimum:['Minimum','Mínimo'],
    observed:['Observed duration','Duração observada'],two:['Rest in two longest periods','Descanso nos dois maiores períodos'],
    'data_gap_24h':['24-hour recording gap','Lacuna de registro em 24 horas'],'data_gap_7d':['7-day recording gap','Lacuna de registro em 7 dias'],
    rest_24h:['Rest below the 24-hour minimum','Descanso abaixo do mínimo em 24 horas'],rest_7d:['Rest below the 7-day minimum','Descanso abaixo do mínimo em 7 dias'],
    fragmented_rest:['Fragmented rest','Descanso fragmentado'],continuous_rest:['Short continuous rest period','Período contínuo de descanso curto'],
    rest_interval:['Long interval between rest periods','Intervalo longo entre períodos de descanso'],conflicting_records:['Conflicting records','Registros conflitantes'],
    drill_disturbance:['Drill interrupted rest','Exercício interrompeu o descanso'],callout_recovery:['Review rest after the call-out','Verificar o descanso após o chamado'],
    'Survey engineer':['Survey engineer','Engenheira de levantamento'],'Hydrographer':['Hydrographer','Hidrógrafa'],
    'Sonar operator':['Sonar operator','Operador de sonar'],'Deck supervisor':['Deck supervisor','Supervisora de convés']
  };
  const node=(tag,text,cls)=>{const el=document.createElement(tag);if(text!==undefined)el.textContent=text;if(cls)el.className=cls;return el;};
  const hours=m=>Math.floor(m/60)+' h'+(m%60?' '+m%60+' min':'');
  const ms=s=>Date.parse(s);
  const daySpan=86400000;
  function mount(root,lang,selection) {
    const pt=lang==='pt-BR';
    const t=k=>words[k]?.[pt?1:0]||k;
    const date=d=>pt?d.split('-').reverse().join('/'):d;
    const fullTime=s=>date(s.slice(0,10))+' '+s.slice(11,16);
    const weekRange=w=>date(w)+' – '+date(new Date(ms(w+'T00:00:00Z')+6*daySpan).toISOString().slice(0,10));
    const data=globalThis.WorkRestSampleData;
    const selects=node('div',undefined,'wrs-filters');
    let view,detail;
    function select(key,items,value,cb) {
      const control=node('select');control.setAttribute('data-wrs-'+key,'');
      for(const [id,label] of items){const opt=node('option',label);opt.value=id;control.append(opt);}
      control.value=value;control.addEventListener('change',()=>cb(control.value));
      const label=node('label',t(key));label.append(control);return label;
    }
    function duration(record,key) {
      const allUnknown = !record.workMinutes && !record.restMinutes && record.unknownMinutes > 0;
      if (allUnknown && (key === 'workMinutes' || key === 'restMinutes')) return '—';
      return hours(record[key]);
    }
    function minutesData(el,source) {
      for(const key of ['workMinutes','restMinutes','unknownMinutes','offRosterMinutes','plannedMinutes'])el.dataset[key]=source[key];
    }
    function showPerson(id,focus=false) {
      const p=view.people.find(x=>x.id===id);
      if(!p)return;
      selection.person=id;
      root.querySelector('[data-wrs-person]').value=id;
      for(const row of root.querySelectorAll('[data-wrs-crew]')) {
        const active=row.dataset.wrsCrew===id;
        row.classList.toggle('wrs-active',active);row.querySelector('button').setAttribute('aria-pressed',String(active));
      }
      detail.replaceChildren();
      const head=node('div',undefined,'wrs-detail-head'),title=node('h3',p.name+' · '+t(p.role));
      title.tabIndex=-1;head.append(title);
      const download=node('button',t('pdf'),'btn secondary');download.type='button';download.dataset.wrsPdf='';
      const feedback=node('span');feedback.setAttribute('role','status');
      download.onclick=()=>{try{globalThis.WorkRestPilotPdf.downloadSample({workspace:view,vessel:view.vessel.id,weekStart:view.weekStart,personId:p.id,revision:p.revision,language:lang});}catch{feedback.textContent=t('pdfIssue');}};
      head.append(download);detail.append(head,feedback,node('p',view.vessel.name+' · '+weekRange(view.weekStart)+' UTC','wrs-note'),node('h4',t('days')));
      const days=node('table',undefined,'wrs-days');
      days.dataset.wrsDays='';const header=days.createTHead().insertRow();
      for(const key of ['day','planned','work','rest','unknown']){const th=node('th',t(key));th.scope='col';header.append(th);}
      const body=days.createTBody();
      for(const day of p.workflow.days){
        const row=body.insertRow();row.dataset.wrsDay=day.date;row.dataset.status=day.status;minutesData(row,day);
        const th=node('th',date(day.date));th.scope='row';row.append(th);
        if(day.status==='outside-assignment'){
          const td=row.insertCell();td.colSpan=4;td.textContent=t('off');continue;
        }
        for(const key of ['plannedMinutes','workMinutes','restMinutes','unknownMinutes'])row.insertCell().textContent=duration(day,key);
      }
      detail.append(days);
      const periods=node('details',undefined,'wrs-disclosure');
      periods.append(node('summary',t('phase')+' / '+t('duty')));
      for(const day of p.workflow.days){
        const start=ms(day.date+'T00:00:00Z'), end=start+daySpan;
        const clipped=(row)=>{
          const a=Math.max(ms(row.start),start),b=Math.min(ms(row.end),end);
          if(b<=a)return '';
          return new Date(a).toISOString().slice(11,16)+'–'+(b===end?'24:00':new Date(b).toISOString().slice(11,16));
        };
        const item=node('div',undefined,'wrs-times');item.append(node('strong',date(day.date)+' UTC'));
        if(day.status==='outside-assignment')item.append(node('span',t('off')));
        else{
          const plan=p.plan.map(clipped).filter(Boolean);
          item.append(node('span',t('duty')+' · '+(plan.join(', ')||t('noPlan'))));
          const segments=p.result.segments.map(seg=>({time:clipped(seg),kind:seg.kind})).filter(seg=>seg.time);
          item.append(node('span',segments.map(seg=>seg.time+' '+t(seg.kind)).join(' · ')));
          if(day.previousRotation)item.append(node('small',t('history')));
        }
        periods.append(item);
      }
      detail.append(periods);
      const policy=node('details',undefined,'wrs-disclosure');policy.dataset.wrsChecks='';
      policy.append(node('summary',t('checks')+' ('+p.result.warnings.length+')'),node('p',t('case')));
      const list=node('ul');for(const w of p.result.warnings){
        const bounds=fullTime(w.start)+' – '+fullTime(w.end)+' UTC';
        const metrics=[];
        if(w.code==='fragmented_rest')metrics.push(t('periods')+' '+w.observedPeriods+' / '+w.maximumPeriods,t('two')+' '+hours(w.twoPeriodMinutes));
        if(Number.isFinite(w.observedMinutes))metrics.push(t('observed')+' '+hours(w.observedMinutes));
        if(Number.isFinite(w.unknownMinutes))metrics.push(t('unknown')+' '+hours(w.unknownMinutes));
        if(Number.isFinite(w.requiredMinutes))metrics.push(t('minimum')+' '+hours(w.requiredMinutes));
        if(Number.isFinite(w.maximumMinutes))metrics.push(t('maximum')+' '+hours(w.maximumMinutes));
        list.append(node('li',[t(w.code),bounds,...metrics].join(' · ')));
      }
      policy.append(p.result.warnings.length?list:node('p',t('noFlags')));detail.append(policy);
      if(focus)title.focus();
    }
    function draw(focusKey) {
      const vessel=data.vessels.some(v=>v.id===selection.vessel)?selection.vessel:'meridian';
      const week=data.weeks.includes(selection.week)?selection.week:data.weeks[0];
      view=data.workspace(vessel,week);
      const id=view.people.find(p=>p.id===selection.person)?.id||view.people.find(p=>p.id==='nila-arden')?.id||view.people[0]?.id;
      selects.replaceChildren(select('vessel',data.vessels.map(v=>[v.id,v.name]),vessel,value=>{selection.vessel=value;draw('vessel');}),
        select('week',data.weeks.map(w=>[w,weekRange(w)+' UTC']),week,value=>{selection.week=value;draw('week');}));
      root.replaceChildren(selects);
      if(view.people.length){
        selects.append(select('person',view.people.map(p=>[p.id,p.name]),id,value=>showPerson(value)));
        root.append(node('h3',t('summary')));
        const table=node('table',undefined,'wrs-summary');table.dataset.wrsSummary='';
        const head=table.createTHead().insertRow();
        for(const key of ['person','status','work','rest','unknown','off']){const th=node('th',t(key));th.scope='col';head.append(th);}
        const body=table.createTBody();
        for(const p of view.people){
          const row=body.insertRow();row.dataset.wrsCrew=p.id;row.dataset.status=p.workflow.status;minutesData(row,p.workflow);
          const cell=node('th');cell.scope='row';const btn=node('button',p.name,'wrs-person');btn.type='button';btn.onclick=()=>showPerson(p.id,true);cell.append(btn);row.append(cell);
          for(const [key,value] of [['status',t(p.workflow.status)],['work',duration(p.workflow,'workMinutes')],['rest',duration(p.workflow,'restMinutes')],
                                     ['unknown',hours(p.workflow.unknownMinutes)],['off',hours(p.workflow.offRosterMinutes)]]) {
            const td=row.insertCell();td.dataset.label=t(key);td.textContent=value;
          }
        }
        detail=node('section',undefined,'wrs-detail');root.append(table,detail);showPerson(id);
      } else root.append(node('p',t('empty'),'wrs-empty'));
      if(focusKey)root.querySelector('[data-wrs-'+focusKey+']')?.focus();
    }
    root.removeAttribute('aria-live');draw();
  }
  globalThis.WorkRestSample=Object.freeze({mount});
})();
