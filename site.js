/* Shared behaviour: theme toggle, mobile nav, scroll reveal.
   Progressive enhancement — the site is fully usable without JS. */
(function () {
  'use strict';

  var root = document.documentElement;

  /* ------------------------------------------------------------ Theme */
  function systemPrefersDark() {
    return window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches;
  }
  function currentTheme() {
    return root.getAttribute('data-theme') ||
      (systemPrefersDark() ? 'dark' : 'light');
  }
  function setTheme(theme) {
    root.setAttribute('data-theme', theme);
    try { localStorage.setItem('theme', theme); } catch (e) {}
    document.querySelectorAll('.theme-toggle').forEach(function (btn) {
      btn.setAttribute('aria-label', theme === 'dark' ? 'Switch to light theme' : 'Switch to dark theme');
    });
  }
  document.querySelectorAll('.theme-toggle').forEach(function (btn) {
    btn.addEventListener('click', function () {
      setTheme(currentTheme() === 'dark' ? 'light' : 'dark');
    });
  });

  /* -------------------------------------------------------- Mobile nav */
  var toggle = document.querySelector('.nav-toggle');
  var links = document.querySelector('.nav-links');
  var NAV_BREAKPOINT = 980;   // same width as the menu's media query in style.css
  if (toggle && links) {
    var closeNav = function () {
      links.classList.remove('open');
      toggle.setAttribute('aria-expanded', 'false');
    };
    toggle.addEventListener('click', function () {
      var open = links.classList.toggle('open');
      toggle.setAttribute('aria-expanded', open ? 'true' : 'false');
    });
    links.querySelectorAll('a').forEach(function (a) {
      a.addEventListener('click', closeNav);
    });
    window.addEventListener('resize', function () {
      if (window.innerWidth > NAV_BREAKPOINT) closeNav();
    });
    document.addEventListener('keydown', function (e) {
      if (e.key !== 'Escape' || !links.classList.contains('open')) return;
      if (links.contains(document.activeElement)) toggle.focus();
      closeNav();
    });
    document.addEventListener('click', function (e) {
      if (!links.contains(e.target) && !toggle.contains(e.target)) closeNav();
    });
  }

  /* ------------------------------------------------------ News interaction */
  /* Each card shows two lines of text; a "Read more" button appears only
     when the text is actually cut off, and works the same on every device. */
  var newsCards = document.querySelectorAll('.news-item');
  function syncReadMore() {
    newsCards.forEach(function (item) {
      var desc = item.querySelector('.news-desc');
      var btn = item.querySelector('.news-more');
      if (!desc || !btn || item.classList.contains('open')) return;
      btn.hidden = desc.scrollHeight <= desc.clientHeight + 2;
    });
  }
  newsCards.forEach(function (item) {
    var btn = item.querySelector('.news-more');
    if (!btn) return;
    btn.addEventListener('click', function () {
      var open = item.classList.toggle('open');
      btn.setAttribute('aria-expanded', open ? 'true' : 'false');
      btn.textContent = open ? 'Show less' : 'Read more';
    });
  });
  /* Show the latest six items; "Show all news" reveals the rest in place. */
  var LATEST = 6;
  var newsList = document.getElementById('news-list');
  var newsToggle = document.querySelector('.news-toggle');
  if (newsList && newsToggle && newsCards.length > LATEST) {
    var total = newsCards.length;
    var setToggle = function (expanded) {
      newsList.classList.toggle('is-limited', !expanded);
      newsToggle.setAttribute('aria-expanded', expanded ? 'true' : 'false');
      newsToggle.innerHTML = expanded
        ? 'Show latest only'
        : 'Show all news <span class="news-toggle-n">(' + total + ')</span>';
    };
    setToggle(false);
    newsToggle.hidden = false;
    newsToggle.addEventListener('click', function () {
      var expand = newsToggle.getAttribute('aria-expanded') !== 'true';
      setToggle(expand);
      if (expand) {
        syncReadMore();   // newly shown cards decide whether they need "Read more"
      } else {
        // Collapsing removes a lot of height; keep the button in view.
        var top = newsToggle.getBoundingClientRect().top;
        if (top < 0 || top > window.innerHeight) {
          newsToggle.scrollIntoView({ block: 'center', behavior: window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' });
        }
      }
    });
  }

  if (newsCards.length) {
    syncReadMore();
    window.addEventListener('resize', syncReadMore);
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(syncReadMore);
  }

  /* ------------------------------------------------------ Research themes */
  /* One list for the whole site: the Research page counts each theme's papers
     and publications.html?theme=<key> filters by it. A paper belongs to a theme
     when its title contains one of the words (or, for "abstract", the abstract
     contains one of those phrases). A paper can also be placed by hand with
     "themes": ["rotating", ...] in publications_data.json. */
  var THEMES = [
    { key: 'nonlinear', name: 'Nonlinear vibrations',
      title: ['nonlinear', 'non-linear', 'large amplitude', 'bifurcation'] },
    { key: 'rotating', name: 'Rotating structures and rotordynamics',
      title: ['rotating', 'rotor', 'blade'] },
    { key: 'spectral', name: 'Spectral and reduced-order modeling',
      title: ['spectral', 'reduced-order'], abstract: ['spectral chebyshev', 'reduced-order model'] },
    { key: 'inverse', name: 'Inverse problems and monitoring',
      title: ['inverse', 'identification', 'monitoring', 'reconstruction', 'fault detection', 'modal analysis'] },
    { key: 'learning', name: 'Machine learning in engineering',
      title: ['learning', 'neural', 'support vector', 'ann-based'] },
    { key: 'nano', name: 'Nanostructures and nonlocal mechanics',
      title: ['nanotube', 'nanoscale', 'nonlocal', 'cnts'] }
  ];
  function inTheme(pub, theme) {
    if (Array.isArray(pub.themes) && pub.themes.indexOf(theme.key) !== -1) return true;
    var t = (pub.title || '').toLowerCase(), a = (pub.abstract || '').toLowerCase();
    return theme.title.some(function (w) { return t.indexOf(w) !== -1; }) ||
      (theme.abstract || []).some(function (w) { return a.indexOf(w) !== -1; });
  }
  window.SiteThemes = { list: THEMES, inTheme: inTheme,
    get: function (key) { return THEMES.filter(function (th) { return th.key === key; })[0]; } };

  /* Theme links on other pages (Research) are rebuilt from THEMES, so adding or
     renaming a theme here updates every page that lists them. */
  document.querySelectorAll('[data-theme-links]').forEach(function (ul) {
    ul.innerHTML = THEMES.map(function (th) {
      return '<li><a class="theme-link" href="publications.html?theme=' + th.key + '">' + th.name +
        '<span class="theme-count" data-theme-count="' + th.key + '"></span></a></li>';
    }).join('');
  });

  /* --------------------------------------------- Self-healing stat counts */
  /* Keep the homepage numbers in sync with their source so they never drift:
     "Journal papers" / "Publications" come from publications_data.json and
     "Students mentored" counts the student cards on people.html and
     "Funded projects" counts the project cards on research.html.
     data-count="project:<key>" counts one project's papers ("project" field).
     build_seo.py writes the same numbers into the HTML as the fallback. */
  function setStat(key, n) {
    document.querySelectorAll('[data-count="' + key + '"]').forEach(function (el) {
      el.textContent = n;
      var link = el.closest('[aria-label]');   // keep the screen-reader label in step
      if (link) link.setAttribute('aria-label', link.getAttribute('aria-label').replace(/^\d+/, n));
    });
  }
  if (document.querySelector('[data-count="publications"], [data-count="journal"], [data-count="project-papers"], [data-count^="project:"], [data-theme-count]')) {
    fetch('publications_data.json')
      .then(function (r) { return r.ok ? r.json() : null; })
      .then(function (data) {
        if (!Array.isArray(data)) return;
        setStat('publications', data.length);
        setStat('journal', data.filter(function (p) { return p.type === 'Journal'; }).length);
        setStat('project-papers', data.filter(function (p) { return !!p.project; }).length);
        document.querySelectorAll('[data-count^="project:"]').forEach(function (el) {
          var key = el.getAttribute('data-count').slice(8);
          setStat('project:' + key, data.filter(function (p) { return p.project === key; }).length);
        });
        document.querySelectorAll('[data-theme-count]').forEach(function (el) {
          var th = window.SiteThemes.get(el.getAttribute('data-theme-count'));
          if (th) el.textContent = data.filter(function (p) { return inTheme(p, th); }).length;
        });
      })
      .catch(function () {});
  }
  function countOnPage(key, url, selector) {
    if (!document.querySelector('[data-count="' + key + '"]') || !window.DOMParser) return;
    fetch(url)
      .then(function (r) { return r.ok ? r.text() : ''; })
      .then(function (page) {
        if (!page) return;
        var doc = new DOMParser().parseFromString(page, 'text/html');
        var n = doc.querySelectorAll(selector).length;
        if (n) setStat(key, n);
      })
      .catch(function () {});
  }
  countOnPage('students', 'people.html', '.people-grid .person-card');
  countOnPage('projects', 'research.html', '#research-projects .project-card');

  /* ------------------------------------------------------- Scroll reveal */
  var reduce = window.matchMedia &&
    window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  var items = document.querySelectorAll(
    '[data-reveal], .timeline-entry, .news-item, .publication-card, .project-card, .person-card, .teaching-card'
  );

  if (reduce || !('IntersectionObserver' in window)) {
    items.forEach(function (el) { el.classList.add('visible'); });
    return;
  }

  var observer = new IntersectionObserver(function (entries) {
    entries.forEach(function (entry) {
      if (!entry.isIntersecting) return;
      var el = entry.target;
      var siblings = el.parentElement ? el.parentElement.children : [el];
      var idx = Array.prototype.indexOf.call(siblings, el);
      el.style.setProperty('--reveal-delay', Math.min(idx, 6) * 0.05 + 's');
      el.classList.add('visible');
      observer.unobserve(el);
      // Once revealed, drop the reveal styles so the element's own hover
      // transitions (lift, shadow) run at their normal speed.
      var done = function () { el.classList.remove('reveal'); el.style.removeProperty('--reveal-delay'); };
      el.addEventListener('transitionend', function te(ev) {
        if (ev.target !== el || ev.propertyName !== 'opacity') return;
        el.removeEventListener('transitionend', te);
        done();
      });
      setTimeout(done, 1600);
    });
  }, { threshold: 0.12, rootMargin: '0px 0px -40px 0px' });

  items.forEach(function (el) {
    if (!el.classList.contains('reveal')) el.classList.add('reveal');
    observer.observe(el);
  });

  /* ------------------------------------------------ Live vibration trace */
  var wave = document.querySelector('.waveform-line');
  var sig = document.querySelector('.hero-signature');
  if (wave) {
    var W = 1200, base = 42, A = 36, k = 1.8, f = 6.0, N = 240;  // richer: more cycles, slower decay
    var travel = 2 * Math.PI * 0.55;   // faster propagation along the beam
    var onscreen = true, running = false, startTs = null;

    function frame(ts) {
      if (!onscreen) { running = false; return; }
      if (startTs === null) startTs = ts;
      var t = (ts - startTs) / 1000;
      var d = '';
      for (var i = 0; i <= N; i++) {
        var x = i / N * W;
        var env = Math.exp(-k * (x / W));
        var y = base - A * env * Math.sin(2 * Math.PI * f * (x / W) - travel * t);
        d += (i === 0 ? 'M' : 'L') + x.toFixed(1) + ' ' + y.toFixed(2) + ' ';
      }
      wave.setAttribute('d', d);
      requestAnimationFrame(frame);
    }
    function startWave() {
      if (running) return;
      running = true; startTs = null;
      wave.style.strokeDasharray = 'none';
      requestAnimationFrame(frame);
    }

    if (sig && 'IntersectionObserver' in window) {
      new IntersectionObserver(function (entries) {
        onscreen = entries[0].isIntersecting;
        if (onscreen) startWave();
      }, { threshold: 0.05 }).observe(sig);
    }
    // Kick off after the one-time draw-in animation completes.
    setTimeout(function () { if (onscreen) startWave(); }, 2200);
  }
})();

/* Load the colour-theme switch on every page. */
(function () {
  var me = document.querySelector('script[src*="site.js"]');
  if (!me) return;
  var s = document.createElement('script');
  s.src = me.getAttribute('src').replace('site.js', 'palette.js');   // same ?v= as site.js
  document.head.appendChild(s);
})();

/* Home hero: fade between the pictures. Auto-advance stops on hover, on focus,
   when the tab is hidden, with the pause button, and for reduced-motion visitors. */
(function () {
  var fig = document.querySelector('[data-slides]');
  if (!fig) return;
  var slides = [].slice.call(fig.querySelectorAll('.lab-slide'));
  var bar = fig.querySelector('.lab-slides-bar'), cap = fig.querySelector('.lab-slides-cap'), ctl = fig.querySelector('.lab-slides-ctl');
  if (slides.length < 2 || !bar) return;
  var reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var cur = 0, timer = null, paused = reduce, hover = false, DELAY = 2000;
  var PAUSE = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 5h4v14H7zM13 5h4v14h-4z"/></svg>';
  var PLAY = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8 5v14l11-7z"/></svg>';
  /* Only the pictures of the colour set in use are fetched; the other set follows if the visitor changes colours. */
  function load(s) { [].forEach.call(s.querySelectorAll('img[data-src]'), function (im) { if (getComputedStyle(im).display === 'none') return; im.src = im.getAttribute('data-src'); im.removeAttribute('data-src'); }); }
  if (window.MutationObserver) new MutationObserver(function () { slides.forEach(load); }).observe(document.documentElement, { attributes: true, attributeFilter: ['data-palette'] });
  var dots = slides.map(function (s, i) {
    var b = document.createElement('button');
    b.type = 'button'; b.className = 'dot'; b.setAttribute('aria-label', s.getAttribute('data-caption')); b.setAttribute('aria-pressed', i === 0 ? 'true' : 'false');
    b.addEventListener('click', function () { show(i); schedule(); });
    ctl.appendChild(b); return b;
  });
  var pp = document.createElement('button');
  pp.type = 'button'; pp.className = 'play'; ctl.appendChild(pp);
  function paint() { pp.innerHTML = paused ? PLAY : PAUSE; pp.setAttribute('aria-label', paused ? 'Play the pictures' : 'Pause the pictures'); }
  pp.addEventListener('click', function () { paused = !paused; paint(); schedule(); });
  function show(i) {
    cur = (i + slides.length) % slides.length;
    load(slides[cur]);
    slides.forEach(function (s, k) { s.classList.toggle('is-on', k === cur); });
    dots.forEach(function (d, k) { d.setAttribute('aria-pressed', k === cur ? 'true' : 'false'); });
    cap.textContent = slides[cur].getAttribute('data-caption');
  }
  function schedule() {
    clearTimeout(timer);
    if (paused || hover || document.hidden) return;
    load(slides[(cur + 1) % slides.length]);
    timer = setTimeout(function () { show(cur + 1); schedule(); }, DELAY);
  }
  fig.addEventListener('mouseenter', function () { hover = true; schedule(); });
  fig.addEventListener('mouseleave', function () { hover = false; schedule(); });
  fig.addEventListener('focusin', function () { hover = true; schedule(); });
  fig.addEventListener('focusout', function () { hover = false; schedule(); });
  document.addEventListener('visibilitychange', schedule);
  bar.hidden = false; paint();
  function begin() { slides.forEach(load); schedule(); }   /* fetch the later pictures once the page itself has loaded */
  if (document.readyState === 'complete') begin(); else window.addEventListener('load', begin);
})();

/* Home highlights: the list scrolls and swipes by itself; this adds previous/next, a counter
   and a slow advance (only while on screen; it ends once the visitor takes over). */
(function () {
  var box = document.querySelector('[data-highlights]');
  if (!box) return;
  var track = box.querySelector('.hl-track'), ctl = box.querySelector('.hl-ctl'), n = track.children.length;
  if (n < 2) return;
  var reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var playing = !reduce && 'IntersectionObserver' in window, seen = !('IntersectionObserver' in window), over = false, timer = null, DELAY = 8000;
  function icon(d) { return '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="' + d + '"/></svg>'; }
  ctl.innerHTML = '<button type="button" class="prev" aria-label="Previous highlight">' + icon('M15 5l-7 7 7 7') + '</button>' +
    '<span class="hl-count"></span><button type="button" class="next" aria-label="Next highlight">' + icon('M9 5l7 7-7 7') + '</button><button type="button" class="play"></button>';
  var count = ctl.querySelector('.hl-count'), pp = ctl.querySelector('.play');
  function at() { return Math.round(track.scrollLeft / track.clientWidth); }
  function paint() {
    count.textContent = (at() + 1) + ' / ' + n;
    pp.innerHTML = icon(playing ? 'M7 5h4v14H7zM13 5h4v14h-4z' : 'M8 5v14l11-7z');
    pp.setAttribute('aria-label', playing ? 'Pause the highlights' : 'Play the highlights');
  }
  function go(i) {
    var k = (i + n) % n, left = k * track.clientWidth;
    if (reduce) { track.scrollTo({ left: left, behavior: 'auto' }); return; }
    if (Math.abs(k - at()) < 2) { track.scrollTo({ left: left, behavior: 'smooth' }); return; }
    /* From the last slide to the first (or back): fade across instead of racing past the others. */
    track.classList.add('is-jumping');
    setTimeout(function () { track.scrollTo({ left: left, behavior: 'instant' }); track.classList.remove('is-jumping'); }, 220);
  }
  function plan() {
    clearTimeout(timer);
    if (playing && seen && !over && !document.hidden) timer = setTimeout(function () { go(at() + 1); plan(); }, DELAY);
  }
  function stop() { playing = false; paint(); plan(); }
  ctl.querySelector('.prev').addEventListener('click', function () { stop(); go(at() - 1); });
  ctl.querySelector('.next').addEventListener('click', function () { stop(); go(at() + 1); });
  pp.addEventListener('click', function () { playing = !playing; paint(); plan(); });
  track.addEventListener('scroll', paint, { passive: true });
  track.addEventListener('touchstart', stop, { passive: true });
  track.addEventListener('wheel', function (e) { if (Math.abs(e.deltaX) > Math.abs(e.deltaY)) stop(); }, { passive: true });
  track.addEventListener('mouseenter', function () { over = true; plan(); });
  track.addEventListener('mouseleave', function () { over = false; plan(); });
  track.addEventListener('focusin', stop);
  document.addEventListener('visibilitychange', plan);
  if ('IntersectionObserver' in window) new IntersectionObserver(function (e) { seen = e[0].isIntersecting; plan(); }, { threshold: 0.5 }).observe(track);
  ctl.hidden = false; paint();
})();
