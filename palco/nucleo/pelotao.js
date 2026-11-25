/* pelotao.js · um THREE.Points por população; cada ponto = uma pessoa real (§1.1, §7.4).
   Estado = interpolação entre dois "quadros" (pos, cor, tamanho+forma). Trocar de formação = trocar o par (sem custo por quadro).
   Formas: 0 disco · 1 anel vazado · 2 pessoinha · 3 disco com contorno (holdout) · 4 pessoinha vazada */
(function () {
  const VTZ = window.VTZ, T = window.THREE;

  VTZ.Q = function (n) {
    const q = { n, pos: new Float32Array(n * 3), cor: new Float32Array(n * 3), tf: new Float32Array(n * 2) };
    q.p = (i, x, y, z) => { q.pos[i * 3] = x; q.pos[i * 3 + 1] = y; q.pos[i * 3 + 2] = z; return q; };
    q.c = (i, rgb) => { q.cor[i * 3] = rgb[0]; q.cor[i * 3 + 1] = rgb[1]; q.cor[i * 3 + 2] = rgb[2]; return q; };
    q.t = (i, tam, forma) => { q.tf[i * 2] = tam; q.tf[i * 2 + 1] = forma || 0; return q; };
    q.copia = () => { const c = VTZ.Q(n); c.pos.set(q.pos); c.cor.set(q.cor); c.tf.set(q.tf); return c; };
    q.todos = (rgb, tam, forma) => { for (let i = 0; i < n; i++) { q.c(i, rgb); q.t(i, tam, forma); } return q; };
    return q;
  };

  const VS = `
  attribute vec3 aPosA, aPosB, aCorA, aCorB; attribute vec2 aTFA, aTFB; attribute float aAtraso, aScore, aGrupo, aId;
  uniform float uMix, uCorMix, uSpread, uArco, uTempo, uRespiro, uPx, uAlfa, uHalo, uFogD, uTamG;
  uniform vec4 uCorte; uniform vec3 uCorteCor1, uCorteCor2; uniform vec2 uMask;
  varying vec3 vCor; varying float vForma, vAlfa, vHaloK;
  float ez(float x){ return x<0.5 ? 4.*x*x*x : 1.-pow(-2.*x+2.,3.)/2.; }
  float bit(float m, float g){ return mod(floor(m/exp2(g)+0.001), 2.); }
  void main(){
    float sp = max(uSpread, 0.0001);
    float m = ez(clamp((uMix - aAtraso*uSpread)/(1.-uSpread),0.,1.));
    float cm = clamp((uCorMix - aAtraso*uSpread)/(1.-uSpread),0.,1.);
    vec3 p = mix(aPosA, aPosB, m); p.y += uArco*4.*m*(1.-m);
    p.y += uRespiro*0.3*sin(6.2831853*0.2*uTempo/1000. + aId*2.39996);
    vec3 c = mix(aCorA, aCorB, cm); float tam = mix(aTFA.x, aTFB.x, cm); float forma = cm<0.5 ? aTFA.y : aTFB.y;
    if (uCorte.y>0. && aScore>=uCorte.x && bit(uMask.x, aGrupo)>0.5) c = mix(c, uCorteCor1, uCorte.y);
    if (uCorte.w>0. && aScore>=uCorte.z && bit(uMask.y, aGrupo)>0.5){ c = mix(c, uCorteCor2, uCorte.w); tam *= 1.+0.25*uCorte.w; }
    vec4 mv = modelViewMatrix*vec4(p,1.); float d = max(-mv.z, 1.);
    float halo = (uHalo>0.5 && forma<1.5) ? 2.2 : 1.12;
    float px = tam*uTamG*uPx/d;
    gl_PointSize = tam>0.001 ? max(px*halo, 2.0) : 0.;
    vHaloK = halo; vCor = c; vForma = forma;
    vAlfa = uAlfa*exp(-pow(uFogD*d,2.))*step(0.001,tam)*clamp(px/1.2,0.35,1.);
    gl_Position = projectionMatrix*mv;
  }`;
  const FS = `
  uniform float uAditivo; varying vec3 vCor; varying float vForma, vAlfa, vHaloK;
  void main(){
    vec2 q = gl_PointCoord*2.-1.; q.y = -q.y; q *= vHaloK;
    float r = length(q); float aa = 0.06*vHaloK + 0.05; float a = 0.; vec3 n = vec3(0.,0.,1.);
    int f = int(vForma+0.5); vec3 col = vCor;
    if (f==2 || f==4){
      float hc = length(q-vec2(0.,0.56))-0.34;
      vec2 bq = q-vec2(0.,-0.40); vec2 bd = abs(bq)-vec2(0.28,0.42); float body = length(max(bd,0.))+min(max(bd.x,bd.y),0.)-0.16;
      float sd = min(hc, body);
      a = 1.-smoothstep(-aa, aa, sd);
      if (f==4) a *= smoothstep(-0.20-aa, -0.20+aa, sd);
      n = normalize(vec3(q*0.5, 1.));
    } else {
      a = 1.-smoothstep(1.-aa, 1.+aa, r);
      if (f==1) a *= smoothstep(0.5-aa, 0.5+aa, r);
      n = vec3(q, sqrt(max(0.,1.-r*r)));
      if (f==3 && r>0.66) col = vec3(0.933,0.953,0.945);
    }
    float luz = 0.74 + 0.36*max(dot(normalize(n), normalize(vec3(-0.4,0.8,0.6))),0.);
    float h = (vHaloK>1.5) ? 0.18*(1.-smoothstep(1.,2.2,r))*step(1.,r) : 0.;
    float A = max(a, h)*vAlfa;
    if (A < 0.004) discard;
    vec3 C = a>=h ? col*luz : vCor;
    gl_FragColor = vec4(C*A, A*(1.-uAditivo));
  }`;

  VTZ.Pelotao = function (mundo, n, opt) {
    opt = opt || {};
    const geo = new T.BufferGeometry();
    const at = {};
    const mk = (nome, it, arr) => { const a = new T.BufferAttribute(arr || new Float32Array(n * it), it); a.setUsage(T.DynamicDrawUsage); geo.setAttribute(nome, a); at[nome] = a; return a; };
    mk('position', 3); mk('aPosA', 3); mk('aPosB', 3); mk('aCorA', 3); mk('aCorB', 3); mk('aTFA', 2); mk('aTFB', 2);
    mk('aAtraso', 1); mk('aScore', 1); mk('aGrupo', 1);
    const ids = new Float32Array(n); for (let i = 0; i < n; i++) ids[i] = i; mk('aId', 1, ids);
    const u = {
      uMix: { value: 0 }, uCorMix: { value: 0 }, uSpread: { value: 0.3 }, uArco: { value: 0 }, uTempo: mundo.tempo, uRespiro: { value: 1 },
      uPx: { value: 500 }, uAlfa: { value: 1 }, uHalo: { value: 1 }, uFogD: { value: 0.0011 }, uTamG: { value: 1 }, uAditivo: { value: 0 },
      uCorte: { value: new T.Vector4(2, 0, 2, 0) }, uCorteCor1: { value: new T.Vector3(...VTZ.rgb(VTZ.COR.vital)) },
      uCorteCor2: { value: new T.Vector3(...VTZ.rgb(VTZ.COR.sol)) }, uMask: { value: new T.Vector2(0, 0) },
    };
    const mat = new T.ShaderMaterial({ uniforms: u, vertexShader: VS, fragmentShader: FS, transparent: true, depthWrite: false, depthTest: true });
    mat.blending = T.CustomBlending; mat.blendSrc = T.OneFactor; mat.blendDst = T.OneMinusSrcAlphaFactor;
    const pts = new T.Points(geo, mat); pts.frustumCulled = false; pts.renderOrder = opt.ordem || 2;
    mundo.cena.add(pts);
    const vinc = {};
    function bind(nome, arr) { if (vinc[nome] === arr) return; vinc[nome] = arr; const a = at[nome]; a.array = arr; a.needsUpdate = true; }
    const P = {
      n, pts, u, geo,
      vazio() { const q = VTZ.Q(n); return q; },
      /* estado completo: quadro A → B, mix de posição, mix de aparência, arco */
      par(qA, qB, mix, corMix, arco) {
        bind('aPosA', qA.pos); bind('aPosB', qB.pos); bind('aCorA', qA.cor); bind('aCorB', qB.cor); bind('aTFA', qA.tf); bind('aTFB', qB.tf);
        u.uMix.value = mix; u.uCorMix.value = corMix == null ? mix : corMix; u.uArco.value = arco || 0;
        P._ult = { qA, qB, mix };
        pts.visible = true;
      },
      parado(q) { P.par(q, q, 1, 1, 0); },
      ordem(arr) { bind('aAtraso', arr); },
      dados(score, grupo) { if (score) bind('aScore', score); if (grupo) bind('aGrupo', grupo); },
      corte(i, v, on, mask, cor) {
        const c = u.uCorte.value;
        if (i === 1) { c.x = v; c.y = on; if (mask != null) u.uMask.value.x = mask; if (cor) u.uCorteCor1.value.set(...VTZ.rgb(cor)); }
        else { c.z = v; c.w = on; if (mask != null) u.uMask.value.y = mask; if (cor) u.uCorteCor2.value.set(...VTZ.rgb(cor)); }
      },
      semCortes() { u.uCorte.value.y = 0; u.uCorte.value.w = 0; },
      alfa(v) { u.uAlfa.value = v; pts.visible = v > 0.001; },
      esconder() { pts.visible = false; },
      /* quadro dominante do estado atual (para a viagem entre cenas da aula) */
      estado() { const l = P._ult; return pts.visible && l ? (l.mix >= 0.5 ? l.qB : l.qA) : null; },
      atualizarPx() { u.uPx.value = mundo.pxPorUnidade(); },
    };
    const z = VTZ.Q(n); P.par(z, z, 0, 0); P.ordem(new Float32Array(n)); P.dados(new Float32Array(n), new Float32Array(n));
    pts.visible = false;
    return P;
  };

  /* ---------- formações (funções puras: índices → posições) ---------- */
  const F = (VTZ.formas = {});
  /* nuvem elíptica determinística (espiral áurea + ruído por id) */
  F.nuvem = function (q, idx, c, rx, ry, rz, semente) {
    const m = idx.length, ga = Math.PI * (3 - Math.sqrt(5));
    for (let k = 0; k < m; k++) {
      const i = idx[k], t = (k + 0.5) / m, r = Math.sqrt(t), th = k * ga;
      const h = VTZ.hash(i, semente || 1), h2 = VTZ.hash(i, (semente || 1) + 7);
      const y = (h - 0.5) * 2 * ry * (1 - 0.6 * r) + ry * 0.15;
      q.p(i, c[0] + r * Math.cos(th) * rx + (h2 - 0.5) * 2, c[1] + Math.max(-ry * 0.2, y), c[2] + r * Math.sin(th) * rz + (h - 0.5) * 2);
    }
    return q;
  };
  /* grade num plano: colunas × linhas, em xz (deitada) ou xy (em pé) */
  F.grade = function (q, idx, o, cols, passo, emPe, passoZ) {
    for (let k = 0; k < idx.length; k++) {
      const cx = k % cols, ln = Math.floor(k / cols);
      if (emPe) q.p(idx[k], o[0] + cx * passo, o[1] + ln * (passoZ || passo), o[2]);
      else q.p(idx[k], o[0] + cx * passo, o[1], o[2] + ln * (passoZ || passo));
    }
    return q;
  };
  /* bloco 3D: largura × profundidade por camada, altura cresce */
  F.bloco = function (q, idx, o, larg, prof, passo) {
    const porCamada = larg * prof;
    for (let k = 0; k < idx.length; k++) {
      const c = Math.floor(k / porCamada), r = k % porCamada;
      q.p(idx[k], o[0] + (r % larg) * passo, o[1] + c * passo, o[2] + Math.floor(r / larg) * passo);
    }
    return q;
  };
  /* disco em filotaxia (área = n) */
  F.disco = function (q, idx, c, passo, y) {
    const ga = Math.PI * (3 - Math.sqrt(5));
    for (let k = 0; k < idx.length; k++) {
      const r = passo * 0.56 * Math.sqrt(k + 0.5), th = k * ga;
      q.p(idx[k], c[0] + r * Math.cos(th), y || c[1], c[2] + r * Math.sin(th));
    }
    return q;
  };
  /* recolhe um conjunto num ponto (invisível): tamanho 0 */
  F.sumir = function (q, idx, c) { for (const i of idx) { q.p(i, c[0], c[1], c[2]); q.t(i, 0, 0); } return q; };
  /* índices por predicado */
  VTZ.onde = function (n, f) { const o = []; for (let i = 0; i < n; i++) if (f(i)) o.push(i); return o; };
  VTZ.ordenar = function (idx, chave) { return idx.slice().sort((a, b) => chave(a) - chave(b)); };
})();
