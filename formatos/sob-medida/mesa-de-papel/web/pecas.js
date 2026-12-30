// Mesa de Papel: as pecas. Servem ao sob medida e ao video longo. Tudo e funcao do tempo; nada guarda estado entre quadros.
const MESA = (() => {
  const bez = (x1, y1, x2, y2) => p => {
    if (p <= 0) return 0; if (p >= 1) return 1;
    let a = 0, b = 1, s = p;
    for (let i = 0; i < 30; i++) { s = (a + b) / 2; if (3 * (1 - s) ** 2 * s * x1 + 3 * (1 - s) * s * s * x2 + s ** 3 < p) a = s; else b = s; }
    return 3 * (1 - s) ** 2 * s * y1 + 3 * (1 - s) * s * s * y2 + s ** 3;
  };
  const E = { folha: bez(.05, .6, .4, 1), pousa: bez(.12, .82, .2, 1), camera: bez(.62, 0, .16, 1), vira: bez(.5, 0, .3, 1), tira: bez(.35, .1, .25, 1) };
  const pr = (t, ini, dur, curva) => { const p = Math.min(1, Math.max(0, (t - ini) / dur)); return curva ? curva(p) : p; };
  const mix = (a, b, p) => a + (b - a) * p;
  const acaso = (n, a = 1) => { const x = Math.sin(n * 127.1 + 311.7) * 43758.5453; return ((x - Math.floor(x)) * 2 - 1) * a; };   // -a..a, sempre o mesmo

  function filtros() {                                     // corte de tesoura e falha de tinta
    if (document.getElementById('mp-corte')) return;
    const d = document.createElement('div');
    d.innerHTML = `<svg width="0" height="0" style="position:absolute"><defs>
      <filter id="mp-corte" x="-5%" y="-5%" width="110%" height="110%"><feTurbulence type="fractalNoise" baseFrequency=".035" numOctaves="2" seed="4"/><feDisplacementMap in="SourceGraphic" scale="4"/></filter>
      <filter id="mp-letra" x="-3%" y="-6%" width="106%" height="112%"><feTurbulence type="fractalNoise" baseFrequency=".09" numOctaves="2" seed="8"/><feDisplacementMap in="SourceGraphic" scale="3.2"/></filter></defs></svg>`;
    document.body.appendChild(d.firstChild);
  }

  // a folha que sobe por cima do que havia. `mundo` e onde tudo mora; a camera move o mundo, nunca a folha
  function folha(raiz) {
    filtros();
    const el = NEX.el('div', 'mp-folha', null, raiz), vista = NEX.el('div', 'mp-vista', null, el), mundo = NEX.el('div', 'mp-mundo', null, vista);
    NEX.el('div', 'mp-tampo', null, mundo); NEX.el('div', 'mp-luz', null, vista); NEX.el('div', 'mp-borda', null, el);
    return {
      el, mundo,
      sobe: (t, ini) => { el.style.transform = `translate3d(0,${(1 - pr(t, ini, 1.8, E.folha)) * (NEX.H + 32)}px,0)`; },
      // s: escala; (cx, cy): ponto do mundo no centro do quadro
      camera: (s, cx, cy) => { mundo.style.transform = `translate3d(${NEX.W / 2 - cx * s}px,${NEX.H / 2 - cy * s}px,0) scale(${s})`; }
    };
  }

  // linhas: [[['Dez ', 0.6], ['paginas', 0.8]], [['doze livros', 3.2, 'tira']]] -> cada palavra surge no segundo dela; 'tira' cola o papel de destaque
  function frase(mundo, x, y, linhas) {
    const el = NEX.el('div', 'mp-frase', null, mundo), partes = [];
    el.style.left = x + 'px'; el.style.top = y + 'px';
    for (const l of linhas) {
      const linha = NEX.el('div', 'mp-linha', null, el), tinta = NEX.el('div', 'mp-tinta', null, linha);
      for (const [txt, ini, modo] of l) {
        const s = NEX.el('span', null, txt, tinta);
        partes.push([s, ini, modo === 'tira' ? NEX.el('div', 'mp-tira', txt, linha) : null]);
      }
    }
    return t => partes.forEach(([s, ini, tira]) => {
      s.style.opacity = pr(t, ini, .17);
      if (!tira) return;
      const k = pr(t, ini + .22, .48, E.tira);
      tira.style.marginLeft = s.offsetLeft + 'px'; tira.style.opacity = k > 0 ? 1 : 0;
      tira.style.clipPath = `inset(-20px ${100 - k * 102}% -20px -20px)`; tira.style.transform = 'rotate(-.45deg)';
    });
  }

  // um recorte de papel: retangulo colorido com o que for desenhado em svg por cima
  function peca(mundo, w, h, cor, svg = '') {
    const e = NEX.el('div', 'mp-peca', svg, mundo);
    e.style.width = w + 'px'; e.style.height = h + 'px'; e.style.backgroundColor = cor;
    return e;
  }
  const por = (e, x, y, giro = 0, extra = '') => { e.style.transform = `translate3d(${x}px,${y}px,0) rotate(${giro}deg) ${extra}`; };
  return { E, pr, mix, acaso, folha, frase, peca, por, CORES: ['#b4503a', '#2f5a5e', '#d8a24a', '#6f7446', '#33404f', '#c9826b'] };
})();
