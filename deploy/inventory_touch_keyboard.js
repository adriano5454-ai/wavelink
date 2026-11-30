function bindInventoryTouchKeyboard(host, selector, signal, current) {
  let contact = null;
  let activated = null;
  let held = null;
  const listen = (type, handler) => host.addEventListener(type, handler, {signal});
  const modified = e => e.altKey || e.ctrlKey || e.metaKey || e.shiftKey || e.isComposing;
  const targetInput = node => node.matches(selector) ? node : node.closest('.inv-select-target')?.control;
  function cancel() {
    contact = null;
    activated = null;
    if (held) {
      held.cancelled = true;
      held.lifecycle.abort();
      held.observer.disconnect();
    }
  }
  function finish() {
    if (!held) return;
    held.lifecycle.abort();
    held.observer.disconnect();
    held.keys.abort();
    held = null;
  }

  listen('pointerdown', e => {
    cancel();
    const input = targetInput(e.target);
    if (e.isTrusted && e.isPrimary && e.pointerType === 'touch' && !modified(e) &&
        input?.matches(selector) && !input.disabled) {
      contact = {input, pointerId:e.pointerId, released:false};
    }
  });
  listen('pointerup', e => {
    if (contact?.pointerId === e.pointerId) contact.released = e.isTrusted && targetInput(e.target) === contact.input;
  });
  listen('pointercancel', cancel);
  listen('change', e => {
    const touch = contact;
    cancel();
    if (e.isTrusted && touch?.released && e.target === touch.input) {
      activated = {input:e.target, checked:e.target.checked, route:location.hash};
    }
  });
  listen('focusout', e => {
    if (e.target === activated?.input || e.target === held?.input) cancel();
  });
  listen('keydown', e => {
    const touch = activated;
    activated = null;
    const input = e.target;
    if (held || !touch || e.key !== ' ' || !e.isTrusted || !e.cancelable || e.defaultPrevented ||
        modified(e) || e.repeat || input !== touch.input || input !== document.activeElement || input.disabled ||
        input.checked !== touch.checked || location.hash !== touch.route || !current()) return;
    // Chromium can release the touch press between Space down and up, dropping its keyboard click.
    if (!input.matches(':active') && !input.closest('.inv-select-target')?.matches(':active')) return;
    e.preventDefault();
    const lifecycle = new AbortController(), keys = new AbortController();
    const observer = new MutationObserver(() => {
      if (!input.isConnected || !host.contains(input)) cancel();
    });
    observer.observe(document.documentElement, {subtree:true, childList:true});
    held = {...touch, lifecycle, keys, observer, cancelled:false};
    for (const type of ['blur','hashchange','popstate','pagehide']) {
      window.addEventListener(type, cancel, {signal:lifecycle.signal});
    }
    document.addEventListener('pointerdown', cancel, {capture:true, signal:lifecycle.signal});
    document.addEventListener('visibilitychange', () => { if (document.hidden) cancel(); }, {signal:lifecycle.signal});

    // Even after cancellation, consume this gesture's own release. A fresh keydown starts a new gesture.
    // These transient key listeners belong to this inventory table and can outlive its normal data rebind.
    host.addEventListener('keydown', next => {
      if (!next.isTrusted) return;
      if (next.key === ' ' && !next.repeat) finish();
      else if (next.key === ' ' && next.repeat) next.preventDefault();
      else cancel();
    }, {capture:true, signal:keys.signal});
    host.addEventListener('keyup', up => {
      if (up.key !== ' ' || !up.isTrusted) return;
      const gesture = held;
      finish();
      if (!up.cancelable || up.defaultPrevented) return;
      up.preventDefault();
      if (!gesture.cancelled && !modified(up) && up.target === input && input.isConnected &&
          host.contains(input) && input === document.activeElement && document.hasFocus() && !document.hidden &&
          !input.disabled && input.checked === gesture.checked && location.hash === gesture.route &&
          current() && !document.querySelector('dialog[open]')) input.click();
    }, {signal:keys.signal});
  });
  signal.addEventListener('abort', cancel, {once:true});
}
