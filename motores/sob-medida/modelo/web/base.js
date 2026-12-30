// Base do motor sob medida. Cada cena e uma secao do DOM com uma linha do tempo GSAP pausada;
// renderAt(t) mostra a cena daquele instante e posiciona a linha do tempo. Nada depende do relogio:
// o mesmo t sempre desenha o mesmo quadro (o render pode comecar em qualquer ponto).
const NEX = (() => {
  const cenas = [];
  const palco = () => document.getElementById('palco');
  const W = window.WORDS || [];
  let opcoes = { legenda: false, porTrecho: 3, maxLetras: 16 };

  // registra uma cena: monta(raiz, tl, ctx) cria os elementos em `raiz` e as animacoes em `tl` (segundos da cena)
  function cena(id, inicio, fim, monta) { cenas.push({ id, inicio, fim, monta }); }

  // tempo (s) em que a palavra e dita; n = qual ocorrencia (1 = primeira). Devolve o inicio da cena se nao achar.
  function quando(palavra, n = 1, padrao = 0) {
    const alvo = norm(palavra); let k = 0;
    for (const w of W) if (norm(w.w) === alvo && ++k === n) return w.s;
    return padrao;
  }
  const norm = s => s.normalize('NFKD').replace(/[^\w]/g, '').toLowerCase();
  const el = (tag, cls, html, pai) => { const e = document.createElement(tag); if (cls) e.className = cls; if (html != null) e.innerHTML = html; if (pai) pai.appendChild(e); return e; };

  function trechos() {
    const out = []; let cur = null;
    W.forEach((w, i) => {
      const prev = W[i - 1];
      const quebra = !cur || cur.length >= opcoes.porTrecho || (cur.map(x => x.w).join('') + w.w).length > opcoes.maxLetras ||
        /[.!?…:]$/.test(prev ? prev.w : '') || (prev && prev.line !== w.line) || (prev && w.s - prev.e > 0.45);
      if (quebra) { cur = []; out.push(cur); }
      cur.push(w);
    });
    return out;
  }
  let TR = [];
  const porQuadro = [];                                   // kit: funcoes chamadas a cada quadro, depois das cenas
  const aoQuadro = f => porQuadro.push(f);

  function legenda(t) {
    const box = document.getElementById('legenda');
    if (!opcoes.legenda) { box.innerHTML = ''; return; }
    const tr = [...TR].reverse().find(x => x[0].s - 0.05 <= t);      // o grupo mais novo ja comecado
    if (!tr || t >= tr[tr.length - 1].e + 0.22) { box.innerHTML = ''; return; }
    box.innerHTML = tr.map(w => `<span class="${t >= w.s - 0.03 ? (t < w.e + 0.05 ? 'agora' : 'dita') : ''}">${NEX.textoLegenda(w.w)}</span>`).join('');
  }

  function pronto() {
    cenas.sort((a, b) => a.inicio - b.inicio);
    for (const c of cenas) {
      c.raiz = el('section', 'cena', null, palco()); c.raiz.id = 'cena-' + c.id;
      c.tl = gsap.timeline({ paused: true });
      c.raiz.dataset.inicio = c.inicio; c.raiz.dataset.fim = c.fim;
      c.monta(c.raiz, c.tl, { dur: c.fim - c.inicio, inicio: c.inicio, rel: s => Math.max(0, s - c.inicio) });
    }
    TR = trechos();
    window.DUR = cenas.length ? cenas[cenas.length - 1].fim : 0;
    window.CENAS = cenas.map(c => [c.id, c.inicio, c.fim]);
    window.renderAt = t => {
      for (const c of cenas) {
        const ativa = t >= c.inicio && (t < c.fim || c === cenas[cenas.length - 1]);
        c.raiz.classList.toggle('ativa', ativa);
        if (ativa) { c.tl.time(Math.max(0, t - c.inicio), false); if (c.quadro) c.quadro(t - c.inicio, t); }
      }
      for (const f of porQuadro) f(t);
      legenda(t);
    };
    window.renderAt(0);
  }

  // o quadro do projeto: 1080x1920, 1920x1080 ou 1080x1080
  return { W: window.innerWidth, H: window.innerHeight, cena, quando, el, pronto, aoQuadro, opcoes: o => Object.assign(opcoes, o), textoLegenda: w => w, cenas };
})();
