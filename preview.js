/* DRAFT ONLY: lets Saeed try the three colour themes of the Eigen Lab design.
   Delete this file, its loader at the end of site.js and the two unused
   [data-palette] blocks in style.css once a theme is chosen. */
(function () {
  'use strict';
  var root = document.documentElement;
  var PALETTES = [['charcoal', 'Charcoal', 'dark', 'heat'], ['stone', 'Stone', 'light', 'heat'], ['copper', 'Copper', 'light', 'copper']];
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
    var bar = document.createElement('div');
    bar.className = 'draft-bar'; bar.setAttribute('role', 'group'); bar.setAttribute('aria-label', 'Draft colour theme');
    bar.innerHTML = '<span>Draft colours</span>' + PALETTES.map(function (p) {
      return '<button type="button" data-p="' + p[0] + '">' + p[1] + '</button>';
    }).join('');
    bar.addEventListener('click', function (e) { var b = e.target.closest('button'); if (b) apply(b.getAttribute('data-p')); });
    document.body.appendChild(bar);
    apply(saved || 'charcoal');
  }
  root.setAttribute('data-palette', saved || 'charcoal');
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();
})();
