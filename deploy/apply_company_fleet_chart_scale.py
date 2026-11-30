"""Keep sub-unit tick labels legible on private Fleet consumption charts."""


def chart_scale(source):
    scale = "  const limit=Math.ceil((max||1)/step)*step, left=49,right=335,baseline=100,height=79;"
    label = "numberFmt.format(limit*t)"
    if source.count(scale) != 1 or source.count(label) != 1:
        raise ValueError("Unexpected Fleet consumption chart scale")
    # Balances allow thousandths. The halfway tick of 0.001 needs four places.
    axis = ("\n  const axisFmt = limit < 1\n"
            "    ? new Intl.NumberFormat(document.documentElement.lang, {maximumFractionDigits:4})\n"
            "    : numberFmt;")
    return source.replace(scale, scale + axis, 1).replace(label, "axisFmt.format(limit*t)", 1)


def transforms():
    return {"app/static/fleet.js": chart_scale}
