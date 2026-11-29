"""Add the reviewed PT-BR messages for org positions and checklist location conflicts."""
import json
from pathlib import Path
import runpy
import sys

BASE = Path(__file__).resolve().parent
PARENT = 'c221744bb8ed9cb1f16dccf669ef38aaba8b7792c11d48ba56ed2b066a8ef0ad'

MESSAGES = {
    'Position request too large.': 'Os dados enviados para a posição no organograma excedem o tamanho permitido.',
    'Invalid position.': 'Os dados da posição no organograma são inválidos.',
    'This checklist ID already uses another location.': 'Este ID de checklist já está associado a outro local.',
}


def update_catalogue(source):
    marker = '\nMESSAGES_PT_BR = {\n'
    if source.count(marker) != 1:
        raise ValueError('Cannot locate the reviewed PT-BR message catalogue')
    entries = ''.join(
        f'    {json.dumps(key, ensure_ascii=False)}: {json.dumps(value, ensure_ascii=False)},\n'
        for key, value in MESSAGES.items()
    )
    return source.replace(marker, marker + entries)


def transforms():
    return {'app/localization.py': update_catalogue}


if __name__ == '__main__':
    runpy.run_path(str(BASE / 'apply_editor_exit.py'))['apply'](
        Path(sys.argv[1]), parent=PARENT, overlays=(Path(__file__).name,), cache=None,
        suffix='validation-messages-pt', scope=__doc__,
    )
