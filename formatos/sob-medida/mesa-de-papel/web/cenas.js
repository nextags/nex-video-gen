// Exemplo curto do estilo, para aprender a tecnica: APAGUE e escreva a cena do seu video.
// O que ele mostra: a folha sobe com palavra e objeto ja chegando; as paginas viram um livro; a camera recua uma vez e
// revela que aquele livro era o primeiro de doze; a tira so entra na conclusao. Os doze estao la, contados.
NEX.cena('mesa', 0, 6, raiz => {
  const { E, pr, mix, acaso, CORES } = MESA, q = (p, padrao) => NEX.quando(p, 1, padrao), emPe = NEX.H > NEX.W;
  const X = 120, Y = 470, COL = emPe ? 3 : 6, LX = 444, LY = 560, L = 326, A = 460, FECHA = 2.2, RECUA = 3.2;
  const folha = MESA.folha(raiz), { mundo } = folha;
  const frase = MESA.frase(mundo, X, 120, [
    [['Dez ', q('dez', .6)], ['páginas ', q('páginas', .8)], ['por dia,', q('dia', 1.3)]],
    [['doze livros', q('doze', 3.6), 'tira'], [' por ano.', q('ano', 4.3)]]]);
  // os livros 2 a 12 ficam por baixo do primeiro, e saem de tras dele
  const etiqueta = '<svg viewBox="0 0 326 460"><path d="M0 0H26V460H0Z" fill="#000" opacity=".16"/><path d="M84 60H246V122H84Z" fill="#f1e6d2"/><path d="M108 82H222M126 100H204" stroke="#3a2e26" stroke-width="6" stroke-linecap="round" opacity=".7"/></svg>';
  const livros = Array.from({ length: 12 }, (_, k) => 11 - k).map(k => [k, MESA.peca(mundo, L, A, CORES[k % CORES.length], etiqueta)]);
  const linhas = '<svg viewBox="0 0 314 446"><path d="M42 60H262M42 100H250M42 140H262M42 180H190M62 240H262M42 280H256M42 320H262M42 360H170" stroke="#5d5046" stroke-width="5" opacity=".45"/></svg>';
  const paginas = Array.from({ length: 10 }, () => MESA.peca(mundo, 314, 446, '#fbf6ec', linhas));

  window.BORRAO = [[.2, .6], [.9, 2], [3.3, 4.5]];                                  // borrao so onde corre
  NEX.cenas.at(-1).quadro = t => {
    folha.sobe(t, 0);
    const c = pr(t, RECUA, 1.15, E.camera);                                         // um recuo so, e depois a deriva lenta
    folha.camera(mix(1 + t * .004, (emPe ? .62 : .66) + (t - 4.3) * .003, c), mix(NEX.W / 2 - (emPe ? 0 : 320), emPe ? 727 : 1393, c), mix(emPe ? 860 : 528, emPe ? 1313 : 800, c));
    frase(t);
    const junta = pr(t, FECHA - .2, .2, E.vira);
    paginas.forEach((e, k) => {
      const p = pr(t, .7 + k * .085, .5, E.pousa);
      e.style.visibility = p > 0 && t < FECHA + .22 ? 'visible' : 'hidden';
      MESA.por(e, mix(NEX.W, X + 6 + acaso(k + 3, 11) * (1 - junta), p), mix(NEX.H, Y + 6 + acaso(k + 19, 9) * (1 - junta), p), mix(34, acaso(k + 41, 3.4) * (1 - junta), p));
    });
    for (const [k, e] of livros) {
      const p = k ? pr(t, RECUA + .2 + k * .08, .52, E.pousa) : 1, vira = k ? 1 : pr(t, FECHA, .44, E.vira);      // o primeiro nasce das paginas
      e.style.visibility = (k ? p : vira) > 0 ? 'visible' : 'hidden';
      e.style.transformOrigin = '0 50%';
      MESA.por(e, X + (k % COL) * LX * p, Y + Math.floor(k / COL) * LY * p, k ? mix(acaso(k + 60, 9), acaso(k + 80, 1.1), p) : 0, `scaleX(${vira})`);
    }
  };
});
