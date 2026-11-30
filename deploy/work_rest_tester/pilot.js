/* UI for the named, single-vessel Demo pilot. All changes pass through the host's authenticated client. */
(function install(global) {
  'use strict';
  const mounts = new WeakMap();
  const dayMs = 86400000;
  const activities = ['routine', 'rest', 'drill', 'callout'];
  const text = {
    title:['Work & Rest','Trabalho e descanso'], pilot:["Fictional simulation","Simulação fictícia"],
    scope:['Vessel week','Semana da embarcação'], crew:['Assigned crew','Tripulação escalada'],
    loading:['Loading this vessel week…','Carregando a semana da embarcação…'],
    saving:["Updating this tab…","Atualizando esta aba…"], refreshing:["Reading this tab’s records…","Lendo os registros desta aba…"],
    refresh:['Refresh records','Atualizar registros'], actor:["Simulated role","Papel simulado"],
    terms:["Fictional records · UTC · Separate from payroll","Registros fictícios · UTC · Separado do ponto para pagamento"],
    member:['Crew member','Tripulante'], status:['Week status','Estado da semana'],
    gaps:['Unrecorded','Sem registro'], noGaps:['No gaps','Sem lacunas'], noCrew:['No crew records in your scope.','Nenhum registro de tripulante no seu escopo.'],
    revision:['Revision','Revisão'], draft:['Draft','Rascunho'], returned:['Returned','Devolvido'], submitted:['Submitted','Enviado'], approved:['Approved','Aprovado'],
    planned:['Planned shift','Turno previsto'], work:['Work','Trabalho'], rest:['Rest','Descanso'], routine:['Work','Trabalho'],
    watch:['Watch','Serviço de quarto'], drill:['Drill','Exercício'], callout:['Call-out','Chamado'], unknown:['Unrecorded','Sem registro'],
    day:['Day (UTC)','Dia (UTC)'], timeline:['Planned and recorded week','Semana prevista e registrada'],
    tracks:['Planned shift above, recorded time below. Select a day for intervals.','O turno previsto aparece acima e os períodos registrados, abaixo. Selecione um dia para ver os intervalos.'],
    actual:['Recorded intervals','Períodos registrados'], emptyEvents:['No actual intervals were recorded for this day.','Nenhum período foi registrado neste dia.'],
    noPlan:['No planned shift for this day.','Nenhum turno previsto para este dia.'], activity:['Activity','Atividade'],
    closed:['Close record','Fechar registro'], pdf:['Download personal PDF','Baixar PDF individual'],
    pdfDone:['Personal PDF prepared.','PDF individual preparado.'], pdfFailed:['The PDF could not be prepared. Refresh this record and try again.','Não foi possível preparar o PDF. Atualize o registro e tente novamente.'],
    edit:['Register time','Registrar período'], correct:['Correct interval','Corrigir período'], from:['Start (UTC)','Início (UTC)'], to:['End (UTC)','Fim (UTC)'],
    overnight:['For an overnight interval, use the following date for the end.','Para um período que atravessa a meia-noite, use a data seguinte no campo de fim.'],
    note:['Note (optional)','Observação (opcional)'], reason:['Reason (required)','Motivo (obrigatório)'],
    cancel:['Cancel','Cancelar'], save:['Save interval','Salvar período'], saveCorrection:['Save correction','Salvar correção'],
    submit:['Submit for review','Enviar para revisão'], approve:['Approve week','Aprovar semana'], return:['Return to crew','Devolver ao tripulante'], reopen:['Reopen week','Reabrir semana'],
    ack:['I acknowledge the unrecorded time and submit this week as incomplete.','Estou ciente dos períodos sem registro e envio esta semana como incompleta.'],
    lockSubmitted:['Submitted for review. Crew editing is locked.','Enviado para revisão. A edição pelo tripulante está bloqueada.'],
    lockApproved:["Approved in the simulation. The fictional reviewer can reopen the week for crew edits.","Aprovado na simulação. O revisor fictício pode reabrir a semana para o tripulante editar."],
    returnedGuide:['Returned for changes. The crew member may correct and resubmit this week.','Devolvido para ajustes. O tripulante pode corrigir e reenviar a semana.'],
    history:['Record history','Histórico do registro'], noHistory:["No simulated changes recorded for this week.","Nenhuma alteração simulada registrada nesta semana."],
    addEvent:['Interval added','Período adicionado'], correctEvent:['Interval corrected','Período corrigido'], submitEvent:['Submitted for review','Enviado para revisão'],
    approveEvent:['Week approved','Semana aprovada'], returnEvent:['Returned for changes','Devolvido para ajustes'], reopenEvent:['Week reopened','Semana reaberta'],
    before:['Before','Antes'], after:['After','Depois'], detail:['Personal week','Semana individual'],
    coverage:['Time in this vessel assignment','Tempo nesta escala da embarcação'], checks:['Rolling rest checks','Verificações de descanso em janelas móveis'],
    checkNote:['Illustrative minimum-rest checks use recorded time across UTC day boundaries.','As verificações ilustrativas de descanso mínimo usam períodos registrados que atravessam a meia-noite UTC.'],
    duration:['Duration','Duração'], distribution:['Distribution','Distribuição'], within:['Within reference','Dentro da referência'],
    boundary:['Rest spans the boundary','Descanso atravessa o limite da janela'], warning:['Threshold warning','Alerta de limite'],
    review:['Review required','Revisão necessária'], incomplete:['Incomplete','Incompleto'], daily:['Last 24 hours','Últimas 24 horas'], weekly:['Last seven days','Últimos sete dias'],
    outside:['Outside assignment','Fora da escala'], unavailable:["The simulation could not open this vessel week.","Não foi possível abrir a semana da embarcação nesta simulação."],
    auth:["This simulation has ended. Open it again from Demo HR.","Esta simulação terminou. Abra-a novamente pelo RH da Demo."],
    denied:["This fictional role cannot perform that action.","Este papel fictício não pode executar essa ação."],
    stale:['The saved record changed. Your draft is here. Refresh to review the latest revision.','O registro salvo mudou. Seu rascunho está aqui. Atualize para conferir a revisão mais recente.'],
    overlap:['The interval overlaps another recorded activity. Check its start, end and activity.','O período coincide com outra atividade registrada. Confira o início, o fim e a atividade.'],
    invalid:['Check the entered interval, reason and required fields.','Confira o período informado, o motivo e os campos obrigatórios.'],
    badRange:['Enter an interval of up to 24 hours within this vessel week. The end must follow the start.','Informe um período de até 24 horas dentro da semana da embarcação. O fim deve ser posterior ao início.'],
    blankReason:['Enter a reason for this change.','Informe o motivo desta alteração.'],
    confirmMissing:['Acknowledge the unrecorded time before submitting.','Confirme que está ciente do tempo sem registro antes de enviar.'],
    uncertain:["The change could not be confirmed in this tab. Retry the same change or refresh to review the simulation.","Não foi possível confirmar a alteração nesta aba. Repita a mesma alteração ou atualize para conferir a simulação."],
    retained:['Your entries are here. Review the saved revision before resuming your draft.','Os dados informados estão aqui. Confira a revisão salva antes de retomar o rascunho.'],
    resume:['Resume this draft','Retomar este rascunho'], recovered:['Draft restored in this tab.','Rascunho recuperado nesta aba.'],
    storage:["Keep this tab open to finish your simulated change.","Mantenha esta aba aberta para concluir a alteração simulada."],
    savedEntry:['Currently saved interval','Período salvo atualmente'], draftLocked:['The current week status prevents this change. You can review or discard your draft.','O estado atual da semana impede esta alteração. Você pode conferir ou descartar o rascunho.'],
    outsideWeek:['Both ends must fit in this vessel week. Keep the original times until the correct week is available.','O início e o fim devem estar nesta semana da embarcação. Mantenha os horários originais até que a semana correta esteja disponível.'],
    outsideVessel:['This interval extends beyond the crew member’s vessel assignment. Review the dates and times.','O período ultrapassa as datas de escala do tripulante nesta embarcação. Confira as datas e os horários.'],
    unchanged:['This interval already has these values. Change an interval field or cancel the correction.','O período já tem esses valores. Altere um campo do período ou cancele a correção.'],
    changedScope:["The simulated role or vessel week changed. Refresh this view.","O papel simulado ou a semana da embarcação mudou. Atualize esta visualização."],
    seenGaps:['Acknowledged unrecorded time','Tempo sem registro reconhecido'],
    checkingPdf:['Checking the saved revision for the PDF…','Conferindo a revisão salva para o PDF…'],
    newPdf:['A newer version is open. Review it before downloading the PDF.','Uma versão mais recente está aberta. Confira a revisão antes de baixar o PDF.'],
    retry:['Retry same change','Repetir a mesma alteração'], saved:["Updated in this simulation.","Atualizado nesta simulação."], inaccessible:['The selected record is unavailable.','O registro selecionado está indisponível.'],
    partyChief:['Party Chief','Chefe da equipe (Party Chief)'], crewRole:['Crew member','Tripulante'],
    pend:['Awaiting review','Aguardando revisão'], reasonText:['Reason','Motivo'], reasonHint:['The reason will appear in the record history.','O motivo aparecerá no histórico do registro.'],
    corrections:['Record changes','Alterações do registro'], unconfirmed:['Unconfirmed change','Alteração não confirmada'], reviewLatest:['Open the latest saved version','Abrir a versão mais recente salva'], recordList:['Source entries','Lançamentos de origem'], selected:['Selected','Selecionado'], dateSource:['Roster','Escala'],
    conflicts:['Conflicting records','Registros conflitantes'], findings:['Findings across the week','Ocorrências ao longo da semana'],
    rest_24h:['Rest in 24 hours','Descanso em 24 horas'], rest_7d:['Rest in seven days','Descanso em sete dias'],
    data_gap_24h:['Unrecorded time in 24 hours','Tempo sem registro em 24 horas'], data_gap_7d:['Unrecorded time in seven days','Tempo sem registro em sete dias'],
    fragmented_rest:['Split rest','Descanso fracionado'], continuous_rest:['Continuous rest','Descanso contínuo'], rest_interval:['Interval between rest periods','Intervalo entre períodos de descanso'],
    callout_recovery:['Call-out interrupted rest','Chamado interrompeu o descanso'],drill_disturbance:['Drill interrupted rest','Exercício interrompeu o descanso'],conflicting_records:['Conflicting records','Registros conflitantes'],
    noFlags:['No warnings in the evaluated windows.','Nenhum alerta nas janelas avaliadas.']
  };
  function el(tag, css, value) {
    const item = document.createElement(tag);
    if (css) item.className = css;
    if (value !== undefined) item.textContent = String(value);
    return item;
  }
  function mark(item, name, value = '') {item.setAttribute('data-wrp-' + name, value); return item;}
  function act(label, name, callback, primary = false) {
    const item = mark(el('button', primary ? 'wr-btn wr-primary' : 'wr-btn', label), name);
    item.type = 'button';
    item.addEventListener('click', callback);
    return item;
  }
  function field(label, input) {
    const item = el('label', 'wr-field');
    item.append(el('span', '', label), input);
    return item;
  }
  function minutes(n) {
    if (!Number.isFinite(n)) return '—';
    const value = Math.round(n);
    const hours = Math.floor(value / 60);
    return [hours || !value ? hours + ' h' : '', value % 60 ? value % 60 + ' min' : ''].filter(Boolean).join(' ');
  }
  function kind(event) {return ['callout','drill'].includes(event.activity) ? event.activity : event.kind;}
  function dateInput(stamp) {return String(stamp || '').slice(0,16);}
  function cells(records, date) {
    const start = Date.parse(date + 'T00:00:00Z'), end = start + dayMs;
    return records.map(r => ({type:kind(r),start:Math.max(start,Date.parse(r.start)),end:Math.min(end,Date.parse(r.end))})).filter(r => r.start < r.end);
  }
  function asLang(code) {return String(code).toLowerCase().startsWith('pt') ? 'pt-BR' : 'en';}
  function mount(root, options = {}) {
    if (!root || !options.client || typeof options.client.workspace !== 'function' || typeof options.client.command !== 'function')
      throw TypeError('A host element and authenticated Work & Rest client are required.');
    mounts.get(root)?.destroy();
    const client = options.client;
    const policy = options.policy || global.WorkRestPolicy;
    const pdf = options.pdf || global.WorkRestPilotPdf;
    const surface = el('section','wl-work-rest wrp-pilot');
    const main = el('div','wr-shell');
    const alert = mark(el('p','wrp-notice'),'notice');
    alert.setAttribute('role','status'); alert.setAttribute('aria-live','polite');
    const storageWarning=mark(el('p','wrp-notice wrp-error'),'storage');
    storageWarning.setAttribute('role','status');
    surface.append(alert,storageWarning,main); root.replaceChildren(surface);
    let language = asLang(options.language || document.documentElement.lang);
    let workspace = null, personId = null, day = '', draft = null, busy = false, disposed = false, notice = '', errorKind = '';
    let mustRefresh = false, uncertain = null, storageFailed = false;
    const recovery = options.recovery;
    const results = new Map();
    const t = key => text[key]?.[language === 'pt-BR' ? 1 : 0] || '';
    const formatDay = (date, style) => new Intl.DateTimeFormat(language,{...style,timeZone:'UTC'}).format(Date.parse(date+'T00:00:00Z'));
    const dateText = date => formatDay(date,{day:'numeric',month:'short',year:'numeric'});
    const dateTime = value => {
      const stamp = Date.parse(value);
      return Number.isFinite(stamp) ? new Intl.DateTimeFormat(language,{timeZone:'UTC',day:'2-digit',month:'short',year:'numeric',hour:'2-digit',minute:'2-digit',hourCycle:'h23'}).format(stamp)+' UTC' : '—';
    };
    function record(){return workspace?.people.find(p => p.id === personId);}
    function announce(key, important = false) {
      notice = key; errorKind = important ? 'error' : '';
      alert.textContent = t(key); alert.classList.toggle('wrp-error',important);
    }
    function focus(name) {main.querySelector('[data-wrp-'+name+']')?.focus();}
    function adopt(value) {
      if (!value?.vessel?.id || !value.actor?.id || !Array.isArray(value.people) || value.days?.length !== 7 || !value.weekStart || value.people.some(p => !p.id || !Number.isInteger(p.revision) || !p.workflow?.capabilities || !Number.isFinite(p.workflow.unknownMinutes) || !Array.isArray(p.actual) || !Array.isArray(p.plan))) throw Error('Invalid workspace');
      if (!policy || typeof policy.evaluate !== 'function') throw Error('Missing policy');
      const oldActor = workspace?.actor.id;
      if (oldActor && oldActor !== value.actor.id) {personId = null; day = ''; draft = null;}
      workspace = value; results.clear();
      if (!record()) personId = value.people.length === 1 ? value.people[0].id : null;
      if (!value.days.includes(day)) day = value.days[0];
    }
    function scope() {
      return workspace && {actorId:workspace.actor.id,vesselId:workspace.vessel.id,weekStart:workspace.weekStart};
    }
    function sameScope(current, value) {
      return current && current.actorId===value?.actor?.id && current.vesselId===value?.vessel?.id && current.weekStart===value?.weekStart;
    }
    function persist() {
      if (!workspace) return;
      if (!recovery) {storageFailed=Boolean(uncertain);return;}
      const state=draft ? {personId,day,draft,uncertain,mustRefresh} : null;
      try{storageFailed=recovery.save(scope(),state)===false;}
      catch{storageFailed=true;}
      storageWarning.textContent=storageFailed && draft ? t('storage') : '';
    }
    function clearView(eraseRecovery = true) {
      if(eraseRecovery){try{recovery?.clear();}catch{}}
      workspace=null;personId=null;day='';draft=null;uncertain=null;storageFailed=false;results.clear();
    }
    function restore() {
      if(!recovery) return;
      let state;
      try{state=recovery.load(scope());}catch{storageFailed=true;return;}
      if(!state)return;
      const p=workspace.people.find(row=>row.id===state.personId),d=state.draft,request=state.uncertain;
      const owner=workspace.actor.role==='crew' && p?.id===workspace.actor.id;
      const allowed=owner?['add','correct','submit']:workspace.actor.role==='party-chief'?['approve','return','reopen']:[];
      if(!p || !allowed.includes(d?.action) || !Number.isInteger(d.base) ||
         !['start','end','note','reason','activity'].every(k=>typeof d[k]==='string') ||
         (d.action==='correct' && typeof d.eventId!=='string') ||
         (request && (request.action!==d.action || request.personId!==p.id || request.vesselId!==workspace.vessel.id ||
           request.weekStart!==workspace.weekStart || request.expectedVersion!==d.base || typeof request.operationId!=='string'))){
        persist();return;
      }
      personId=p.id; day=workspace.days.includes(state.day)?state.day:workspace.days[0];
      draft=d;uncertain=request || null;
    }
    function evaluated(p) {
      if (!results.has(p.id)) {
        const end = new Date(Date.parse(workspace.days[6]+'T00:00:00Z')+dayMs).toISOString();
        results.set(p.id,policy.evaluate(p.actual.map(r=>({...r,kind:kind(r)})),{start:workspace.weekStart+'T00:00:00Z',end}));
      }
      return results.get(p.id);
    }
    async function refresh() {
      if (disposed || busy) return;
      const previous=scope(), originalPerson=draft && personId;
      busy=true; announce(workspace?'refreshing':'loading'); draw();
      try {
        const value=await client.workspace();
        if (disposed) return;
        if(previous && !sameScope(previous,value)){clearView();mustRefresh=true;announce('changedScope',true);return;}
        adopt(value);
        if(!previous)restore();
        mustRefresh=false;
        const latest=record();
        if(previous && originalPerson && latest?.id!==originalPerson){clearView();mustRefresh=true;announce('inaccessible',true);return;}
        announce(uncertain?'uncertain':draft ? (draft.base!==latest?.revision?'retained':'recovered') : '',Boolean(uncertain));
        persist();
      } catch (e) {
        if(disposed) return;
        mustRefresh=true;
        if ([401,403,404].includes(Number(e?.status)))clearView();
        else persist();
        announce(e?.status===401?'auth':[403,404].includes(e?.status)?'denied':'unavailable',true);
      } finally {if(!disposed){busy=false; draw();}}
    }
    function edit(action,event) {
      const p=record();
      if (!p?.workflow.capabilities[action] || busy || mustRefresh || uncertain) return;
      draft={action,eventId:event?.id,base:p.revision,activity:event?.activity||'routine',
        start:dateInput(event?.start || day+'T08:00'),end:dateInput(event?.end || day+'T09:00'),note:event?.note||'',reason:'',acknowledgeMissing:false};
      persist(); announce(''); draw(); focus(['add','correct'].includes(action)?'activity':action==='submit'&&p.workflow.unknownMinutes>0?'ack':['return','reopen'].includes(action)?'reason':'save');
    }
    function errorCode(e) {
      const code=String(e?.code||e?.detail?.code||'').toLowerCase();
      if (e?.status===401) return 'auth';
      if (e?.status===403 || e?.status===404) return 'denied';
      if (code==='unchanged-actual') return 'unchanged';
      if (code==='outside-vessel-assignment') return 'outsideVessel';
      if (code==='outside-pilot-week') return 'outsideWeek';
      if (/overlap|collision/.test(code)) return 'overlap';
      if (/reason/.test(code)) return 'blankReason';
      if (/acknowledg|missing_ack|gap_ack/.test(code)) return 'confirmMissing';
      if (e?.status===409 || /stale|locked|revision|transition/.test(code)) return 'stale';
      if (e?.status===400 || e?.status===422) return 'invalid';
      return 'uncertain';
    }
    async function send(body) {
      if(busy||disposed) return;
      const expected=scope();
      uncertain=body;
      persist();
      busy=true; announce('saving'); draw();
      try {
        const value=await client.command(body);
        if(disposed)return;
        if(!sameScope(expected,value)){clearView();mustRefresh=true;announce('changedScope',true);return;}
        adopt(value);draft=null;uncertain=null;mustRefresh=false;persist();announce('saved');
      } catch(e) {
        if(disposed)return;
        const key=errorCode(e);
        if(['auth','denied'].includes(key)){clearView();mustRefresh=true;uncertain=null;}
        else if(key==='stale'){mustRefresh=true;uncertain=null;}
        else if(key!=='uncertain')uncertain=null;
        persist();announce(key,true);
      } finally {
        if(!disposed){busy=false;draw();focus(uncertain?'retry':mustRefresh?'refresh':draft?'save':'detail-title');}
      }
    }
    function submitDraft() {
      const p=record();
      if(!draft || !p || busy || mustRefresh || uncertain || draft.base!==p.revision || !p.workflow.capabilities[draft.action])return;
      const action=draft.action;
      const body={action,personId:p.id,vesselId:workspace.vessel.id,weekStart:workspace.weekStart,expectedVersion:draft.base,operationId:global.crypto.randomUUID()};
      if (['return','reopen','correct'].includes(action)){
        body.reason=draft.reason.trim();
        if(!body.reason){announce('blankReason',true);focus('reason');return;}
      }
      if(action==='add'||action==='correct'){
        const start=Date.parse(draft.start+'Z'),end=Date.parse(draft.end+'Z'),min=Date.parse(workspace.days[0]+'T00:00:00Z'),max=min+7*dayMs;
        if(!Number.isFinite(start)||!Number.isFinite(end)||end<=start||end-start>dayMs){announce('badRange',true);focus('end');return;}
        if(start<min||end>max){announce('outsideWeek',true);focus(start<min?'start':'end');return;}
        Object.assign(body,{activity:draft.activity,start:new Date(start).toISOString(),end:new Date(end).toISOString(),note:draft.note.trim()});
        if(action==='correct')body.eventId=draft.eventId;
      }
      if(action==='submit' && p.workflow.unknownMinutes>0){
        if(!draft.acknowledgeMissing){announce('confirmMissing',true);focus('ack');return;}
        body.acknowledgeMissing=true;
      }
      if(action==='approve' && draft.note.trim())body.note=draft.note.trim();
      void send(body);
    }

    const roleNames={
      Hydrographer:'Especialista em hidrografia','Survey engineer':'Profissional de engenharia de levantamento',
      'Sonar operator':'Operador de sonar','Deck supervisor':'Supervisor de convés'
    };
    function roleName(role){return language==='pt-BR' ? roleNames[role]||role : role;}
    function statusTag(p){
      const item=mark(el('span','wrp-badge',t(p.workflow.status)||'—'),'status',p.workflow.status);
      return item;
    }
    function toggleMember(p){
      if(busy)return;
      personId=p.id; draft=null;
      draw();
      main.querySelector('[data-wrp-detail-title]')?.focus();
    }
    function summary(){
      const card=el('section','wr-card');
      const bar=el('div','wr-card-head'), title=el('div');
      title.append(el('p','wr-kicker',t('scope')),el('h2','',workspace.vessel.name),el('p','wr-sub',dateText(workspace.days[0])+' – '+dateText(workspace.days[6])+' UTC'));
      bar.append(title,act(t('refresh'),'refresh',()=>void refresh()));card.append(bar);
      if(!workspace.people.length){card.append(el('p','wr-empty',t('noCrew')));return card;}
      const table=mark(el('table','wrp-members'),'members'),head=el('thead'),row=el('tr');
      table.setAttribute('aria-label',t('crew'));
      for(const key of ['member','status','gaps']){const th=el('th','',t(key));th.scope='col';row.append(th);}
      head.append(row);
      const body=el('tbody');
      for(const p of workspace.people){
        const row=el('tr'),name=el('th'),state=el('td'),gap=el('td');name.scope='row';
        const btn=act(p.name,'member',()=>toggleMember(p));btn.className='wr-person';mark(btn,'member',p.id);
        btn.setAttribute('aria-expanded',String(personId===p.id));btn.append(el('small','',roleName(p.role)));
        name.append(btn);state.append(statusTag(p));gap.textContent=p.workflow.unknownMinutes===0?t('noGaps'):minutes(p.workflow.unknownMinutes);
        row.append(name,state,gap);body.append(row);
      }
      table.append(head,body);card.append(table);return card;
    }
    function weekChart(p, result){
      const card=mark(el('section','wr-section'),'timeline');
      card.append(el('h3','',t('timeline')),el('p','wr-sub',t('tracks')));
      const legend=el('ul','wr-legend');
      for(const type of ['planned','work','rest','drill','callout','unknown']){
        const li=el('li'),swatch=el('i');swatch.dataset.wrKind=type;li.append(swatch,el('span','',t(type)));legend.append(li);
      }
      card.append(legend);
      const grid=el('div','wrp-days');
      for(const date of workspace.days){
        const plan=cells(p.plan,date), actual=cells(result.segments,date), start=Date.parse(date+'T00:00:00Z');
        const total=type=>actual.filter(r=>type==='work'?['work','drill','callout'].includes(r.type):type===r.type).reduce((sum,r)=>sum+(r.end-r.start)/60000,0);
        const assigned=p.workflow.days?.find(d=>d.date===date)?.status!=='outside-assignment';
        const btn=act('', 'day-cell',()=>{day=date;draft=null;draw();focus('day');});
        btn.className='wrp-cell';mark(btn,'day-cell',date);btn.setAttribute('aria-pressed',String(date===day));
        const label=formatDay(date,{weekday:'short',day:'numeric',month:'short'});
        btn.setAttribute('aria-label',[label,assigned?t('work')+' '+minutes(total('work')):t('outside'),assigned?t('rest')+' '+minutes(total('rest')):'',assigned?t('gaps')+' '+minutes(total('unknown')):''].filter(Boolean).join(', '));
        btn.append(el('strong','',label));
        const tracks=el('span','wr-tracks');tracks.setAttribute('aria-hidden','true');
        for(const [isPlan,items] of [[true,plan],[false,actual]]){
          const line=el('span',isPlan?'wr-plan':'wr-actual');
          for(const r of items){
            const bar=el('span');bar.dataset.wrKind=isPlan?'planned':r.type;bar.style.left=100*(r.start-start)/dayMs+'%';bar.style.width=100*(r.end-r.start)/dayMs+'%';line.append(bar);
          }
          tracks.append(line);
        }
        if(!assigned)btn.setAttribute('data-wr-off-roster','');
        btn.append(tracks,el('small','wrp-cell-note',!assigned?t('outside'):total('unknown')?minutes(total('unknown'))+' '+t('gaps').toLowerCase():t('noGaps')));
        grid.append(btn);
      }
      card.append(grid);return card;
    }
    function intervals(p,result) {
      const card=mark(el('section','wr-section'),'recorded');
      const head=el('div','wr-card-head'), choose=mark(el('select'),'day');
      for(const date of workspace.days){
        const opt=el('option','',formatDay(date,{weekday:'short',day:'numeric',month:'short'}));opt.value=date;choose.append(opt);
      }
      choose.value=day; choose.addEventListener('change',()=>{day=choose.value;draft=null;draw();focus('day');});
      head.append(el('h3','',t('actual')),field(t('day'),choose));card.append(head);
      const start=Date.parse(day+'T00:00:00Z'), end=start+dayMs;
      const hm=val=>new Date(val).toISOString().slice(11,16);
      const span=r=>hm(r.start)+' – '+(r.end===end?'24:00':hm(r.end))+' UTC';
      const assigned=cells(p.plan,day);
      card.append(el('p','wr-sub',assigned.length?t('planned')+' · '+assigned.map(span).join(', '):t('noPlan')));
      const scope=p.workflow.days?.find(d=>d.date===day);
      if(scope?.status==='outside-assignment'){card.append(el('p','wr-sub',t('outside')));return card;}
      const actualDay=cells(result.segments,day), list=el('ul','wr-details-list');
      for(const r of actualDay){
        const li=mark(el('li'),'segment',r.type);li.append(el('span','',t(r.type)),el('time','',span(r)));list.append(li);
      }
      card.append(list);
      const source=p.actual.filter(r=>Date.parse(r.start)<end&&Date.parse(r.end)>start).sort((a,b)=>Date.parse(a.start)-Date.parse(b.start));
      if(!source.length)card.append(el('p','wr-sub',t('emptyEvents')));
      else {
        const sourceList=el('ul','wrp-source-list');
        for(const r of source){
          const li=el('li'),info=el('div'),start=Date.parse(r.start), end=Date.parse(r.end);
          const rowTime=r.start.slice(0,10)===r.end.slice(0,10)?hm(start)+' – '+hm(end)+' UTC':dateTime(r.start)+' – '+dateTime(r.end);
          info.append(el('strong','',t(r.activity)||t(kind(r))),el('small','',rowTime));
          if(r.note)info.append(el('small','',r.note));
          li.append(info);
          if(p.workflow.capabilities.correct && r.editable){
            const btn=act(t('correct'),'correct',()=>edit('correct',r));mark(btn,'correct',r.id);btn.setAttribute('aria-label',t('correct')+' · '+rowTime);li.append(btn);
          }
          sourceList.append(li);
        }
        const group=el('details','wr-panel');
        group.open=Boolean(p.workflow.capabilities.correct);
        group.append(el('summary','',t('recordList')+' · '+source.length),sourceList);card.append(group);
      }
      return card;
    }
    function profile(result){
      const field=el('details','wr-panel');
      field.append(el('summary','',t('checks')),el('p','wr-sub',t('checkNote')));
      for(const [key,label] of [['daily','daily'],['weekly','weekly']]){
        const win=result.windows[key].at(-1);if(!win)continue;
        const group=el('div','wrp-slice');
        group.append(el('strong','',t(label)),el('small','',dateTime(win.start)+' – '+dateTime(win.end)),
          el('span','',t('rest')+' '+minutes(win.restMinutes)+' / '+minutes(win.requiredMinutes)+' · '+t('gaps')+' '+minutes(win.unknownMinutes)),
          el('span','',t('duration')+' · '+t(win.durationStatus)));
        if(key==='daily')group.append(el('span','',t('distribution')+' · '+t(win.distributionStatus)));
        field.append(group);
      }
      if(result.warnings.length) {
        const findings=el('ul','wr-history');
        for(const w of result.warnings) {
          const row=el('li'),period=dateTime(w.start)+' – '+dateTime(w.end);
          row.append(el('strong','',t(w.code)),el('small','',period+' · '+t(w.status)));
          if(w.code.startsWith('data_gap_'))row.append(el('small','',t('gaps')+' '+minutes(w.unknownMinutes)));
          else if(w.code==='fragmented_rest')row.append(el('small','',t('distribution')+' · '+w.observedPeriods+' / '+w.maximumPeriods));
          else if(Number.isFinite(w.observedMinutes))row.append(el('small','',minutes(w.observedMinutes)+(Number.isFinite(w.requiredMinutes)?' / '+minutes(w.requiredMinutes):Number.isFinite(w.maximumMinutes)?' / '+minutes(w.maximumMinutes):'')));
          findings.append(row);
        }
        field.append(el('h4','',t('findings')),findings);
      } else field.append(el('p','wr-sub',t('noFlags')));
      return field;
    }
    function history(p){
      const section=mark(el('section','wr-section'),'history');section.append(el('h3','',t('history')));
      const events=[...(p.history||[])].sort((a,b)=>b.version-a.version || Date.parse(b.at)-Date.parse(a.at));
      if(!events.length){section.append(el('p','wr-sub',t('noHistory')));return section;}
      const list=el('ol','wr-history');
      function displaySnap(v){
        if(!v?.start||!v?.end)return '';
        return [t(v.activity)||t(kind(v)),dateTime(v.start)+' – '+dateTime(v.end),v.note].filter(Boolean).join(' · ');
      }
      for(const h of events){
        const row=mark(el('li'),'history-action',h.action);
        row.append(el('strong','',t(h.action+'Event')),el('small','',[h.actorName,dateTime(h.at),t('revision')+' '+h.version].join(' · ')));
        if(h.fromStatus && h.toStatus && h.fromStatus!==h.toStatus)row.append(el('small','',t(h.fromStatus)+' → '+t(h.toStatus)));
        if(h.acknowledgedMissing && Number.isFinite(h.unknownMinutes))row.append(el('small','',t('seenGaps')+' · '+minutes(h.unknownMinutes)));
        if(h.reason)row.append(el('p','',t('reasonText')+' · '+h.reason));
        if(h.note && h.note!==h.reason)row.append(el('p','',h.note));
        if(displaySnap(h.before))row.append(el('small','',t('before')+' · '+displaySnap(h.before)));
        if(displaySnap(h.after))row.append(el('small','',t('after')+' · '+displaySnap(h.after)));
        list.append(row);
      }
      section.append(list);return section;
    }

    function canResume(p) {
      return p.workflow.capabilities[draft.action] && (draft.action!=='correct' || p.actual.some(r=>r.id===draft.eventId && r.editable));
    }
    function entryForm(p){
      const f=mark(el('form','wrp-form wr-panel'),'form',draft.action);
      f.addEventListener('submit',e=>{e.preventDefault();submitDraft();});
      const action=draft.action, isEntry=action==='add'||action==='correct';
      const caption=isEntry?(action==='add'?'edit':'correct'):action;
      f.setAttribute('aria-label',t(caption));
      f.append(el('h4','',t(caption)));
      const outdated=draft.base!==p.revision || !canResume(p);
      if(uncertain && !busy)f.append(el('p','wr-sub',t('uncertain')));
      else if(outdated){
        f.append(el('p','wr-sub',t(canResume(p)?'retained':'draftLocked')));
        const actual=draft.action==='correct' && p.actual.find(r=>r.id===draft.eventId);
        if(actual)f.append(mark(el('p','wr-sub',[t('savedEntry'),t(actual.activity),dateTime(actual.start)+' – '+dateTime(actual.end),actual.note].filter(Boolean).join(' · ')),'saved-entry'));
      }
      function input(key,label,type,required=false){
        const box=mark(el(type==='textarea'?'textarea':'input'),key);
        if(type!=='textarea')box.type=type;
        else {box.rows=2;box.maxLength=1000;}
        if(type==='datetime-local')box.step='60';
        box.value=draft[key]||'';box.required=required;
        box.addEventListener('input',()=>{if(draft){draft[key]=box.value;persist();}});return field(t(label),box);
      }
      if(isEntry){
        const select=mark(el('select'),'activity');
        for(const activity of draft.activity==='watch'?['watch',...activities]:activities){const opt=el('option','',t(activity));opt.value=activity;select.append(opt);}
        select.value=draft.activity;
        select.addEventListener('change',()=>{draft.activity=select.value;persist();});
        f.append(field(t('activity'),select),el('p','wr-sub',t('overnight')));
        const dates=el('div','wrp-fieldgrid');
        dates.append(input('start','from','datetime-local',true),input('end','to','datetime-local',true));
        f.append(dates,input('note','note','textarea'));
      }
      if(['return','reopen','correct'].includes(action))f.append(input('reason','reason','textarea',true),el('p','wr-sub',t('reasonHint')));
      if(action==='approve')f.append(input('note','note','textarea'));
      if(action==='submit' && p.workflow.unknownMinutes>0){
        f.append(el('p','',t('gaps')+' · '+minutes(p.workflow.unknownMinutes)));
        const check=mark(el('input'),'ack');check.type='checkbox';check.required=true;check.checked=draft.acknowledgeMissing;
        check.addEventListener('change',()=>{draft.acknowledgeMissing=check.checked;persist();});
        const label=el('label','wrp-check');label.append(check,el('span','',t('ack')));f.append(label);
      }
      const actions=el('div','wrp-actions'),commit=mark(el('button','wr-btn wr-primary',t(action==='correct'?'saveCorrection':action==='add'?'save':action)),'save');
      commit.type='submit';
      actions.append(commit,act(t('cancel'),'cancel',()=>{draft=null;mustRefresh=false;persist();announce('');draw();focus(action);}));
      if(!mustRefresh && !uncertain && outdated && canResume(p))actions.append(act(t('resume'),'resume',()=>{
        draft.base=p.revision;draft.acknowledgeMissing=false;
        persist();announce('recovered');draw();focus(isEntry?'activity':action==='submit'?'save':action==='approve'?'note':'reason');
      },true));
      if(uncertain && !busy)actions.prepend(act(t('retry'),'retry',()=>void send(uncertain),true));
      f.append(actions);return f;
    }
    function detail(p){
      const card=mark(el('section','wr-card'),'detail');
      const head=el('div','wr-card-head'),title=el('div'),name=mark(el('h2','',p.name),'detail-title');
      name.tabIndex=-1;
      title.append(el('p','wr-kicker',t('detail')),name,el('p','wr-sub',roleName(p.role)+' · '+workspace.vessel.name+' · '+dateText(workspace.days[0])+' – '+dateText(workspace.days[6])));
      const actions=el('div','wrp-actions');
      if(pdf?.download)actions.append(act(t('pdf'),'pdf',async()=>{
        if(!record()||draft||busy||mustRefresh||uncertain)return;
        const expected={actor:workspace.actor.id,vessel:workspace.vessel.id,week:workspace.weekStart,id:p.id,revision:p.revision};
        busy=true;announce('checkingPdf');draw();
        try{
          const latest=await client.workspace();
          if(disposed)return;
          if(latest?.actor?.id!==expected.actor || latest?.vessel?.id!==expected.vessel || latest?.weekStart!==expected.week){
            clearView();mustRefresh=true;announce('changedScope',true);return;
          }
          adopt(latest);
          const selected=record();
          if(selected?.id!==expected.id){announce('inaccessible',true);return;}
          if(selected.revision!==expected.revision){announce('newPdf',true);return;}
          await pdf.download({workspace,vessel:workspace.vessel.id,weekStart:workspace.weekStart,personId:selected.id,language,revision:selected.revision});
          if(!disposed)announce('pdfDone');
        }catch(err){
          if(disposed)return;
          if(err.status===401||err.status===403||err.status===404){clearView();announce(err.status===401?'auth':'denied',true);}
          else announce('pdfFailed',true);
        }finally{if(!disposed){busy=false;draw();focus(record()?'pdf':'refresh');}}
      }));
      if(workspace.people.length>1)actions.append(act(t('closed'),'close',()=>{personId=null;draft=null;draw();const btn=[...main.querySelectorAll('[data-wrp-member]')].find(b=>b.dataset.wrpMember===p.id);btn?.focus();}));
      head.append(title,actions);card.append(head);
      const meta=el('div','wrp-actions'),revision=mark(el('small','',t('revision')+' '+p.revision),'revision',p.revision);
      meta.append(statusTag(p),revision);card.append(meta);
      const note={submitted:'lockSubmitted',approved:'lockApproved',returned:'returnedGuide'}[p.workflow.status];
      if(note)card.append(el('p','wrp-lock',t(note)));
      const stats=el('dl','wr-metrics');stats.setAttribute('aria-label',t('coverage'));
      for(const [key,field] of [['work','workMinutes'],['rest','restMinutes'],['unknown','unknownMinutes'],['outside','offRosterMinutes']]){
        const minutesValue=p.workflow[field];
        if(!Number.isFinite(minutesValue)||key==='outside'&&minutesValue===0)continue;
        const row=el('div'),value=mark(el('dd','',minutes(minutesValue)),'total',key);
        value.dataset.minutes=String(minutesValue);row.append(el('dt','',t(key)),value);stats.append(row);
      }
      card.append(stats);
      const result=evaluated(p);
      card.append(weekChart(p,result));
      const caps=p.workflow.capabilities,commands=el('div','wrp-actions');
      for(const k of ['add','submit','approve','return','reopen']){
        if(!caps[k])continue;
        commands.append(act(t(k==='add'?'edit':k),k,()=>edit(k),['add','approve'].includes(k)));
      }
      if(commands.childElementCount && !draft)card.append(commands);
      if(draft)card.append(entryForm(p));
      card.append(intervals(p,result),profile(result),history(p));return card;
    }
    function draw() {
      if(disposed)return;
      surface.lang=language;surface.setAttribute('aria-busy',String(busy));
      main.replaceChildren();
      const head=el('header','wr-head'),identity=el('div');
      identity.append(el('h1','',t('title')),el('p','',t('terms')));
      if(workspace)identity.append(el('small','wr-source',t('actor')+' · '+workspace.actor.name+' · '+t(workspace.actor.role==='party-chief'?'partyChief':'crewRole')));
      head.append(identity,el('span','wr-badge',t('pilot')));main.append(head);
      if(workspace){
        main.append(summary());
        const p=record();if(p)main.append(detail(p));
      } else if(!busy)main.append(act(t('refresh'),'refresh',()=>void refresh()));
      if(draft){
        for(const c of main.querySelectorAll('[data-wrp-member],[data-wrp-day-cell],[data-wrp-day],[data-wrp-close],[data-wrp-refresh],[data-wrp-correct],[data-wrp-pdf]'))c.disabled=true;
      }
      const p=record(), outdated=draft && p && (draft.base!==p.revision || !canResume(p));
      if(busy || mustRefresh || uncertain || outdated){
        const allowed=busy ? [] : uncertain ? ['refresh','retry'] : mustRefresh ? ['refresh'] : ['resume','cancel','refresh'];
        for(const control of main.querySelectorAll('button,input,select,textarea'))control.disabled=!allowed.some(key=>control.hasAttribute('data-wrp-'+key));
      }
      storageWarning.textContent=storageFailed && draft ? t('storage') : '';
      alert.textContent=t(notice);alert.classList.toggle('wrp-error',errorKind==='error');
    }
    const api={
      ready:null,refresh,hasUnsavedChanges(){return Boolean(draft||uncertain);},
      setLanguage(value){language=asLang(value);draw();return api;},
      destroy(){disposed=true;clearView(false);if(surface.parentNode===root)surface.remove();mounts.delete(root);}
    };
    mounts.set(root,api);api.ready=refresh();return api;
  }
  global.WorkRestPilotUI=Object.freeze({mount});
})(globalThis);
