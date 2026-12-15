/* prompt.js · vídeo 4.2 (2D). O espectador entende: "a IA só escreve: o prompt tem uma parte fixa (voz, regras, proibições) e slots
   preenchidos com categorias e fatos do treino; score e risco nunca são citados; trocar um atributo muda o texto, não a oferta;
   travas automáticas conferem cada mensagem, o que falha vira template; custa centavos e não guarda dado pessoal".
   Mapeamento: documento = o prompt (cinza = fixo; slots coloridos = variável) · fichas que saem do pino = atributos de C1 ·
   cadeado = não citar · e-mail que se digita = mensagem real do cliente-fio (msg_fio) · linha = número do assunto ligado ao fato ·
   luzes = guardrails · mosaico = as mensagens do lote (verde = aprovada de primeira; cinza = template seguro). */
(function () {
  const VTZ = window.VTZ;
  VTZ.cenasAula.prompt = function (ctx) {
    const passos = VTZ.mkPassos([['dolly', 2400], ['blocos.1', 2400], ['blocos.2', 2400], ['blocos.3', 2600]].concat([...Array(6).keys()].map((k) => ['slots.' + (k + 1), 2400]),
      [['mensagem.1', 3600], ['mensagem.2', 2200]], [...Array(12).keys()].map((k) => ['guardrails.' + (k + 1), 2400]), [['regra@5.5', 2400]])), pp = {}; passos.forEach((p) => (pp[p.id] = p));
    const u = VTZ.passos(passos), k = (id, t) => (t < pp[id].ini ? 0 : t >= pp[id].fim ? 1 : u(t, id)), em = (id, t) => t >= pp[id].ini && t < pp[id].fim;
    const N = (c) => VTZ.num(c, '');
    const fx = { seg: N('msg_fio.prompt.segmento'), fase: N('msg_fio.prompt.fase'), risco: N('msg_fio.prompt.faixa_risco'), of: N('msg_fio.prompt.oferta'), canal: N('msg_fio.prompt.canal'), tom: N('msg_fio.prompt.tom'),
      v0: N('msg_fio.prompt.var0'), v1: N('msg_fio.prompt.var1'), fator: N('msg_fio.prompt.fator'), ass: N('msg_fio.assunto'), txt: String(N('msg_fio.texto')), cta: N('msg_fio.cta') };
    const G = { n: VTZ.num('genai_v2.n_mensagens', 2580), ap: VTZ.num('genai_v2.aprovacao_1a', 0.77), tp: VTZ.num('genai_v2.taxa_template', 0.17), mil: VTZ.num('genai_v2.custo_por_mil_brl', 2.42) };
    const D = VTZ.d2(ctx), card = (html, css) => D.el(html, Object.assign({ width: '540px' }, css), 'a2d-card');
    const pino = D.el('<svg width="60" height="90"><line x1="30" y1="40" x2="30" y2="88" stroke="#EEF3F1" stroke-width="4"/><circle cx="30" cy="26" r="22" fill="#FF7563"/></svg><b style="display:block;text-align:center">C1</b>', { left: '20px', top: '560px' });
    const doc = card('<small>prompt</small><div class="fixo" style="margin:10px 0 14px;padding:12px;border-radius:10px;background:#24364A;font:500 24px/30px var(--f);color:#A9B8C4">voz da marca · regras · proibições:<br>sem culpa, sem urgência falsa, sem saúde, sem dado pessoal</div><div class="slots" style="display:grid;grid-template-columns:1fr 1fr;gap:8px"></div>', { left: '0px', top: '0px', height: '560px' });
    const CORES = ['#9B83F0', '#4FB3E0', '#FF7563', '#FFD25E', '#1FD69B', '#E571A8', '#EEF3F1'], NOMES = ['segmento', 'fase', 'risco', 'oferta', 'canal', 'tom', 'fatos'];
    const VAL = [fx.seg, fx.fase, fx.risco, fx.of, fx.canal, fx.tom, fx.v0 + '<br>' + fx.v1 + '<br>fator: ' + fx.fator];
    const slots = NOMES.map((nm, j) => { const e = document.createElement('div'); e.style.cssText = `border:2px dashed ${CORES[j]};border-radius:10px;padding:6px 10px;min-height:56px;font:600 22px/26px var(--f);${j === 6 ? 'grid-column:span 2;min-height:110px' : ''}`;
      e.innerHTML = `<small style="color:${CORES[j]};font:700 20px/24px var(--f)">${nm}</small><div class="v"></div><b class="cad" style="display:none;color:#FFD25E">🔒 não citar</b>`; doc.querySelector('.slots').appendChild(e); return e; });
    const mail = card(`<small>e-mail · ${fx.canal}</small><b class="ass" style="display:block;font:800 30px/36px var(--f);margin:8px 0"></b><div class="corpo" style="font:500 24px/31px var(--f);white-space:pre-wrap;min-height:250px"></div><span class="cta" style="display:inline-block;margin-top:10px;background:#1FD69B;color:#07111C;padding:8px 18px;border-radius:10px;font:800 24px/28px var(--f)">${fx.cta}</span>`, { left: '620px', top: '0px', width: '580px' });
    const ass = mail.querySelector('.ass'), corpo = mail.querySelector('.corpo'), cta = mail.querySelector('.cta');
    const liga = D.svg(); const lig = D.no(liga, 'path', { fill: 'none', stroke: '#FFD25E', 'stroke-width': 4, 'stroke-dasharray': '8 6' });
    const GR = ['tamanho', 'oferta única', 'sem culpa', 'sem urgência falsa', 'sem saúde', 'sem dado pessoal', 'números conferem'];
    const luzes = D.el(GR.map((g) => `<span style="display:inline-flex;align-items:center;gap:8px;margin:0 14px 10px 0;font:600 24px/28px var(--f)"><i style="width:22px;height:22px;border-radius:11px;background:#24364A;display:inline-block"></i>${g}</span>`).join(''), { left: '620px', top: '600px', width: '600px' });
    const lz = [...luzes.querySelectorAll('i')];
    const mos = D.el([...Array(120).keys()].map((i) => `<i style="display:inline-block;width:34px;height:24px;margin:3px;border-radius:4px;background:#24364A"></i>`).join(''), { left: '0px', top: '80px', width: '640px' });
    const ms = [...mos.querySelectorAll('i')], nAp = Math.round(120 * G.ap), nTp = Math.round(120 * G.tp);
    const tag = D.el(`R$ ${VTZ.fmtNum(G.mil, { dec: 2 })} por mil<br><small>mensagens geradas por IA</small>`, { left: '680px', top: '120px', font: '800 40px/48px var(--fc)', background: '#FFD25E', color: '#07111C', padding: '12px 22px', borderRadius: '12px', rotate: '-6deg' });
    const selo = D.el('retenção zero · sem identificador', { left: '700px', top: '420px', font: '800 32px/38px var(--f)', background: '#1FD69B', color: '#07111C', padding: '8px 18px', borderRadius: '10px' });
    const lupa = D.el('🔍', { left: '0px', top: '0px', font: '60px/60px sans-serif' }), mao = D.el('✋', { left: '0px', top: '0px', font: '70px/70px sans-serif' });
    const tons = D.el('', { left: '300px', top: '420px', font: '800 30px/36px var(--f)', color: '#E571A8' });
    return {
      id: 'prompt', prova: 'A IA só escreve: prompt com travas, mensagem verificada, custo de centavos.', passos, cam: () => ({ alvo: [0, 0, 0], elev: 30, azim: -4, dist: 700, fov: 30 }),
      seek(t) {
        for (const p in ctx.P) ctx.P[p].esconder();
        // vídeo-resumo 5.5: 'a regra decide oferta e canal, a IA só escreve' = o prompt chega com só oferta e canal já preenchidos (pela regra)
        const r55 = VTZ.fala && VTZ.fala.cap === '5.5', reg = t >= pp['regra@5.5'].ini, kr = reg ? u(t, 'regra@5.5') : 0;
        if (reg) {
          [mail, luzes, mos, tag, selo, lupa, mao, tons].forEach((e) => D.mostra(e, 0, 0)); lig.setAttribute('opacity', 0);
          D.mostra(pino, VTZ.clamp(kr * 3), 0); pino.style.translate = (1 - VTZ.ease.viagem(VTZ.clamp(kr * 2))) * -300 + 'px 0px';
          D.mostra(doc, VTZ.clamp(kr * 3 - 0.3), 0); doc.querySelector('.fixo').style.opacity = 0;
          slots.forEach((e, j) => { const rg = j === 3 || j === 4, ch = rg ? VTZ.clamp(kr * 3 - 1.2 - (j - 3) * 0.4) : 0, v = e.querySelector('.v');
            e.style.opacity = rg ? Math.max(0.35, ch).toFixed(2) : '0.35'; VTZ.txt(v, ''); v.innerHTML = ch > 0.05 ? VAL[j] + ' <small style="color:#A9B8C4">· regra</small>' : ''; v.style.opacity = ch;
            e.style.background = ch > 0.5 ? CORES[j] + '22' : 'transparent'; e.querySelector('.cad').style.display = 'none'; e.style.outline = 'none'; });
          return;
        }
        const lote = t >= pp['guardrails.6'].ini;
        D.mostra(pino, em('dolly', t) ? u(t, 'dolly') : t < pp['mensagem.1'].ini ? 1 : 0, 0); pino.style.translate = (em('dolly', t) ? (1 - VTZ.ease.viagem(u(t, 'dolly'))) * -300 : 0) + 'px 0px';
        D.mostra(doc, lote ? 0 : k('blocos.1', t) * 2, 0); doc.querySelector('.fixo').style.opacity = k('blocos.2', t);
        slots.forEach((e, j) => { const rg = r55 && (j === 3 || j === 4); // no resumo, oferta e canal já vêm da regra desde o 1º trecho
          e.style.opacity = (rg ? 1 : r55 ? Math.max(0.35, VTZ.clamp(k('blocos.3', t) * 7 - j)) : VTZ.clamp(k('blocos.3', t) * 7 - j)).toFixed(2); const ch = rg ? 1 : VTZ.clamp(k('slots.1', t) * 6 - j) * (j < 6 ? 1 : 0) + (j === 6 ? k('slots.2', t) : 0);
          const v = e.querySelector('.v'); let html = VAL[j]; if (j === 6 && t < pp['slots.3'].ini) html = fx.v0; if (j === 5 && em('slots.5', t) && u(t, 'slots.5') > 0.5) html = 'conquista';
          VTZ.txt(v, ''); v.innerHTML = ch > 0.05 ? html : ''; v.style.opacity = ch; e.style.background = ch > 0.5 ? CORES[j] + '22' : 'transparent';
          e.querySelector('.cad').style.display = (j === 2) && t >= pp['slots.4'].ini ? 'block' : 'none'; if (j === 3) e.style.outline = t >= pp['slots.6'].ini ? '3px solid #FFD25E' : 'none'; });
        // e-mail
        const km = k('mensagem.1', t); D.mostra(mail, lote ? 0 : t >= pp['slots.5'].ini ? 1 : 0, 0);
        VTZ.txt(ass, fx.ass); const nTxt = t >= pp['mensagem.1'].ini ? Math.round(fx.txt.length * VTZ.clamp(km * 1.15)) : em('slots.5', t) || em('slots.6', t) ? fx.txt.length : 0; VTZ.txt(corpo, fx.txt.slice(0, nTxt)); cta.style.opacity = km > 0.9 ? 1 : 0;
        if (em('slots.6', t)) VTZ.txt(corpo, fx.txt.replace(/companhia/g, 'conquista').slice(0, fx.txt.length));
        const kl = em('mensagem.2', t) ? u(t, 'mensagem.2') : 0; lig.setAttribute('d', 'M640 60 C 560 60, 560 520, 60 470'); lig.setAttribute('opacity', kl); lig.setAttribute('stroke-dashoffset', (1 - kl) * 400);
        // guardrails
        D.mostra(luzes, t >= pp['guardrails.1'].ini && !lote ? 1 : 0, 0); lz.forEach((e, j) => { const on = j < 4 ? k('guardrails.2', t) * 4 - j : k('guardrails.3', t) * 3 - (j - 4); e.style.background = on > 0.5 ? '#1FD69B' : '#24364A'; });
        D.mostra(lupa, em('guardrails.4', t) ? 1 : 0, 0); D.pos(lupa, 640 + u(t, 'guardrails.4') * 480, 160 + Math.sin(u(t, 'guardrails.4') * 9) * 60);
        D.mostra(tons, em('guardrails.5', t) ? 1 : 0, 0); VTZ.txt(tons, ['turma', 'conquista', 'leveza'][Math.floor(u(t, 'guardrails.5', 'linear') * 5) % 3]);
        D.mostra(mos, lote ? 1 : 0, 0); ms.forEach((e, i) => { const a = VTZ.clamp(k('guardrails.6', t) * 1.5 - i / 160), tpl = i >= nAp && i < nAp + nTp && t >= pp['guardrails.7'].ini, refaz = t >= pp['guardrails.8'].ini && i % 9 === 0;
          e.style.background = a < 0.5 ? '#24364A' : tpl ? '#7F93A3' : refaz && em('guardrails.8', t) ? '#FFD25E' : i < nAp ? '#1FD69B' : '#FF7563'; });
        D.mostra(mao, em('guardrails.9', t) ? 1 : 0, 0); D.pos(mao, 200 + u(t, 'guardrails.9') * 200, 300 - u(t, 'guardrails.9') * 120);
        D.mostra(tag, t >= pp['guardrails.10'].ini && t < pp['guardrails.12'].fim ? k('guardrails.10', t) * 2 : 0, 0);
        D.mostra(selo, t >= pp['guardrails.11'].ini ? k('guardrails.11', t) * 2 : 0, 0);
        if (em('guardrails.12', t)) { const k12 = u(t, 'guardrails.12'); mos.style.scale = (1 - 0.7 * k12).toFixed(3); mos.style.opacity = (1 - k12).toFixed(2); }
        else { mos.style.scale = '1'; }
      },
    };
  };
})();
