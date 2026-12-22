/* Schematic figures of the home page ("Who We Are"): one drawing per research
   theme of the physical system itself, never a result plot.

   The 3D parts are small models (a swept section, a cylinder, a lattice)
   projected to the page and shaded from one light, so the six figures share
   one camera, light, set of line weights and palette. Colours are CSS classes
   (".theme-fig" in style.css) and follow the light and dark themes.

   In the browser the figures move while they are on screen and can be turned
   by dragging. The same code, run with Node, writes the still versions into
   index.html (shown before the script loads, without JavaScript and when the
   visitor asks for reduced motion):

     node figures.js           rewrites the figures in index.html
     node figures.js --check   fails if index.html is out of date            */
(function () {
  'use strict';
  var W = 480, TONES = 24, KTONES = 48, PI = Math.PI;

  /* ---------------------------------------------------------------- vectors */
  function add(a, b) { return [a[0] + b[0], a[1] + b[1], a[2] + b[2]]; }
  function sub(a, b) { return [a[0] - b[0], a[1] - b[1], a[2] - b[2]]; }
  function mul(a, k) { return [a[0] * k, a[1] * k, a[2] * k]; }
  function dot(a, b) { return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]; }
  function cross(a, b) { return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]; }
  function unit(a) { var n = Math.sqrt(dot(a, a)) || 1; return [a[0] / n, a[1] / n, a[2] / n]; }
  function rad(d) { return d * PI / 180; }
  function range(n) { var r = []; for (var i = 0; i < n; i++) r.push(i); return r; }
  function f(x) { var s = x.toFixed(1); return s.slice(-2) === '.0' ? s.slice(0, -2) : s; }
  function P(pts, close) {
    return 'M' + pts.map(function (p) { return f(p[0]) + ' ' + f(p[1]); }).join('L') + (close ? 'Z' : '');
  }

  /* ----------------------------------------------------------------- camera */
  /* Orthographic. World z is up; the viewer looks along +y after a turn of
     `az` about z, from `el` above the horizon. */
  var LIGHT = unit([-0.5, 0.72, 0.48]); // right, up, toward the viewer
  function Cam(az, el, scale, ox, oy) {
    this.ca = Math.cos(rad(az)); this.sa = Math.sin(rad(az));
    this.ce = Math.cos(rad(el)); this.se = Math.sin(rad(el));
    this.scale = scale; this.ox = ox; this.oy = oy;
  }
  Cam.prototype.view = function (p) { // right, up, away
    var x = p[0] * this.ca - p[1] * this.sa, y = p[0] * this.sa + p[1] * this.ca;
    return [x, p[2] * this.ce + y * this.se, y * this.ce - p[2] * this.se];
  };
  Cam.prototype.pt = function (p) {
    var v = this.view(p);
    return [this.ox + this.scale * v[0], this.oy - this.scale * v[1]];
  };
  Cam.prototype.away = function (p) { return this.view(p)[2]; };
  Cam.prototype.facing = function (n) { return this.view(n)[2] < -1e-9; };
  Cam.prototype.tone = function (n, lo, hi) {
    var v = this.view(unit(n));
    var lam = Math.max(0, v[0] * LIGHT[0] + v[1] * LIGHT[1] - v[2] * LIGHT[2]);
    lo = lo === undefined ? 0 : lo; hi = hi === undefined ? 1 : hi;
    return lo + (hi - lo) * lam;
  };
  /* The camera of a figure: its own angles plus what the visitor has turned. */
  function cam(o, az, el, scale, ox, oy) {
    return new Cam(Math.max(-62, Math.min(-6, az + o.daz)), Math.max(6, Math.min(52, el + o.del)), scale, ox, oy);
  }

  function cls(fam, t) {
    var n = fam === 'k' ? KTONES : TONES;
    return fam + Math.max(0, Math.min(n - 1, Math.round(t * (n - 1))));
  }
  function path(c, d, style) { return '<path class="' + c + '"' + (style ? ' style="' + style + '"' : '') + ' d="' + d + '"/>'; }
  function poly(c, cm, pts, close) { return path(c, P(pts.map(function (p) { return cm.pt(p); }), close)); }
  function meanAway(cm, pts) { var s = 0; pts.forEach(function (p) { s += cm.away(p); }); return s / pts.length; }

  /* A solid swept along its length: `rings` are closed sections with the same
     number of points. Faces are painted far to near; creased edges and section
     lines are drawn with the faces that own them, so hidden lines stay hidden. */
  function sweep(cm, rings, fam, opt) {
    opt = opt || {};
    var m = rings[0].length, items = [], lines = opt.lines || [];
    for (var i = 0; i < rings.length - 1; i++) {
      var a = rings[i], b = rings[i + 1];
      for (var j = 0; j < m; j++) {
        var k = (j + 1) % m, q = [a[j], a[k], b[k], b[j]];
        var n = cross(sub(q[1], q[0]), sub(q[3], q[0]));
        if (!cm.facing(n)) continue;
        var s = poly(cls(fam, cm.tone(n, opt.lo, opt.hi)) + ' s', cm, q, true);
        s += path('e', P([cm.pt(a[j]), cm.pt(b[j])]) + P([cm.pt(a[k]), cm.pt(b[k])]));
        if (lines.indexOf(i) >= 0) s += path('e2', P([cm.pt(a[j]), cm.pt(a[k])]));
        items.push([meanAway(cm, q), s]);
      }
    }
    [[rings[rings.length - 1], 1], [rings[0], -1]].forEach(function (end) {
      var ring = end[0], c = [0, 0, 0];
      ring.forEach(function (p) { c = add(c, p); });
      c = mul(c, 1 / m);
      var n = mul(cross(sub(ring[0], c), sub(ring[1], c)), end[1]);
      if (cm.facing(n)) items.push([meanAway(cm, ring) - 1e-3, poly(cls(fam, cm.tone(n)) + ' e-on', cm, ring, true)]);
    });
    items.sort(function (x, y) { return y[0] - x[0]; });
    return items.map(function (it) { return it[1]; }).join('');
  }

  /* A vertical cylinder with its outline. */
  function cylinder(cm, cx, cy, z0, z1, r, fam, n) {
    n = n || 64;
    var out = '', vis = [], i;
    function at(a, z) { return [cx + r * Math.cos(a), cy + r * Math.sin(a), z]; }
    for (i = 0; i < n; i++) {
      var a0 = 2 * PI * i / n, a1 = 2 * PI * (i + 1) / n, am = (a0 + a1) / 2, nrm = [Math.cos(am), Math.sin(am), 0];
      if (!cm.facing(nrm)) continue;
      out += poly(cls(fam, cm.tone(nrm)) + ' s', cm, [at(a0, z0), at(a1, z0), at(a1, z1), at(a0, z1)], true);
      vis.push(i);
    }
    var start = vis.filter(function (v) { return vis.indexOf((v - 1 + n) % n) < 0; })[0];
    var ang = range(vis.length + 1).map(function (k) { return 2 * PI * (start + k) / n; });
    var rim0 = ang.map(function (a) { return cm.pt(at(a, z0)); }), rim1 = ang.map(function (a) { return cm.pt(at(a, z1)); });
    out += poly(cls(fam, cm.tone([0, 0, 1])) + ' e-on', cm, range(n).map(function (k) { return at(2 * PI * k / n, z1); }), true);
    return out + path('e', P([rim1[0]].concat(rim0, [rim1[rim1.length - 1]])));
  }

  /* An axis-aligned block: the faces that look at the viewer, outlined. */
  function box(cm, x0, x1, y0, y1, z0, z1, fam, lo, hi) {
    var c = [];
    [x0, x1].forEach(function (x) { [y0, y1].forEach(function (y) { [z0, z1].forEach(function (z) { c.push([x, y, z]); }); }); });
    var quads = [[[-1, 0, 0], [0, 1, 3, 2]], [[1, 0, 0], [4, 6, 7, 5]], [[0, -1, 0], [0, 4, 5, 1]],
                 [[0, 1, 0], [2, 3, 7, 6]], [[0, 0, -1], [0, 2, 6, 4]], [[0, 0, 1], [1, 5, 7, 3]]];
    return quads.map(function (q) {
      if (!cm.facing(q[0])) return '';
      return poly(cls(fam, cm.tone(q[0], lo, hi)) + ' e-on', cm, q[1].map(function (i) { return c[i]; }), true);
    }).join('');
  }

  /* Diagonal hatching over a flat quad: the sign of a fixed support. */
  function hatch(cm, q, n) {
    var d = '';
    function at(u, v) { return add(add(q[0], mul(sub(q[1], q[0]), u)), mul(sub(q[3], q[0]), v)); }
    for (var i = 1; i < 2 * n; i++) {
      var p = i <= n ? at(i / n, 0) : at(1, i / n - 1), r = i <= n ? at(0, i / n) : at(i / n - 1, 1);
      d += P([cm.pt(p), cm.pt(r)]);
    }
    return path('e2', d);
  }

  /* ------------------------------------------------------------- 2D symbols */
  function head(p, q, size, c) {
    var dx = q[0] - p[0], dy = q[1] - p[1], n = Math.hypot(dx, dy) || 1, ux = dx / n, uy = dy / n;
    var b = [q[0] - ux * size, q[1] - uy * size], w = size * 0.42;
    return path(c || 'af', P([q, [b[0] - uy * w, b[1] + ux * w], [b[0] + uy * w, b[1] - ux * w]], true));
  }
  function arrow(p, q, size, style) {
    size = size || 8;
    var dx = q[0] - p[0], dy = q[1] - p[1], n = Math.hypot(dx, dy) || 1;
    var body = path('a', P([p, [q[0] - dx / n * size * 0.8, q[1] - dy / n * size * 0.8]])) + head(p, q, size);
    return style ? '<g style="' + style + '">' + body + '</g>' : body;
  }
  function arrowAlong(pts, size, style) {
    var body = path('a', P(pts.slice(0, -1))) + head(pts[pts.length - 3], pts[pts.length - 1], size);
    return style ? '<g style="' + style + '">' + body + '</g>' : body;
  }
  function spring(p, q, coils, amp, lead) {
    var dx = q[0] - p[0], dy = q[1] - p[1], n = Math.hypot(dx, dy), ux = dx / n, uy = dy / n;
    var pts = [p, [p[0] + ux * lead, p[1] + uy * lead]], body = n - 2 * lead;
    for (var i = 0; i < coils * 2; i++) {
      var s = lead + body * (i + 0.5) / (coils * 2), sg = i % 2 ? -1 : 1;
      pts.push([p[0] + ux * s - uy * amp * sg, p[1] + uy * s + ux * amp * sg]);
    }
    pts.push([q[0] - ux * lead, q[1] - uy * lead], q);
    return path('e', P(pts));
  }
  function damper(p, q, w, cup) {
    var dx = q[0] - p[0], dy = q[1] - p[1], n = Math.hypot(dx, dy), ux = dx / n, uy = dy / n;
    function at(s, o) { return [p[0] + ux * s - uy * o, p[1] + uy * s + ux * o]; }
    var m1 = n - 8, m0 = m1 - cup, rod = Math.max(m0 + 3, Math.min(m1 - 3, 36));
    return path('e', P([p, at(rod, 0)]) + P([at(rod, -w + 2), at(rod, w - 2)]) +
      P([at(m0, -w), at(m1, -w), at(m1, w), at(m0, w)]) + P([at(m1, 0), q]));
  }
  function text(x, y, s, c, anchor) {
    return '<text x="' + f(x) + '" y="' + f(y) + '" text-anchor="' + (anchor || 'middle') + '" class="' + (c || 't') + '">' + s + '</text>';
  }
  function shadow(cx, cy, rx, ry) {
    return '<ellipse class="shadow" cx="' + cx + '" cy="' + cy + '" rx="' + rx + '" ry="' + ry + '"/>';
  }

  /* Sections of a flat strip along x whose mid-surface is z = zc(x) + tw(x) y. */
  function stripRings(xs, zc, hw, th, tw) {
    return xs.map(function (x) {
      var z = zc(x), t = tw ? tw(x) * hw : 0;
      return [[x, -hw, z - t - th / 2], [x, hw, z + t - th / 2], [x, hw, z + t + th / 2], [x, -hw, z - t + th / 2]];
    });
  }

  /* ================================================= 1. nonlinear vibrations */
  function clampedPinned(xi) {
    var b = 3.926602, k = (Math.sin(b) - Math.sinh(b)) / (Math.cos(b) - Math.cosh(b));
    return (Math.sin(b * xi) - Math.sinh(b * xi) - k * (Math.cos(b * xi) - Math.cosh(b * xi))) / 1.5113;
  }
  function figNonlinear(o) {
    var cm = cam(o, -22, 22, 41, 88, 116);
    var L = 8, hw = 0.55, th = 0.2, A = 0.62, w = 2 * PI / 2.6;
    var q = Math.cos(w * o.t);
    function shape(x) { return A * clampedPinned(x / L); }
    function zc(x) { return q * shape(x); }
    var xs = range(61).map(function (i) { return L * i / 60; });
    var b = shadow(250, 280, 200, 9);
    // clamped end: a wall block, hatched on the face the beam leaves
    b += box(cm, -0.8, 0, -1.25, 1.25, -1.5, 1.5, 'n');
    b += hatch(cm, [[0, -1.25, -1.5], [0, 1.25, -1.5], [0, 1.25, 1.5], [0, -1.25, 1.5]], 8);
    // the two ends of the swing
    b += path('g', [-1, 1].map(function (sg) { return P(xs.map(function (x) { return cm.pt([x, -hw, sg * shape(x)]); })); }).join(''));
    // pinned end: a wedge on a base
    var zt = -th / 2;
    var ap0 = [L, -hw, zt], ap1 = [L, hw, zt], f0 = [L - 0.5, -hw, -1], f1 = [L + 0.5, -hw, -1], r1 = [L + 0.5, hw, -1];
    b += box(cm, L - 0.95, L + 0.95, -hw - 0.3, hw + 0.3, -1.22, -1, 'n');
    b += poly(cls('n', cm.tone([1, 0, 0.5])) + ' e-on', cm, [ap0, f1, r1, ap1], true);
    b += poly(cls('n', cm.tone([0, -1, 0])) + ' e-on', cm, [ap0, f0, f1], true);
    // a mass on a spring and a damper, hanging from the beam
    var xm = 0.56 * L, zm = -1.78 + 0.3 * Math.cos(w * o.t - 1.9);
    b += spring(cm.pt([xm - 0.4, -hw, zc(xm - 0.4) - th / 2]), cm.pt([xm - 0.4, -hw, zm]), 5, 5.5, 6);
    b += damper(cm.pt([xm + 0.4, -hw, zc(xm + 0.4) - th / 2]), cm.pt([xm + 0.4, -hw, zm]), 5.5, 26);
    b += box(cm, xm - 0.8, xm + 0.8, -hw, hw, zm - 0.85, zm, 'w', 0.15, 1);
    var mp = cm.pt([xm, -hw, zm - 0.42]);
    b += text(mp[0], mp[1] + 5, 'm', 't it');
    b += sweep(cm, stripRings(xs, zc, hw, th), 'k');
    // harmonic force
    var xf = 0.3 * L, tip = cm.pt([xf, 0, zc(xf) + th / 2]), top = cm.pt([xf, 0, A * shape(xf) + 1.45]);
    b += arrow(top, tip, 9);
    b += text(top[0] + 9, top[1] + 12, '<tspan class="it">F</tspan> cos <tspan class="it">Ωt</tspan>', 't', 'start');
    return b;
  }

  /* ====================================================== 2. rotating blade */
  /* Sections of a pre-twisted blade that points along `psi` from the hub. */
  function bladeRings(r0, len, c0, c1, thick, th0, th1, n, psi, bend) {
    var d = [Math.cos(psi), Math.sin(psi), 0], t = [-Math.sin(psi), Math.cos(psi), 0], z = [0, 0, 1];
    return range(n + 1).map(function (i) {
      var s = i / n, th = rad(th0 + (th1 - th0) * s), c = c0 + (c1 - c0) * s;
      var ch = add(mul(t, Math.cos(th)), mul(z, Math.sin(th))), nn = add(mul(t, -Math.sin(th)), mul(z, Math.cos(th)));
      var org = add(mul(d, r0 + len * s), mul(nn, bend ? bend(s) : 0));
      return [[-1, -1], [1, -1], [1, 1], [-1, 1]].map(function (k) {
        return add(org, add(mul(ch, k[0] * c / 2), mul(nn, k[1] * thick / 2)));
      });
    });
  }
  function ghost(cm, rings) {
    var last = rings[rings.length - 1];
    return path('g', [0, 1].map(function (j) { return P(rings.map(function (r) { return cm.pt(r[j]); })); }).join('') +
      P([cm.pt(last[0]), cm.pt(last[1])]));
  }
  function figRotating(o) {
    var cm = cam(o, -34, 27, 45, 236, 164), R = 0.95, n = 3;
    var psi0 = rad(o.psi === undefined ? -25 : o.psi) + o.t * 2 * PI / 12;
    var b = shadow(240, 272, 200, 10);
    b += path('ax', P([cm.pt([0, 0, -2.25]), cm.pt([0, 0, 2.7])]));
    var blades = range(n).map(function (k) {
      var psi = psi0 + 2 * PI * k / n;
      var flap = o.still ? null : function (s) { return 0.09 * Math.sin(o.t * 7 + 2 * k) * s * s; };
      return [cm.away([Math.cos(psi), Math.sin(psi), 0]),
        sweep(cm, bladeRings(R - 0.12, 3.75, 1.2, 0.86, 0.12, 98, 34, 30, psi, flap), 'k', { lines: [5, 10, 15, 20, 25], lo: 0.22 })];
    }).sort(function (x, y) { return y[0] - x[0]; });
    function side(far) { return blades.filter(function (bl) { return (bl[0] > 0) === far; }).map(function (bl) { return bl[1]; }).join(''); }
    b += cylinder(cm, 0, 0, -1.8, -0.5, 0.3, 'n');
    b += side(true);
    b += cylinder(cm, 0, 0, -0.5, 0.5, R, 'n');
    b += cylinder(cm, 0, 0, 0.5, 1.5, 0.3, 'n');
    b += side(false);
    var arc = [];
    for (var v = -250; v <= 60; v += 6) arc.push(cm.pt([0.62 * Math.cos(rad(v)), 0.62 * Math.sin(rad(v)), 1.9]));
    b += arrowAlong(arc, 9);
    var c = cm.pt([0, 0, 1.9]);
    return b + text(c[0] + 42, c[1] + 4, 'Ω', 't it', 'start');
  }

  /* ============================================ 3. spectral / periodic beam */
  function cgl(n) { return range(n + 1).map(function (i) { return 0.5 - 0.5 * Math.cos(PI * i / n); }); } // Chebyshev-Gauss-Lobatto
  function sandwich(cm, cells, la, lb, hw, skin, core, lift) {
    var out = box(cm, 0, cells * (la + lb), -hw, hw, 0, skin, 'n', 0, 0.75), x = 0;
    for (var i = 0; i < cells; i++) {
      out += box(cm, x, x + la, -hw, hw, skin, skin + core, 'k');
      out += box(cm, x + la, x + la + lb, -hw, hw, skin, skin + core, 'w', 0.25, 1);
      x += la + lb;
    }
    return out + box(cm, 0, x, -hw, hw, skin + core + lift, 2 * skin + core + lift, 'n', 0, 0.75);
  }
  function figSpectral(o) {
    var cm = cam(o, -26, 24, 32, 70, 92);
    var cells = 8, la = 0.78, lb = 0.6, hw = 0.8, skin = 0.13, core = 0.62, Lx = cells * (la + lb);
    var b = sandwich(cm, cells, la, lb, hw, skin, core, 0);
    // a wave that comes in from the left and dies out inside the band gap
    var zt = 2 * skin + core + 1.05, pts = [];
    for (var i = 0; i <= 240; i++) {
      var x = -0.9 + (Lx + 1.6) * i / 240, env = x < 0.6 ? 1 : Math.exp(-(x - 0.6) / 2.3);
      pts.push(cm.pt([x, 0, zt + 0.62 * env * Math.sin(2 * PI * (x / 1.55 - o.t / 1.6))]));
    }
    b += path('a', P(pts));
    b += arrow(cm.pt([-1.8, 0, zt]), cm.pt([-1.0, 0, zt]), 8);
    // one unit cell, enlarged and opened, with the nodes of a spectral element
    var zc = cam(o, -26, 24, 74, 152, 254), x0 = 3 * (la + lb), lift = 0.3, top = 2 * skin + core + lift;
    b += path('g', P([cm.pt([x0, -hw, 0]), zc.pt([0, -hw, top])]) + P([cm.pt([x0 + la + lb, -hw, 0]), zc.pt([la + lb, -hw, top])]));
    b += shadow(222, 274, 112, 6);
    b += sandwich(zc, 1, la, lb, hw, skin, core, lift);
    var nodes = '', grid = '';
    [[0, la], [la, la + lb]].forEach(function (s) {
      cgl(5).forEach(function (u, iu) {
        var x = s[0] + (s[1] - s[0]) * u;
        if (iu > 0 && iu < 5) grid += P([zc.pt([x, -hw, skin]), zc.pt([x, -hw, skin + core])]);
        cgl(4).forEach(function (v) { var p = zc.pt([x, -hw, skin + core * v]); nodes += 'M' + f(p[0]) + ' ' + f(p[1]) + 'h0'; });
      });
      cgl(4).slice(1, 4).forEach(function (v) { grid += P([zc.pt([s[0], -hw, skin + core * v]), zc.pt([s[1], -hw, skin + core * v])]); });
    });
    b += path('e2', grid) + path('node', nodes);
    var tp = zc.pt([la + lb, hw, 0.2]);
    return b + text(tp[0] + 16, tp[1] - 4, 'unit cell', 't', 'start');
  }

  /* ================================================= 4. inverse / monitoring */
  function figInverse(o) {
    var cm = cam(o, -30, 30, 37, 92, 80);
    var L = 7.6, hw = 1.25, th = 0.12, gap = 2.75, q = Math.cos(o.t * 2 * PI / 3.2);
    function bend(x) { return q * 0.34 * Math.pow(x / L, 2) * (3 - x / L); }
    function twist(x) { return q * 0.2 * Math.pow(x / L, 1.5); }
    function zs(x, y) { return bend(x) + twist(x) * y; }
    var xs = range(39).map(function (i) { return L * i / 38; });
    var b = box(cm, -0.7, 0, -1.7, 1.7, -gap - 0.55, 0.75, 'n');
    b += hatch(cm, [[0, -1.7, -gap - 0.55], [0, 1.7, -gap - 0.55], [0, 1.7, 0.75], [0, -1.7, 0.75]], 11);
    // lower layer: the reconstructed full field, as a shaded mesh
    var nx = 19, ny = 6, zmax = 0.34 * 2 + 0.2 * hw, items = [];
    b += poly('g', cm, [[0, -hw, -gap], [L, -hw, -gap], [L, hw, -gap]]);
    for (var i = 0; i < nx; i++) {
      for (var j = 0; j < ny; j++) {
        var xa = L * i / nx, xb = L * (i + 1) / nx, ya = -hw + 2 * hw * j / ny, yb = -hw + 2 * hw * (j + 1) / ny;
        var quad = [[xa, ya], [xb, ya], [xb, yb], [xa, yb]].map(function (p) { return [p[0], p[1], zs(p[0], p[1]) - gap]; });
        var val = Math.abs(zs((xa + xb) / 2, (ya + yb) / 2)) / zmax;
        items.push([meanAway(cm, quad), poly(cls('k', 0.98 - 0.9 * Math.pow(Math.min(1, val), 0.8)) + ' m', cm, quad, true)]);
      }
    }
    items.sort(function (x, y) { return y[0] - x[0]; });
    b += items.map(function (it) { return it[1]; }).join('');
    var edge = xs.map(function (x) { return [x, -hw, zs(x, -hw) - gap]; })
      .concat(xs.slice().reverse().map(function (x) { return [x, hw, zs(x, hw) - gap]; }));
    b += poly('e', cm, edge);
    // sensors, and their links down to the mesh
    var sens = [];
    [0.16, 0.42, 0.68, 0.92].forEach(function (u) { [-0.62, 0, 0.62].forEach(function (v) { sens.push([L * u, hw * v]); }); });
    var links = '', dots = '';
    sens.forEach(function (s) {
      var lo = cm.pt([s[0], s[1], zs(s[0], s[1]) - gap]);
      links += P([cm.pt([s[0], s[1], zs(s[0], s[1]) + th / 2]), lo]);
      dots += 'M' + f(lo[0]) + ' ' + f(lo[1]) + 'h0';
    });
    b += path('lk', links) + path('node', dots);
    // upper layer: the structure itself
    b += sweep(cm, stripRings(xs, bend, hw, th, twist), 'n');
    sens.forEach(function (s) {
      b += poly('sens', cm, [[-0.26, -0.15], [0.26, -0.15], [0.26, 0.15], [-0.26, 0.15]].map(function (d) {
        return [s[0] + d[0], s[1] + d[1], zs(s[0] + d[0], s[1] + d[1]) + th / 2 + 0.005];
      }), true);
    });
    var t1 = cm.pt([L, hw, 0.68]), t2 = cm.pt([L, -hw, -gap]);
    b += text(t1[0] + 6, t1[1] - 26, 'strain sensors', 't', 'end');
    return b + text(t2[0] - 6, t2[1] + 30, 'reconstructed shape', 't', 'end');
  }

  /* ==================================================== 5. machine learning */
  function figLearning(o) {
    var b = '', lines = [4, 8, 12, 16, 20];
    // left: the structure whose design goes in
    var cl = cam(o, -34, 27, 20, 28, 122);
    b += shadow(84, 172, 70, 5);
    b += cylinder(cl, 0, 0, -0.5, 0.5, 1, 'n', 40);
    b += sweep(cl, bladeRings(0.88, 5.2, 1.5, 1.15, 0.16, 96, 28, 24, 0), 'n', { lines: lines });
    // right: the response that comes out
    var cr = cam(o, -34, 27, 20, 364, 122), amp = -0.9 * Math.cos(o.t * 2 * PI / 2.4);
    b += shadow(420, 172, 70, 5);
    b += cylinder(cr, 0, 0, -0.5, 0.5, 1, 'n', 40);
    b += ghost(cr, bladeRings(0.88, 5.2, 1.5, 1.15, 0.16, 96, 28, 24, 0).slice(3));
    b += sweep(cr, bladeRings(0.88, 5.2, 1.5, 1.15, 0.16, 96, 28, 24, 0, function (s) { return amp * s * s; }), 'k', { lines: lines });
    // centre: the network
    var layers = [[176, 4], [220, 6], [264, 6], [308, 3]], cy = 150, dy = 36, seed = 7;
    var pos = layers.map(function (l) { return range(l[1]).map(function (i) { return [l[0], cy + dy * (i - (l[1] - 1) / 2)]; }); });
    var phase = (o.t / 2.4) % 1 * 4.5 - 0.75; // a pulse that runs from the inputs to the outputs
    function glow(k) { return o.still ? 0 : Math.max(0, 1 - Math.abs(k - phase) / 0.75); }
    for (var k = 0; k < pos.length - 1; k++) {
      for (var i = 0; i < pos[k].length; i++) {
        for (var j = 0; j < pos[k + 1].length; j++) {
          seed = (seed * 1103515245 + 12345) % 2147483648;
          var w = seed / 2147483648, g = glow(k + 0.5);
          b += path('ln', P([pos[k][i], pos[k + 1][j]]),
            'stroke-opacity:' + Math.min(1, 0.1 + 0.6 * w * w + 0.5 * g * w).toFixed(2) + ';stroke-width:' + (0.7 + 1.5 * w * w).toFixed(1));
        }
      }
    }
    pos.forEach(function (layer, k) {
      layer.forEach(function (p) {
        b += '<circle class="nd' + (k === 0 || k === pos.length - 1 ? ' nd-io' : '') + '" cx="' + f(p[0]) + '" cy="' + f(p[1]) + '" r="' + f(8 + 1.6 * glow(k)) + '"/>' +
          '<circle class="nd-hi" cx="' + f(p[0] - 2.6) + '" cy="' + f(p[1] - 2.8) + '" r="2.2"/>';
      });
    });
    b += arrow([134, 150], [160, 150], 8) + arrow([322, 150], [340, 142], 8);
    return b + text(84, 200, 'design') + text(242, 276, 'neural network') + text(420, 200, 'response');
  }

  /* ====================================================== 6. carbon nanotube */
  function figNano(o) {
    var cm = cam(o, -27, 13, 0.93, 62, 128);
    var nr = 11, a = 12.4, C = nr * Math.sqrt(3) * a, r = C / (2 * PI), rows = 22, Lt = 1.5 * a * rows + a;
    var amp = 34 * Math.cos(o.t * 2 * PI / 3);
    function shape(v) { var s = v / Lt; return s * s * (3 - s) / 2; }
    function centre(v) { return [v, 0, -amp * shape(v)]; }
    function tangent(v) { return unit(sub(centre(v + 1), centre(v - 1))); }
    function atom(p) {
      var ph = 2 * PI * p[0] / C, tg = tangent(p[1]);
      var out = add(mul([-tg[2], 0, tg[0]], Math.cos(ph)), mul([0, 1, 0], Math.sin(ph)));
      return [add(centre(p[1]), mul(out, r)), out];
    }
    function A(i, j) { return [Math.sqrt(3) * a * (i + j / 2), 1.5 * a * j]; }
    function B(i, j) { return [Math.sqrt(3) * a * (i + j / 2), 1.5 * a * j + a]; }
    var front = '', back = '', dots = '';
    for (var j = 0; j <= rows; j++) {
      for (var i = 0; i < nr; i++) {
        var pa = atom(A(i, j)), pb = atom(B(i, j));
        var ends = [pb];
        if (j > 0) ends.push(atom(B(i, j - 1)), atom(B(i + 1, j - 1)));
        ends.forEach(function (e) {
          var seg = P([cm.pt(pa[0]), cm.pt(e[0])]);
          if (cm.facing(add(pa[1], e[1]))) front += seg; else back += seg;
        });
        [pa, pb].forEach(function (p) {
          if (cm.view(p[1])[2] < -0.22) { var s = cm.pt(p[0]); dots += 'M' + f(s[0]) + ' ' + f(s[1]) + 'h0'; }
        });
      }
    }
    var b = shadow(250, 276, 190, 8);
    b += box(cm, -34, 0, -70, 70, -78, 78, 'n');
    b += hatch(cm, [[0, -70, -78], [0, 70, -78], [0, 70, 78], [0, -70, 78]], 9);
    var vs = range(41).map(function (k) { return Lt * k / 40; });
    b += path('g', P(vs.map(function (v) { return cm.pt([v, 0, 34 * shape(v)]); })) + P(vs.map(function (v) { return cm.pt([v, 0, -34 * shape(v)]); })));
    b += path('cnt-b', back);
    // the fluid inside, and its flow
    b += path('fluid', P(vs.map(function (v) { return cm.pt(centre(v)); })), 'stroke-width:' + f(r * 1.25 * cm.scale));
    [0, 1, 2].forEach(function (k) {
      var s0 = ((k / 3 + o.t / 4.5) % 1) * 0.92 - 0.06, fade = Math.max(0, Math.min(1, s0 / 0.08, (0.8 - s0) / 0.08));
      if (o.still) { s0 = 0.1 + 0.27 * k; fade = 1; }
      if (fade <= 0) return;
      var seg = range(9).map(function (n) { return cm.pt(centre(Lt * Math.max(0, s0 + 0.15 * n / 8))); });
      b += arrowAlong(seg, 8, 'opacity:' + fade.toFixed(2));
    });
    b += path('cnt-f', front) + path('atom', dots);
    // the jet that leaves the free end
    var tg = tangent(Lt), e0 = cm.pt(add(centre(Lt), mul(tg, 16))), e1 = cm.pt(add(centre(Lt), mul(tg, 62)));
    b += arrow(e0, e1, 10);
    return b + text(e1[0] - 10, e1[1] - 12, 'U', 't it');
  }

  var FIGS = {
    nonlinear: [figNonlinear, 'Schematic of a clamped and pinned beam under a harmonic force, carrying a mass on a spring and a damper, drawn at large deflection'],
    rotating: [figRotating, 'Schematic of three pre-twisted blades rotating on a hub'],
    spectral: [figSpectral, 'Schematic of a periodic sandwich beam in which an incoming wave dies out, with one unit cell enlarged to show the nodes of a spectral element'],
    inverse: [figInverse, 'Schematic of a clamped plate with twelve strain sensors and, below it, the full deformed shape reconstructed from them'],
    learning: [figLearning, 'Schematic of a neural network that takes the design of a rotating blade and returns its vibration response'],
    nano: [figNano, 'Schematic of a carbon nanotube, clamped at one end, that conveys fluid and bends as it vibrates']
  };
  function draw(key, o) {
    return FIGS[key][0]({ psi: o && o.psi, t: o && o.t || 0, daz: o && o.daz || 0, del: o && o.del || 0, still: !o || !!o.still });
  }

  /* ------------------------------------------------------------------- Node */
  if (typeof module !== 'undefined' && module.exports) {
    module.exports = { draw: draw, FIGS: FIGS };
    if (require.main === module) {
      var fs = require('fs'), file = require('path').join(__dirname, 'index.html');
      var html = fs.readFileSync(file, 'utf8'), out = html;
      Object.keys(FIGS).forEach(function (key) {
        var re = new RegExp('(<!-- fig:' + key + ':start -->)[\\s\\S]*?(<!-- fig:' + key + ':end -->)');
        if (!re.test(out)) { console.error('index.html has no fig:' + key + ' marks'); process.exit(1); }
        var el = '<svg class="theme-fig" data-fig="' + key + '" viewBox="0 0 ' + W + ' 300" role="img" aria-label="' + FIGS[key][1] + '">' + draw(key) + '</svg>';
        out = out.replace(re, function (m, a, z) { return a + el + z; });
      });
      if (process.argv.indexOf('--check') >= 0) {
        if (out !== html) { console.error('index.html figures are out of date: run node figures.js'); process.exit(1); }
        console.log('figures up to date');
      } else {
        fs.writeFileSync(file, out);
        console.log('wrote ' + Object.keys(FIGS).length + ' figures');
      }
    }
    return;
  }

  /* ---------------------------------------------------------------- Browser */
  var calm = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var figs = [].slice.call(document.querySelectorAll('svg.theme-fig[data-fig]')).filter(function (el) { return FIGS[el.getAttribute('data-fig')]; })
    .map(function (el) { return { el: el, key: el.getAttribute('data-fig'), t: 0, daz: 0, del: 0, seen: false, drag: null, dirty: false }; });
  if (!figs.length) return;

  function render(fg) {
    fg.el.innerHTML = draw(fg.key, { t: fg.t, daz: fg.daz, del: fg.del, still: calm });
    fg.dirty = false;
  }
  figs.forEach(function (fg) {
    var el = fg.el;
    el.classList.add('is-live');
    el.addEventListener('pointerdown', function (e) {
      fg.drag = { x: e.clientX, y: e.clientY, daz: fg.daz, del: fg.del };
      el.setPointerCapture(e.pointerId);
      el.classList.add('is-dragging');
    });
    el.addEventListener('pointermove', function (e) {
      if (!fg.drag) return;
      var k = 480 / el.getBoundingClientRect().width;
      fg.daz = Math.max(-18, Math.min(16, fg.drag.daz + (e.clientX - fg.drag.x) * k * 0.3));
      fg.del = Math.max(-10, Math.min(14, fg.drag.del + (e.clientY - fg.drag.y) * k * 0.25));
      fg.dirty = true;
      if (calm) render(fg);
    });
    ['pointerup', 'pointercancel'].forEach(function (ev) {
      el.addEventListener(ev, function () { fg.drag = null; el.classList.remove('is-dragging'); });
    });
    el.addEventListener('dblclick', function () { fg.daz = 0; fg.del = 0; fg.dirty = true; if (calm) render(fg); });
  });
  if (calm) return;

  if ('IntersectionObserver' in window) {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        figs.forEach(function (fg) { if (fg.el === en.target) fg.seen = en.isIntersecting; });
      });
    }, { rootMargin: '40px' });
    figs.forEach(function (fg) { io.observe(fg.el); });
  } else {
    figs.forEach(function (fg) { fg.seen = true; });
  }
  var last = 0;
  function frame(now) {
    requestAnimationFrame(frame);
    if (now - last < 30) return; // about 30 frames a second is plenty
    var dt = Math.min(0.1, (now - last) / 1000);
    last = now;
    figs.forEach(function (fg) {
      if (!fg.seen) return;
      fg.t += dt;
      render(fg);
    });
  }
  requestAnimationFrame(frame);
})();
