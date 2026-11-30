"""Offer private PDF and Excel files from the same current authorized HR report."""
from pathlib import Path
import runpy
import sys


BASE = Path(__file__).resolve().parent
PARENT = "c2e9ae2a93867aa3b3e221e81b18eb296426d7d4d2b33444489929df58419991"


def once(s, a, b):
    if s.count(a) != 1:
        raise ValueError("Unexpected private HR report anchor: " + a[:80])
    return s.replace(a, b, 1)


def hr_export(source):
    source = once(source, 'def export_workbook(hr, actor, scope, kind, token):',
                  'def report_sheet(hr, actor, scope, kind, token):')
    return once(source, '''    return workbook_bytes([{"title": title, "metadata": metadata, "headers": [col[lang] for col in schema],
                            "types": [col[2] for col in schema], "rows": rows}])''', '''    return {"title": title, "metadata": metadata, "headers": [col[lang] for col in schema],
            "types": [col[2] for col in schema], "rows": rows}


def export_workbook(hr, actor, scope, kind, token):
    return workbook_bytes([report_sheet(hr, actor, scope, kind, token)])


def export_pdf(hr, actor, scope, kind, token):
    from .company_hr_pdf import expense_summary, report_pdf
    sheet = report_sheet(hr, actor, scope, kind, token)
    pt = report_language() == "pt-BR"
    summary = expense_summary(sheet, pt) if kind == "expenses" else ()
    return report_pdf(sheet["title"], [sheet], pt, summary=summary)''')


def hr_api(source):
    source = once(source, 'from .hr_report_export import export_workbook, report_tokens',
                  'from .hr_report_export import export_pdf, export_workbook, report_tokens')
    source = once(source, """    @app.get('/api/hr/reports/{kind}.xlsx')
    def report_excel(kind:str,""", """    @app.get('/api/hr/reports/{kind}.xlsx')
    @app.get('/api/hr/reports/{kind}.pdf')
    def report_file(request:Request,kind:str,""")
    return once(source, """        with account_report_language(person):
            content = export_workbook(store.hr, person, scope, kind, token)
        headers = dict(PRIVATE_HEADERS)
        headers['Content-Disposition'] = f'attachment; filename="rh-{kind}-{start_on}.xlsx"'
        return Response(content, media_type=XLSX_MIME, headers=headers)""", """        pdf = request.url.path.endswith('.pdf')
        with account_report_language(person):
            render = export_pdf if pdf else export_workbook
            content = render(store.hr, person, scope, kind, token)
        headers = dict(PRIVATE_HEADERS)
        extension = 'pdf' if pdf else 'xlsx'
        headers['Content-Disposition'] = f'attachment; filename="rh-{kind}-{start_on}.{extension}"'
        return Response(content, media_type='application/pdf' if pdf else XLSX_MIME, headers=headers)""")


def hr_js(s):
    s = once(s, """el('hr-export-xlsx')?.addEventListener('click',exportExcelReport);lockReportButtons();""",
                """el('hr-export-xlsx')?.addEventListener('click',()=>exportFileReport('xlsx'));
  el('hr-export-pdf')?.addEventListener('click',()=>exportFileReport('pdf'));lockReportButtons();""")
    s = once(s, "button('hr-export-xlsx',wtext(", """button('hr-export-pdf',wtext('Baixar PDF','Download PDF'))+button('hr-export-xlsx',wtext(""")
    s = once(s, """const csv=el('hr-export-csv'),xlsx=el('hr-export-xlsx');
  if(csv)csv.disabled=reading;
  if(xlsx)xlsx.disabled=reading||!workspace?.report_tokens?.[reportKind]||xlsx.dataset.preparing==='true';""",
                """const csv=el('hr-export-csv');
  if(csv)csv.disabled=reading;
  for(const b of [el('hr-export-pdf'),el('hr-export-xlsx')])if(b)b.disabled=reading||!workspace?.report_tokens?.[reportKind]||b.dataset.preparing==='true';""")
    s = once(s, """async function exportExcelReport(){
  const button=el('hr-export-xlsx'),kind=reportKind,snapshot=workspace,scope=workspaceScope;""",
                """async function exportFileReport(format){
  const id='hr-export-'+format,button=el(id),kind=reportKind,snapshot=workspace,scope=workspaceScope;""")
    s = once(s, """&&el('hr-export-xlsx')===button&&canSection(kind)""", """&&el(id)===button&&canSection(kind)""")
    s = once(s, """'/api/hr/reports/'+kind+'.xlsx?'+query""", """'/api/hr/reports/'+kind+'.'+format+'?'+query""")
    s = once(s, """'rh-'+kind+'-'+scope.start_on+'.xlsx'""", """'rh-'+kind+'-'+scope.start_on+'.'+format""")
    return once(s, """if(el('hr-export-xlsx')===button)lockReportButtons();""", """if(el(id)===button)lockReportButtons();""")


def additions():
    return {"app/company_hr_pdf.py": (BASE / "company_hr_pdf.py").read_bytes()}


def transforms():
    return {"app/hr_api.py":hr_api, "app/hr_report_export.py":hr_export, "app/static/hr_workspace.js":hr_js}


if __name__ == "__main__":
    runpy.run_path(str(BASE / "apply_editor_exit.py"))["apply"](
        Path(sys.argv[1]), parent=PARENT, overlays=(Path(__file__).name,),
        previous_cache="ui162-company-fleet-operations", cache="ui162-company-hr-pdf",
        suffix="company-hr-pdf", scope="Add named-account PDF downloads to the existing authorized private HR reports.")
