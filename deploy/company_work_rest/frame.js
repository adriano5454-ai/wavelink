/* The Company shell grants access to a fixed exercise. This document has an opaque origin. */
'use strict';
window.addEventListener('message',function initialize(event){
  const payload=event.data,port=event.ports[0];
  if(event.source!==parent||parent===window||payload?.type!=='company-training'||!port)return;
  window.removeEventListener('message',initialize);
  const language=payload.language==='pt-BR'?'pt-BR':'en';
  const t=(pt,en)=>language==='pt-BR'?pt:en;
  document.documentElement.lang=language;
  const root=document.querySelector('#training');
  function element(tag,text){const node=document.createElement(tag);if(text)node.textContent=text;return node;}
  const controls=element('section'),title=element('h2',t('Escolha um papel fictício','Choose a fictional role'));
  const note=element('p',t('Pratique o registro, a correção e a revisão da semana. Os papéis e aprovações deste exercício são fictícios. Ao sair da seção, a simulação é apagada.','Practice recording, correcting and reviewing a week. Roles and approvals in this exercise are fictional. Leaving the section clears the exercise.'));
  const label=element('label',t('Participante fictício','Fictional participant')),select=element('select'),start=element('button',t('Iniciar exercício','Start exercise')),reset=element('button',t('Reiniciar exercício','Reset exercise'));
  const area=element('div'),confirmBox=element('div'),message=element('p'),ok=element('button',t('Confirmar','Confirm')),cancel=element('button',t('Cancelar','Cancel'));
  controls.className='wr-controls';select.id='wr-training-persona';label.htmlFor=select.id;start.id='wr-training-start';reset.id='wr-training-reset';confirmBox.id='wr-training-confirm';confirmBox.setAttribute('role','group');confirmBox.hidden=true;confirmBox.append(message,ok,cancel);
  label.append(select);controls.append(title,note,label,start,reset,confirmBox);root.append(controls,area);
  let visit=null,controller=null,active='',next=0,continuation=null;
  const awaiting=new Map();
  function checkAccess(){return new Promise(resolve=>{const id=++next;awaiting.set(id,resolve);port.postMessage({type:'access',id});});}
  port.onmessage=({data})=>{const resolve=awaiting.get(data?.id);if(resolve&&data.allowed===true){awaiting.delete(data.id);resolve();}};
  function clear(){
    controller?.destroy();controller=null;visit?.end();active='';
    visit=CompanyWorkRestStore.createVisit({seed:payload.fixture,reviewer:payload.reviewer,policy:WorkRestPolicy});
    select.replaceChildren();
    for(const row of visit.personas()){
      const text=row.name+' · '+(row.role==='crew'?t('Tripulante','Crew'):t('Chefe da equipe','Party Chief'));
      const option=element('option',text);option.value=row.id;select.append(option);
    }
    start.hidden=false;reset.hidden=true;select.disabled=false;area.replaceChildren();
  }
  function mount(id){
    const raw=visit.client(id),scope=visit;
    controller?.destroy();active=id;select.value=id;start.hidden=true;reset.hidden=false;
    const guard=async ()=>{await checkAccess();if(active!==id||visit!==scope)throw Object.assign(Error('inactive'),{status:403});};
    controller=WorkRestPilotUI.mount(area,{language,policy:WorkRestPolicy,pdf:WorkRestPilotPdf,client:{
      async workspace(...args){await guard();return raw.workspace(...args);},
      async command(body){await guard();return raw.command(body);}
    }});
  }
  function finish(){continuation=null;confirmBox.hidden=true;select.disabled=false;reset.disabled=false;}
  function confirm(text,fn){
    message.textContent=text;continuation=fn;confirmBox.hidden=false;select.disabled=true;reset.disabled=true;cancel.focus();
  }
  ok.onclick=()=>{const fn=continuation;finish();fn?.();};
  cancel.onclick=()=>{finish();select.focus();};
  start.onclick=()=>mount(select.value);
  select.onchange=()=>{
    if(!active)return;
    const id=select.value;select.value=active;
    if(controller?.hasUnsavedChanges())confirm(t('Descartar o formulário em edição e trocar de participante?','Discard the open form and switch participants?'),()=>mount(id));
    else mount(id);
  };
  reset.onclick=()=>confirm(t('Apagar os registros e decisões deste exercício e começar de novo?','Clear the records and reviews in this exercise and start again?'),()=>{clear();start.focus();});
  clear();
});
