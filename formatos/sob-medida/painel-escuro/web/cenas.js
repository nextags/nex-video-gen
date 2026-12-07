// Formato "painel-escuro". Zonas fixas (cabecalho, apresentador) + uma grade de cartoes por cena.
// Para outro video: troque so os dados de CENAS abaixo (titulo da marca, total de fases, cartoes de cada cena).
NEX.opcoes({ legenda: true, porTrecho: 2, maxLetras: 14 });
const MARCA = ['Sua loja no', 'piloto automático'];
const ICONES = {
  balao: '<svg class="ic" viewBox="0 0 68 68"><ellipse cx="34" cy="30" rx="30" ry="22" fill="#e9e4f7"/><path d="M14 44 L8 60 L28 50Z" fill="#e9e4f7"/></svg>',
  sino: '<svg class="ic" viewBox="0 0 68 68"><path d="M34 6c-12 0-18 9-18 22v12l-8 10h52l-8-10V28C52 15 46 6 34 6z" fill="#ff5fa8"/><circle cx="34" cy="58" r="7" fill="#ff5fa8"/></svg>',
  folha: '<svg class="ic" viewBox="0 0 68 68"><path d="M14 4h28l14 14v46H14z" fill="#e6dcf5"/><path d="M22 28h24M22 38h24M22 48h16" stroke="#8d82a6" stroke-width="4"/></svg>',
  carrinho: '<svg class="ic" viewBox="0 0 68 68"><path d="M4 10h10l8 34h32l8-24H20" fill="none" stroke="#7fd1ff" stroke-width="6" stroke-linejoin="round"/><circle cx="26" cy="56" r="6" fill="#7fd1ff"/><circle cx="50" cy="56" r="6" fill="#7fd1ff"/></svg>',
};
// cada cena: [inicio, fim, fase (1-8), [[icone, titulo, sub, palavra que faz o cartao entrar], ...]]
const fim = (window.WORDS || []).length ? WORDS[WORDS.length - 1].e + 0.7 : 12;
const CENAS_DADOS = [
  [0, NEX.quando('Muita', 1, fim / 3), 1, [['carrinho', 'Sete em dez', 'vão embora no caixa', 'Sete']]],
  [NEX.quando('Muita', 1, fim / 3), NEX.quando('Quem', 1, fim * 2 / 3), 2, [['balao', 'Não é anúncio', 'o buraco é o carrinho', 'Muita'], ['carrinho', 'Carrinho', 'onde a venda vaza', 'buraco']]],
  [NEX.quando('Quem', 1, fim * 2 / 3), fim, 3, [['sino', 'Avisa', 'em dez minutos', 'lembrete'], ['balao', 'Conversa', 'pelo WhatsApp', 'volta.'], ['folha', 'Recupera', 'a venda perdida', 'Comenta']]],
];

function topo(raiz, fase, tCena0) {
  const t = NEX.el('div', null, null, raiz); t.id = 'topo';
  NEX.el('div', 'marca', `${MARCA[0]}<b>${MARCA[1]}</b>`, t);
  const rel = NEX.el('div', 'relogio', '', t);
  const fases = NEX.el('div', 'fases', Array.from({ length: 8 }, (_, i) => `<i class="${i < fase - 1 ? 'feita' : ''}">${i + 1}</i>`).join(''), t);
  return { rel, atual: fases.children[fase - 1] };
}

CENAS_DADOS.forEach(([ini, fimC, fase, cartoes], k) => {
  NEX.cena('c' + k, ini, fimC, (raiz, tl, ctx) => {
    const { rel, atual } = topo(raiz, fase);
    const grade = NEX.el('div', 'grade', null, raiz);
    cartoes.forEach(([ic, titulo, sub, palavra], i) => {
      const c = NEX.el('div', 'item', `${ICONES[ic]}<h3>${titulo}</h3><p>${sub}</p><span class="ok"></span>`, grade);
      const t0 = Math.max(0.05 + i * 0.25, ctx.rel(NEX.quando(palavra, 1, ini)) - 0.1);
      tl.from(c, { y: 60, opacity: 0, scale: 0.94, duration: 0.4, ease: 'power3.out' }, t0);
      tl.from(c.querySelector('.ok'), { scale: 0, duration: 0.3, ease: 'back.out(2.5)' }, t0 + 0.45);
    });
    const ap = NEX.el('div', 'apresentador', '<div class="cabelo"></div><div class="cabeca"></div><div class="corpo"></div>', raiz);
    tl.fromTo(ap, { y: 0 }, { y: -10, duration: 0.9, ease: 'sine.inOut', yoyo: true, repeat: Math.ceil(ctx.dur / 0.9) }, 0);
    tl.to(atual, { backgroundColor: '#f2a13a', color: '#1a1205', duration: 0.3 }, Math.max(0, ctx.dur - 0.5));
    const cena = NEX.cenas[NEX.cenas.length - 1];
    cena.quadro = (tc, tv) => {                       // cronometro regressivo: 30:00 no inicio, 00:00 no fim
      const resta = Math.max(0, 1800 * (1 - tv / fim));
      rel.textContent = String(Math.floor(resta / 60)).padStart(2, '0') + ':' + String(Math.floor(resta % 60)).padStart(2, '0');
    };
  });
});
