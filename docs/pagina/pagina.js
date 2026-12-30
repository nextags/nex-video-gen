/* Página do nex-video-gen: abas, copiar, faixas de vídeo, comparação e conversa. */
(() => {
  const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const calmo = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const raiz = document.documentElement;

  $('#tema').onclick = () => {
    const t = raiz.dataset.tema === 'escuro' ? 'claro' : 'escuro';
    raiz.dataset.tema = t; try { localStorage.setItem('tema', t); } catch (e) {}
  };

  // copiar
  const aviso = $('#aviso'); let some;
  const avisar = t => { aviso.textContent = t; aviso.classList.add('on'); clearTimeout(some); some = setTimeout(() => aviso.classList.remove('on'), 1800); };
  // o mesmo pedido começa com / no Claude e com $ no Codex
  let ia = 'claude';
  function usar(qual) {
    ia = qual;
    $$('.qual [data-ia]').forEach(b => b.setAttribute('aria-pressed', b.dataset.ia === qual));
    $$('[data-cmd]').forEach(c => { c.textContent = (qual === 'codex' ? '$' : '/') + 'novo-video'; });
  }
  $$('.qual [data-ia]').forEach(b => b.addEventListener('click', () => {
    const codex = b.dataset.ia === 'codex', aberta = $('#instalar [role=tab][aria-selected=true]').id === 'i-i-cod';
    if (codex !== aberta) abrir($(codex ? '#i-i-cod' : '#i-i-app')); else usar(b.dataset.ia);
  }));
  async function copiar(txt) {
    if (ia === 'codex') txt = txt.replace(/^\/novo-video/, '$$novo-video');
    try { await navigator.clipboard.writeText(txt); }
    catch (e) {
      const a = document.createElement('textarea'); a.value = txt; a.style.cssText = 'position:fixed;opacity:0';
      document.body.append(a); a.select(); const ok = document.execCommand('copy'); a.remove();
      if (!ok) return avisar('Não deu para copiar. Selecione o texto.');
    }
    avisar('Copiado.');
  }
  addEventListener('click', e => { const b = e.target.closest('[data-copiar]'); if (b) copiar(b.dataset.copiar); });

  // abas
  function abrir(aba, foco) {
    const l = aba.closest('[role=tablist]');
    $$('[role=tab]', l).forEach(t => {
      const s = t === aba; t.setAttribute('aria-selected', s); t.tabIndex = s ? 0 : -1;
      $('#' + t.getAttribute('aria-controls')).hidden = !s;
    });
    if (/^[hi]-/.test(aba.id)) {                       // a escolha do topo vale para a instalação e para os pedidos, e o contrário também
      usar(aba.id.endsWith('-cod') ? 'codex' : 'claude');
      const par = $('#' + (aba.id[0] === 'h' ? aba.id.replace(/h-/g, 'i-') : aba.id.replace(/i-/g, 'h-')));
      if (par && par.getAttribute('aria-selected') !== 'true') abrir(par);
    }
    if (foco) aba.focus();
    if (l.scrollWidth > l.clientWidth) l.scrollTo({ left: aba.offsetLeft - l.clientWidth / 2 + aba.offsetWidth / 2, behavior: calmo ? 'auto' : 'smooth' });
  }
  $$('[role=tablist]').forEach(l => {
    const ts = $$('[role=tab]', l);
    l.addEventListener('click', e => { const t = e.target.closest('[role=tab]'); if (t) abrir(t); });
    l.addEventListener('keydown', e => {
      const i = ts.indexOf(document.activeElement); if (i < 0) return;
      const n = { ArrowRight: i + 1, ArrowLeft: i - 1, Home: 0, End: ts.length - 1 }[e.key];
      if (n !== undefined) { e.preventDefault(); abrir(ts[(n + ts.length) % ts.length], true); }
    });
  });
  $$('[data-abre]').forEach(a => a.addEventListener('click', () => abrir($('#' + a.dataset.abre))));

  // vídeos dos tutoriais: tocam sozinhos, sem som, só quando estão na tela
  const tocar = v => { const p = v.play(); if (p) p.catch(() => {}); };
  const olho = new IntersectionObserver(es => es.forEach(({ target: v, isIntersecting: s }) => { if (s && !calmo) tocar(v); else v.pause(); }), { threshold: .4 });
  $$('video[data-clipe]').forEach(v => { v.controls = calmo; olho.observe(v); });

  // faixas sem fim: o CSS move; aqui só tocam os vídeos que estão na tela ou chegando nela
  if (!calmo) {
    const itens = $$('.faixa video');
    const ronda = () => {
      const L = innerWidth, A = innerHeight;
      itens.forEach(v => {
        const r = v.parentElement.getBoundingClientRect(), perto = !document.hidden && r.right > -40 && r.left < L + 260 && r.bottom > -80 && r.top < A + 80;
        if (perto && v.paused) tocar(v); else if (!perto && !v.paused) v.pause();
      });
    };
    ronda(); setInterval(ronda, 400);
  }

  // antes e depois: um vídeo só, com as duas metades desenhadas no canvas. O volume de cada som acompanha a barra.
  {
    const cmp = $('#comparar'), v = $('video', cmp), cv = $('canvas', cmp), x = cv.getContext('2d'), faixa = $('input', cmp), bt = $('.cmp-som', cmp);
    let visivel = false, ligado = false, anda = 0, ctx, sons, ganhos, fontes, t0 = 0, ultimo = 0;
    const suave = (a, b, p) => { p = Math.min(1, Math.max(0, (p - a) / (b - a))); return p * p * (3 - 2 * p); };
    const volumes = () => {
      if (!ganhos) return;
      const p = suave(.55, .85, faixa.value / 100) * Math.PI / 2, t = ctx.currentTime;
      [Math.sin(p), Math.cos(p)].forEach((g, i) => ganhos[i].gain.setTargetAtTime(ligado ? g : 0, t, .03));
    };
    const mover = () => { cmp.style.setProperty('--p', faixa.value + '%'); volumes(); };
    const levar = (alvo, ms = 650) => new Promise(fim => {
      cancelAnimationFrame(anda); const de = +faixa.value, ini = performance.now();
      const q = t => { const u = Math.min(1, (t - ini) / ms); faixa.value = de + (alvo - de) * suave(0, 1, u); mover(); if (u < 1) anda = requestAnimationFrame(q); else fim(); };
      anda = requestAnimationFrame(q);
    });
    const onde = () => (ctx.currentTime - t0) % v.duration;
    const parar = (cauda = .02) => { if (fontes) fontes.forEach(f => { try { f.stop(ctx.currentTime + cauda); } catch (e) {} }); fontes = null; };
    const casar = () => {   // os dois sons começam juntos, no ponto em que a imagem está
      parar(); const p = v.currentTime; t0 = ctx.currentTime - p;
      fontes = sons.map((b, i) => { const f = ctx.createBufferSource(); f.buffer = b; f.loop = true; f.loopEnd = v.duration; f.connect(ganhos[i]); f.start(0, p); return f; });
    };
    const som = async sim => {
      ligado = sim; bt.setAttribute('aria-pressed', sim);
      if (!sim) { volumes(); parar(.25); return; }
      try {
        if (!ctx) {
          if (navigator.audioSession) navigator.audioSession.type = 'playback';
          ctx = new (window.AudioContext || window.webkitAudioContext)();
          ganhos = [0, 1].map(() => { const g = ctx.createGain(); g.gain.value = 0; g.connect(ctx.destination); return g; });
        }
        ctx.resume(); tocar(v);
        sons = sons || await Promise.all([bt.dataset.antes, bt.dataset.depois].map(u => fetch(u).then(r => r.arrayBuffer()).then(b => new Promise((s, n) => ctx.decodeAudioData(b, s, n)))));
        if (!v.duration && !v.error) await new Promise(s => ['loadedmetadata', 'error'].forEach(e => v.addEventListener(e, s, { once: true })));   // o som pode chegar antes do vídeo
        if (ligado) { casar(); volumes(); }
      } catch (e) { som(false); avisar('Não deu para tocar o som neste navegador.'); }
    };
    const desenha = t => {
      if (!visivel) return;
      if (v.readyState >= 2) {
        const W = cv.width, H = cv.height, vw = v.videoWidth, vh = v.videoHeight / 2, p = faixa.value / 100;
        x.drawImage(v, 0, vh, vw, vh, 0, 0, W, H);
        if (p > 0) x.drawImage(v, 0, 0, vw * p, vh, 0, 0, W * p, H);
        cmp.classList.add('pronto');
      }
      if (fontes && t - ultimo > 300) {
        ultimo = t; let d = Math.abs(onde() - v.currentTime); d = Math.min(d, v.duration - d);
        if (d > .08 && !v.seeking) casar();
      }
      requestAnimationFrame(desenha);
    };
    faixa.addEventListener('pointerdown', () => cancelAnimationFrame(anda));
    faixa.addEventListener('input', mover); mover();
    $$('[data-vai]', cmp).forEach(b => b.onclick = () => levar(+b.dataset.vai));
    bt.onclick = () => som(!ligado);
    let mostrou = calmo;
    new IntersectionObserver(([e]) => {
      const antes = visivel; visivel = e.isIntersecting;
      if (visivel && !antes) {
        if (!calmo) tocar(v); requestAnimationFrame(desenha);
        if (!mostrou) { mostrou = true; (async () => { for (const [a, ms] of [[68, 700], [32, 1000], [50, 700]]) { if (cmp.matches(':active')) return; await levar(a, ms); } })(); }   // a barra balança uma vez: dá para arrastar
      }
      if (!visivel) { v.pause(); if (ligado) som(false); }
    }, { threshold: .35 }).observe(cmp);
  }

  // conversa aparece aos poucos
  const falas = $('.falas');
  if (!calmo) {
    falas.classList.add('anima');
    const o = new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting) for (let f = e.target; f; f = f.previousElementSibling) { f.classList.add('foi'); o.unobserve(f); } }), { threshold: .15 });
    [...falas.children].forEach(f => o.observe(f));
  }

  // palavra digitada no título
  const d = $('#digita');
  if (!calmo) {
    const ps = ['Reels', 'anúncio', 'vídeo do YouTube', 'edit com música', 'tutorial']; let i = 0;
    const espera = ms => new Promise(r => setTimeout(r, ms));
    (async () => {
      for (;;) {
        await espera(1900);
        while (d.textContent) { d.textContent = d.textContent.slice(0, -1); await espera(32); }
        i = (i + 1) % ps.length;
        for (const l of ps[i]) { d.textContent += l; await espera(62); }
      }
    })();
  }
})();
