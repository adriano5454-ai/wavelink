function companyFleetReportActions(siteId, result, make) {
 const controls = make('div');
 controls.id = 'fleet-consumption-downloads';
 controls.className = 'actions';
 controls.setAttribute('role', 'group');
 controls.setAttribute('aria-label', fmT('Relatórios de consumo', 'Consumption reports'));
 const status = make('p');
 status.setAttribute('role', 'status');
 const {range, report_revision: revision} = result;
 const query = new URLSearchParams({start: range.from, end: range.to, revision});
 if (siteId) query.set('site_id', siteId);
 for (const [format, label] of [['pdf', fmT('Baixar PDF', 'Download PDF')], ['xlsx', fmT('Baixar Excel', 'Download Excel')]]) {
  const button = make('button', label);
  button.type = 'button';
  button.className = 'btn';
  button.dataset.format = format;
  button.disabled = !revision;
  controls.append(button);
  button.addEventListener('click', async () => {
   if (button.disabled) return;
   button.disabled = true;
   status.textContent = fmT('Preparando relatório.', 'Preparing report.');
   try {
    await download('/api/fleet/consumption-report/' + format + '?' + query, 'wavelink-water-fuel-' + range.from + '.' + format);
    if (controls.isConnected) status.textContent = '';
   } catch (error) {
    if (controls.isConnected && error?.status === 409 && error?.data?.report_changed)
     status.textContent = fmT('Os dados mudaram. Atualize o gráfico antes de baixar o relatório.', 'The data changed. Refresh the chart before downloading the report.');
    else if (controls.isConnected && !error?.obsolete && !error?.fleetHandled)
     status.textContent = error?.userMessage || error?.message || fmT('Falha ao baixar o relatório.', 'Report download failed.');
   } finally {
    if (controls.isConnected) button.disabled = false;
   }
  });
 }
 controls.append(status);
 return controls;
}
