"""Restore the activating link after browser Back returns to a Fleet comparison."""
from pathlib import Path


def chart(source):
    origin_script = Path(__file__).with_suffix(".js").read_text(encoding="utf-8")
    replacements = [
        ("function renderFleetConsumptionComparison(card,result,make){",
         origin_script + "\nfunction renderFleetConsumptionComparison(card,result,make){\n"
         " const returningRow=takeComparisonOrigin();\n let returningLink;"),
        ("link.addEventListener('click',()=>{readingRangeConsumption=true;});",
         "link.addEventListener('click',event=>{markComparisonOrigin(event,site.id,kind);readingRangeConsumption=true;});\n"
         "   if(returningRow?.site===site.id && returningRow.kind===kind)returningLink=link;"),
        ("  grid.append(tile);\n }\n}\n\nasync function showTankSection(",
         "  grid.append(tile);\n }\n if(returningLink?.isConnected)returningLink.focus();\n}\n\nasync function showTankSection("),
    ]
    for old, new in replacements:
        if source.count(old) != 1:
            raise ValueError("Unexpected Fleet comparison integration point")
        source = source.replace(old, new)
    return source


def transforms():
    return {"app/static/fleet.js": chart}
