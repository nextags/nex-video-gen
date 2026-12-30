/* Desenhos animados 0-9 usados quando a cena nao recebe midia ({img} ou {quadros,n,fps}). */
NEXL.desenhos = (c, box, i) => {
  const { el, lerp, p, E, clamp } = c;
  const k = ((i % 10) + 10) % 10;
  const W = 640, H = 360, NS = 'http://www.w3.org/2000/svg';
  const svg = document.createElementNS(NS, 'svg'); svg.setAttribute('viewBox', `0 0 ${W} ${H}`); svg.setAttribute('preserveAspectRatio', 'xMidYMid slice');
  Object.assign(svg.style, { position: 'absolute', width: '100%', height: '100%' }); box.appendChild(svg);
  const F = c.tipografia, T = F.titulo.familia, I = F.enfase.familia;
  const tx = (x, y, s, txt, cor, extra = '') => `<text x="${x}" y="${y}" font-size="${s}" fill="${cor}" font-family="${T}" font-weight="800" ${extra}>${txt}</text>`;
  const it = (x, y, s, txt, cor, extra = '') => `<text x="${x}" y="${y}" font-size="${s}" fill="${cor}" font-family="${I}" font-style="italic" ${extra}>${txt}</text>`;
  const uid = 'm' + (NEXL._n = (NEXL._n || 0) + 1);
  const grad = (a, b, x2 = 1, y2 = 1) => `<defs><linearGradient id="${uid}g" x1="0" y1="0" x2="${x2}" y2="${y2}"><stop stop-color="${a}"/><stop offset="1" stop-color="${b}"/></linearGradient></defs><rect width="${W}" height="${H}" fill="url(#${uid}g)"/>`;
  let h = '', anima = () => {};
  const g = id => svg.querySelector('#' + uid + id);
  if (k === 0) {
    h = grad('#fbf7ea', '#efe6cd') + Array.from({ length: 8 }, (_, j) => `<path d="M0 ${70 + j * 38}H640" stroke="#b9c9e0" stroke-width="1.5"/>`).join('') + '<path d="M74 0V360" stroke="#e58f8f" stroke-width="2"/>' +
      `<rect id="${uid}a" x="96" y="83" width="0" height="34" fill="#ffd93d" opacity=".75"/><rect id="${uid}b" x="96" y="197" width="0" height="34" fill="#8fe3b0" opacity=".8"/>` +
      tx(100, 62, 30, 'Revolução Industrial', '#1d2b4a') + it(100, 108, 32, 'começa na Inglaterra, séc. XVIII', '#2a3550') + it(100, 146, 32, 'máquina a vapor muda o trabalho', '#2a3550') + it(100, 222, 32, 'cidades crescem depressa', '#2a3550') + it(100, 260, 32, 'surge o operário assalariado', '#2a3550') +
      `<g id="${uid}c"><path d="M0 0l12 -26 110 -76 24 34 -110 76z" fill="#23345f"/><path d="M0 0l12 -26 24 34z" fill="#ffd93d"/></g>`;
    anima = t => { const a = p(t, .4, 1.3, E.vai), b = p(t, 2, 1.2, E.vai); g('a').setAttribute('width', 420 * a); g('b').setAttribute('width', 330 * b);
      g('c').setAttribute('transform', `translate(${96 + (b > 0 ? 330 * b : 420 * a) + 4},${(b > 0 ? 228 : 114) + Math.sin(t * 9) * 3})`); };
  } else if (k === 1) {
    h = grad('#2350d6', '#0b1650') + `<circle cx="200" cy="180" r="112" fill="none" stroke="#ffffff22" stroke-width="20"/><circle id="${uid}a" cx="200" cy="180" r="112" fill="none" stroke="#7fd1ff" stroke-width="20" stroke-linecap="round" transform="rotate(-90 200 180)" stroke-dasharray="704" />` +
      `<text id="${uid}n" x="200" y="200" font-size="58" fill="#fff" text-anchor="middle" font-family="${T}" font-weight="800">25:00</text>` + tx(350, 168, 52, 'Foco', '#fff') + it(350, 222, 48, 'sem celular', '#9fd4ff');
    anima = t => { const s = 1500 - Math.floor(t * 37); g('a').setAttribute('stroke-dashoffset', 704 * (1 - clamp(t * .09 + .45))); g('n').textContent = `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`; };
  } else if (k === 2) {
    const r = c.sorte(31), pts = Array.from({ length: 26 }, () => [70 + r() * 500, 40 + r() * 260]);
    const liga = []; pts.forEach((a, m) => pts.forEach((b, n) => { if (n > m && Math.hypot(a[0] - b[0], a[1] - b[1]) < 130) liga.push([a, b]); }));
    h = grad('#171a33', '#05060d') + liga.map(([a, b]) => `<path d="M${a}L${b}" stroke="#6b7bff" stroke-opacity=".4" stroke-width="1.8"/>`).join('') + pts.map((a, m) => `<circle id="${uid}p${m}" cx="${a[0]}" cy="${a[1]}" r="5" fill="#aeb8ff"/>`).join('') + tx(30, 334, 24, 'MEMÓRIA', '#8f99c9', 'letter-spacing="8"');
    anima = t => pts.forEach((_, m) => { const v = Math.max(0, Math.sin(t * 2.6 - m * .55)); const e = g('p' + m); e.setAttribute('r', 4 + v * 9); e.setAttribute('fill', v > .7 ? '#ffd56b' : '#aeb8ff'); });
  } else if (k === 3) {
    h = grad('#ff7a59', '#d93a4f') + '<rect x="70" y="42" width="500" height="284" rx="20" fill="#fff"/>' + tx(96, 88, 28, 'Plano de revisão', '#2a1418') +
      Array.from({ length: 21 }, (_, j) => { const x = 96 + (j % 7) * 66, y = 110 + Math.floor(j / 7) * 68; return `<rect x="${x}" y="${y}" width="54" height="56" rx="10" fill="#f4eef0"/>${tx(x + 8, y + 22, 17, j + 1, '#b09a9f')}`; }).join('') +
      [0, 1, 3, 7, 16].map((j, n) => `<circle id="${uid}c${n}" cx="${123 + (j % 7) * 66}" cy="${146 + Math.floor(j / 7) * 68}" r="0" fill="#d93a4f"/>`).join('');
    anima = t => [0, 1, 2, 3, 4].forEach(n => g('c' + n).setAttribute('r', 14 * p(t, .2 + n * .45, .5, E.mola)));
  } else if (k === 4) {
    h = grad('#ffffff', '#e4ecfd') + tx(48, 70, 32, 'Acertos por tentativa', '#16223f') + [0, 1, 2, 3, 4].map(j => `<rect id="${uid}b${j}" x="${70 + j * 108}" y="310" width="72" height="0" rx="12" fill="${j === 4 ? '#0b64d8' : '#a9c9f4'}"/>`).join('') + '<path d="M40 312H600" stroke="#c7d0e4" stroke-width="2"/>';
    anima = t => [62, 96, 138, 176, 214].forEach((v, j) => { const q = v * p(t, .1 + j * .18, .8, E.mola), e = g('b' + j); e.setAttribute('y', 310 - q); e.setAttribute('height', Math.max(0, q)); });
  } else if (k === 5) {
    h = grad('#10936f', '#064536') + '<path d="M80 80Q200 40 320 90Q440 40 560 80V300Q440 262 320 312Q200 262 80 300Z" fill="#fbf8ee"/><path d="M320 90V312" stroke="#d9d2bc" stroke-width="3"/>' +
      Array.from({ length: 7 }, (_, j) => `<path d="M112 ${122 + j * 23}q90-18 180 4M348 ${126 + j * 23}q90-24 180-4" stroke="#9aa49d" stroke-width="6" fill="none" stroke-linecap="round"/>`).join('') + `<path id="${uid}a" d="M320 90Q440 40 560 80V300Q440 262 320 312Z" fill="#fffdf6"/>`;
    anima = t => { const q = (t * .55) % 1, s = Math.cos(q * Math.PI); g('a').setAttribute('transform', `translate(320 0) scale(${s} 1) translate(-320 0)`); g('a').setAttribute('fill', s > 0 ? '#fffdf6' : '#eee8d5'); };
  } else if (k === 6) {
    h = grad('#2a5045', '#10241f') + `<g id="${uid}a" fill="none" stroke="#eef5ee" stroke-width="6" stroke-linecap="round"><path d="M70 280V70M70 280H320"/><path d="M76 92C130 190 180 240 310 262" stroke="#ffd56b"/></g>` + it(360, 140, 66, 'esquecer', '#eef5ee') + it(360, 208, 66, 'é normal', '#ffd56b') + it(360, 276, 40, 'revisar segura', '#a9d8c2');
    anima = t => [...g('a').children].forEach((e, j) => { e.setAttribute('stroke-dasharray', 700); e.setAttribute('stroke-dashoffset', 700 * (1 - p(t, .1 + j * .4, 1.3, E.vai))); });
  } else if (k === 7) {
    h = grad('#8262ff', '#3b1f9e') + [0, 1, 2].map(j => `<g id="${uid}c${j}"><rect x="-130" y="-90" width="260" height="180" rx="20" fill="${['#cfc3ff', '#e6dfff', '#ffffff'][j]}"/>${j === 2 ? tx(0, -16, 27, 'Em que ano', '#2a1870', 'text-anchor="middle"') + tx(0, 18, 27, 'foi isso?', '#2a1870', 'text-anchor="middle"') + it(0, 62, 28, 'toque para virar', '#7c5cff', 'text-anchor="middle"') : ''}</g>`).join('');
    anima = t => [0, 1, 2].forEach(j => { const a = p(t, j * .15, .9, E.mola); g('c' + j).setAttribute('transform', `translate(320 ${190 + (1 - a) * 200}) rotate(${(j - 2) * 11 * a + Math.sin(t + j) * 1.5}) translate(${(j - 2) * 30 + 30} ${(2 - j) * -6})`); });
  } else if (k === 8) {
    const r = c.sorte(77), est = Array.from({ length: 40 }, () => [r() * 640, r() * 230, r() * 2 + .6]);
    h = grad('#1a2a6e', '#4a2f7e', 0, 1) + est.map((e, j) => `<circle id="${uid}s${j}" cx="${e[0]}" cy="${e[1]}" r="${e[2]}" fill="#fff"/>`).join('') + '<circle cx="470" cy="110" r="58" fill="#ffe9ad"/><circle cx="494" cy="94" r="52" fill="#263373"/><path d="M0 300Q120 230 260 290T640 270V360H0Z" fill="#0c1033"/>' + tx(48, 150, 52, 'Dormir', '#fff') + it(48, 204, 46, 'também é estudar', '#c9c4ff');
    anima = t => est.forEach((_, j) => g('s' + j).setAttribute('opacity', .35 + .65 * Math.abs(Math.sin(t * 1.7 + j))));
  } else {
    h = grad('#ffc24b', '#f08a24') + tx(40, 72, 32, 'Explique em voz alta', '#3a1d00') + Array.from({ length: 44 }, (_, j) => `<rect id="${uid}b${j}" x="${44 + j * 12.6}" y="180" width="7" height="4" rx="3.5" fill="#3a1d00"/>`).join('');
    anima = t => { for (let j = 0; j < 44; j++) { const v = 14 + Math.abs(Math.sin(j * .47 + t * 5) * Math.sin(j * .13 - t * 2.1)) * 190, e = g('b' + j); e.setAttribute('height', v); e.setAttribute('y', 200 - v / 2); } };
  }
  svg.innerHTML = h; c.a(t => anima(t)); anima(0);
};
