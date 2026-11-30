const workRestAssets = new Map();
let sampleFilters;

function loadWorkRestAsset(name) {
    if (workRestAssets.has(name)) return workRestAssets.get(name);
    const pending = new Promise((resolve, reject) => {
        const style = name.endsWith('.css');
        const asset = document.createElement(style ? 'link' : 'script');
        const url = '/__demo/work-rest-test/' + name;
        if (style) {
            asset.rel = 'stylesheet';
            asset.href = url;
        } else {
            asset.src = url;
        }
        asset.onload = resolve;
        asset.onerror = () => {
            asset.remove();
            reject(new Error('Work & Rest sample unavailable'));
        };
        document.head.append(asset);
    }).catch(error => {
        workRestAssets.delete(name);
        throw error;
    });
    workRestAssets.set(name, pending);
    return pending;
}

function loadWorkRestSample() {
    const names = ['data.js','policy.js','pilot_pdf.js','sample_data.js','sample.js','sample.css'];
    return Promise.all(names.map(loadWorkRestAsset));
}

function renderWorkRestPanel() {
    const url = workRestDestination(), area = el('hr-records'), pages = el('hr-pages');
    area.replaceChildren(); pages.replaceChildren(); pages.hidden = true;
    if (!url) return;
    const section = document.createElement('section');
    section.className = 'hr-panel wrs';
    section.dataset.hrWorkRestPanel = '';
    section.setAttribute('aria-labelledby','hr-work-rest-case');
    const title = document.createElement('h2');
    title.id = 'hr-work-rest-case';
    title.textContent = wtext('Registros fictícios de trabalho e descanso','Fictional work and rest records');
    const note = document.createElement('p');
    note.className = 'wrs-note';
    note.textContent = wtext('Amostra fictícia, somente leitura e sem validade oficial. Horários em UTC.',
                             'Read-only fictional sample. Unofficial records. All times are UTC.');
    const sample = document.createElement('div');
    sample.dataset.wrsRoot = '';
    sample.setAttribute('aria-live','polite');
    sample.textContent = wtext('Carregando amostra…','Loading sample…');
    const open = document.createElement('a');
    open.className = 'btn secondary';
    open.dataset.workRestTester = '';
    open.href = url;
    open.textContent = wtext('Praticar com uma cópia separada nesta aba','Practice with a separate copy in this tab');
    section.append(title,note,sample,open);
    area.append(section);
    const params = new URLSearchParams(url.split('?')[1]);
    const visit = params.get('visit'), language = params.get('lang');
    if (sampleFilters?.visit !== visit) sampleFilters = {visit};
    const current = () => section.isConnected && location.hash === workRestHash && workRestDestination() === url;
    loadWorkRestSample().then(() => {
        if (current()) window.WorkRestSample.mount(sample,language,sampleFilters);
    }).catch(() => {
        if (!current()) return;
        sample.textContent = wtext('Não foi possível carregar a amostra. ', 'The sample could not load. ');
        const retry = document.createElement('button');
        retry.type = 'button'; retry.textContent = wtext('Tentar novamente','Try again');
        retry.onclick = renderWorkRestPanel;
        sample.append(retry);
    });
}
