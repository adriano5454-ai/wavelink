"""Expose the existing fictional simulation as a standard public Demo HR section."""
from pathlib import Path
import runpy
import sys


BASE = Path(__file__).resolve().parent
PARENT = "ad6fe027131b68f95125cac606e94a0db29499d43449ba5d54ce99139b5c423c"


def once(source, before, after):
    if source.count(before) != 1:
        raise ValueError("Unexpected public HR section anchor: " + before[:80])
    return source.replace(before, after, 1)


def hr_tab(source):
    previous = (BASE / "demo_hr_tester_entry.js").read_text(encoding="utf-8").rstrip()
    helper = (BASE / "demo_work_rest_hr_tab.js").read_text(encoding="utf-8").rstrip()
    source = once(source, previous, helper)
    source = once(source, "+workRestTesterLink()+button('hr-refresh'", "+button('hr-refresh'")
    # Reuse both standard tab presentations and their selection/focus behavior.
    source = once(source, "['org',orgText('Organograma','Organization chart'),true]",
                  "['work-rest',workRestLabel(),Boolean(workRestDestination())],['org',orgText('Organograma','Organization chart'),true]")
    tab_list = "['dashboard','calendar','org','people','reports','reviews'].includes(t[0])"
    if source.count(tab_list) != 2:
        raise ValueError("Expected one primary and one secondary HR tab list")
    source = source.replace(tab_list, "['dashboard','calendar','work-rest','org','people','reports','reviews'].includes(t[0])")
    for value in ("b.dataset.hrTab", "e.target.value"):
        source = once(source, "if(employeeSectionRoute(" + value + "))return;",
                      "if(selectWorkRestSection(" + value + ")||employeeSectionRoute(" + value + "))return;")
    source = once(source, "function handles(hash=location.hash){return ", "function handles(hash=location.hash){return (hash===workRestHash&&Boolean(workRestDestination()))||")
    source = once(source, "const hash=location.hash,recordRoute=hash.match(employeeRecords);",
                  "const hash=location.hash,recordRoute=hash.match(employeeRecords);\n  if(syncWorkRestSection(hash,force))return;")
    source = once(source, "if(next!==owner){dismissEmployeeSheet(false);",
                  "if(next!==owner){workRestOrigin=null;workRestFocus=false;dismissEmployeeSheet(false);")
    # A direct visit needs HR's regular read-only navigation context, but the
    # fictional pane does not query the employee board or populate vessel filters.
    source = once(source, "if(!await readWorkspace(c,queryFilters,hash,id)||!c.pending())return;",
                  "if((hash!==workRestHash&&!await readWorkspace(c,queryFilters,hash,id))||!c.pending())return;")
    source = once(source, "E(view==='org'?orgText", "E(view==='work-rest'?workRestLabel():view==='org'?orgText")
    source = once(source, "if(!['people','documents'].includes(view)){", "if(!['people','documents','work-rest'].includes(view)){")
    source = once(source, ".hidden=['org','people','reviews'].includes(view);", ".hidden=['org','people','reviews','work-rest'].includes(view);")
    source = once(source, ".hidden=['dashboard','calendar','org','people','reports'].includes(view);",
                  ".hidden=['dashboard','calendar','work-rest','org','people','reports'].includes(view);")
    source = once(source, "if(current()&&!form&&view==='org'){renderOrg();return;}",
                  "if(current()&&!form&&view==='work-rest'){renderWorkRestPanel();return;}\n  if(current()&&!form&&view==='org'){renderOrg();return;}")
    return once(source, "renderRecords();recordContext();restoreEmployee();renderReceipt();H.nav();",
                "renderRecords();recordContext();restoreEmployee();renderReceipt();H.nav();focusWorkRestSection();")


def transforms():
    return {"app/static/hr_workspace.js": hr_tab}


if __name__ == "__main__":
    runpy.run_path(str(BASE / "apply_editor_exit.py"))["apply"](
        Path(sys.argv[1]), parent=PARENT, overlays=(Path(__file__).name,),
        previous_cache="ui162-demo-hr-work-rest-tester", cache="ui162-demo-work-rest-hr-tab",
        suffix="demo-work-rest-hr-tab",
        scope="Show the visit-isolated fictional Work & Rest simulation in public Demo HR.")
