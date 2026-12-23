/* DRAFT ONLY: lets Saeed try the three colour themes of the Eigen Lab design.
   Delete this file, its loader at the end of site.js and the two unused
   [data-palette] blocks in style.css once a theme is chosen. */
(function () {
  'use strict';
  var root = document.documentElement;
  var PALETTES = [['charcoal', 'Charcoal', 'dark', 'heat'], ['stone', 'Stone', 'light', 'heat'], ['copper', 'Copper', 'light', 'copper']];
  var LOGO = '<svg class="lab-logo" viewBox="0 0 64 64" aria-hidden="true"><defs><linearGradient id="lab-lg" x1="0" y1="1" x2="1" y2="0">' +
    '<stop offset="0" stop-color="var(--lg1)"/><stop offset=".5" stop-color="var(--lg2)"/><stop offset="1" stop-color="var(--lg3)"/></linearGradient></defs>' +
    '<path d="M11.1 52.9 L13.9 52.7 L16.8 52.3 L19.6 51.8 L22.4 51.2 L25.1 50.2 L27.5 48.6 L29.4 46.4 L30.4 43.8 L30.8 40.9 L30.6 38.1 L30.1 35.2 L29.3 32.5 L28.3 29.8 L27.1 27.2 L25.7 24.7 L24.1 22.3 L22.4 20.0 L20.5 17.8 L18.4 15.8 L16.3 13.9 L14.0 12.1 L11.6 10.5 L11.0 8.0 L13.4 9.6 L15.7 11.3 L18.0 13.1 L20.1 15.0 L22.2 17.0 L24.1 19.2 L26.0 21.3 L27.7 23.6 L29.4 25.9 L31.0 28.3 L32.5 30.8 L34.0 33.3 L35.3 35.8 L36.7 38.3 L38.0 40.9 L39.4 43.4 L40.9 45.8 L42.8 48.0 L44.9 49.9 L47.5 51.3 L50.2 52.3 L52.9 52.9" fill="none" stroke="url(#lab-lg)" stroke-width="6.5" stroke-linecap="round" stroke-linejoin="round"/></svg>';

  function apply(key) {
    var p = PALETTES.filter(function (x) { return x[0] === key; })[0] || PALETTES[0];
    root.setAttribute('data-palette', p[0]);
    root.setAttribute('data-theme', p[2]);
    try { localStorage.setItem('draft-palette', p[0]); localStorage.setItem('theme', p[2]); } catch (e) {}
    document.querySelectorAll('img[data-set]').forEach(function (img) {
      var src = 'home/' + img.getAttribute('data-set') + '-' + p[3] + '.webp';
      if (img.getAttribute('src') !== src) img.setAttribute('src', src);
    });
    document.querySelectorAll('.draft-bar button').forEach(function (b) {
      b.setAttribute('aria-pressed', b.getAttribute('data-p') === p[0] ? 'true' : 'false');
    });
  }

  var saved = null;
  try { saved = localStorage.getItem('draft-palette'); } catch (e) {}

  function start() {
    document.querySelectorAll('.nav-brand').forEach(function (a) { a.innerHTML = LOGO + '<span>Eigen Lab</span>'; });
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
