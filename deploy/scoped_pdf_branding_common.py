"""Bind new report families to the existing project-owned report profile."""
from pathlib import Path
import runpy
import json


def once(source, old, new):
    if source.count(old) != 1:
        raise ValueError("Unexpected scoped PDF branding anchor: " + old[:85])
    return source.replace(old, new, 1)


def categories(source):
    anchor = "    'inventory': 'Inventory verification',"
    return once(source, anchor, anchor + "\n    'hr': 'HR reports', 'fleet_consumption': 'Fleet water and fuel consumption',")


def controls(source):
    anchor = "inventory:'Inventory verification'};"
    source = once(source, 'E(label)}</span><input id="company-', 'E(__wl118.t(label))}</span><input id="company-')
    source = once(source, "textContent=draft?.logo?'Logo ready in this unsaved form.':'No company logo selected.'",
                  "textContent=__wl118.t(draft?.logo?'Logo ready in this unsaved form.':'No company logo selected.')")
    source = once(source, "editing?'Edit report profile':E(p.company_name||'Set up your company')",
                  "editing?__wl118.t('Edit report profile'):E(p.company_name||__wl118.t('Set up your company'))")
    return once(source, anchor, """inventory:'Inventory verification',
              hr:__wl118.locale==='pt-BR'?'Relatórios de RH':'HR reports',
              fleet_consumption:__wl118.locale==='pt-BR'?'Consumo de água e combustível da frota':'Fleet water and fuel consumption'};""")


def report_labels(source):
    anchor = 'window.WAVELINK_PT_BR=Object.freeze({\n'
    labels = {
        "Edit report branding": "Editar identidade visual dos relatórios",
        "Company name": "Nome da empresa",
        "Company address (shown on optional cover)": "Endereço da empresa (na capa opcional)",
        "Company email": "E-mail da empresa",
        "Company phone": "Telefone da empresa",
        "Website (printed text, not fetched)": "Site (texto impresso)",
        "Header / strapline": "Texto de cabeçalho",
        "Footer note": "Nota de rodapé",
        "Document classification / confidentiality wording": "Classificação ou aviso de confidencialidade",
        "Choose PNG / JPEG": "Escolher PNG / JPEG",
        "Report accent colour": "Cor de destaque dos relatórios",
        "Logo position": "Posição do logotipo",
        "Left": "Esquerda",
        "Right": "Direita",
        "Company logo": "Logotipo da empresa",
        "Remove logo from this draft": "Remover o logotipo do rascunho",
        "Apply to these PDF reports": "Aplicar a estes relatórios em PDF",
        "Use this report identity on selected generated PDFs": "Usar esta identidade nos PDFs selecionados",
        "Add a company cover page before the saved report": "Incluir capa da empresa antes do relatório",
        "I reviewed this report profile and the selected report types. Apply it only to future report exports from this company workspace.": "Revisei a identidade visual e os tipos de relatório selecionados. Aplicar às próximas exportações desta empresa.",
        "Save report profile": "Salvar perfil de relatórios",
        "Download unsaved PDF preview": "Baixar prévia em PDF do rascunho",
        "Download PDF preview": "Baixar prévia em PDF",
        "No company logo selected.": "Nenhum logotipo da empresa selecionado.",
        "Logo ready in this unsaved form.": "O logotipo está pronto no rascunho.",
        "Edit report profile": "Editar perfil de relatórios",
        "Set up your company": "Configurar empresa"
}
    missing = [json.dumps(key, ensure_ascii=False) + ': ' + json.dumps(br, ensure_ascii=False) + ','
               for key, br in labels.items() if json.dumps(key, ensure_ascii=False) + ':' not in source]
    return once(source, anchor, anchor + ''.join('  ' + row + '\n' for row in missing))


def render(source, *, demo):
    source = once(source, "def report_pdf(title, sheets, pt, *, ", "def report_pdf(title, sheets, pt, *, branding=None, ")
    selected = "None if demo else branding" if demo else "branding"
    return once(source, "    doc.build(story,onFirstPage=decorate,onLaterPages=decorate)",
                "    from .company_reports import build_report\n    build_report(doc, story, " + selected + ", legacy_page=decorate)")


def apply_stage(filename, parent, previous_cache, cache, suffix, scope, runtime):
    source = Path(filename).resolve()
    runpy.run_path(str(source.with_name('apply_editor_exit.py')))['apply'](
        Path(runtime), parent=parent, overlays=(source.name,), previous_cache=previous_cache,
        cache=cache, suffix=suffix, scope=scope)
