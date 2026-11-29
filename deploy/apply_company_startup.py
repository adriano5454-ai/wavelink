"""Add a script-independent retry to the private company's initial loading panel."""
from pathlib import Path
import runpy
import sys

BASE = Path(__file__).resolve().parent
PARENT = 'd5b6af6544f8bc79b7a85d3ec6b78601bb28e23b3f494a083f9bcfd6955b9262'


def once(source, old, new):
    if source.count(old) != 1:
        raise ValueError('Unexpected company startup anchor: ' + old)
    return source.replace(old, new, 1)


def language(source):
    source = once(source, 'from typing import Literal', 'from html import escape\nfrom typing import Literal')
    code = """def opening_retry(request, language):
    # The empty form action inherits the current path and fragment. A one-bit
    # query change forces a GET even when the original route has a fragment.
    # Carry only the recognised private presentation and window selectors.
    fields = []
    choice = ui_language(request.query_params.get('wl_lang'), None)
    if choice:
        fields.append(('wl_lang', choice))
    window = request.query_params.get('browser_workspace')
    if window:
        fields.append(('browser_workspace', window))
    if 'wl_open_retry' not in request.query_params:
        fields.append(('wl_open_retry', '1'))
    inputs = ''.join(f'<input type="hidden" name="{name}" value="{escape(value, quote=True)}">' for name, value in fields)
    if language == PT_BR:
        notice, label = 'Se o ambiente continuar carregando, tente abrir esta página novamente.', 'Tentar novamente'
    else:
        notice, label = 'If the workspace keeps loading, try opening this page again.', 'Retry'
    return (f'<form method="get" class="wl-company-opening-retry">{inputs}<p>{notice}</p>'
            f'<button type="submit" class="btn">{label}</button></form>')


"""
    source = once(source, 'def page_response(', code + 'def page_response(')
    source = once(source, '    portuguese = localized_html_path(request.url.path, static_root, PT_BR if choice else default)',
                  """    company_opening = request.url.path == '/' and getattr(request.state, 'company_opening', False)
    portuguese = localized_html_path(request.url.path, static_root, PT_BR if choice or company_opening else default)""")
    source = once(source, '    if not choice:\n        return FileResponse(portuguese,', '    if not choice and not company_opening:\n        return FileResponse(portuguese,')
    source = once(source, 'page = portuguese if choice == PT_BR else', 'page = portuguese if (choice or default) == PT_BR else')
    source = once(source, '''    html = page.read_text(encoding='utf-8').replace('/static/workspace-locale.js"',
                                                    f'/static/workspace-locale.js?wl_lang={choice}"')''',
                  '''    html = page.read_text(encoding='utf-8')
    if choice:
        html = html.replace('/static/workspace-locale.js"', f'/static/workspace-locale.js?wl_lang={choice}"')
    if company_opening:
        html = html.replace('<!--wl-company-opening-->', opening_retry(request, choice or default), 1)''')
    return source


def shell(source):
    start = '<main id="app"><div class="loading" role="status">'
    if source.count(start) != 1:
        raise ValueError('Missing initial workspace status')
    begin = source.index(start)
    end = source.index('</div></main>', begin)
    return source[:end] + source[end:].replace('</div></main>', '</div><!--wl-company-opening--></main>', 1)


def style(source):
    return source + """
.wl-company-opening-retry {text-align:center; animation:wl-company-retry-delay 0s 5s backwards}
.wl-company-opening-retry button {min-height:44px; min-width:44px}
@keyframes wl-company-retry-delay {from {visibility:hidden} to {visibility:visible}}
"""


def transforms():
    return {'app/profile_language.py':language, 'app/static/index.html':shell,
            'app/static/pt-BR/index.html':shell, 'app/static/style.css':style}


if __name__ == '__main__':
    runpy.run_path(str(BASE / 'apply_editor_exit.py'))['apply'](
        Path(sys.argv[1]), parent=PARENT, overlays=(Path(__file__).name,),
        previous_cache='ui162-company-toolbox-read', cache='ui162-company-startup', suffix='company-startup',
        scope='Recover an interrupted private workspace opening with a user-initiated same-tab GET.')
