 function rotationStatus(check){
  const labels={
   covered:['Válido do embarque ao retorno','Valid from joining through return'],
   restricted:['Solicite ao RH a conferência da escala.','Ask HR to check this assignment.'],
   missing:['Consulte o RH para obter o documento exigido.','Contact HR for the required document.'],
   needs_verification:['Peça ao RH para conferir o documento e seu anexo.','Ask HR to verify the document and its attachment.'],
   unknown_validity:['Peça ao RH para confirmar as datas de validade.','Ask HR to confirm the validity dates.'],
   starts_after_joining:['Emissão posterior ao embarque. Consulte o RH.','Issued after joining. Contact HR.'],
   expired_before_joining:['Venceu antes do embarque. Consulte o RH.','Expired before joining. Contact HR.'],
   expires_during_assignment:['Vence antes do retorno. Confira a renovação com o RH.','Expires before return. Check the renewal with HR.']
  };
  return wtext(...(labels[check.state]||labels.unknown_validity));
 }
 function rotationEvidence(check){
  if(!check.evidence_id||check.state==='restricted')return '';
  return recordLink({kind:'documents',id:check.evidence_id},wtext('Abrir documento','Open document'));
 }
 function rotationCheck(check){
  const type=check.requirement?T(types[check.requirement]||check.requirement):'';
  const expiry=check.expires_on?' · '+wtext('Validade até ','Valid through ')+date(check.expires_on):'';
  return '<li><p>'+(type?'<strong>'+E(type)+'</strong> · ':'')+E(rotationStatus(check)+expiry)+'</p>'+rotationEvidence(check)+'</li>';
 }
 function rotationWarning(w){
  const label=wtext('Documentos da escala','Assignment documents');
  const check={...w,state:w.requirement_state};
  return '<li><div><span class="ux123-warning-tag">'+E(label)+'</span><strong>'+E(w.user_name)+'</strong><p>'+
   (check.requirement?E(T(types[check.requirement]||check.requirement))+' · ':'')+
   E(rotationStatus(check))+'</p></div><div class="actions">'+rotationEvidence(check)+
   recordLink({kind:'shifts',id:w.id},wtext('Abrir escala','Open assignment'))+'</div></li>';
 }
 function rotationRows(filtered){
  return filtered.records.filter(r=>r.kind==='shifts'&&r.document_checks?.length);
 }
 function rotationPanel(filtered){
  const total=rotationRows(filtered).length;
  if(!total)return '';
  return '<details class="hr-panel" id="hr-rotation-documents"><summary>'+
   E(wtext('Documentos da escala','Assignment documents'))+' · '+
   E(wtext('Escalas no período','Assignments in period'))+' ('+total+')</summary><div></div></details>';
 }
 function bindRotationPanel(body){
  const panel=body.querySelector('#hr-rotation-documents');
  if(!panel)return;
  panel.addEventListener('toggle',()=>{
   const items=panel.querySelector('div');
   if(!panel.open||!panel.isConnected||items.childElementCount)return;
   const rows=rotationRows(window.AJHRInsights.select(workspace,planningQuery,planningFocus));
   items.innerHTML=rows.map(r=>'<section><h3>'+E(r.user_name)+' · '+E(r.title)+'</h3><p>'+
    E(date(r.start_on))+' – '+E(date(r.end_on))+'</p><ul>'+r.document_checks.map(rotationCheck).join('')+
    '</ul>'+recordLink(r,wtext('Abrir escala','Open assignment'))+'</section>').join('');
   bindRecordActions(items);
  });
 }
