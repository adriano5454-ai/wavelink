// A lost comparison row may have fallen outside the current person's scope.
function restoreComparisonFocus(origin, link, landmark) {
 if (!origin) return;
 if (link?.isConnected) {
  link.focus();
 } else if (landmark?.isConnected) {
  landmark.tabIndex = -1;
  landmark.focus();
 }
}
