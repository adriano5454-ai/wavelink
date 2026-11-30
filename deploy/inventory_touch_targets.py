"""Give native Inventory checkbox and Open controls independent mobile tap areas."""

CHECKBOX = '''<td><input type="checkbox" data-inv-select="${esc(x.id)}" ${inventorySelected.has(x.id)?'checked':''} aria-label="${esc(txt('Selecionar','Select')+' '+x.name)}"></td>'''
CARD_CELL = "#app .inv-browser .iw-table .fw-table td:first-child { position: absolute; inset: .3rem .3rem auto auto; padding: .4rem; }"


def once(source, old, new):
    if source.count(old) != 1:
        raise ValueError("Unexpected inventory row structure")
    return source.replace(old, new)


def markup(source):
    labelled = CHECKBOX.replace('<td><input', '<td><label class="inv-select-target"><input')
    return once(source, CHECKBOX, labelled.replace('></td>', '></label></td>'))


def styles(source):
    desktop = '#app .inv-browser .inv-select-target { display: contents; }'
    marker = '@media (min-width: 1050px) {'
    source = once(source, marker, desktop + '\n\n' + marker)
    # The shared table skin controls cell padding. Reserve the space inside the record itself.
    mobile = '''
  #app .inv-browser #inv-rows .inv-select-target {
    position: absolute; inset: 0 0 auto auto;
    display: grid; place-items: center; width: 44px; height: 44px;
    margin: 0; padding: 0; cursor: pointer;
  }
  #app .inv-browser #inv-rows .inv-select-target input { margin: 0; }
  #app .inv-browser #inv-rows .inv-select-target:has(input:focus-visible) {
    outline: 2px solid var(--inv-accent); outline-offset: 1px; border-radius: .35rem;
  }
  #app .inv-browser #inv-rows .inv-record { padding-inline-end: 48px; }
  #app .inv-browser #inv-rows [data-inv-item] {
    min-height: 44px; max-width: 100%; white-space: normal; overflow-wrap: anywhere;
  }'''
    return once(source, CARD_CELL, CARD_CELL + mobile)


def transforms():
    return {'app/static/fieldwork.js': markup, 'app/static/inventory_navigation.css': styles}
