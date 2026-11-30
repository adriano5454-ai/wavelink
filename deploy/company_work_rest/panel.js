 const wrHash='#hr/work-rest';
 let wrPanel=null;
 const wrPage=`<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="Content-Security-Policy" content="connect-src 'none'; form-action 'none'; base-uri 'none'; object-src 'none'"><link rel="stylesheet" href="/static/company_work_rest/work_rest.css"><link rel="stylesheet" href="/static/company_work_rest/pilot.css"><link rel="stylesheet" href="/static/company_work_rest/frame.css"><script defer src="/static/company_work_rest/policy.js"></script><script defer src="/static/company_work_rest/store.js"></script><script defer src="/static/company_work_rest/pilot_pdf.js"></script><script defer src="/static/company_work_rest/pilot.js"></script><script defer src="/static/company_work_rest/frame.js"></script></head><body><main id="training"></main></body></html>`;
 function closeWorkRest(){
   const previous=wrPanel;
   wrPanel=null;
   previous?.dispose();
 }
 async function openWorkRest(){
   if(wrPanel?.active())return;
   closeWorkRest();
   generation++;reading=false;host=null;
   const ownerId=identity(),accountId=accountKey(),section=document.createElement('section');
   const title=document.createElement('h1'),guide=document.createElement('p'),back=document.createElement('a'),status=document.createElement('p');
   section.id='company-wr-pane';section.className='card';
   title.textContent=wtext('Trabalho e descanso','Work & Rest');
   guide.textContent=wtext('Exercício não oficial com tripulação e embarcação fictícias. As alterações duram enquanto esta seção estiver aberta nesta aba. O ponto para pagamento fica em outra área.','Unofficial exercise with a fictional vessel and crew. Changes last while this section is open in this tab. Payroll timesheets are in a separate area.');
   back.href='#hr';back.className='btn secondary';back.textContent=wtext('Voltar ao RH','Back to HR');
   status.setAttribute('role','status');status.textContent=wtext('Abrindo o exercício…','Opening the exercise…');
   section.append(back,title,guide,status);H.root.replaceChildren(section);H.nav?.();
   let frame=null,channel=null,pending=null;
   const panel={
     active:()=>wrPanel===panel&&section.isConnected&&location.hash===wrHash&&ownerId===identity()&&accountId===accountKey()&&allowed(),
     dispose(){
       window.removeEventListener('focus',resume);
       window.removeEventListener('hashchange',leave);
       window.removeEventListener('pagehide',leavePage);
       document.removeEventListener('visibilitychange',visible);
       channel?.port1.close();frame?.remove();
     }
   };
   wrPanel=panel;
   function assertScope(){if(!panel.active())throw Error('inactive');}
   function fail(){
     if(wrPanel!==panel)return;
     const here=panel.active();closeWorkRest();
     if(!here)return;
     status.textContent=wtext('Não foi possível confirmar seu acesso ao RH. Abra o exercício novamente quando sua sessão estiver disponível.','HR access could not be confirmed. Reopen the exercise when your session is available.');
     const retry=document.createElement('button');retry.type='button';retry.className='btn secondary';retry.textContent=wtext('Tentar novamente','Retry');retry.onclick=()=>void openWorkRest();section.append(retry);
   }
   function check(){
     if(!pending)pending=(async()=>{
       assertScope();
       const access=await H.api('/api/hr/work-rest-simulation/access',{beforeSend:assertScope});
       assertScope();if(access?.allowed!==true)throw Error('unavailable');
     })().finally(()=>{pending=null;});
     return pending;
   }
   function resume(){if(frame&&!document.hidden)check().then(()=>{if(panel.active())frame.hidden=false;}).catch(fail);}
   function visible(){if(document.hidden){if(frame)frame.hidden=true;}else resume();}
   function leave(){if(!panel.active()&&wrPanel===panel)closeWorkRest();}
   function leavePage(){if(wrPanel===panel)closeWorkRest();}
   try{
     const result=await H.api('/api/hr/work-rest-simulation',{beforeSend:assertScope});
     assertScope();
     if(!result?.fixture||!result?.reviewer)throw Error('missing');
     const target=document.createElement('iframe');
     frame=target;frame.setAttribute('sandbox','allow-scripts allow-downloads allow-forms');frame.width='100%';frame.height='860';frame.title=wtext('Simulação fictícia de trabalho e descanso','Fictional Work & Rest exercise');
     channel=new MessageChannel();
     channel.port1.onmessage=async ({data})=>{
       if(data?.type!=='access'||!Number.isSafeInteger(data.id))return;
       try{await check();assertScope();channel.port1.postMessage({id:data.id,allowed:true});}catch{fail();}
     };
     frame.addEventListener('load',()=>{
       if(!panel.active()||!target.contentWindow)return;
       target.contentWindow.postMessage({type:'company-training',language:wtext('pt-BR','en'),fixture:result.fixture,reviewer:result.reviewer},'*',[channel.port2]);
       status.textContent='';
     },{once:true});
     window.addEventListener('focus',resume);window.addEventListener('hashchange',leave);window.addEventListener('pagehide',leavePage);
     document.addEventListener('visibilitychange',visible);
     frame.srcdoc=wrPage;section.append(frame);
   }catch{fail();}
 }
