"""Preserve a signed-in company's mobile Toolbox preview when a list read finishes."""
from pathlib import Path
import runpy
import sys

BASE = Path(__file__).resolve().parent
PARENT = "4cc01f2ea127053bf40e29ed5895958c1a478c133b98ee40dcdae4df3fb0fdb6"
PREVIOUS_CACHE = "ui162-source-pdf-viewer"
CACHE = "ui162-company-toolbox-read"
once = runpy.run_path(str(BASE / "apply_org_chart_filters.py"))["replace_once"]


def toolbox_context(source):
    source = once(source,
        "  const pending=()=>current()&&stamp===dialogEpoch()&&wasOpen===dlg.open&&child===observed?.firstElementChild&&!document.querySelector('dialog[open]:not(#dialog)');",
        """  const sameForm=()=>current()&&stamp===dialogEpoch()&&wasOpen===dlg.open&&child===observed?.firstElementChild;
  const pending=()=>sameForm()&&!document.querySelector('dialog[open]:not(#dialog)');
  const onlyReadPreview=sheet=>{
   if(!sheet||dlg.open||!sameForm())return false;
   const open=document.querySelectorAll('dialog[open]:not(#dialog)');
   return open.length===1&&open[0]===sheet;
  };""")
    return once(source, "return {current,pending,before:()=>", "return {current,pending,onlyReadPreview,before:()=>")


def fieldwork(source):
    read = "  try{const data=await api(id?'/api/toolbox/talks/'"
    source = once(source, read, """  const activeReadPreview=()=>{
   const entry=window.history.state?.tbPreview;
   if(!document.body?.classList.contains('wl-company-account')||id||!mounted||!entry||entry.scope!==previewScope)return null;
   const selected=root.querySelector('#tb-results [aria-current="true"]');
   if(selected?.dataset.toolboxId!==entry.id)return null;
   const sheet=root.querySelector('.tb-preview-layout > dialog.tb-talk-preview[open]');
   return ctx.onlyReadPreview(sheet)?entry:null;
  };
  const clearReadPreview=()=>{
   const next={...window.history.state};delete next.tbPreview;
   window.history.replaceState(next,'',location.href);
  };
""" + read)
    source = once(source, "   if(!own())return;\n   if(!ctx.pending()){", """   if(!own())return;
   const uninterrupted=ctx.pending();
   const preview=uninterrupted?null:activeReadPreview();
   if(!uninterrupted&&!preview){""")
    paint = "   toolboxNotice('');if(loading||!mounted||sig!==lastResponse){"
    source = once(source, paint, """   if(preview){
    if(sig===lastResponse&&!root.querySelector('.tb-stale'))return;
    if(!data.talks.some(talk=>talk.id===preview.id))clearReadPreview();
   }
""" + paint)
    interrupted = "   if(!ctx.pending()){\n    if(!toolboxReadNotice("
    return once(source, interrupted, """   if(denied&&activeReadPreview()){
    clearReadPreview();toolboxNotice(message(e),true);return;
   }
""" + interrupted)


def transforms():
    return {
        "app/static/toolbox_ui.js": toolbox_context,
        "app/static/fieldwork.js": fieldwork,
    }


if __name__ == "__main__":
    runpy.run_path(str(BASE / "apply_editor_exit.py"))["apply"](
        Path(sys.argv[1]), parent=PARENT, overlays=(Path(__file__).name,),
        previous_cache=PREVIOUS_CACHE, cache=CACHE, suffix="company-toolbox-read",
        scope="Keep the mobile company Toolbox read preview in sync with its authorized list.")
