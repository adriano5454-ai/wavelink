"""Render native manifest labels in the already-authorized report language."""
def once(text, old, new):
    if text.count(old) != 1:
        raise ValueError("Unexpected manifest report source: " + old[:80])
    return text.replace(old, new)


def api(source):
    header = "def report(mid: str,a=Depends(logged)):"
    if "with account_report_language(a):" in source:
        current = "        from .report_localization import account_report_language\n        with account_report_language(a):\n            return Response(manifest_pdf(store,mid,a)"
        return once(source, current, current.replace("import account_report_language", "import account_report_language, report_language").replace("manifest_pdf(store,mid,a)", "manifest_pdf(store,mid,a,locale=report_language())"))
    source = once(source, header, "def report(mid: str, request: Request, a=Depends(logged)):")
    return once(source, "        return Response(manifest_pdf(store,mid,a)", "        from .profile_language import report_language\n        return Response(manifest_pdf(store,mid,a,locale=report_language(request))")


def report(source):
    source = once(source, "from .report_localization import report_text as _rt, report_status as _rs",
                  "from .localization import PT_BR, company_locale\nfrom .report_localization import REPORT_MESSAGES_PT_BR, STATUS_PT_BR")
    source = once(source, "def manifest_pdf(store,mid,actor):", '''# Missing labels for the manifest's own finite state, event and condition fields.
# Existing shared translations take precedence. Do not apply these to stored prose.
_MANIFEST_PT = {
    'ready': 'Pronto para expedição',
    'part_received': 'Recebido parcialmente',
    'received_damaged': 'Recebido com avaria',
    'returned': 'Devolvido',
    'returned_damaged': 'Devolvido com avaria',
    'good': 'Conforme a condição registrada',
    'damaged': 'Avariado',
    'manifest_created': 'Manifesto criado',
    'draft_updated': 'Rascunho atualizado',
    'dispatched': 'Expedido',
    'receipt': 'Recebimento',
    'delivery_exception': 'Ocorrência na entrega',
    'file_attached': 'Arquivo anexado',
    'placed_in_inventory': 'Alocado no inventário',
}


def manifest_pdf(store,mid,actor,*,locale=None):''')
    source = once(source, "    branding=store.company_branding.report('manifests')", '''    portuguese = (locale or company_locale()) == PT_BR

    def _rt(literal):
        return REPORT_MESSAGES_PT_BR.get(literal, literal) if portuguese else literal

    def enum_label(code, fallback):
        if portuguese:
            return STATUS_PT_BR.get(code, _MANIFEST_PT.get(code, fallback))
        return fallback

    branding=store.company_branding.report('manifests')''')
    source = once(source, "_rs(m['status'])", "enum_label(m['status'], m['status'].replace('_', ' ').title())")
    source = once(source, "line['status'].replace('_',' ')", "enum_label(line['status'], line['status'].replace('_',' '))")
    source = once(source, "p((rec.get('condition','')+' / '+rec.get('location',''))", "p((enum_label(rec.get('condition',''), rec.get('condition',''))+' / '+rec.get('location',''))")
    return once(source, "x['action'].replace('_',' ')", "enum_label(x['action'], x['action'].replace('_',' '))")


def transforms():
    return {"app/fleet_api.py": api, "app/fleet_reports.py": report}
