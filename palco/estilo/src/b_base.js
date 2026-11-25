/* B · base do palco: um renderer, pós-processamento (MSAA 4× + bloom + ACES), materiais que emitem a cor da instância,
   rótulos DOM presos a pontos 3D. Cada slide tem sua cena e sua câmera; a troca é um corte por preto. */
const B = (() => {
  const cv = $('#c3d'), PR = /leve/.test(location.hash) ? 1.25 : 2;   // #leve: máquina sem GPU dedicada
  const R = new THREE.WebGLRenderer({canvas: cv, antialias: false, powerPreference: 'high-performance'});
  R.setPixelRatio(PR); R.setSize(1920, 1080, false);
  R.shadowMap.enabled = true; R.shadowMap.type = THREE.PCFSoftShadowMap;
  R.toneMapping = THREE.ACESFilmicToneMapping; R.toneMappingExposure = 1.05;
  const comp = new ADD.EffectComposer(R);
  comp.renderTarget1.samples = 4; comp.renderTarget2.samples = 4;
  const rp = new ADD.RenderPass(new THREE.Scene(), new THREE.PerspectiveCamera());
  const bloom = new ADD.UnrealBloomPass(new THREE.Vector2(1920, 1080), .55, .75, .82);
  comp.addPass(rp); comp.addPass(bloom); comp.addPass(new ADD.OutputPass());
  const env = new THREE.PMREMGenerator(R).fromScene(new ADD.RoomEnvironment(), .04).texture;
  const FUNDO = 0x04080D;

  function cena(nevoa = .004) {
    const S = new THREE.Scene(); S.background = new THREE.Color(FUNDO); S.fog = new THREE.FogExp2(FUNDO, nevoa);
    S.environment = env; S.environmentIntensity = .28; return S;
  }
  function render(S, cam, o = {}) {
    rp.scene = S; rp.camera = cam; bloom.strength = o.bloom ?? .55; bloom.radius = o.raio ?? .75; bloom.threshold = o.limiar ?? .82;
    const p = $('#palco').style; p.setProperty('--foco-longe', (o.focoLonge ?? 520) + 'px'); p.setProperty('--foco-px', (o.focoPx ?? 5) + 'px'); p.setProperty('--foco-perto', (o.focoPerto ?? 150) + 'px');
    comp.render();
  }
  // material padrão que também EMITE a cor da instância (cor > 1 = brilha e alimenta o bloom)
  function matEmissor(par = {}, em = .85) {
    const m = new THREE.MeshStandardMaterial(Object.assign({roughness: .36, metalness: 0}, par));
    m.onBeforeCompile = sh => { sh.fragmentShader = sh.fragmentShader.replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>\n#ifdef USE_COLOR\n totalEmissiveRadiance += vColor.rgb * ${em.toFixed(2)};\n#endif`); };
    m.customProgramCacheKey = () => 'emissor' + em.toFixed(2);
    return m;
  }
  function figura() {
    const a = new THREE.CapsuleGeometry(.36, .36, 6, 16); a.translate(0, .54, 0);
    const b = new THREE.SphereGeometry(.255, 18, 14); b.translate(0, 1.43, 0);
    const g = new THREE.BufferGeometry(), pa = a.attributes, pb = b.attributes, na = pa.position.count;
    const cat = k => { const o = new Float32Array(pa[k].array.length + pb[k].array.length); o.set(pa[k].array); o.set(pb[k].array, pa[k].array.length); return o; };
    g.setAttribute('position', new THREE.BufferAttribute(cat('position'), 3)); g.setAttribute('normal', new THREE.BufferAttribute(cat('normal'), 3));
    const ia = a.index.array, ib = b.index.array, idx = new Uint32Array(ia.length + ib.length); idx.set(ia); for (let i = 0; i < ib.length; i++) idx[ia.length + i] = ib[i] + na;
    g.setIndex(new THREE.BufferAttribute(idx, 1)); return g;
  }
  function chao(S, o = {}) {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(4000, 4000), new THREE.MeshStandardMaterial({color: o.cor ?? 0x070C14, roughness: o.rug ?? .3, metalness: o.metal ?? .55, transparent: !!o.espelho, opacity: o.espelho ? (o.op ?? .8) : 1}));
    m.rotation.x = -Math.PI / 2; m.receiveShadow = true; m.renderOrder = 1; S.add(m); return m;
  }
  // instâncias com reflexo: a mesma malha espelhada sob um chão translúcido (reflexo "de palco" sem custo de Reflector)
  function instancias(S, geo, mat, n, espelho = true) {
    const M = new THREE.InstancedMesh(geo, mat, n); M.frustumCulled = false; M.renderOrder = 2;
    const cor = new Float32Array(n * 3); M.instanceColor = new THREE.InstancedBufferAttribute(cor, 3); S.add(M);
    let Mr = null;
    if (espelho) { const mr = mat.clone(); mr.onBeforeCompile = mat.onBeforeCompile; mr.customProgramCacheKey = mat.customProgramCacheKey; mr.side = THREE.BackSide; Mr = new THREE.InstancedMesh(geo, mr, n); Mr.instanceMatrix = M.instanceMatrix; Mr.instanceColor = M.instanceColor;
      Mr.scale.y = -1; Mr.frustumCulled = false; Mr.renderOrder = 0; S.add(Mr); }
    return {M, Mr, mx: M.instanceMatrix.array, cor, atualiza() { M.instanceMatrix.needsUpdate = true; M.instanceColor.needsUpdate = true; }};
  }
  // rótulos DOM ancorados
  const v = new THREE.Vector3();
  function ancora(el, p, cam, dx = 0, dy = 0, alinh = '-50%,-100%') {
    v.copy(p).project(cam); const x = (v.x * .5 + .5) * 1920 + dx, y = (-v.y * .5 + .5) * 1080 + dy;
    el.style.transform = `translate(${x.toFixed(1)}px,${y.toFixed(1)}px) translate(${alinh})`; return [x, y];
  }
  function rotulo(pai, html, cls = '') { const e = document.createElement('div'); e.className = 'anc ' + cls; e.innerHTML = html; pai.appendChild(e); return e; }
  const C = h => { const c = new THREE.Color(h); return [c.r, c.g, c.b]; };
  const mix3 = (o, i, a, b, w, k = 1) => { o[i] = (a[0] + (b[0] - a[0]) * w) * k; o[i + 1] = (a[1] + (b[1] - a[1]) * w) * k; o[i + 2] = (a[2] + (b[2] - a[2]) * w) * k; };
  const bo = $('#blackout');
  function aoPintar(T, deck) {
    let dip = 0; const TR = 1100;
    for (let i = 0; i < deck.slides.length - 1; i++) { const x = (T - deck.slides[i].T1) / TR; if (x > 0 && x < 1) dip = E.io(1 - Math.abs(2 * x - 1)); }
    bo.style.opacity = dip;
  }
  const ativo = c => c.ent >= .5 && c.sai < .5;
  return {R, env, cena, render, matEmissor, figura, chao, instancias, ancora, rotulo, C, mix3, aoPintar, ativo};
})();
