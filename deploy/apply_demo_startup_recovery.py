"""Give public visits a same-page retry if the shell or startup cannot finish."""
import argparse
from pathlib import Path
import runpy

BASE = Path(__file__).resolve().parent
PARENT = '01ea9881e3ae2a058a0f1f790e045a95dffaeb309274013fc3260d378e87fdd1'
CACHE = 'ui162-demo-startup-recovery'


def replace_once(source, before, after):
    if source.count(before) != 1:
        raise ValueError('Unexpected Demo startup anchor: ' + before)
    return source.replace(before, after)


def install_guard(source):
    return (BASE / 'demo_startup_recovery.js').read_text(encoding='utf-8') + '\n' + source


def shell(source):
    return replace_once(source, '<main id="app"><div class="loading" role="status">',
                        '<main id="app"><div id="wl-demo-opening" class="loading" role="status">')


def application(source):
    source = replace_once(source, 'function renderWorkspaceIssue() {\n    workspaceNav();', '''function renderWorkspaceIssue() {
    if (workspaceIssue?.kind === 'startup' && window.WavelinkDemoStartup?.failed()) return;
    window.WavelinkDemoStartup?.finish();
    workspaceNav();''')
    # A transient /me response on the first public load must not discard the seeded visit.
    source = replace_once(source, 'if(error.status===401||seeded){state.auth=null;',
                          '''if (window.WavelinkDemoStartup && (!error.status || error.status === 429 || error.status >= 500)) throw error;
                if(error.status===401||seeded){state.auth=null;''')
    return replace_once(source, "        if('serviceWorker' in navigator&&window.isSecureContext){",
                        "        window.WavelinkDemoStartup?.finish();\n        if('serviceWorker' in navigator&&window.isSecureContext){")


def controls(source):
    return source + '\n#wl-demo-startup-recovery button{min-height:44px;min-width:44px}\n'


def transforms():
    return {'app/static/profile_language.js': install_guard, 'app/static/interface_components.js': install_guard,
            'app/static/index.html': shell, 'app/static/pt-BR/index.html': shell,
            'app/static/app.js': application, 'app/static/style.css': controls}


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('runtime', type=Path)
    cli.add_argument('--parent', default=PARENT)
    cli.add_argument('--previous-cache', default='ui162-scoped-app-reports')
    args = cli.parse_args()
    runpy.run_path(str(BASE / 'apply_editor_exit.py'))['apply'](
        args.runtime, parent=args.parent, overlays=(Path(__file__).name,), previous_cache=args.previous_cache,
        cache=CACHE, suffix='demo-startup-recovery', scope='Offer a same-visit retry when the public Demo cannot open.')
