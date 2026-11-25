/* Palco 3D: um renderer para a capa e para a janela de palco (MSAA 4× + bloom + ACES). Sem WebGL, a MESMA cena é desenhada em Canvas 2D
   (mesmas posições, mesma câmera, mesmos rótulos DOM): nenhum pôster, nenhum texto duplicado, nenhum erro. */
const CENAS = {};
const D = VZ.dados();
const {clamp, lerp, E, seg, fmt, hash, $, $$, svg, html} = VZ;
const P3 = (() => {
  const cv = $('#c3d'), c2 = $('#c2d'), PR = /leve/.test(location.hash) ? 1.25 : 2, FUNDO = 0x04080D;
  let gl = !/semwebgl/.test(location.hash) && (() => { try { const t = document.createElement('canvas'); return !!(t.getContext('webgl2') || t.getContext('webgl')); } catch (e) { return false; } })();
  let R = null, comp = null, rp = null, bloom = null, env = null;
  if (gl) {
    try {
      R = new THREE.WebGLRenderer({canvas: cv, antialias: false, powerPreference: 'high-performance'});
      R.setPixelRatio(PR); R.setSize(1920, 1080, false); R.toneMapping = THREE.ACESFilmicToneMapping; R.toneMappingExposure = 1.05;
      comp = new ADD.EffectComposer(R); comp.renderTarget1.samples = 4; comp.renderTarget2.samples = 4;
      rp = new ADD.RenderPass(new THREE.Scene(), new THREE.PerspectiveCamera()); bloom = new ADD.UnrealBloomPass(new THREE.Vector2(1920, 1080), .34, .6, .9);
      comp.addPass(rp); comp.addPass(bloom); comp.addPass(new ADD.OutputPass());
      env = new THREE.PMREMGenerator(R).fromScene(new ADD.RoomEnvironment(), .04).texture;
    } catch (e) { gl = false; R = null; }
  }
  if (!gl) { document.body.classList.add('sem-webgl'); c2.width = 1920; c2.height = 1080; }
  function cena(nevoa = .004) { const S = new THREE.Scene(); S.background = new THREE.Color(FUNDO); S.fog = new THREE.FogExp2(FUNDO, nevoa); if (env) { S.environment = env; S.environmentIntensity = .16; } S.userData.inst = []; return S; }
  function matEmissor(par = {}, em = .4) {
    const m = new THREE.MeshStandardMaterial(Object.assign({roughness: .3, metalness: 0}, par));
    m.onBeforeCompile = sh => { sh.fragmentShader = sh.fragmentShader.replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>\n#ifdef USE_COLOR\n totalEmissiveRadiance += vColor.rgb * ${em.toFixed(2)};\n#endif`); };
    m.customProgramCacheKey = () => 'emissor' + em.toFixed(2); return m;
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
  function chao(S, op = .8) {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(4000, 4000), new THREE.MeshStandardMaterial({color: 0x04070c, roughness: .92, metalness: 0, transparent: true, opacity: op}));
    m.rotation.x = -Math.PI / 2; m.renderOrder = 1; S.add(m); return m;
  }
  // instâncias com reflexo de palco (mesma malha espelhada sob o chão translúcido); larg/alt servem ao desenho 2D
  function instancias(S, geo, mat, n, o = {}) {
    const M = new THREE.InstancedMesh(geo, mat, n); M.frustumCulled = false; M.renderOrder = 2;
    const cor = new Float32Array(n * 3); M.instanceColor = new THREE.InstancedBufferAttribute(cor, 3); S.add(M);
    if (o.espelho !== false) { const mr = mat.clone(); mr.onBeforeCompile = mat.onBeforeCompile; mr.customProgramCacheKey = mat.customProgramCacheKey; mr.side = THREE.BackSide;
      const Mr = new THREE.InstancedMesh(geo, mr, n); Mr.instanceMatrix = M.instanceMatrix; Mr.instanceColor = M.instanceColor; Mr.scale.y = -1; Mr.frustumCulled = false; Mr.renderOrder = 0; S.add(Mr); }
    const g = {M, mx: M.instanceMatrix.array, cor, n, larg: o.larg ?? .55, alt: o.alt ?? 1.7, rev: !!o.rev, atualiza() { M.instanceMatrix.needsUpdate = true; M.instanceColor.needsUpdate = true; }};
    S.userData.inst.push(g); return g;
  }
  const vp = new THREE.Matrix4(), v = new THREE.Vector3();
  function render2d(S, cam) {
    const ctx = c2.getContext('2d'); ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.fillStyle = '#04080D'; ctx.fillRect(0, 0, 1920, 1080);
    cam.updateMatrixWorld(); cam.matrixWorldInverse.copy(cam.matrixWorld).invert(); vp.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse);
    const e = vp.elements, f = 540 * cam.projectionMatrix.elements[5], gm = x => Math.round(235 * Math.pow(clamp(x), .5));
    for (const g of S.userData.inst) {
      const {mx, cor, n, larg, alt} = g;
      for (let q = 0; q < n; q++) {
        const i = g.rev ? n - 1 - q : q, o = i * 16, sy = mx[o + 5]; if (sy < .02) continue;
        const x = mx[o + 12], y = mx[o + 13], z = mx[o + 14], w = e[3] * x + e[7] * y + e[11] * z + e[15]; if (w < 1) continue;
        const px = ((e[0] * x + e[4] * y + e[8] * z + e[12]) / w * .5 + .5) * 1920, py = (-(e[1] * x + e[5] * y + e[9] * z + e[13]) / w * .5 + .5) * 1080, k = f / w, lw = Math.max(1.2, larg * mx[o] * k), lh = Math.max(1.2, alt * sy * k);
        ctx.fillStyle = `rgb(${gm(cor[i * 3])},${gm(cor[i * 3 + 1])},${gm(cor[i * 3 + 2])})`; ctx.fillRect(px - lw / 2, py - lh, lw, lh);
      }
    }
    if (S.userData.extra2d) S.userData.extra2d(ctx, p => { v.copy(p).project(cam); return [(v.x * .5 + .5) * 1920, (-v.y * .5 + .5) * 1080]; });
  }
  function render(S, cam, o = {}) {
    if (!gl) return render2d(S, cam);
    rp.scene = S; rp.camera = cam; bloom.strength = o.bloom ?? .34; bloom.radius = o.raio ?? .6; bloom.threshold = o.limiar ?? .9; comp.render();
  }
  function ancora(el, p, cam, dx = 0, dy = 0, alinh = '-50%,-100%', ox = 0, oy = 0) {
    v.copy(p).project(cam); const x = (v.x * .5 + .5) * 1920 + dx - ox, y = (-v.y * .5 + .5) * 1080 + dy - oy;
    el.style.transform = `translate(${x.toFixed(1)}px,${y.toFixed(1)}px) translate(${alinh})`; return [x, y];
  }
  const rotulo = (pai, h, cls = '') => html(pai, 'div', 'anc ' + cls, h);
  return {get gl() { return gl; }, cena, render, matEmissor, figura, chao, instancias, ancora, rotulo};
})();
