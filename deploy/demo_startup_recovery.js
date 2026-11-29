/* Both early shell bundles carry this guard so a missing bundle cannot hide Retry. */
(() => {
    'use strict';
    const query = new URLSearchParams(location.search);
    if (window.WavelinkDemoStartup || query.get('public_demo') !== '1'
        || !query.get('browser_workspace') || !['/', '/__demo/native/pt'].includes(location.pathname)) return;

    const isPortuguese = document.documentElement.lang.toLowerCase().startsWith('pt');
    const text = (en, pt) => isPortuguese ? pt : en;
    const criticalScripts = new Set(['app.js', 'personal_home.js', 'home_workspace.js',
        'profile_language.js', 'interface_components.js', 'workspace-locale.js', 'locale-pt.js']);
    let active = true;
    let waitingForDom = false;
    let failed = false;
    let retrying = false;

    function show(error = false, force = false) {
        if (!active) return false;
        failed ||= error;
        const app = document.getElementById('app');
        if (!app) {
            if (!waitingForDom) {
                waitingForDom = true;
                document.addEventListener('DOMContentLoaded', () => show(failed), {once: true});
            }
            return false;
        }
        let panel = document.getElementById('wl-demo-startup-recovery');
        if (!panel && !force && !document.getElementById('wl-demo-opening')) return false;
        if (!panel) {
            panel = document.createElement('section');
            panel.id = 'wl-demo-startup-recovery';
            panel.className = 'card';
            const heading = document.createElement('h1');
            heading.setAttribute('role', 'alert');
            const explanation = document.createElement('p');
            explanation.textContent = text('Retry to reopen this page in the same Demo visit.',
                'Tente novamente para reabrir esta página na mesma visita à demonstração.');
            const button = document.createElement('button');
            button.type = 'button';
            button.className = 'btn';
            button.textContent = text('Retry', 'Tentar novamente');
            button.addEventListener('click', () => {
                if (retrying) return;
                retrying = true;
                button.disabled = true;
                location.reload();
            });
            panel.append(heading, explanation, button);
            app.replaceChildren(panel);
        }
        const heading = panel.querySelector('h1');
        heading.textContent = failed
            ? text('The Demo could not finish opening.', 'Não foi possível abrir a demonstração.')
            : text('The Demo is taking longer than usual to open.', 'A demonstração está demorando para abrir.');
        if (failed && document.activeElement === document.body) panel.querySelector('button').focus();
        return true;
    }

    function onError(event) {
        const resource = event.target instanceof HTMLScriptElement ? event.target.src : '';
        const url = resource || event.filename;
        if (!url) return;
        let file;
        try { file = new URL(url, location.href); } catch (_) { return; }
        if (file.origin !== location.origin) return;
        if (criticalScripts.has(file.pathname.split('/').pop())) show(true);
    }

    const timer = window.setTimeout(() => show(), 15000);
    window.addEventListener('error', onError, true);
    function finish() {
        active = false;
        clearTimeout(timer);
        window.removeEventListener('error', onError, true);
    }
    window.addEventListener('pagehide', finish, {once: true});
    window.WavelinkDemoStartup = {failed: () => show(true, true), finish};
})();
