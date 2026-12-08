// Formato nanquim: historia narrada em papel creme, tinta preta e um vermelho.
// O filme sai do roteiro (window.ROTEIRO): cada bloco e um plano. Campos do bloco:
//   tipo: paisagem | objetos | icones | roda | cartaz | baloes | numero | texto
//   personagem: {pose: parado|andando|feliz|bravo|pensando|comemora, x: 0..1, escala: 1}   (false = sem personagem)
//   destaque: ["palavra"]   itens: [...]   rotulo: "texto"   letreiro: "PALAVRA"   transicao: chicote|tinta|zoom|corte
//   paisagem: sol true/false, casas true/false      cartaz: titulo, icone, texto, preco      numero: valor, prefixo, sufixo
// No topo: personagem {cachecol: "#c8201c", chapeu: false}, acento "#c8201c".
// As letras na tela sao as palavras da narracao, em tres vozes tipograficas que se alternam.
const R = window.ROTEIRO || { blocos: [], duracao: 4 };
const W = window.WORDS || [];
const B = R.blocos;
const FIM = (R.duracao || 4) + 0.7;
B.forEach((b, i) => { b.t0 = i === 0 ? 0 : Math.max(0, b.inicio - 0.1); });
B.forEach((b, i) => { b.t1 = i + 1 < B.length ? B[i + 1].t0 : FIM; });
const ACENTO = R.acento || '#c8201c';
document.documentElement.style.setProperty('--acento', ACENTO);
const PERS = Object.assign({ cachecol: ACENTO, chapeu: false }, R.personagem || {});
const norm = s => String(s).normalize('NFKD').replace(/[^\w]/g, '').toLowerCase();
const esc = s => String(s).replace(/[&<>]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;' }[c]));
function rng(seed) { let s = seed >>> 0; return () => ((s = (s * 1664525 + 1013904223) >>> 0) / 4294967296); }
const NS = 'http://www.w3.org/2000/svg';
const svg = (html, cls = 'cheio', vb = '0 0 1080 1920') => { const s = document.createElementNS(NS, 'svg'); s.setAttribute('viewBox', vb); s.setAttribute('class', cls); s.innerHTML = html; return s; };
const SONS = [];
const som = (t, s, ganho = 0.4, pan = 0) => SONS.push({ t: +Math.max(0, t).toFixed(2), som: s, ganho, pan });

// ---------------------------------------------------------------- icones (traco de nanquim, 100x100)
const T = 'fill="none" stroke="#161413" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"';
const P = 'fill="#161413"';
const ICONES = {
  casa: `<path ${T} d="M12 50 L50 16 L88 50 M22 44 V86 H78 V44"/><rect ${P} x="43" y="58" width="16" height="28"/>`,
  martelo: `<path ${T} d="M30 86 L62 34"/><rect ${P} x="44" y="12" width="44" height="22" rx="4" transform="rotate(32 66 23)"/>`,
  conta: `<path ${T} d="M24 10 H76 V84 L68 90 L60 84 L52 90 L44 84 L36 90 L24 84 Z M36 30 H64 M36 44 H64 M36 58 H54"/>`,
  moeda: `<circle ${T} cx="50" cy="50" r="36"/><path ${T} d="M58 36 C50 28 38 32 40 42 C42 52 60 48 60 58 C60 68 46 72 40 62 M50 24 V76"/>`,
  celular: `<rect ${T} x="28" y="8" width="44" height="84" rx="9"/><path ${T} d="M44 80 H56"/>`,
  lampada: `<path ${T} d="M36 60 C22 48 26 16 50 16 C74 16 78 48 64 60 V70 H36 Z M40 82 H60"/>`,
  seta: `<path ${T} d="M50 88 V14 M22 42 L50 14 L78 42"/>`,
  grafico: `<path ${T} d="M12 86 H88 M22 70 L42 50 L56 62 L84 26 M66 26 H84 V44"/>`,
  relogio: `<circle ${T} cx="50" cy="50" r="38"/><path ${T} d="M50 26 V50 L66 60"/>`,
  coracao: `<path ${P} d="M50 86 C10 58 14 22 36 22 C44 22 50 30 50 30 C50 30 56 22 64 22 C86 22 90 58 50 86 Z"/>`,
  estrela: `<path ${P} d="M50 8 L61 38 L93 38 L67 57 L77 88 L50 69 L23 88 L33 57 L7 38 L39 38 Z"/>`,
  video: `<rect ${T} x="10" y="26" width="58" height="48" rx="8"/><path ${P} d="M72 44 L92 30 V70 L72 56 Z"/><circle ${T} cx="38" cy="50" r="10"/>`,
  megafone: `<path ${T} d="M14 42 V60 H30 L64 80 V22 L30 42 Z M76 38 C84 44 84 58 76 64"/>`,
  codigo: `<rect ${T} x="8" y="16" width="84" height="68" rx="8"/><path ${T} d="M8 32 H92 M38 50 L28 60 L38 70 M62 50 L72 60 L62 70 M54 46 L46 74"/>`,
  carrinho: `<path ${T} d="M8 18 H22 L32 62 H76 L86 30 H28"/><circle ${P} cx="38" cy="78" r="8"/><circle ${P} cx="70" cy="78" r="8"/>`,
  saco: `<path ${T} d="M34 26 L28 12 H72 L66 26 M34 26 C10 46 12 90 50 90 C88 90 90 46 66 26 Z"/><path ${T} d="M58 48 C50 42 40 46 42 54 C44 62 60 58 60 66 C60 74 46 76 40 68 M50 40 V78"/>`,
  pessoa: `<circle ${P} cx="50" cy="24" r="16"/><path ${P} d="M24 92 C24 54 76 54 76 92 Z"/>`,
  mesa: `<path ${T} d="M6 34 H94 M18 34 V90 M82 34 V90"/>`,
  certo: `<path ${T} stroke-width="11" d="M16 54 L40 78 L86 24"/>`,
  errado: `<path ${T} stroke-width="11" d="M22 22 L78 78 M78 22 L22 78"/>`,
};
const icone = (nome, x, y, tam) => `<g transform="translate(${x - tam / 2} ${y - tam / 2}) scale(${tam / 100})">${ICONES[nome] || ICONES.estrela}</g>`;

// ---------------------------------------------------------------- personagem (desenho proprio)
// Cabeca redonda de papel, casaco de tinta, cachecol na cor de destaque. Os bracos e as pernas sao linhas.
function personagem(raiz, o) {
  const esc0 = o.escala || 1, cx = 1080 * (o.x != null ? o.x : 0.5), chao = o.chao || 1392;
  const g = document.createElementNS(NS, 'g');
  g.innerHTML = `
    <g class="pernas"><line class="pe" x1="-22" y1="-70" x2="-26" y2="0" stroke="#161413" stroke-width="15" stroke-linecap="round"/><line class="pd" x1="22" y1="-70" x2="26" y2="0" stroke="#161413" stroke-width="15" stroke-linecap="round"/></g>
    <g class="tronco">
      <line class="be" x1="-44" y1="-196" x2="-66" y2="-104" stroke="#161413" stroke-width="15" stroke-linecap="round"/>
      <line class="bd" x1="44" y1="-196" x2="66" y2="-104" stroke="#161413" stroke-width="15" stroke-linecap="round"/>
      <path d="M-50 -214 Q0 -236 50 -214 L62 -66 Q0 -50 -62 -66 Z" fill="#161413"/>
      <path d="M-46 -216 Q0 -190 46 -216 L44 -196 Q0 -170 -44 -196 Z" fill="${PERS.cachecol}"/>
      <path class="ponta" d="M22 -200 L46 -122 L26 -118 L12 -194 Z" fill="${PERS.cachecol}"/>
      <g class="cabeca" transform="translate(0 -290)">
        <circle r="74" fill="#fbfaf5" stroke="#161413" stroke-width="9"/>
        ${PERS.chapeu ? '<path d="M-96 -34 H96 M-56 -36 Q0 -120 56 -36" fill="#161413" stroke="#161413" stroke-width="12" stroke-linecap="round"/>' : ''}
        <g class="olhos"><ellipse class="oe" cx="-26" cy="4" rx="8" ry="11" fill="#161413"/><ellipse class="od" cx="26" cy="4" rx="8" ry="11" fill="#161413"/></g>
        <line class="se" x1="-42" y1="-24" x2="-14" y2="-24" stroke="#161413" stroke-width="8" stroke-linecap="round"/>
        <line class="sd" x1="14" y1="-24" x2="42" y2="-24" stroke="#161413" stroke-width="8" stroke-linecap="round"/>
        <path class="boca" d="M-12 36 H12" fill="none" stroke="#161413" stroke-width="6" stroke-linecap="round"/>
      </g>
    </g>`;
  const s = svg(''); s.appendChild(g); raiz.appendChild(s);
  const q = c => g.querySelector(c);
  const POSES = {      // sobrancelhas (graus, interna para baixo = +), boca, bracos (graus a partir de "para baixo")
    parado: { s: 0, boca: 'M-12 36 H12', be: 0, bd: 0 }, feliz: { s: -8, boca: 'M-16 30 Q0 48 16 30', be: 0, bd: 0 },
    bravo: { s: 22, boca: 'M-12 40 Q0 32 12 40', be: 8, bd: -8 }, pensando: { s: -10, boca: 'M-8 38 H8', be: 0, bd: -150 },
    comemora: { s: -10, boca: 'M-18 28 Q0 54 18 28', be: 125, bd: -125 }, andando: { s: 6, boca: 'M-12 36 H12', be: 0, bd: 0 },
    aponta: { s: 4, boca: 'M-12 36 H12', be: 0, bd: -95 },
  };
  const p = POSES[o.pose] || POSES.parado;
  q('.boca').setAttribute('d', p.boca);
  q('.se').setAttribute('transform', `rotate(${p.s} -28 -24)`); q('.sd').setAttribute('transform', `rotate(${-p.s} 28 -24)`);
  return {
    g, pose: o.pose || 'parado',
    quadro(tc, dur) {                // tudo em funcao do tempo da cena
      const anda = o.pose === 'andando', k = anda ? Math.sin(tc * 9) : 0;
      const sobe = anda ? Math.abs(Math.sin(tc * 9)) * 9 : Math.sin(tc * 2.1) * 2.5;
      const x = cx + (anda ? (tc / dur - 0.5) * 260 : 0);
      g.setAttribute('transform', `translate(${x} ${chao - sobe}) scale(${esc0})`);
      q('.pe').setAttribute('x2', -26 + k * 30); q('.pd').setAttribute('x2', 26 - k * 30);
      q('.be').setAttribute('transform', `rotate(${p.be + (anda ? k * 24 : Math.sin(tc * 2.1) * 2)} -44 -196)`);
      q('.bd').setAttribute('transform', `rotate(${p.bd - (anda ? k * 24 : Math.sin(tc * 2.1) * 2) + (o.pose === 'comemora' ? Math.sin(tc * 11) * 9 : 0)} 44 -196)`);
      q('.ponta').setAttribute('transform', `rotate(${Math.sin(tc * 3.1) * 7 + (anda ? -14 : 0)} 22 -200)`);
      q('.cabeca').setAttribute('transform', `translate(0 ${-290 + (o.pose === 'comemora' ? -Math.abs(Math.sin(tc * 11)) * 8 : 0)}) rotate(${Math.sin(tc * 1.3) * 2.5 + (o.pose === 'pensando' ? 8 : 0)})`);
      const pisca = ((tc + 0.6) % 3.1) < 0.1 || o.pose === 'feliz' || o.pose === 'comemora';
      q('.oe').setAttribute('ry', pisca ? 2.2 : 11); q('.od').setAttribute('ry', pisca ? 2.2 : 11);
    },
  };
}

// ---------------------------------------------------------------- cenario
function montanhas(seed, comSol) {
  const r = rng(seed); let s = '';
  if (comSol) s += `<ellipse cx="${760 + r() * 120}" cy="${470 + r() * 60}" rx="250" ry="120" fill="${ACENTO}" opacity=".62" style="filter:blur(46px)"/>`;
  [[0.2, 760, 18, 0.4], [0.4, 900, 10, 0.34], [0.78, 1010, 4, 0.5]].forEach(([op, base, blur, alt], k) => {
    let d = `M-60 1500 `, x = -60, y = base - r() * 200;
    while (x < 1140) { d += `L${x.toFixed(0)} ${y.toFixed(0)} `; x += 24 + r() * 70; y += (r() - 0.5) * 230 * alt * 2; y = Math.max(base - 420, Math.min(base + 120, y)); if (r() < 0.25) y = base - 330 * r() - 60; }
    s += `<path class="m${k}" d="${d}L1140 1500 Z" fill="url(#g${seed}${k})" style="filter:blur(${blur}px)" opacity="${op + 0.15}"/><defs><linearGradient id="g${seed}${k}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#161413"/><stop offset=".5" stop-color="#161413" stop-opacity=".25"/><stop offset=".85" stop-color="#161413" stop-opacity="0"/></linearGradient></defs>`;
  });
  return s;
}
const chao = (y = 1392) => `<path d="M-20 ${y} C200 ${y - 5} 420 ${y + 6} 640 ${y - 2} S960 ${y + 5} 1100 ${y}" fill="none" stroke="#161413" stroke-width="13" stroke-linecap="round" style="filter:url(#pincel)"/>`;
function casas(seed) { const r = rng(seed); let s = ''; for (let i = 0; i < 4; i++) { const x = 70 + i * 270 + r() * 40, w = 150 + r() * 50, h = 110 + r() * 40, y = 1392; s += `<path d="M${x} ${y} V${y - h} L${x + w / 2} ${y - h - 80} L${x + w} ${y - h} V${y} M${x - 14} ${y - h + 12} L${x + w / 2} ${y - h - 84} L${x + w + 14} ${y - h + 12}" fill="#fbfaf5" stroke="#161413" stroke-width="7" stroke-linejoin="round"/><rect x="${x + w * 0.22}" y="${y - h * 0.62}" width="${w * 0.2}" height="${h * 0.3}" fill="none" stroke="#161413" stroke-width="5"/><rect x="${x + w * 0.6}" y="${y - h * 0.5}" width="${w * 0.2}" height="${h * 0.5}" fill="#161413"/>`; } return s; }
const borrao = (cx, cy, raio, seed) => { const r = rng(seed); let d = ''; for (let i = 0; i < 14; i++) { const a = i / 14 * Math.PI * 2, rr = raio * (0.72 + r() * 0.5); d += (i ? 'L' : 'M') + (cx + Math.cos(a) * rr).toFixed(0) + ' ' + (cy + Math.sin(a) * rr).toFixed(0) + ' '; } let pingos = ''; for (let i = 0; i < 9; i++) { const a = r() * 7, rr = raio * (1.2 + r() * 0.7); pingos += `<circle cx="${cx + Math.cos(a) * rr}" cy="${cy + Math.sin(a) * rr}" r="${4 + r() * 14}"/>`; } return `<g fill="#161413" opacity=".09" style="filter:url(#pincel)"><path d="${d}Z"/>${pingos}</g>`; };

// ---------------------------------------------------------------- letras: as palavras da narracao em tres vozes
const VOZES = ['caixa', 'italico', 'mini'];
function letras(raiz, tl, b, i, ctx, topoPadrao) {
  const ws = W.filter(w => w.line === i); if (!ws.length || b.letras === false) return;
  const chaves = (b.destaque || []).map(norm), grupos = []; let cur = null, n = 0;
  ws.forEach(w => { const prev = cur && cur[cur.length - 1]; if (!cur || cur.length >= 4 || n + w.w.length > 18 || /[.!?…,;:]$/.test(prev.w) || w.s - prev.e > 0.4) { cur = []; n = 0; grupos.push(cur); } cur.push(w); n += w.w.length + 1; });
  grupos.forEach((g, k) => {
    const voz = VOZES[(i + k) % 3], d = document.createElement('div'); d.className = 'letra ' + voz;
    const topo = b.letras_y != null ? b.letras_y : topoPadrao; d.style.top = (topo + (voz === 'mini' ? 26 : 0)) + 'px';
    d.innerHTML = g.map(w => `<span class="${chaves.includes(norm(w.w)) ? 'chave' : ''}">${esc(w.w.replace(/[.,;:]$/, ''))}</span>`).join('');
    raiz.appendChild(d);
    const ini = ctx.rel(g[0].s) - 0.05, fim = grupos[k + 1] ? ctx.rel(grupos[k + 1][0].s) - 0.08 : ctx.dur;
    [...d.children].forEach((sp, j) => {
      const t = Math.max(0, ctx.rel(g[j].s) - 0.05);
      if (voz === 'caixa') tl.fromTo(sp, { opacity: 0, y: 46, scale: 1.25 }, { opacity: 1, y: 0, scale: 1, duration: 0.2, ease: 'back.out(2.2)' }, t);
      else if (voz === 'italico') tl.fromTo(sp, { opacity: 0, x: -26 }, { opacity: 1, x: 0, duration: 0.3, ease: 'power3.out' }, t);
      else tl.fromTo(sp, { opacity: 0, letterSpacing: '22px' }, { opacity: 1, letterSpacing: '9px', duration: 0.36, ease: 'power2.out' }, t);
    });
    if (grupos[k + 1]) tl.to(d, { opacity: 0, y: -24, duration: 0.1, ease: 'power1.in' }, Math.max(ini + 0.3, fim - 0.1));
  });
}

// ---------------------------------------------------------------- transicoes e camera
const TRANS = ['chicote', 'tinta', 'zoom', 'chicote', 'corte'];
function entrada(raiz, cam, tl, b, i, ctx) {
  const tipo = i === 0 ? 'nada' : (b.transicao || TRANS[i % TRANS.length]), lado = i % 2 ? 1 : -1;
  if (tipo === 'chicote') { tl.fromTo(cam, { x: lado * 1180, filter: 'blur(22px)', skewX: lado * -9 }, { x: 0, filter: 'blur(0px)', skewX: 0, duration: 0.24, ease: 'power4.out' }, 0); som(b.t0 - 0.08, 'whoosh', 0.42, lado * 0.4); }
  else if (tipo === 'zoom') { tl.fromTo(cam, { scale: 1.9, filter: 'blur(16px)', opacity: 0.4 }, { scale: 1, filter: 'blur(0px)', opacity: 1, duration: 0.26, ease: 'power3.out' }, 0); som(b.t0 - 0.06, 'swish', 0.4); }
  else if (tipo === 'tinta') { const m = svg(`<circle cx="540" cy="960" r="1400" fill="#161413"/>`); m.style.zIndex = 30; raiz.appendChild(m); tl.fromTo(m.firstChild, { attr: { r: 1400 } }, { attr: { r: 0 }, duration: 0.34, ease: 'power3.inOut' }, 0); som(b.t0 - 0.04, 'baque', 0.36); }
  else if (tipo === 'corte') som(b.t0, 'clique', 0.3);
  tl.fromTo(cam, { scale: 1 }, { scale: 1.055, duration: ctx.dur, ease: 'none' }, tipo === 'zoom' ? 0.27 : 0);     // empurrao lento: nada fica parado
  if (i < B.length - 1 && (B[i + 1].transicao || TRANS[(i + 1) % TRANS.length]) === 'chicote') tl.to(cam, { x: (i % 2 ? 1 : -1) * 520, filter: 'blur(14px)', duration: 0.1, ease: 'power2.in' }, ctx.dur - 0.1);
}
const quandoItem = (b, i, txt, k, n, ctx) => { const alvo = norm(String(txt).split(/\s+/)[0] || ''); const w = W.find(w => w.line === i && alvo.length > 2 && norm(w.w) === alvo); return w ? Math.max(0.05, ctx.rel(w.s) - 0.08) : 0.3 + (ctx.dur - 0.9) * k / Math.max(n, 1); };

// ---------------------------------------------------------------- tipos de plano
const TIPOS = {
  paisagem(raiz, cam, tl, b, i, ctx) {
    const s = svg(montanhas(11 + i * 7, b.sol !== false && i % 3 === 0 || b.sol === true) + (b.casas ? casas(i + 3) : '') + chao());
    cam.appendChild(s);
    s.querySelectorAll('path[class^=m]').forEach((m, k) => tl.fromTo(m, { x: (k + 1) * 26 }, { x: -(k + 1) * 26, duration: ctx.dur, ease: 'none' }, 0));   // paralaxe
    return 330;
  },
  objetos(raiz, cam, tl, b, i, ctx) {
    const itens = (b.itens || ['martelo', 'conta', 'moeda']).slice(0, 6), r = rng(i + 31), s = svg(borrao(540, 900, 260, i + 2)); cam.appendChild(s);
    itens.forEach((nome, k) => {
      const g = document.createElementNS(NS, 'g'), x = 190 + (k % 3) * 350 + (r() - 0.5) * 80, y = 760 + Math.floor(k / 3) * 330 + (r() - 0.5) * 90, tam = 210 + r() * 70, rot = (r() - 0.5) * 50;
      g.innerHTML = icone(nome, 0, 0, tam); s.appendChild(g);
      const t = quandoItem(b, i, nome, k, itens.length, ctx);
      tl.fromTo(g, { x, y: -260, rotation: rot * 4, svgOrigin: '0 0' }, { x, y, rotation: rot, duration: 0.5, ease: 'bounce.out' }, t);
      tl.to(g, { rotation: rot + 5, duration: 1.3, yoyo: true, repeat: Math.ceil(ctx.dur / 1.3), ease: 'sine.inOut' }, t + 0.5);
      som(b.t0 + t + 0.18, 'baque', 0.34, (x - 540) / 700);
    });
    return 330;
  },
  icones(raiz, cam, tl, b, i, ctx) {
    const itens = (b.itens || []).slice(0, 4), g = document.createElement('div'); g.className = 'grade'; cam.appendChild(g);
    itens.forEach((it, k) => {
      const [nome, rot] = String(it).includes('|') ? String(it).split('|') : [it, it], d = document.createElement('div');
      d.innerHTML = `<svg viewBox="0 0 100 100">${ICONES[norm(nome)] || ICONES.estrela}</svg>${esc(rot)}`; g.appendChild(d);
      const t = quandoItem(b, i, rot, k, itens.length, ctx);
      tl.fromTo(d, { opacity: 0, scale: 0.4, rotation: -14 }, { opacity: 1, scale: 1, rotation: 0, duration: 0.34, ease: 'back.out(2.4)' }, t);
      som(b.t0 + t, 'pop', 0.42, k % 2 ? 0.4 : -0.4);
    });
    return 300;
  },
  roda(raiz, cam, tl, b, i, ctx) {
    const s = svg(`<circle cx="540" cy="1000" r="310" fill="none" stroke="#161413" stroke-width="44" stroke-linecap="round" stroke-dasharray="1948" stroke-dashoffset="1948" transform="rotate(-90 540 1000)" style="filter:url(#pincel)"/>`); cam.appendChild(s);
    tl.to(s.firstChild, { attr: { 'stroke-dashoffset': 1948 * (1 - (b.volta != null ? b.volta : 0.86)) }, duration: Math.max(0.6, ctx.dur - 0.5), ease: 'power2.inOut' }, 0.15);
    (b.itens || []).slice(0, 4).forEach((it, k) => { const d = document.createElement('div'); d.className = 'rotulo'; d.textContent = it; const pos = [[0, 590], [0, 1385], [-415, 985], [415, 985]][k]; d.style.top = pos[1] + 'px'; d.style.transform = `translateX(${pos[0]}px) rotate(${pos[0] ? (pos[0] < 0 ? -90 : 90) : 0}deg)`; cam.appendChild(d); d.style.fontSize = '34px'; d.style.letterSpacing = '5px'; tl.fromTo(d, { opacity: 0 }, { opacity: 0.6, duration: 0.3 }, quandoItem(b, i, it, k, 4, ctx)); });
    som(b.t0 + 0.2, 'subida', 0.3);
    return 330;
  },
  cartaz(raiz, cam, tl, b, i, ctx) {
    const c = document.createElement('div'); c.className = 'cartaz';
    c.innerHTML = `<header>${esc(b.titulo || 'Título')}</header><div class="miolo"><svg viewBox="0 0 100 100">${ICONES[norm(b.icone || 'grafico')] || ICONES.grafico}</svg>${esc(b.texto || '')}</div>`; cam.appendChild(c);
    tl.fromTo(c, { y: 1500, rotation: 24, scale: 0.7 }, { y: 0, rotation: -3, scale: 1, duration: 0.5, ease: 'back.out(1.3)' }, 0.1);
    tl.to(c, { rotation: 2, duration: 2.2, yoyo: true, repeat: Math.ceil(ctx.dur / 2.2), ease: 'sine.inOut' }, 0.6);
    som(b.t0 + 0.12, 'papel', 0.5);
    if (b.preco) { const p = document.createElement('div'); p.className = 'preco'; let pts = ''; for (let k = 0; k < 28; k++) { const a = k / 28 * Math.PI * 2, rr = k % 2 ? 148 : 118; pts += `${150 + Math.cos(a) * rr},${150 + Math.sin(a) * rr} `; } p.innerHTML = `<svg viewBox="0 0 300 300" width="300" height="300"><polygon points="${pts}" fill="${ACENTO}"/></svg><b>${esc(b.preco)}</b>`; cam.appendChild(p); const t = quandoItem(b, i, b.preco, 1, 2, ctx); tl.fromTo(p, { scale: 0, rotation: -80 }, { scale: 1, rotation: 0, duration: 0.4, ease: 'back.out(2.6)' }, t); som(b.t0 + t, 'ding', 0.42); }
    return 250;
  },
  baloes(raiz, cam, tl, b, i, ctx) {
    const s = svg(icone('pessoa', 230, 1230, 330) + icone('pessoa', 850, 1230, 330) + icone('mesa', 540, 1330, 620) + `<path d="M540 480 V560 M500 560 H580 L600 620 H480 Z" fill="#161413" stroke="#161413" stroke-width="6"/><ellipse cx="540" cy="900" rx="430" ry="330" fill="#f6d77a" opacity=".22" style="filter:blur(40px)"/>`); cam.appendChild(s);
    (b.itens || ['R$', '$$$']).slice(0, 2).forEach((it, k) => { const d = document.createElement('div'); d.className = 'balao'; d.textContent = it; d.style.cssText = `left:${k ? 610 : 150}px; top:${k ? 640 : 720}px; width:330px; height:230px;`; cam.appendChild(d); const t = quandoItem(b, i, it, k, 2, ctx); tl.fromTo(d, { scale: 0, transformOrigin: '40% 120%' }, { scale: 1, duration: 0.34, ease: 'back.out(2.2)' }, t); som(b.t0 + t, 'bolha', 0.45, k ? 0.4 : -0.4); });
    return 250;
  },
  numero(raiz, cam, tl, b, i, ctx) {
    cam.appendChild(svg(borrao(540, 830, 330, i + 9)));
    const d = document.createElement('div'); d.className = 'numero' + (b.destaque_numero === false ? '' : ' chave'); cam.appendChild(d);
    const alvo = +b.valor || 0, de = +b.de || 0, casas = b.casas || 0, dur = Math.min(1.4, ctx.dur * 0.5);
    const fmt = v => (b.prefixo || '') + v.toLocaleString('pt-BR', { minimumFractionDigits: casas, maximumFractionDigits: casas }) + (b.sufixo || '');
    const tam = Math.min(340, 1500 / Math.max(fmt(alvo).length, 1)); d.style.fontSize = tam + 'px';
    tl.fromTo(d, { scale: 0.5, opacity: 0 }, { scale: 1, opacity: 1, duration: 0.25, ease: 'back.out(2)' }, 0.08);
    raiz._quadro = tc => { const k = 1 - Math.pow(1 - Math.min(1, Math.max(0, (tc - 0.1) / dur)), 3); d.textContent = fmt(de + (alvo - de) * k); };
    if (b.rotulo) { const r = document.createElement('div'); r.className = 'rotulo'; r.style.top = '1190px'; r.textContent = b.rotulo; cam.appendChild(r); tl.fromTo(r, { opacity: 0, y: 20 }, { opacity: 1, y: 0, duration: 0.3 }, 0.4); }
    som(b.t0, 'subida', 0.34); som(b.t0 + 0.1 + dur, 'baque', 0.5);
    return 380;
  },
  texto(raiz, cam, tl, b, i, ctx) { cam.appendChild(svg(borrao(540, 960, 380, i + 5))); return 780; },
};

// ---------------------------------------------------------------- monta o filme
NEX.opcoes({ legenda: false });
B.forEach((b, i) => {
  NEX.cena('b' + i, b.t0, b.t1, (raiz, tl, ctx) => {
    const cam = document.createElement('div'); cam.className = 'cam'; raiz.appendChild(cam);
    const tipo = TIPOS[b.tipo] ? b.tipo : (i % 2 ? 'texto' : 'paisagem');
    const topo = TIPOS[tipo](raiz, cam, tl, b, i, ctx);
    let boneco = null;
    const comBoneco = b.personagem !== false && (b.personagem || tipo === 'paisagem' || tipo === 'roda');
    if (comBoneco) { const o = Object.assign({ pose: 'parado', x: 0.5 }, typeof b.personagem === 'object' ? b.personagem : {}); if (tipo === 'paisagem') o.escala = o.escala || 1.2; if (tipo === 'roda') { o.chao = 1130; o.escala = o.escala || 0.62; } if (tipo === 'objetos' || tipo === 'icones' || tipo === 'numero' || tipo === 'texto') { o.chao = 1640; o.escala = o.escala || 0.6; } boneco = personagem(cam, o); if (o.pose === 'andando') for (let k = 0; k * 0.35 < ctx.dur; k++) som(b.t0 + k * 0.35, 'passo', 0.16); }
    if (b.letreiro) { const l = document.createElement('div'); l.className = 'letreiro'; l.textContent = (b.letreiro + '  ').repeat(4); raiz.appendChild(l); tl.fromTo(l, { x: 200 }, { x: -700, duration: ctx.dur, ease: 'none' }, 0); }
    if (b.rotulo && tipo !== 'numero') { const r = document.createElement('div'); r.className = 'rotulo'; r.style.top = '250px'; r.textContent = b.rotulo; raiz.appendChild(r); tl.fromTo(r, { opacity: 0 }, { opacity: 0.8, duration: 0.3 }, 0.15); }
    letras(raiz, tl, b, i, ctx, topo);
    entrada(raiz, cam, tl, b, i, ctx);
    if (b.parte === 'cta' && (!i || B[i - 1].parte !== 'cta')) som(b.t0 + 0.3, 'sucesso', 0.42);
    const cena = NEX.cenas.find(c => c.id === 'b' + i);
    cena.quadro = tc => { if (boneco) boneco.quadro(tc, ctx.dur); if (raiz._quadro) raiz._quadro(tc); };
  });
});
window.SONS = SONS.sort((a, b) => a.t - b.t);
NEX.pronto();
