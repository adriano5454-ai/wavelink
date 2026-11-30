"""Keep keyboard position on return if a vessel left the permitted comparison."""
from pathlib import Path


def chart(source):
    code = Path(__file__).with_suffix(".js").read_text(encoding="utf-8")
    empty_message = "fmT('Nenhuma embarcação disponível.','No vessels available.')"
    # The integration points are emitted by the pinned Fleet comparison and focus stages.
    changes = [
        ("function renderFleetConsumptionComparison(card,result,make){",
         code + "\nfunction renderFleetConsumptionComparison(card,result,make){"),
        (" if(returningLink?.isConnected)returningLink.focus();",
         " restoreComparisonFocus(returningRow,returningLink,title);"),
        ("if(!result.sites.length){card.append(make('p'," + empty_message + "));return;}",
         "if(!result.sites.length){\n"
         "   const empty=make('p'," + empty_message + ");empty.id='fleet-comparison-empty';\n"
         "   card.append(readingRangeControls(make,result.range),empty);\n"
         "   restoreComparisonFocus(takeComparisonOrigin(),null,empty);return;\n  }"),
    ]
    for old, new in changes:
        if source.count(old) != 1:
            raise ValueError("Unexpected Fleet comparison integration point")
        source = source.replace(old, new)
    return source


def transforms():
    return {"app/static/fleet.js": chart}
