"""Translate the exact validation errors emitted by private Fleet operations."""
import json

MESSAGES = {
    "Fleet operation not available.": "Operação da frota indisponível.",
    "You can view this vessel, but do not have permission to post consumption.":
        "Você pode consultar esta embarcação, mas não tem permissão para registrar o consumo.",
    "Consumption posting requires an active vessel grant.":
        "Para registrar o consumo, é necessária uma permissão de acesso a uma embarcação ativa.",
    "Consumption entry not available.": "Registro de consumo indisponível.",
    "Choose a contents type and use its displayed unit.":
        "Selecione o produto e use a unidade indicada para ele.",
    "Enter a completed UTC day.": "Informe um dia já encerrado em UTC.",
    "Enter a nonnegative quantity up to one billion in each field.":
        "Informe em cada campo uma quantidade entre zero e um bilhão.",
    "Use no more than three decimal places.": "Use no máximo três casas decimais.",
    "Onboard production is only supported for fresh water.":
        "A produção a bordo só pode ser registrada para água doce.",
    "The balance is negative. Check the stocks and movements.":
        "O balanço ficou negativo. Confira os estoques e as movimentações.",
    "A balance already exists for this vessel, date and contents.":
        "Já existe um balanço para esta embarcação, data e produto.",
    "Select an active vessel.": "Selecione uma embarcação ativa.",
    "Position changed. Reload the map.": "A posição mudou. Recarregue o mapa.",
    "Invalid latitude or longitude.": "Latitude ou longitude inválida.",
    "Enter a valid UTC observation time, not in the future.":
        "Informe um horário válido para a observação em UTC. O horário não pode ser futuro.",
    "An older observation cannot replace the latest position.":
        "Uma observação anterior não pode substituir a posição mais recente.",
    "Choose valid UTC dates up to 12 months, ending no later than today.":
        "Escolha um período de até 12 meses com datas válidas em UTC. A data final deve ser hoje ou anterior.",
    "Active vessel not available.": "Embarcação ativa indisponível.",
    "Reading not available.": "Leitura indisponível.",
    "Choose compatible contents, unit and measurement method.":
        "Selecione um produto, uma unidade e um método de medição compatíveis.",
    "Enter a finite nonnegative quantity up to one billion.":
        "Informe uma quantidade entre zero e um bilhão.",
    "Enter UTC measurement time.": "Informe o horário da medição em UTC.",
    "Enter valid UTC measurement time, not in the future.":
        "Informe um horário válido para a medição em UTC. O horário não pode ser futuro.",
    # fieldwork_common.text emits these four messages for Fleet's two input labels.
    "Position source is invalid or too long.": "A fonte da posição é inválida ou excede o limite de caracteres.",
    "Enter position source.": "Informe a fonte da posição.",
    "Tank is invalid or too long.": "O nome ou código do tanque é inválido ou excede o limite de caracteres.",
    "Enter tank.": "Informe o nome ou código do tanque.",
}


def catalogue(source):
    anchor = '\nMESSAGES_PT_BR = {\n'
    if source.count(anchor) != 1:
        raise ValueError('Unexpected private message catalogue')
    entries = ''.join(f'    {json.dumps(key)}: {json.dumps(value, ensure_ascii=False)},\n'
                      for key, value in MESSAGES.items())
    return source.replace(anchor, anchor + entries, 1)


def transforms():
    return {'app/localization.py': catalogue}
