/* Public Demo simulation host. All workflow reads and changes use the fictional visit adapter. */
(function startTester() {
  'use strict';
  const get = key => document.querySelector('[data-wrt-' + key + ']');
  const controls = get('controls'), start = get('start'), select = get('role'), switchRole = get('switch');
  const reset = get('reset'), root = get('workspace'), back = get('back'), languageButton = get('language');
  const url = new URL(location.href);
  const visitId = url.searchParams.get('visit') || '';
  const uuid = /^[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12}$/i;
  const expiry = Number(document.querySelector('meta[name="wavelink-visit-expires"]')?.content);
  const expired = () => !Number.isSafeInteger(expiry) || expiry <= 0 || Date.now() >= expiry * 1000;
  let language = url.searchParams.get('lang') === 'pt-BR' ? 'pt-BR' : 'en';
  const labels = {
    title:['Work & Rest simulation','Simulação de trabalho e descanso'],
    description:['Try logging a call-out as a crew member, then review the week as Party Chief. All crew and records are fictional.',
      'Registre um chamado como tripulante e depois revise a semana como chefe da equipe (Party Chief). A tripulação e os registros são fictícios.'],
    tab:['Recorded changes and the current role’s draft survive a reload in this tab. A new visit or a reset restores the original sample.',
      'Os registros salvos e o rascunho do papel em uso permanecem nesta aba após recarregá-la. Uma nova visita ou o reinício recupera o exemplo inicial.'],
    draftMemory:['Saved records remain in this tab, but this browser could not keep a copy of your draft. Keep the page open to finish editing.',
      'Os registros salvos ficam nesta aba, mas o navegador não conseguiu guardar uma cópia do rascunho. Mantenha a página aberta para concluir a edição.'],
    memory:['This browser can keep changes only while the page is open. Reloading, leaving or resetting starts with the original records.',
      'Este navegador só consegue manter as alterações enquanto a página está aberta. Recarregar, sair ou reiniciar recupera os registros iniciais.'],
    start:['Start simulation','Iniciar simulação'], role:['Fictional role','Papel fictício'],
    placeholder:['Choose a fictional crew member or reviewer','Escolha um tripulante ou revisor fictício'],
    crew:['Crew member','Tripulante'], chief:['Reviewer · Party Chief','Revisor · Chefe da equipe (Party Chief)'],
    open:['Use this role','Usar este papel'], reset:['Reset simulation','Reiniciar simulação'],
    active:['Simulating as','Papel em simulação'], back:['Back to Demo HR','Voltar ao RH da Demo'],
    discard:['Discard your unfinished edit and change fictional roles?','Descartar a alteração em andamento e trocar de papel fictício?'],
    leave:['Leave this simulation and discard this tab’s changes?','Sair da simulação e descartar as alterações desta aba?'],
    restart:['Reset this tab’s fictional records and discard its drafts?','Reiniciar os registros fictícios desta aba e descartar os rascunhos?'],
    expired:['This Demo test visit has ended. Return to HR to start another visit.','Esta visita de teste à Demo terminou. Volte ao RH para iniciar outra visita.'],
    failed:['The simulation could not open. Reload this page or return to Demo HR.','Não foi possível abrir a simulação. Recarregue a página ou volte ao RH da Demo.']
  };
  const t = key => labels[key][language === 'pt-BR' ? 1 : 0];
  let visit = null, people = [], actor = '', controller = null, started = false, status = '';
  let timer, generation = 0, opening = false;
  const navigationType = () => performance.getEntriesByType('navigation')[0]?.type || 'navigate';
  function tabStorage() {try{return window.sessionStorage;}catch{return null;}}
  const draftKey='wavelink.work-rest-tester.draft.v1';
  let draftStorageFailed=false;
  function clearDraft() {
    try{tabStorage()?.removeItem(draftKey);return true;}catch{return false;}
  }
  function storageLabel() {
    if(!visit)return '';
    return t(visit.persistence()==='memory'?'memory':draftStorageFailed?'draftMemory':'tab');
  }
  function draftFor(id, canRestore) {
    function permitted(scope) {
      return !expired() && visit?.persistence()==='tab' && actor===id &&
        scope?.actorId===id && scope.vesselId==='meridian' && scope.weekStart==='2026-11-23';
    }
    return {
      load(scope) {
        if(!canRestore || !permitted(scope))return null;
        canRestore=false;
        try{
          const value=JSON.parse(tabStorage()?.getItem(draftKey) || 'null');
          if(!value)return null;
          if(value.version===1 && value.visit===visitId && value.actor===id &&
            value.vessel===scope.vesselId && value.week===scope.weekStart &&
            typeof value.state?.personId==='string' && value.state.draft)return value.state;
        }catch{draftStorageFailed=true;}
        clearDraft();return null;
      },
      save(scope,state) {
        if(!state)return clearDraft();
        if(!permitted(scope)){clearDraft();return false;}
        try{
          const storage=tabStorage();
          if(!storage)throw Error();
          const {personId,day,draft,uncertain,mustRefresh}=state;
          storage.setItem(draftKey,JSON.stringify({version:1,visit:visitId,actor:id,vessel:scope.vesselId,
            week:scope.weekStart,state:{personId,day,draft,uncertain,mustRefresh}}));
          draftStorageFailed=false;
        }catch{clearDraft();draftStorageFailed=true;}
        get('storage').textContent=storageLabel();
        return !draftStorageFailed;
      },
      clear:clearDraft
    };
  }
  function end() {
    clearDraft();draftStorageFailed=false;
    ++generation; opening=false; controller?.destroy(); controller=null; visit?.end(); visit=null;
    people=[];actor='';started=false;root.replaceChildren();
  }
  function allowed() {
    if(!expired() && uuid.test(visitId))return true;
    clearTimeout(timer);end();status='expired';render();return false;
  }
  function create(resume) {
    if(!resume)clearDraft();
    if(!uuid.test(visitId))return allowed();
    try {
      visit=window.WorkRestTesterStore.createVisit({data:window.WorkRestData,policy:window.WorkRestPolicy,visitId,resume,storage:tabStorage()});
      if(!allowed())return false;
      people=visit.personas();
      if(!Array.isArray(people) || !people.length || !window.WorkRestPilotUI?.mount || !window.WorkRestPilotPdf?.download)throw Error();
      status='';return true;
    }catch{end();status=expired()?'expired':'failed';render();return false;}
  }
  function render() {
    document.documentElement.lang=language;
    document.title=t('title')+' · WaveLink Demo';
    document.querySelector('#tester-title').textContent=t('title');
    get('description').textContent=t('description');
    get('storage').textContent=storageLabel();
    back.textContent=t('back');
    back.href=hrDestination();
    languageButton.lang=language==='en'?'pt-BR':'en';
    languageButton.textContent=language==='en'?'Português (Brasil)':'English';
    start.textContent=t('start');start.hidden=!visit || started;
    controls.hidden=!visit || !started;
    get('role-label').textContent=t('role');
    const pending=select.value;
    select.replaceChildren(new Option(t('placeholder'),''));
    for(const p of people)select.add(new Option(p.name+' · '+t(p.role==='party-chief'?'chief':'crew'),p.id));
    select.value=people.some(p=>p.id===pending)?pending:actor;
    switchRole.textContent=t('open');
    switchRole.disabled=opening || !select.value || select.value===actor;
    reset.textContent=t('reset');reset.disabled=opening;
    select.disabled=opening;
    const active=people.find(p=>p.id===actor);
    get('actor').hidden=!active;
    get('actor').textContent=active?t('active')+' · '+active.name+' · '+t(active.role==='party-chief'?'chief':'crew'):'';
    get('status').textContent=status?t(status):'';
  }
  async function useRole(id, resumeDraft=false) {
    if(!allowed() || !visit || !people.some(p=>p.id===id) || opening || actor===id)return;
    if(controller?.hasUnsavedChanges() && !confirm(t('discard'))){select.value=actor;render();return;}
    if(!resumeDraft){clearDraft();draftStorageFailed=false;}
    controller?.destroy();controller=null;
    const version=++generation;
    try{
      opening=true;started=true;actor=id;select.value=id;render();
      const local=visit.client(id);
      // Check the current admission again after a frozen/sleeping tab before applying any simulated action.
      function checked(method,arg) {
        if(expired() || version!==generation || !visit) {
          if(expired())allowed();
          return Promise.reject(Object.assign(new Error('visit-ended'),{status:403,code:'visit-ended'}));
        }
        return Promise.resolve(local[method](arg)).finally(()=>{
          if(version===generation && visit) {
            if(visit.persistence()==='memory')clearDraft();
            get('storage').textContent=storageLabel();
          }
        });
      }
      controller=window.WorkRestPilotUI.mount(root,{language,recovery:draftFor(id,resumeDraft),client:{workspace:()=>checked('workspace'),command:body=>checked('command',body)},policy:window.WorkRestPolicy,pdf:window.WorkRestPilotPdf});
      await controller.ready;
      if(generation===version){opening=false;render();}
    }catch{
      if(generation===version){end();status='failed';render();}
    }
  }
  function hrDestination() {
    const nativeVisit=/^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;
    if(expired() || url.searchParams.getAll('visit').length!==1 || !nativeVisit.test(visitId))return '/__demo/public?area=hr';
    // The native shell consumes visit_language before restoring its saved language preference.
    const params=new URLSearchParams({browser_workspace:visitId,public_demo:'1',visit_language:language});
    return (language==='pt-BR'?'/__demo/native/pt':'/')+'?'+params+'#hr/work-rest';
  }
  start.onclick=()=>{if(!allowed() || !visit)return;started=true;render();select.focus();};
  select.onchange=()=>{switchRole.disabled=opening || !select.value || select.value===actor;};
  controls.onsubmit=event=>{event.preventDefault();void useRole(select.value);};
  reset.onclick=()=>{
    if(!allowed() || (actor && !confirm(t('restart'))))return;
    end();select.value='';create(false);render();start.focus();
  };
  languageButton.onclick=()=>{
    language=language==='en'?'pt-BR':'en';url.searchParams.set('lang',language);
    history.replaceState(null,'',url.pathname+url.search);
    if(!allowed())return;
    controller?.setLanguage(language);render();
  };
  back.addEventListener('click',event=>{
    if(actor && !confirm(t('leave'))){event.preventDefault();return;}
    back.href=hrDestination();
    end();
  });
  // Never remove restorable tab data on pagehide: reload also fires this event.
  window.addEventListener('pagehide',()=>{++generation;clearTimeout(timer);controller?.destroy();controller=null;});
  function initialize(resume) {
    if(!create(resume))return;
    const saved=visit.restoredPersona();
    const startRequested=url.searchParams.getAll('start').length===1 && url.searchParams.get('start')==='1';
    if(startRequested){
      url.searchParams.delete('start');
      history.replaceState(history.state,'',url.pathname+url.search);
    }
    if(saved && people.some(person=>person.id===saved)){started=true;void useRole(saved,true);}
    else {
      clearDraft();
      started=startRequested && navigationType()==='navigate';
    }
    render();
    if(started && !actor)select.focus();
    clearTimeout(timer);timer=setTimeout(allowed,Math.max(0,expiry*1000-Date.now()));
  }
  window.addEventListener('pageshow',event=>{
    if(event.persisted){end();initialize(false);}
    else if(expired())allowed();
  });
  document.addEventListener('visibilitychange',()=>{if(!document.hidden && expired())allowed();});
  initialize(navigationType()==='reload');
})();
