"""Add the reviewed PT-BR messages for org positions and checklist location conflicts."""
import json
from pathlib import Path
import runpy
import sys

BASE = Path(__file__).resolve().parent
PARENT = '4cc01f2ea127053bf40e29ed5895958c1a478c133b98ee40dcdae4df3fb0fdb6'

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
