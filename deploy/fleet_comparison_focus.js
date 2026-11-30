// Remember the exact comparison row on its own history entry.
let returningComparisonRow = null;
window.addEventListener('popstate', event => {
 const row = event.state?.fleetComparisonRow;
 returningComparisonRow = location.hash === '#waterfuel' && row ? row : null;
});

function markComparisonOrigin(event, site, kind) {
 if (event.defaultPrevented || event.button !== 0 || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
 history.replaceState({...history.state, fleetComparisonRow: {site, kind}}, '');
}

function takeComparisonOrigin() {
 const row = returningComparisonRow;
 returningComparisonRow = null;
 return location.hash === '#waterfuel' ? row : null;
}
