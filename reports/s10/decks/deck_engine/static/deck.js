/* Motor de slides Vitaliza: navegação, índice, modo apresentador, animações, nuvem da capa (WebGL cru, sem lib). */
(function () {
  'use strict';
  var root = document.documentElement;
  var qs = new URLSearchParams(location.search);
  var PRINT = qs.has('print');
  if (PRINT) root.classList.add('print');
  if (qs.has('qa')) root.classList.add('qa');
  var stage = document.getElementById('stage');
  var slides = Array.prototype.slice.call(document.querySelectorAll('.slide'));
  var cur = -1;
  var reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  function fit() {
    if (PRINT) return;
    var vp = document.getElementById('viewport');
    var s = Math.min(vp.clientWidth / 1920, vp.clientHeight / 1080);
    stage.style.transform = 'scale(' + s + ')';
    window.__stageScale = s;
  }
  window.addEventListener('resize', fit);

  function play(sl) {
    sl.classList.remove('play');
    void sl.offsetWidth;
    if (!reduce) sl.classList.add('play');
  }

  function show(i, dir) {
    i = Math.max(0, Math.min(slides.length - 1, i));
    if (i === cur) return;
    var prev = slides[cur];
    if (prev) prev.classList.remove('active', 'enter-next', 'enter-prev', 'play');
    cur = i;
    var sl = slides[i];
    sl.classList.add('active');
    if (!reduce && dir) sl.classList.add(dir > 0 ? 'enter-next' : 'enter-prev');
    play(sl);
    history.replaceState(null, '', '#' + (i + 1));
    document.getElementById('counter').textContent = (i + 1) + ' / ' + slides.length;
    document.getElementById('hud').firstElementChild.style.width = ((i + 1) / slides.length * 100) + '%';
    updatePresenter();
    markIndex();
    if (window.__cover) window.__cover.visible(sl.classList.contains('cover'));
  }
  function next() { show(cur + 1, 1); }
  function prev() { show(cur - 1, -1); }

  /* ---------- índice ---------- */
  var idx = document.getElementById('index');
  function buildIndex() {
    var g = idx.querySelector('.grid');
    slides.forEach(function (s, i) {
      var b = document.createElement('button');
      b.innerHTML = '<b>' + (i + 1) + ' · ' + (s.dataset.tag || '') + '</b>' + (s.dataset.title || '');
      b.addEventListener('click', function () { toggleIndex(false); show(i, i > cur ? 1 : -1); });
      g.appendChild(b);
    });
  }
  function markIndex() {
    var bs = idx.querySelectorAll('button');
    for (var i = 0; i < bs.length; i++) bs[i].classList.toggle('cur', i === cur);
  }
  function toggleIndex(v) { idx.classList.toggle('open', v === undefined ? !idx.classList.contains('open') : v); }

  /* ---------- apresentador ---------- */
  var t0 = Date.now(), pres = document.getElementById('presenter');
  function updatePresenter() {
    if (!document.body.classList.contains('presenter')) return;
    var s = slides[cur], n = s.querySelector('.notes');
    pres.querySelector('.nt').innerHTML = n ? n.innerHTML : '<p>(sem notas)</p>';
    var nx = slides[cur + 1];
    pres.querySelector('.nx').textContent = nx ? 'Próximo: ' + (nx.dataset.title || '') : 'Fim do deck';
    pres.querySelector('.pn').textContent = 'Slide ' + (cur + 1) + ' de ' + slides.length;
  }
  function togglePresenter() {
    document.body.classList.toggle('presenter');
    t0 = Date.now();
    updatePresenter(); fit();
  }
  setInterval(function () {
    var el = pres.querySelector('.clk'); if (!el) return;
    var s = Math.floor((Date.now() - t0) / 1000), m = Math.floor(s / 60);
    el.textContent = (m < 10 ? '0' : '') + m + ':' + (s % 60 < 10 ? '0' : '') + (s % 60);
  }, 1000);
  new ResizeObserver(function () { fit(); }).observe(document.getElementById('viewport'));

  document.addEventListener('keydown', function (e) {
    if (e.metaKey || e.ctrlKey || e.altKey) return;
    var k = e.key;
    if (k === 'ArrowRight' || k === 'ArrowDown' || k === 'PageDown' || k === ' ' || k === 'Enter') { e.preventDefault(); next(); }
    else if (k === 'ArrowLeft' || k === 'ArrowUp' || k === 'PageUp' || k === 'Backspace') { e.preventDefault(); prev(); }
    else if (k === 'Home') show(0, -1);
    else if (k === 'End') show(slides.length - 1, 1);
    else if (k === 'n' || k === 'N') togglePresenter();
    else if (k === 'o' || k === 'O') toggleIndex();
    else if (k === 'Escape') toggleIndex(false);
    else if (k === 'f' || k === 'F') { if (document.fullscreenElement) document.exitFullscreen(); else root.requestFullscreen && root.requestFullscreen(); }
  });
  stage.addEventListener('click', function (e) {
    if (e.target.closest('a,button')) return;
    var r = stage.getBoundingClientRect();
    if ((e.clientX - r.left) / r.width < 0.28) prev(); else next();
  });
  var tx = null;
  stage.addEventListener('touchstart', function (e) { tx = e.touches[0].clientX; }, { passive: true });
  stage.addEventListener('touchend', function (e) {
    if (tx === null) return;
    var dx = e.changedTouches[0].clientX - tx; tx = null;
    if (Math.abs(dx) > 50) { dx < 0 ? next() : prev(); }
  });

  /* ---------- nuvem da capa: 14.753 pontos, WebGL cru ---------- */
  function initCloud() {
    var canvas = document.getElementById('cloud-gl');
    var data = window.__CLOUD;
    if (!canvas || !data) return;
    var gl = null;
    try { gl = canvas.getContext('webgl', { antialias: true, alpha: false }); } catch (e) { gl = null; }
    if (!gl) { root.classList.add('nowebgl'); return; }
    var vs = 'attribute vec3 p0;attribute vec3 p1;attribute float g;attribute float r;uniform float t;uniform float rot;uniform float asp;uniform float sz;' +
      'varying float vg;varying float vr;void main(){float e=t*t*(3.0-2.0*t);vec3 p=mix(p0,p1,clamp(e*1.15-r*0.15,0.0,1.0));' +
      'float c=cos(rot),s=sin(rot);vec3 r0=vec3(p.x*c+p.z*s,p.y,-p.x*s+p.z*c);vec3 q=vec3(r0.x,r0.y*0.55-r0.z*0.835,r0.y*0.835+r0.z*0.55);float k=1.0/(1.9-q.z*0.55);' +
      'gl_Position=vec4(q.x*k/asp,q.y*k,0.0,1.0);gl_PointSize=sz*k*(g>0.5&&g<1.5?1.9:1.0)*(0.8+r*0.5);vg=g;vr=r;}';
    var fs = 'precision mediump float;varying float vg;varying float vr;void main(){vec2 d=gl_PointCoord-0.5;float a=smoothstep(0.5,0.18,length(d));' +
      'vec3 col=vec3(1.0,0.78,0.24);float al=0.72;if(vg>0.5&&vg<1.5){col=vec3(1.0,0.36,0.28);al=1.0;}else if(vg>1.5){col=vec3(0.52,0.6,0.64);al=0.30;}' +
      'gl_FragColor=vec4(col,al*a);}';
    function sh(type, src) { var s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s); if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s)); return s; }
    var prog;
    try { prog = gl.createProgram(); gl.attachShader(prog, sh(gl.VERTEX_SHADER, vs)); gl.attachShader(prog, sh(gl.FRAGMENT_SHADER, fs)); gl.linkProgram(prog); if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) throw new Error('link'); }
    catch (e) { root.classList.add('nowebgl'); return; }
    canvas.addEventListener('webglcontextlost', function (ev) { ev.preventDefault(); root.classList.add('nowebgl'); });
    gl.useProgram(prog);
    var seed = 20260930; function rnd() { seed = (seed * 1664525 + 1013904223) >>> 0; return seed / 4294967296; }
    function gauss() { return (rnd() + rnd() + rnd() + rnd() - 2) / 2; }
    var g0 = data.groups[0], g1 = data.groups[1], g2 = data.groups[2], N = g0 + g1 + g2;
    var P0 = new Float32Array(N * 3), P1 = new Float32Array(N * 3), G = new Float32Array(N), Rr = new Float32Array(N);
    for (var i = 0; i < N; i++) {
      var grp = i < g0 ? 0 : (i < g0 + g1 ? 1 : 2);
      G[i] = grp; Rr[i] = rnd();
      var u = rnd() * 2 - 1, th = rnd() * 6.2832, rr = Math.cbrt(rnd()) * 0.62, sq = Math.sqrt(1 - u * u);
      P0[i * 3] = rr * sq * Math.cos(th); P0[i * 3 + 1] = rr * u; P0[i * 3 + 2] = rr * sq * Math.sin(th);
      var x, y, z;
      if (grp === 0) { var a = rnd() * 6.2832, rad = Math.sqrt(rnd()) * 0.78; x = rad * Math.cos(a); z = rad * Math.sin(a) * 0.9; y = gauss() * 0.05 - 0.02; }
      else if (grp === 1) { var a1 = rnd() * 6.2832, rd = 0.2 + gauss() * 0.012; x = 0.52 + rd * Math.cos(a1); y = 0.50 + rd * Math.sin(a1) * 0.9; z = 0.25 + gauss() * 0.01; }
      else { x = -0.56 + gauss() * 0.16; y = -0.52 + gauss() * 0.1; z = -0.2 + gauss() * 0.1; }
      P1[i * 3] = x; P1[i * 3 + 1] = y; P1[i * 3 + 2] = z;
    }
    function buf(arr, name, size) { var b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, arr, gl.STATIC_DRAW); var l = gl.getAttribLocation(prog, name); gl.enableVertexAttribArray(l); gl.vertexAttribPointer(l, size, gl.FLOAT, false, 0, 0); }
    buf(P0, 'p0', 3); buf(P1, 'p1', 3); buf(G, 'g', 1); buf(Rr, 'r', 1);
    var uT = gl.getUniformLocation(prog, 't'), uRot = gl.getUniformLocation(prog, 'rot'), uAsp = gl.getUniformLocation(prog, 'asp'), uSz = gl.getUniformLocation(prog, 'sz');
    gl.enable(gl.BLEND); gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);
    var visible = false, start = 0, raf = 0;
    function size() {
      var dpr = Math.min(2, (window.devicePixelRatio || 1) * (window.__stageScale || 1));
      var w = Math.round(canvas.clientWidth * dpr), h = Math.round(canvas.clientHeight * dpr);
      if (canvas.width !== w || canvas.height !== h) { canvas.width = w; canvas.height = h; gl.viewport(0, 0, w, h); }
      return dpr;
    }
    function frame(ts) {
      if (!visible) { raf = 0; return; }
      var dpr = size();
      if (!start) start = ts;
      var el = (ts - start) / 1000, t = reduce ? 1 : Math.min(1, Math.max(0, (el - 0.9) / 2.6));
      gl.clearColor(0.051, 0.106, 0.165, 1); gl.clear(gl.COLOR_BUFFER_BIT);
      gl.uniform1f(uT, t); gl.uniform1f(uRot, reduce ? 0.35 : 0.35 + Math.sin(el * 0.25) * 0.28);
      gl.uniform1f(uAsp, canvas.width / canvas.height); gl.uniform1f(uSz, 4.2 * dpr);
      gl.drawArrays(gl.POINTS, 0, N);
      raf = requestAnimationFrame(frame);
    }
    window.__cover = { visible: function (v) { visible = v; if (v) { start = 0; if (!raf) raf = requestAnimationFrame(frame); } } };
    window.__coverReady = true;
  }

  window.__go = function (i) { cur = -1; show(i, 0); };
  /* ---------- init ---------- */
  fit();
  buildIndex();
  var h = parseInt((location.hash || '').replace('#', ''), 10);
  if (PRINT) {
    slides.forEach(function (s) { s.classList.add('active'); });
    document.fonts && document.fonts.ready.then(function () { document.body.setAttribute('data-ready', '1'); });
  } else {
    try { initCloud(); } catch (e) { root.classList.add('nowebgl'); }
    show(isNaN(h) ? 0 : h - 1, 0);
    document.fonts && document.fonts.ready.then(function () { document.body.setAttribute('data-ready', '1'); });
  }
})();
