(function () {
  'use strict';
  var D = window.DATA;
  var STAGE = document.getElementById('stage');
  var VIS = document.getElementById('visual');
  var CAP = document.getElementById('caption');
  var CHAP = document.getElementById('chapter');
  var BAR = document.getElementById('bar');

  function el(tag, cls, text) {
    var n = document.createElement(tag);
    if (cls) n.className = cls;
    if (text !== undefined && text !== null) n.textContent = text;
    return n;
  }
  function clamp(x, a, b) { return Math.min(b, Math.max(a, x)); }
  function ease(p) { return p < 0.5 ? 2 * p * p : 1 - Math.pow(-2 * p + 2, 2) / 2; }
  function splitLines(txt) { return txt.replace(/\s+$/, '').split('\n'); }
  function firstClause(t) {
    var s = t.replace(/^Step [a-z]+\.\s*/i, '');
    return s.split(/[.,;]/)[0].trim();
  }

  // ---- flatten script + timeline into one entry per sentence, resolving reused visuals ----
  var tlByScene = {};
  D.timeline.scenes.forEach(function (s) { tlByScene[s.id] = s; });
  var entries = [];
  D.script.scenes.forEach(function (sc) {
    var tl = tlByScene[sc.id];
    if (!tl) throw new Error('timeline has no scene ' + sc.id);
    var lastB = null;
    var lastT = null;
    sc.sentences.forEach(function (s, j) {
      var ts = tl.sentences.filter(function (x) { return x.i === j; })[0];
      if (!ts) throw new Error('timeline missing sentence ' + sc.id + '#' + j);
      var v = s.visual;
      var e = { scene: sc.id, chapter: sc.chapter, text: s.text, start: ts.start_s, end: ts.end_s, vt: v.type, v: v };
      if (sc.id === 'architecture') e.archKey = D.archKeys[j];
      if (v.type === 'bullets') {
        if (v.heading || v.items) {
          lastB = { heading: v.heading || (lastB ? lastB.heading : ''), items: v.items || (lastB ? lastB.items : []) };
        }
        e.heading = lastB ? lastB.heading : '';
        e.items = lastB ? lastB.items : [];
        e.show = v.show || e.items.length;
      }
      if (v.type === 'table') {
        if (v.keep && lastT) { e.table = lastT; }
        else { lastT = { heading: v.heading || '', head: v.head, rows: v.rows }; e.table = lastT; }
        e.footer = v.footer || '';
      }
      if (v.type === 'terminal') {
        e.cmd = v.cmd || null;
        if (v.show === 'usage') {
          var u = D.captures['captures/usage.txt'];
          e.mode = u ? 'capture' : 'missing';
          e.lines = u ? splitLines(u) : null;
        } else if (v.capture && D.captures[v.capture] !== undefined) {
          e.mode = 'capture';
          e.lines = splitLines(D.captures[v.capture]);
        } else if (v.fallback_card) {
          e.mode = 'card';
          e.card = v.fallback_card;
        } else {
          e.mode = 'missing';
        }
      }
      entries.push(e);
    });
  });

  // ---- renderers ----
  function renderTitle(e) {
    var w = el('div', 'title');
    w.appendChild(el('h1', null, e.v.heading || ''));
    if (e.v.sub) w.appendChild(el('p', 'sub', e.v.sub));
    VIS.appendChild(w);
    if (e.scene === 'intro') VIS.appendChild(el('div', 'masknote', 'Account id and local paths are masked'));
  }

  function renderBullets(e) {
    var w = el('div', 'bullets');
    if (e.heading) w.appendChild(el('h2', null, e.heading));
    var ul = el('ul');
    e.items.forEach(function (txt, i) {
      var li = el('li', null, txt);
      if (i >= e.show) li.className = 'hidden';
      else if (i === e.show - 1) li.className = 'emph';
      ul.appendChild(li);
    });
    w.appendChild(ul);
    VIS.appendChild(w);
  }

  function renderTable(e) {
    var w = el('div', 'tablewrap');
    if (e.table.heading) w.appendChild(el('h2', null, e.table.heading));
    var t = el('table');
    var hr = el('tr');
    e.table.head.forEach(function (h) { hr.appendChild(el('th', null, h)); });
    t.appendChild(hr);
    e.table.rows.forEach(function (row) {
      var tr = el('tr');
      row.forEach(function (c) { tr.appendChild(el('td', null, c)); });
      t.appendChild(tr);
    });
    w.appendChild(t);
    if (e.footer) w.appendChild(el('div', 'footer', e.footer));
    VIS.appendChild(w);
  }

  // ---- image: full-width card (1800 px) holding the full-resolution PNG in a layer.
  // The layer (image + account mask) is the only thing transformed, so the mask moves with it.
  // Full view: layer height = card height, width by aspect. Region zoom: region + 6 % margin per
  // side fills the card as far as the aspect allows, scale capped at 3.2x, 0.9 s ease.
  var CARD_W = 1800;
  var CARD_H = 700;      // no callout
  var CARD_H_CALLOUT = 600;
  var ZMAX = 3.2;
  var MARGIN = 0.06;
  var REGION_S = 0.9;
  var INTRO_HOLD = 3.0;  // intro sentence: full view for 3 s, then slow zoom to INTRO_ZOOM
  var INTRO_ZOOM = 1.25;

  function renderImage(e, keep) {
    var H = e.v.callout ? CARD_H_CALLOUT : CARD_H;
    var wrap = VIS.querySelector('.imgwrap');
    var card = VIS.querySelector('.imgcard');
    var layer = VIS.querySelector('.imglayer');
    if (!keep || !wrap || !card || !layer) {
      VIS.innerHTML = '';
      wrap = el('div', 'imgwrap');
      card = el('div', 'imgcard');
      layer = el('div', 'imglayer');
      card.appendChild(layer);
      wrap.appendChild(card);
      VIS.appendChild(wrap);
      if (D.imageOk) {
        var im = el('img');
        im.alt = 'Lab as built';
        im.src = '../' + e.v.src;
        layer.appendChild(im);
        var m = D.maskFrac;
        var mask = el('div', 'acctmask');
        mask.style.left = (m[0] * 100) + '%';
        mask.style.top = (m[1] * 100) + '%';
        mask.style.width = ((m[2] - m[0]) * 100) + '%';
        mask.style.height = ((m[3] - m[1]) * 100) + '%';
        layer.appendChild(mask);
      } else {
        layer.appendChild(el('div', 'placeholder', 'architecture.png not available (source PNG not copied into assets/)'));
      }
    }
    wrap.style.height = H + 'px';
    card.style.height = H + 'px';
    card.style.width = CARD_W + 'px';
    // layer size: height = card height, width by the PNG aspect (1:1 pixel size at 1x)
    var ih = H;
    var iw = H * (D.imgW / D.imgH);
    layer.style.width = iw + 'px';
    layer.style.height = ih + 'px';
    layer.style.left = '0px'; // centring is done by the transform (applyImageView)
    layer.style.top = '0px';
    layer.dataset.iw = iw;
    layer.dataset.ih = ih;
    layer.dataset.cw = CARD_W;
    layer.dataset.ch = H;
    layer.dataset.key = e.archKey || 'other';
    VIS.querySelectorAll('.badge,.sidelabel,.callout,.imgtag').forEach(function (n) { n.remove(); });
    if (e.v.step) {
      VIS.appendChild(el('div', 'badge', String(e.v.step)));
      VIS.appendChild(el('div', 'sidelabel', firstClause(e.text)));
    }
    if (e.v.caption_tag) VIS.appendChild(el('div', 'imgtag', e.v.caption_tag));
    if (e.v.callout) VIS.appendChild(el('div', 'callout', e.v.callout));
  }

  // view for an image entry at local time loc (seconds into the sentence)
  function applyImageView(e, loc, dur) {
    var layer = VIS.querySelector('.imglayer');
    var card = VIS.querySelector('.imgcard');
    if (!layer || !card) return;
    var iw = parseFloat(layer.dataset.iw), ih = parseFloat(layer.dataset.ih);
    var cw = parseFloat(layer.dataset.cw), ch = parseFloat(layer.dataset.ch);
    var s = 1, cx = iw / 2, cy = ih / 2;
    var key = e.archKey;
    if (D.imageOk && key === 'intro') {
      layer.style.transition = 'none';
      var p = clamp((loc - INTRO_HOLD) / Math.max(0.5, dur - INTRO_HOLD), 0, 1);
      s = 1 + (INTRO_ZOOM - 1) * ease(p);
    } else if (D.imageOk && key && D.regions[key]) {
      layer.style.transition = 'transform ' + REGION_S + 's ease';
      var r = D.regions[key];
      var rw = (r[2] - r[0]) * iw, rh = (r[3] - r[1]) * ih;
      s = Math.min(ZMAX,
        cw / (rw * (1 + 2 * MARGIN)),
        ch / (rh * (1 + 2 * MARGIN)));
      s = Math.max(1, s);
      cx = (r[0] + r[2]) / 2 * iw;
      cy = (r[1] + r[3]) / 2 * ih;
    } else {
      layer.style.transition = 'transform ' + REGION_S + 's ease';
    }
    var tx = cw / 2 - s * cx;
    var ty = ch / 2 - s * cy;
    layer.style.transformOrigin = '0 0';
    layer.style.transform = 'translate(' + tx.toFixed(1) + 'px,' + ty.toFixed(1) + 'px) scale(' + s.toFixed(4) + ')';
  }

  // code: file path + label, dark panel, line numbers, highlighted lines, optional pan
  function pathLabel(file) {
    if (file === 'TF') return 'lower/dev/services/onprem_irsa_lab.tf (iac worktree pref-coint21929-irsa-lab-stage2)';
    return file;
  }
  function renderCode(e) {
    var v = e.v;
    var lines = D.code[v.file];
    var w = el('div', 'codewrap');
    w.appendChild(el('div', 'codepath', pathLabel(v.file)));
    if (v.label) w.appendChild(el('div', 'codelabel', v.label));
    var panel = el('div', 'codepanel');
    var inner = el('div', 'codeinner');
    var range = v.lines === 'all' ? [1, lines.length] : v.lines;
    var hlSet = {};
    (v.hl || []).forEach(function (n) { hlSet[n] = true; });
    var re = v.hl_regex ? new RegExp(v.hl_regex) : null;
    var hasHl = (v.hl && v.hl.length > 0) || !!re;
    var hlRows = [];
    for (var n = range[0]; n <= range[1]; n++) {
      var txt = lines[n - 1];
      if (txt === undefined) break;
      var row = el('div', 'codeline');
      row.appendChild(el('span', 'gutter', String(n)));
      row.appendChild(el('span', 'code', txt));
      var isHl = !!hlSet[n] || (re !== null && re.test(txt));
      if (hasHl) row.classList.add(isHl ? 'hl' : 'dim');
      if (isHl) hlRows.push(row);
      inner.appendChild(row);
    }
    panel.appendChild(inner);
    w.appendChild(panel);
    VIS.appendChild(w);
    e.dom = { inner: inner, panel: panel, hlRows: hlRows };
  }
  // Longer ranges scroll. If all highlighted lines fit in the panel, the view is centred on them
  // and stays still (they are visible the whole time). Otherwise the panel pans top to bottom.
  // translate that puts one row's top at the panel top (no row cut at the top edge), closest to
  // want; with a block [top, bot] given, only rows that keep the whole block inside the panel
  function snapToRow(inner, want, over, ph, top, bot) {
    var best = null, bestD = Infinity;
    var rows = inner.children;
    for (var i = 0; i < rows.length; i++) {
      var tr = -rows[i].offsetTop;
      if (tr < -over || tr > 0) continue;
      if (top !== undefined && (top + tr < 0 || bot + tr > ph)) continue;
      var dd = Math.abs(tr - want);
      if (dd < bestD) { bestD = dd; best = tr; }
    }
    return best === null ? want : best;
  }
  function updCode(e, loc) {
    var d = e.dom;
    if (!d) return;
    var over = d.inner.offsetHeight - d.panel.clientHeight;
    if (over <= 0) return;
    var ph = d.panel.clientHeight;
    var off;
    if (d.hlRows.length) {
      var top = d.hlRows[0].offsetTop;
      var last = d.hlRows[d.hlRows.length - 1];
      var bot = last.offsetTop + last.offsetHeight;
      if (bot - top <= ph - 16) {
        // centred on the highlighted block, fixed for the whole sentence: hl lines always visible
        var want = clamp(-((top + bot) / 2 - ph / 2), -over, 0);
        off = snapToRow(d.inner, want, over, ph, top, bot);
        d.inner.style.transform = 'translateY(' + off.toFixed(1) + 'px)';
        return;
      }
    }
    var dur = e.end - e.start;
    var p = clamp((loc - 0.6) / Math.max(0.5, dur - 1.2), 0, 1);
    off = snapToRow(d.inner, -over * ease(p), over, ph);
    d.inner.style.transform = 'translateY(' + off.toFixed(1) + 'px)';
  }

  // terminal: typed command, capture lines revealed progressively, last line ~1 s before end
  function renderTerminal(e) {
    if (e.mode === 'card') {
      var c = el('div', 'cardbox');
      c.appendChild(el('div', 'cardlabel', 'fallback card (no live capture for this step)'));
      c.appendChild(el('div', null, e.card));
      VIS.appendChild(c);
      return;
    }
    if (e.mode === 'missing') {
      VIS.appendChild(el('div', 'notcap', 'not captured'));
      return;
    }
    var w = el('div', 'termwrap');
    var bar = el('div', 'termbar');
    bar.appendChild(el('span', 'dot r'));
    bar.appendChild(el('span', 'dot y'));
    bar.appendChild(el('span', 'dot g'));
    w.appendChild(bar);
    var body = el('div', 'termbody');
    var cmd = null;
    if (e.cmd) {
      cmd = el('div', 'prompt', '$ ');
      body.appendChild(cmd);
    }
    var lineEls = e.lines.map(function (txt) {
      var d = el('div', null, txt === '' ? ' ' : txt);
      d.style.display = 'none';
      body.appendChild(d);
      return d;
    });
    w.appendChild(body);
    VIS.appendChild(w);
    e.dom = { cmd: cmd, lines: lineEls, body: body };
  }
  function updTerm(e, loc) {
    var d = e.dom;
    if (!d) return;
    var dur = e.end - e.start;
    if (d.cmd) {
      var n = Math.round(clamp((loc - 0.2) / 0.8, 0, 1) * e.cmd.length);
      d.cmd.textContent = '$ ' + e.cmd.slice(0, n) + (loc < 1.0 ? '█' : '');
    }
    var t0 = d.cmd ? 1.2 : 0.4;
    // last capture line is complete 1.6 s before the sentence ends (the sentence has time to read it)
    var t1 = Math.max(t0 + 0.5, dur - 1.6);
    var N = d.lines.length;
    var r = N ? clamp(Math.floor((loc - t0) / (t1 - t0) * N), 0, N) : 0;
    for (var k = 0; k < N; k++) d.lines[k].style.display = k < r ? 'block' : 'none';
    d.body.scrollTop = d.body.scrollHeight;
  }

  // ---- main loop ----
  var curIdx = -1;
  function enter(idx) {
    var prev = curIdx >= 0 ? entries[curIdx] : null;
    var e = entries[idx];
    curIdx = idx;
    var keep = !!prev && prev.vt === 'image' && e.vt === 'image';
    if (!keep) VIS.innerHTML = '';
    switch (e.vt) {
      case 'title': renderTitle(e); break;
      case 'bullets': renderBullets(e); break;
      case 'image': renderImage(e, keep); break;
      case 'code': renderCode(e); break;
      case 'table': renderTable(e); break;
      case 'terminal': renderTerminal(e); break;
      default: VIS.appendChild(el('div', 'missing', 'unknown visual type ' + e.vt));
    }
    CAP.textContent = e.text;
    CHAP.textContent = e.chapter;
  }
  function update(e, loc) {
    if (e.vt === 'terminal') updTerm(e, loc);
    else if (e.vt === 'code') updCode(e, loc);
    else if (e.vt === 'image') applyImageView(e, loc, e.end - e.start);
  }

  var base = 0;
  var running = false;
  var total = D.timeline.total_s;
  var manualT = null; // test-only: when set, the clock is frozen at this time
  function frame() {
    if (!running) return;
    var t = manualT !== null ? manualT : (performance.now() - base) / 1000;
    var idx = 0;
    for (var k = 0; k < entries.length; k++) {
      if (entries[k].start <= t) idx = k; else break;
    }
    if (idx !== curIdx) enter(idx);
    var e = entries[idx];
    update(e, t - e.start);
    BAR.style.width = (clamp(t / total, 0, 1) * 100) + '%';
    requestAnimationFrame(frame);
  }

  function fit() {
    var s = Math.min(window.innerWidth / 1920, window.innerHeight / 1080);
    STAGE.style.transform = 'scale(' + s + ')';
  }

  window.startAt = function (t0) {
    manualT = null;
    base = performance.now() - t0 * 1000;
    if (!running) { running = true; requestAnimationFrame(frame); }
  };
  // test-only: freeze the clock at t (used for still checks, not by the recording)
  window.seekTo = function (t) {
    manualT = t;
    if (!running) { running = true; requestAnimationFrame(frame); }
  };
  window.getClock = function () {
    if (!running) return null;
    return manualT !== null ? manualT : (performance.now() - base) / 1000;
  };

  // debug only (used by the smoke check): render every sentence once, near its end
  window.__renderAll = function () {
    entries.forEach(function (e, i) { enter(i); update(e, (e.end - e.start) * 0.9); });
    return entries.length;
  };

  fit();
  window.addEventListener('resize', fit);
  enter(0);
  window.__ready = true;
})();
