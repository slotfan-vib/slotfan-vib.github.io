/* Color themes: a "Colors" menu in the header (Charcoal, Stone, Copper, Blue).
   The choice is kept in localStorage; the inline script in each page's <head>
   applies it before first paint. Loaded from the end of site.js. */
(function () {
  'use strict';
  var root = document.documentElement;
  var PALETTES = [['charcoal', 'Charcoal', 'dark', 'heat'], ['stone', 'Stone', 'light', 'heat'], ['copper', 'Copper', 'light', 'copper'], ['blue', 'Blue', 'light', 'heat']];
  function apply(key) {
    var p = PALETTES.filter(function (x) { return x[0] === key; })[0] || PALETTES[0];
    root.setAttribute('data-palette', p[0]);
    root.setAttribute('data-theme', p[2]);
    try { localStorage.setItem('palette', p[0]); localStorage.setItem('theme', p[2]); } catch (e) {}
    document.querySelectorAll('.color-panel button').forEach(function (b) {
      b.setAttribute('aria-pressed', b.getAttribute('data-p') === p[0] ? 'true' : 'false');
    });
  }

  var saved = null;
  try { saved = localStorage.getItem('palette'); } catch (e) {}

  function start() {
    document.querySelectorAll('.theme-toggle').forEach(function (b) { b.hidden = true; b.style.display = 'none'; });
    /* Preview of each theme: background, accent, text. */
    var SW = { charcoal: ['#17191d', '#f58a4b', '#9a9ea6'], stone: ['#edebe6', '#55298a', '#5d5f66'], copper: ['#f5f4f2', '#84391a', '#60646b'], blue: ['#fbfbfc', '#14417a', '#5f6873'] };
    var menu = document.createElement('div');
    menu.className = 'color-menu';
    menu.innerHTML = '<button class="color-btn" type="button" aria-expanded="false" aria-controls="color-panel">' +
      '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3a9 9 0 1 0 0 18c1.2 0 1.8-.8 1.8-1.7 0-1.3-1-1.5-1-2.6 0-.9.7-1.5 1.7-1.5h2.3A4.2 4.2 0 0 0 21 11c0-4.5-4-8-9-8Z"/><circle cx="7.6" cy="12" r="1.5"/><circle cx="10" cy="7.8" r="1.5"/><circle cx="14.8" cy="7.8" r="1.5"/></svg><span>Colors</span></button>' +
      '<div class="color-panel" id="color-panel" role="group" aria-label="Site colors" hidden><p>Choose how the site looks</p>' +
      PALETTES.map(function (p) {
        var c = SW[p[0]];
        return '<button type="button" data-p="' + p[0] + '"><span class="sw" aria-hidden="true" style="--sw-a:' + c[0] + ';--sw-b:' + c[1] + ';--sw-c:' + c[2] + '"></span>' + p[1] +
          '<svg class="ok" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg></button>';
      }).join('') + '</div>';
    var btn = menu.querySelector('.color-btn'), panel = menu.querySelector('.color-panel');
    function open(on) { panel.hidden = !on; btn.setAttribute('aria-expanded', on ? 'true' : 'false'); }
    btn.addEventListener('click', function () { open(panel.hidden); });
    /* The menu stays open after a choice, so visitors can compare the themes. */
    panel.addEventListener('click', function (e) { var b = e.target.closest('button'); if (b) apply(b.getAttribute('data-p')); });
    document.addEventListener('click', function (e) { if (!menu.contains(e.target)) open(false); });
    menu.addEventListener('focusout', function (e) { if (e.relatedTarget && !menu.contains(e.relatedTarget)) open(false); });
    document.addEventListener('keydown', function (e) { if (e.key === 'Escape' && !panel.hidden) { open(false); btn.focus(); } });
    var slot = document.querySelector('.nav-actions');
    if (slot) slot.insertBefore(menu, slot.firstChild);
    apply(saved || 'charcoal');
  }
  root.setAttribute('data-palette', saved || 'charcoal');
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();
})();
