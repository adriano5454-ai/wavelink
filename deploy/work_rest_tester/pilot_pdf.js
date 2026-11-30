/* Public tester simulation report for the selected fictional person and week. Offline layout and policy presentation from f42c851. */
(function(root, factory) {
  const api = factory(root);
  if (typeof module === 'object' && module.exports) module.exports = api;
  root.WorkRestPilotPdf = api;
})(typeof globalThis === 'object' ? globalThis : window, function(root) {
  'use strict';
  const width = 595, height = 842, left = 44, right = 551;
  const navy = '0.075 0.18 0.25', teal = '0.04 0.39 0.42', gray = '0.22 0.30 0.33';
  const extra = '€\u0081‚ƒ„…†‡ˆ‰Š‹Œ\u008dŽ\u008f\u0090‘’“”•–—˜™š›œ\u009džŸ';

  function printable(text) {
    return String(text).normalize('NFC').replace(/[^\S\n]+/gu, ' ').replace(/[\x00-\x08\x0b-\x1f\x7f]/g, '');
  }

  function hexText(text) {
    let hex = '';
    for (const ch of printable(text)) {
      const code = ch.codePointAt(0), index = extra.indexOf(ch);
      if (code < 128 || (code >= 160 && code <= 255)) hex += code.toString(16).padStart(2, '0');
      else if (index >= 0) hex += (128 + index).toString(16);
      else for (const digit of '[U+' + code.toString(16).toUpperCase() + ']') hex += digit.charCodeAt(0).toString(16);
    }
    return '<' + hex + '>';
  }

  function textWidth(text, size) {
    // Width estimates for base-14 Helvetica. A conservative margin leaves room for bold glyphs.
    let units = 0;
    for (const ch of text) {
      if (' ,.:;!|ilI\'’'.includes(ch)) units += 0.30;
      else if ('MW@%wm'.includes(ch)) units += 0.94;
      else if (/[A-ZÁ-Þ]/.test(ch)) units += 0.73;
      else if (ch.codePointAt(0) > 255 && !extra.includes(ch)) units += 4.8;
      else units += 0.59;
    }
    return units * size;
  }

  function wrap(text, size, available) {
    const lines = [];
    for (const paragraph of printable(text).split('\n')) {
      let line = '';
      for (const word of paragraph.split(/\s+/u).filter(Boolean)) {
        if (line && textWidth(line + ' ' + word, size) > available) { lines.push(line); line = ''; }
        if (textWidth(word, size) <= available) { line += (line ? ' ' : '') + word; continue; }
        for (const ch of word) {
          if (line && textWidth(line + ch, size) > available) { lines.push(line); line = ''; }
          line += ch;
        }
      }
      lines.push(line);
    }
    return lines;
  }

  function documentWriter(title, scope, simulation, pageLabel) {
    const pages = [];
    let current, y;
    function put(text, x, top, size, bold, color) {
      current.push('BT /' + (bold ? 'B' : 'R') + ' ' + size + ' Tf ' + color + ' rg 1 0 0 1 ' + x + ' ' + (height - top) + ' Tm ' + hexText(text) + ' Tj ET');
    }
    function addPage() {
      current = [];
      pages.push(current);
      current.push(navy + ' rg 0 ' + (height - 58) + ' ' + width + ' 58 re f');
      put('WaveLink  /  ' + title, left, 25, 15, true, '1 1 1');
      put(simulation, left, 44, 9, true, '0.78 0.91 0.91');
      const scopeLines = wrap(scope, 9, right - left - 1);
      scopeLines.forEach((line, i) => put(line, left, 78 + 13 * i, 9, false, gray));
      y = 97 + (scopeLines.length - 1) * 13;
      current.push('0.80 0.85 0.86 RG 0.6 w ' + left + ' 39 m ' + right + ' 39 l S');
      put(simulation, left, height - 22, 8, false, gray);
      put(pageLabel + ' ' + pages.length, right - 55, height - 22, 8, false, gray);
    }
    function space(points) { if (y + points > height - 56) addPage(); }
    function paragraph(value, options = {}) {
      const size = options.size || 10, indent = options.indent || 0, leading = size + 4;
      const lines = wrap(value, size, right - left - indent - 2);
      if (options.keep) space(leading * Math.min(lines.length, 2) + options.keep);
      for (const line of lines) { space(leading); put(line, left + indent, y, size, !!options.bold, options.color || gray); y += leading; }
      y += options.gap === undefined ? 3 : options.gap;
    }
    function warning(label, details) {
      const size = 9, indent = 12, leading = size + 4;
      const titleLines = wrap(label, size, right - left - 2);
      const detailLines = wrap(details, size, right - left - indent - 2);
      space(leading * (titleLines.length + detailLines.length));
      paragraph(label, {bold:true, size, gap:0});
      paragraph(details, {indent, size});
    }
    function section(label) {
      space(48);
      current.push('0.82 0.87 0.88 RG 0.6 w ' + left + ' ' + (height-y+4) + ' m ' + right + ' ' + (height-y+4) + ' l S');
      y += 13;
      paragraph(label, {size:12, bold:true, color:teal, keep:16, gap:4});
    }
    function finish() {
      const objects = [null];
      function add(body) { objects.push(body); return objects.length - 1; }
      add('<< /Type /Catalog /Pages 2 0 R >>');
      add('');
      const roman = add('<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>');
      const bold = add('<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>');
      const pageIds = [];
      for (const commands of pages) {
        const stream = commands.join('\n') + '\n';
        const content = add('<< /Length ' + stream.length + ' >>\nstream\n' + stream + 'endstream');
        pageIds.push(add('<< /Type /Page /Parent 2 0 R /MediaBox [0 0 ' + width + ' ' + height + '] /Resources << /Font << /R ' + roman + ' 0 R /B ' + bold + ' 0 R >> >> /Contents ' + content + ' 0 R >>'));
      }
      objects[2] = '<< /Type /Pages /Count ' + pageIds.length + ' /Kids [' + pageIds.map(i => i + ' 0 R').join(' ') + '] >>';
      let raw = '%PDF-1.4\n', offsets = [0];
      for (let i = 1; i < objects.length; i++) {
        offsets.push(raw.length);
        raw += i + ' 0 obj\n' + objects[i] + '\nendobj\n';
      }
      const xref = raw.length;
      raw += 'xref\n0 ' + objects.length + '\n0000000000 65535 f \n' + offsets.slice(1).map(n => String(n).padStart(10, '0') + ' 00000 n \n').join('');
      raw += 'trailer\n<< /Size ' + objects.length + ' /Root 1 0 R >>\nstartxref\n' + xref + '\n%%EOF\n';
      return Uint8Array.from(raw, ch => ch.charCodeAt(0));
    }
    addPage();
    return {section, paragraph, warning, finish};
  }
  const labels = {
    sampleMark: ['PUBLIC DEMO · FICTIONAL SAMPLE · UNOFFICIAL RECORD', 'DEMO PÚBLICA · AMOSTRA FICTÍCIA · REGISTRO NÃO OFICIAL'],
    sampleRecord: ['Fictional record', 'Registro fictício'],
    sampleStatus: ['Recording status', 'Situação do registro'],
    previousRotation: ['Previous rotation log', 'Registro da rotação anterior'],
    sampleStates: [{recorded:'Recorded', incomplete:'Incomplete', unrecorded:'Unrecorded'}, {recorded:'Registrado', incomplete:'Incompleto', unrecorded:'Sem registro'}],
    sampleNote: ['This read-only example carries no official signature or endorsement.', 'Esta amostra de leitura não contém assinatura nem endosso oficial.'],
    samplePolicy: ['For human review. A rolling window may include earlier days and days outside the assignment. Gaps remain unknown. This example does not certify compliance.', 'Para análise humana. Uma janela móvel pode incluir dias anteriores e dias fora da escala. Lacunas permanecem desconhecidas. Este exemplo não certifica conformidade.'],
    saved: ['Simulated record', 'Registro simulado'], state: ['Status', 'Situação'], revision: ['Revision', 'Revisão'],
    draft: ['Draft', 'Rascunho'], submitted: ['Submitted', 'Enviado'], approved: ['Approved', 'Aprovado'], returned: ['Returned', 'Devolvido'],
    planned: ['Planned week', 'Semana planejada'], planDay: ['Planned', 'Planejado'], actualDay: ['Recorded', 'Registrado'],
    outside: ['Outside assignment', 'Fora da escala'],
    unscheduled: ['Unscheduled', 'Sem planejamento'], noPlan: ['No planned interval', 'Nenhum intervalo planejado'],
    planNote: ['Only explicit roster intervals are planned. Unscheduled time is not recorded rest.',
               'Somente intervalos explícitos da escala entram no planejamento. Tempo sem planejamento não é descanso registrado.'],
    history: ['Change history', 'Histórico de alterações'], noChanges: ['No changes in this simulation.', 'Nenhuma alteração nesta simulação.'],
    before: ['Before', 'Antes'], after: ['After', 'Depois'], reason: ['Reason', 'Motivo'], by: ['Simulated by', 'Simulado por'],
    watch: ['Watch', 'Quarto de serviço'], routine: ['Routine work', 'Trabalho de rotina'],
    intervalRevision: ['Interval revision', 'Revisão do intervalo'], changedState:['Status change', 'Mudança de situação'],
    unknownAtSubmit: ['Unrecorded at submission', 'Sem registro no envio'],
    acknowledgedMissing: ['Missing time acknowledged', 'Lacunas reconhecidas'],
    refresh: ['Refresh the displayed simulation before downloading.', 'Atualize a simulação exibida antes do download.'],
    note: ['Note', 'Observação'], reviewed: ['Role-played by', 'Papel simulado por'],
    add: ['Interval added', 'Intervalo adicionado'], correct: ['Interval corrected', 'Intervalo corrigido'],
    submit: ['Record submitted', 'Registro enviado'], approve: ['Record approved', 'Registro aprovado'],
    return: ['Record returned', 'Registro devolvido'], reopen: ['Record reopened', 'Registro reaberto'],
    title: ['Work & Rest record', 'Registro de trabalho e descanso'],
    simulation: ['PUBLIC DEMO · TESTER SIMULATION · UNOFFICIAL RECORD', 'DEMO PÚBLICA · SIMULAÇÃO DE TESTE · REGISTRO NÃO OFICIAL'],
    scope: ['Select a person and week on the displayed vessel before downloading.', 'Selecione uma pessoa e uma semana na embarcação exibida antes do download.'],
    missingModel: ['The Work & Rest calculator is unavailable. Reopen the preview.', 'O cálculo de trabalho e descanso está indisponível. Reabra a demonstração.'],
    vessel: ['Vessel', 'Embarcação'], person: ['Person', 'Pessoa'], week: ['Week', 'Semana'], page: ['Page', 'Página'],
    zone: ['Time zone', 'Fuso horário'], totals: ['Recorded week', 'Semana registrada'],
    work: ['Work', 'Trabalho'], rest: ['Rest', 'Descanso'], unknown: ['Unrecorded', 'Sem registro'],
    daily: ['Daily record', 'Registro diário'], drill: ['Drill', 'Exercício'], callout: ['Call-out', 'Chamado'],
    gap: ['Unrecorded interval', 'Intervalo sem registro'], conflict: ['Conflicting records', 'Registros conflitantes'],
    restInterrupt: ['Interrupted recorded rest', 'Interrupção de descanso registrado'],
    actualNote: ['Totals use recorded intervals. Blank time remains unrecorded. Drills and call-outs count as work.', 'Os totais usam os intervalos registrados. O tempo em branco permanece sem registro. Exercícios e chamados contam como trabalho.'],
    events: ['Recorded drills and call-outs', 'Exercícios e chamados registrados'],
    noEvents: ['No drill or call-out recorded for this person in this week.', 'Nenhum exercício ou chamado registrado para esta pessoa nesta semana.'],
    policy: ['Sample rest policy', 'Política de descanso de exemplo'],
    thresholds: ['Illustrative minimums', 'Mínimos ilustrativos'],
    range24: ['in a rolling 24 hours', 'em 24 horas móveis'], range7: ['in a rolling 7 days', 'em 7 dias móveis'],
    splitA: ['Up to', 'Até'], splitB: ['rest periods, with one of at least', 'períodos de descanso, com um de pelo menos'],
    between: ['Maximum interval between rests', 'Intervalo máximo entre descansos'],
    policyNote: ['For human review. A rolling window may include earlier days. Gaps remain unknown. This simulation does not certify compliance.', 'Para análise humana. Uma janela móvel pode incluir dias anteriores. Lacunas permanecem desconhecidas. Esta simulação não certifica conformidade.'],
    warning: ['Warning', 'Alerta'], review: ['Review', 'Analisar'], incomplete: ['Incomplete', 'Incompleto'],
    recorded: ['Observed', 'Observado'], required: ['Minimum', 'Mínimo'], maximum: ['Maximum', 'Máximo'],
    recordedRest: ['Recorded rest', 'Descanso registrado'], restLimit: ['Maximum rest periods', 'Máximo de períodos de descanso'],
    twoLongest: ['Rest in the two longest periods', 'Descanso nos dois maiores períodos'],
    periods: ['Rest periods', 'Períodos de descanso'], noWarnings: ['No flags from this sample calculation.', 'Nenhum alerta gerado por este cálculo de exemplo.'],
    data_gap_24h: ['Recording gap in a 24-hour window', 'Lacuna em uma janela de 24 horas'],
    data_gap_7d: ['Recording gap in a 7-day window', 'Lacuna em uma janela de 7 dias'],
    rest_24h: ['Rest below the 24-hour sample minimum', 'Descanso abaixo do mínimo de exemplo em 24 horas'],
    rest_7d: ['Rest below the 7-day sample minimum', 'Descanso abaixo do mínimo de exemplo em 7 dias'],
    fragmented_rest: ['Rest split across multiple periods', 'Descanso dividido em vários períodos'],
    continuous_rest: ['Continuous rest below sample minimum', 'Descanso contínuo abaixo do mínimo de exemplo'],
    rest_interval: ['Long interval between rest periods', 'Intervalo longo entre períodos de descanso'],
    conflicting_records: ['Overlapping work and rest records', 'Sobreposição de registros de trabalho e descanso'],
    drill_disturbance: ['Drill during recorded rest', 'Exercício durante descanso registrado'],
    callout_recovery: ['Review recovery after a call-out', 'Verificar recuperação após chamado'],
    stages: ['Review and endorsement stages', 'Etapas de revisão e endosso'],
    reviews: ['Review history', 'Histórico de revisões'],
    'party-chief': ['Party Chief review', 'Revisão do chefe da equipe (Party Chief)'], crew: ['Crew acknowledgment', 'Ciência do tripulante'],
    master: ['Master or authorized officer endorsement', 'Endosso do comandante ou oficial autorizado'],
    pending:['Pending', 'Pendente'], currentReview:['Current', 'Vigente'],
    previousRevision:['Historical', 'Histórico'], noReviews: ['No review recorded in this scope.', 'Nenhuma revisão registrada neste escopo.'],
    simulationNote: ['Participants play fictional roles. Their actions simulate acknowledgment and review. No official signatures are issued.', 'Os participantes assumem papéis fictícios. Suas ações simulam a ciência e a revisão do registro. Nenhuma assinatura oficial é emitida.']
  };

  const dayMs = 86_400_000;
  function dateLabel(iso, pt) {
    const date = iso.slice(0, 10);
    return pt ? date.split('-').reverse().join('/') : date;
  }
  function instantLabel(iso, pt) {
    const stamp = new Date(iso).toISOString();
    return dateLabel(stamp, pt) + ' ' + stamp.slice(11,16);
  }
  function clockAt(ms, endOfDay) {
    return ms === endOfDay ? '24:00' : new Date(ms).toISOString().slice(11, 16);
  }
  function duration(mins) {
    const seconds = Math.round(mins * 60);
    const h = Math.floor(seconds / 3600), m = Math.floor(seconds % 3600 / 60), s = seconds % 60;
    return h + 'h' + (m || s ? ' ' + String(m).padStart(2,'0') + 'min' : '') + (s ? ' ' + String(s).padStart(2,'0') + 's' : '');
  }
  const ids = value => typeof value === 'string' ? value : value?.id;

  function auditStamp(stamp, pt) {
    const match = typeof stamp === 'string' && /^(\d{4}-\d{2}-\d{2})T(\d{2}:\d{2}(?::\d{2}(?:\.\d+)?)?)(?:Z|\+00:00)$/.exec(stamp);
    return match ? dateLabel(match[1], pt) + ' ' + match[2] + ' UTC' : instantLabel(stamp, pt) + ' UTC';
  }

  function clippedParts(segments, from, end) {
    return segments.filter(s => s.startMs < end && s.endMs > from)
      .map(s => ({...s, begin:Math.max(from,s.startMs), finish:Math.min(end,s.endMs)}));
  }

  function eligible(row, workspace, person) {
    return row && (!row.personId || row.personId === person.id) &&
      (!row.vesselId || row.vesselId === workspace.vessel.id) && (!row.weekStart || row.weekStart === workspace.weekStart);
  }

  function render(options, sample) {
    const {workspace, vessel, weekStart, personId, language, revision} = options || {};
    const pt = language === 'pt-BR';
    const t = key => labels[key][Number(pt)];
    const person = workspace?.people?.find(entry => entry.id === personId);
    const days = workspace?.days;
    const startMs = typeof weekStart === 'string' ? Date.parse(weekStart + 'T00:00:00Z') : NaN;
    const actor = workspace?.actor;
    const sourceAllowed = sample
      ? workspace?.source?.kind === 'fictional-sample' && actor == null &&
        workspace.people.filter(row => row.id === personId).length === 1 && new Date(startMs).getUTCDay() === 1
      : workspace?.source?.kind === 'tester-simulation' && actor?.id &&
        (actor.role === 'party-chief' || (actor.role === 'crew' && actor.id === personId));
    if (!person || !sourceAllowed ||
        !(sample ? ['recorded','incomplete','unrecorded'] : ['draft','submitted','returned','approved']).includes(person.workflow?.status) || person.workflow.version !== revision ||
        !Number.isSafeInteger(revision) || person.revision !== revision || !workspace.vessel || workspace.vessel.id !== ids(vessel) || workspace.weekStart !== weekStart ||
        workspace.zone !== 'UTC' || !Array.isArray(days) || days.length !== 7 || !Number.isFinite(startMs) ||
        days.some((date, index) => date !== new Date(startMs + index * dayMs).toISOString().slice(0,10)) ||
        workspace.weekEnd !== days[6]) throw new Error(t('scope'));
    const policy = root.WorkRestPolicy;
    if (!policy?.evaluate) throw new Error(t('missingModel'));
    const endMs = startMs + 7 * dayMs;
    const scoped = rows => (rows || []).filter(row => eligible(row, workspace, person));
    const records = scoped(person.actual).map(record => ({...record, kind: ['drill','callout'].includes(record.activity) ? record.activity : record.kind}));
    const result = policy.evaluate(records, {start:new Date(startMs).toISOString(), end:new Date(endMs).toISOString()});
    const onboard = person.workflow;
    if (!Array.isArray(onboard.days) || onboard.days.length !== days.length ||
        onboard.days.some((d,i) => d.date !== days[i] || !['assigned','outside-assignment'].includes(d.status))) {
      throw new Error(t('refresh'));
    }
    const scopeText = [t('vessel') + ' · ' + workspace.vessel.name, t('person') + ' · ' + person.name,
                       t('week') + ' · ' + dateLabel(days[0], pt) + ' – ' + dateLabel(days[6], pt), t('zone') + ' · UTC', t('revision') + ' ' + person.revision].join('   |   ');
    const doc = documentWriter(t('title'), scopeText, t(sample ? 'sampleMark' : 'simulation'), t('page'));
    const totalsText = ({workMinutes,restMinutes,unknownMinutes}) => {
      const noActual = !workMinutes && !restMinutes && unknownMinutes > 0;
      return [t('work') + ' ' + (noActual ? '—' : duration(workMinutes)), t('rest') + ' ' + (noActual ? '—' : duration(restMinutes)),
              t('unknown') + ' ' + duration(unknownMinutes)].join('   |   ');
    };
    const plannedRecords = scoped(person.plan).map(row => ({...row, kind:row.kind === 'rest' || row.activity === 'rest' ? 'rest' : 'work'}));
    const plan = policy.evaluate(plannedRecords, {start:new Date(startMs).toISOString(), end:new Date(endMs).toISOString()});
    const project = result => result.segments.map(s => ({...s, startMs:Date.parse(s.start), endMs:Date.parse(s.end)}));
    const planSegments = project(plan);
    const planTotals = {workMinutes:0,restMinutes:0,unknownMinutes:0};
    for (const [i,day] of onboard.days.entries()) {
      if (day.status !== 'assigned') continue;
      const begin = startMs + i * dayMs;
      for (const part of clippedParts(planSegments,begin,begin + dayMs)) {
        planTotals[{work:'workMinutes',rest:'restMinutes',unknown:'unknownMinutes'}[part.kind]] += (part.finish-part.begin)/60000;
      }
    }
    doc.section(t(sample ? 'sampleRecord' : 'saved'));
    doc.paragraph(t(sample ? 'sampleStatus' : 'state') + ' · ' + (sample ? t('sampleStates')[person.workflow.status] : t(person.workflow.status)) + '   |   ' + t('revision') + ' · ' + person.revision, {bold:true, size:12});
    doc.section(t('planned'));
    doc.paragraph([t('work') + ' ' + (planTotals.workMinutes ? duration(planTotals.workMinutes) : '—'),
                   t('rest') + ' ' + (planTotals.restMinutes ? duration(planTotals.restMinutes) : '—'),
                   t('unscheduled') + ' ' + duration(planTotals.unknownMinutes)].join('   |   '));
    doc.paragraph(t('planNote'));
    doc.section(t('totals'));
    doc.paragraph(totalsText(onboard), {bold:true, size:12});
    doc.paragraph(t('outside') + ' · ' + duration(onboard.offRosterMinutes));
    doc.paragraph(t('actualNote'));
    doc.section(t('daily'));
    const segments = project(result);
    const verified = {workMinutes:0, restMinutes:0, unknownMinutes:0, offRosterMinutes:0};
    function verifySampleDay(saved, totals, offRoster) {
      if (!sample) return;
      for (const key of Object.keys(verified)) {
        const minutes = key === 'offRosterMinutes' ? offRoster : totals?.[key] ?? 0;
        if (saved[key] !== minutes) throw new Error(t('refresh'));
        verified[key] += minutes;
      }
    }
    for (const [index, day] of days.entries()) {
      const from = startMs + index * dayMs, end = from + dayMs;
      const savedDay = onboard.days[index];
      if (savedDay.status === 'outside-assignment') {
        verifySampleDay(savedDay, null, 1440);
        doc.paragraph(dateLabel(day,pt) + '   |   ' + t('outside'), {bold:true,color:navy});
        continue;
      }
      const parts = clippedParts(segments,from,end);
      const totals = {workMinutes:0, restMinutes:0, unknownMinutes:0};
      for (const part of parts) {
        const key = part.kind === 'unknown' ? 'unknownMinutes' : part.kind === 'rest' ? 'restMinutes' : 'workMinutes';
        totals[key] += (part.finish - part.begin) / 60000;
      }
      if (Object.keys(totals).some(key => totals[key] !== savedDay[key])) throw new Error(t('refresh'));
      doc.paragraph(dateLabel(day,pt) + '   |   ' + totalsText(savedDay), {bold:true, color:navy, keep:14, gap:1});
      verifySampleDay(savedDay, totals, 0);
      if (sample && savedDay.previousRotation) doc.paragraph(t('previousRotation'), {indent:12, size:9, gap:1});
      const scheduled = clippedParts(planSegments,from,end).filter(s => s.kind !== 'unknown');
      doc.paragraph(t('planDay') + ' · ' + (scheduled.length ? scheduled.map(s =>
        clockAt(s.begin,end) + '–' + clockAt(s.finish,end) + ' ' + t(s.kind)).join(' / ') : t('noPlan')), {indent:12,size:9,gap:1});
      for (const part of parts) {
        const label = part.kind === 'unknown' ? t(part.cause === 'conflict' ? 'conflict' : 'gap') : t(part.kind);
        let line = clockAt(part.begin,end) + '–' + clockAt(part.finish,end) + '   ' + label;
        if (part.drillInRest || part.calloutInRest) line += ' · ' + t('restInterrupt');
        doc.paragraph(line, {indent:12, size:9, gap:0});
      }
    }
    if (sample && Object.keys(verified).some(key => verified[key] !== onboard[key])) throw new Error(t('refresh'));
    doc.section(t('events'));
    const events = records.filter(e => ['drill','callout'].includes(e.kind) && Date.parse(e.start) < endMs && Date.parse(e.end) > startMs)
      .sort((a,b) => Date.parse(a.start) - Date.parse(b.start));
    for (const entry of events) {
      const a = Math.max(startMs,Date.parse(entry.start)), b = Math.min(endMs,Date.parse(entry.end));
      doc.paragraph(t(entry.kind) + ' · ' + instantLabel(a,pt) + ' – ' + instantLabel(b,pt) + ' UTC');
    }
    if (!events.length) doc.paragraph(t('noEvents'));
    doc.section(t('policy'));
    const profile = result.profile;
    doc.paragraph(t('thresholds') + ' · ' + duration(profile.dailyRestMinutes) + ' ' + t('range24') + ' / ' +
                  duration(profile.weeklyRestMinutes) + ' ' + t('range7') + '.');
    doc.paragraph(t('splitA') + ' ' + profile.maxRestPeriods + ' ' + t('splitB') + ' ' + duration(profile.minimumContinuousRestMinutes) +
                  '. ' + t('between') + ' · ' + duration(profile.maximumIntervalMinutes) + '.');
    doc.paragraph(t(sample ? 'samplePolicy' : 'policyNote'));
    for (const flag of result.warnings) {
      const bounds = instantLabel(flag.start, pt) + ' – ' + instantLabel(flag.end, pt) + ' UTC';
      const metrics = [];
      const observedLabel = flag.code === 'fragmented_rest' ? 'recordedRest' : 'recorded';
      for (const [field,label] of [['observedMinutes',observedLabel],['requiredMinutes','required'],['maximumMinutes','maximum'],['unknownMinutes','unknown']]) {
        if (Number.isFinite(flag[field])) metrics.push(t(label) + ' ' + duration(flag[field]));
      }
      if (Number.isFinite(flag.observedPeriods)) metrics.push(t('periods') + ' ' + flag.observedPeriods);
      if (flag.code === 'fragmented_rest') {
        if (Number.isFinite(flag.maximumPeriods)) metrics.push(t('restLimit') + ' ' + flag.maximumPeriods);
        if (Number.isFinite(flag.twoPeriodMinutes)) metrics.push(t('twoLongest') + ' ' + duration(flag.twoPeriodMinutes));
      }
      doc.warning(t(flag.status) + ' · ' + t(flag.code), [bounds, ...metrics].join(' · '));
    }
    if (!result.warnings.length) doc.paragraph(t('noWarnings'));
    const safe = value => String(value).replace(/[^a-zA-Z0-9_-]+/g, '-').slice(0,80);
    function finish(kind) {
      return {filename:'wavelink-work-rest-' + kind + '-' + safe(ids(vessel)) + '-' + safe(personId) + '-' + weekStart + '-r' + revision + '.pdf', bytes:doc.finish()};
    }
    if (sample) {
      doc.paragraph(t('sampleNote'));
      return finish('sample');
    }
    doc.section(t('history'));
    const actions = {add:'add',correct:'correct',submit:'submit',approve:'approve',return:'return',reopen:'reopen'};
    const changes = (person.history || []).filter(h => eligible(h, workspace, person));
    function savedInterval(row) {
      if (!eligible(row, workspace, person) || !row.start || !row.end) return '';
      const kind = ['routine','watch','rest','drill','callout'].includes(row.activity) ? row.activity : row.kind;
      const text = [t(kind), instantLabel(row.start,pt) + ' – ' + instantLabel(row.end,pt) + ' UTC'];
      if (Number.isSafeInteger(row.revision)) text.push(t('intervalRevision') + ' ' + row.revision);
      if (row.note) text.push(t('note') + ' · ' + row.note);
      return text.join(' · ');
    }
    for (const change of changes) {
      const action = actions[change.action];
      if (!action) continue;
      const version = Number.isSafeInteger(change.version) ? ' · ' + t('revision') + ' ' + change.version : '';
      doc.paragraph(t(action) + version, {bold:true, keep:16, gap:0});
      doc.paragraph(auditStamp(change.at,pt) + ' · ' + t('by') + ' · ' + change.actorName, {indent:12, size:9, gap:1});
      if (change.fromStatus !== change.toStatus) {
        doc.paragraph(t('changedState') + ' · ' + t(change.fromStatus) + ' – ' + t(change.toStatus), {indent:12,size:9,gap:1});
      }
      if (action === 'submit' && change.unknownMinutes > 0) {
        doc.paragraph(t('unknownAtSubmit') + ' · ' + duration(change.unknownMinutes) +
          (change.acknowledgedMissing ? ' · ' + t('acknowledgedMissing') : ''), {indent:12,size:9,gap:1});
      }
      if (change.note && action !== 'correct' && action !== 'add') doc.paragraph(t('note') + ' · ' + change.note, {indent:12,size:9,gap:1});
      if (change.reason) doc.paragraph(t('reason') + ' · ' + change.reason, {indent:12, size:9, gap:1});
      if (action === 'correct' || action === 'add') {
        for (const side of ['before','after']) {
          const interval = savedInterval(change[side]);
          if (interval) doc.paragraph(t(side) + ' · ' + interval, {indent:12, size:9, gap:1});
        }
      }
    }
    if (!changes.length) doc.paragraph(t('noChanges'));
    const roles = ['party-chief', 'crew', 'master'];
    const scopedReview = entry => entry && entry.personId === personId && entry.vesselId === workspace.vessel.id &&
      entry.weekStart === weekStart && entry.status === 'signed' && entry.source === 'tester-simulation' && ['crew','party-chief'].includes(entry.role);
    function currentReview(entry) {
      const selected = person.signoffs?.[entry.role];
      return entry.current === true && scopedReview(selected) && selected.current === true && selected.id === entry.id;
    }
    const reviewText = entry => [t(entry.role), t(currentReview(entry) ? 'currentReview' : 'previousRevision'),
      t('reviewed'), entry.reviewerName, auditStamp(entry.at,pt), t('revision') + ' ' + entry.revision].join(' · ');
    doc.section(t('stages'));
    doc.paragraph(t('simulationNote'));
    for (const role of roles) {
      const entry = person.signoffs?.[role];
      doc.paragraph(scopedReview(entry) && entry.role === role && currentReview(entry) ? reviewText(entry) : t(role) + ' · ' + t('pending'));
    }
    doc.section(t('reviews'));
    const reviews = (person.reviews || []).filter(scopedReview).slice().sort((a,b) => Date.parse(a.at) - Date.parse(b.at));
    for (const review of reviews) doc.paragraph(reviewText(review));
    if (!reviews.length) doc.paragraph(t('noReviews'));
    return finish('simulation');
  }

  const build = options => render(options, false);
  const buildSample = options => render(options, true);

  function saveFile(file) {
    const url = root.URL.createObjectURL(new Blob([file.bytes], {type:'application/pdf'}));
    const anchor = root.document.createElement('a');
    try {
      anchor.href = url;
      anchor.download = file.filename;
      root.document.body.appendChild(anchor);
      anchor.click();
    } finally {
      anchor.remove();
      root.setTimeout(() => root.URL.revokeObjectURL(url), 30000);
    }
    return file.filename;
  }
  const download = options => saveFile(build(options));
  const downloadSample = options => saveFile(buildSample(options));
  return Object.freeze({build, download, buildSample, downloadSample});
});
