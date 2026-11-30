// This runs inside the admitted HR workspace after browserWorkspace resolves any tab fork.
function workRestTesterLink() {
    if (!window.WavelinkNativeDemo?.active() || !['/', '/__demo/native/pt'].includes(location.pathname))
        return '';
    const query = new URLSearchParams(location.search);
    const only = key => query.getAll(key).length === 1 ? query.get(key) : null;
    const visit = only('browser_workspace');
    if (only('public_demo') !== '1' || only('tester') !== 'work-rest' ||
        !/^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i.test(visit || '') ||
        typeof browserWorkspace === 'undefined' || browserWorkspace.id() !== visit)
        return '';
    const pt = window.WavelinkI18n?.locale === 'pt-BR';
    const params = new URLSearchParams({lang: pt ? 'pt-BR' : 'en', visit});
    const label = pt ? 'Testar trabalho e descanso' : 'Test Work & Rest';
    return '<a class="btn secondary" data-work-rest-tester href="' +
        E('/__demo/work-rest-test/?' + params.toString()) + '">' + E(label) + '</a>';
}
