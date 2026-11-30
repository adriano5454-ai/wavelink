// The public Demo supplies this capability with its existing, signed /api/info response.
const workRestHash = '#hr/work-rest';
let workRestOrigin = null, workRestFocus = false;

function workRestDestination() {
    if (!window.WavelinkNativeDemo?.active() || typeof state === 'undefined' ||
        state.info?.capabilities?.work_rest_tester !== true ||
        !['/', '/__demo/native/pt'].includes(location.pathname)) return '';
    const query = new URLSearchParams(location.search);
    const visit = query.get('browser_workspace');
    if (query.getAll('public_demo').length !== 1 || query.get('public_demo') !== '1' ||
        query.getAll('browser_workspace').length !== 1 ||
        !/^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i.test(visit || '') ||
        typeof browserWorkspace === 'undefined' || browserWorkspace.id() !== visit) return '';
    const lang = window.WavelinkI18n?.locale === 'pt-BR' ? 'pt-BR' : 'en';
    return '/__demo/work-rest-test/?' + new URLSearchParams({lang, visit, start:'1'});
}
function workRestLabel() {
    return wtext('Trabalho e descanso', 'Work & Rest');
}
function selectWorkRestSection(tab) {
    if (tab === 'work-rest' && workRestDestination()) {
        if (location.hash !== workRestHash) {
            workRestOrigin = {hash:location.hash, view, query, page};
            workRestFocus = true;
            location.hash = workRestHash;
        }
        return true;
    }
    if (location.hash !== workRestHash) return false;
    view = tab;
    query = '';
    page = 0;
    workRestFocus = true;
    location.hash = '#hr';
    return true;
}
function focusWorkRestSection() {
    if (!workRestFocus) return;
    workRestFocus = false;
    const mobile = el('hr-section-select');
    const control = mobile?.getClientRects().length ? mobile : host.querySelector('[data-hr-tab="' + view + '"]');
    control?.focus();
}
function syncWorkRestSection(hash, force) {
    if (hash === workRestHash) {
        view = 'work-rest';
        if (!force && !reading && directory && overview && host?.isConnected && host === el('hr-workspace')) {
            if (lastHash !== hash) {
                lastHash = hash;
                host.dataset.hrRoute = hash;
                renderOverview();
            }
            return true;
        }
    } else if (view === 'work-rest') {
        const origin = workRestOrigin?.hash === hash ? workRestOrigin : null;
        view = origin?.view || 'dashboard';
        query = origin?.query || '';
        page = origin?.page || 0;
    }
    if (hash !== workRestHash) workRestOrigin = null;
    return false;
}
function renderWorkRestPanel() {
    const url = workRestDestination();
    const area = el('hr-records');
    area.replaceChildren();
    const pages = el('hr-pages');
    pages.replaceChildren();
    pages.hidden = true;
    if (!url) return;
    const section = document.createElement('section');
    section.className = 'hr-panel';
    section.dataset.hrWorkRestPanel = '';
    section.setAttribute('aria-labelledby', 'hr-work-rest-case');
    const title = document.createElement('h2');
    title.id = 'hr-work-rest-case';
    title.textContent = wtext('DEMO Meridian · 23 a 29 de novembro de 2026 (UTC)', 'DEMO Meridian · 23–29 November 2026 (UTC)');
    const description = document.createElement('p');
    description.textContent = wtext(
        'Compare a escala com o trabalho e o descanso registrados. Envie a semana como tripulante ou revise o registro como chefe da equipe (Party Chief).',
        'Compare planned watches with recorded work and rest. Submit a week as a crew member or review it as Party Chief.');
    const scope = document.createElement('p');
    scope.textContent = wtext('Registro fictício e sem validade oficial. As alterações ficam nesta aba durante a visita ao Demo.',
        'Unofficial fictional record. Changes stay in this browser tab during the Demo visit.');
    const open = document.createElement('a');
    open.className = 'btn primary';
    open.dataset.workRestTester = '';
    open.href = url;
    open.textContent = wtext('Iniciar simulação', 'Start simulation');
    section.append(title, description, scope, open);
    area.append(section);
}
