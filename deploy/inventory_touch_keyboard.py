"""Enable the native checkbox touch-to-keyboard handoff only on inventory data rows."""
from pathlib import Path

def once(text, anchor, replacement):
    if text.count(anchor) != 1:
        raise ValueError("Unexpected Inventory keyboard binding")
    return text.replace(anchor, replacement)

def selection_script(text):
    bind = " function bind(host,selector,opts={}){"
    source = Path(__file__).with_suffix(".js").read_text(encoding="utf8")
    text = once(text, bind, source + "\n" + bind)
    setup = "  if(!host.hasAttribute('tabindex'))host.tabIndex=0;paint();"
    return once(text, setup, "  if(opts.inventoryTouchKeyboard)bindInventoryTouchKeyboard(host,selector,signal,opts.inventoryTouchKeyboard);\n" + setup)

def inventory_script(text):
    anchor = "'[data-inv-select]',{anchor:selectionAnchor"
    return once(text, anchor, "'[data-inv-select]',{inventoryTouchKeyboard:()=>mounted===root.firstElementChild&&viewBox===viewKey&&ownerKey===AJInventoryWorkspace.key()&&permission('inventory.view'),anchor:selectionAnchor")

def transforms():
    return {'app/static/row_selection.js':selection_script, 'app/static/fieldwork.js':inventory_script}
