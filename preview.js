/* Colour themes: a four-colour switch in the header (Charcoal, Stone, Copper, Blue).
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
    try { localStorage.setItem('draft-palette', p[0]); localStorage.setItem('theme', p[2]); } catch (e) {}
    document.querySelectorAll('.draft-bar button').forEach(function (b) {
      b.setAttribute('aria-pressed', b.getAttribute('data-p') === p[0] ? 'true' : 'false');
    });
  }

  var saved = null;
  try { saved = localStorage.getItem('draft-palette'); } catch (e) {}

  function start() {
    document.querySelectorAll('.theme-toggle').forEach(function (b) { b.hidden = true; b.style.display = 'none'; });
    var SW = { charcoal: ['#17191d', '#f58a4b'], stone: ['#edebe6', '#55298a'], copper: ['#f5f4f2', '#84391a'], blue: ['#ffffff', '#1f5fd0'] };
    var bar = document.createElement('div');
    bar.className = 'palette-switch draft-bar'; bar.setAttribute('role', 'group'); bar.setAttribute('aria-label', 'Colour theme');
    bar.innerHTML = PALETTES.map(function (p) {
      return '<button type="button" data-p="' + p[0] + '" title="' + p[1] + '" aria-label="' + p[1] + ' colours" style="--sw-a:' + SW[p[0]][0] + ';--sw-b:' + SW[p[0]][1] + '"></button>';
    }).join('');
    bar.addEventListener('click', function (e) { var b = e.target.closest('button'); if (b) apply(b.getAttribute('data-p')); });
    var slot = document.querySelector('.nav-actions');
    if (slot) slot.insertBefore(bar, slot.firstChild); else document.body.appendChild(bar);
    apply(saved || 'charcoal');
  }
  root.setAttribute('data-palette', saved || 'charcoal');
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();
})();
