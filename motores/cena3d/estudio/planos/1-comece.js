// Este plano so prova que o estudio roda: apague e escreva os seus.
// A fala manda no tempo: NEX.quando('palavra', 1, 2) e o segundo em que ela e dita (2 se nao achar); o filme acaba em ROTEIRO.duracao.
import { E, chao, esmalte, fosco, mistura, p as prog, plano, torno, vista } from '../cena3d/cena3d.js';
const fim = ROTEIRO.duracao, vira = NEX.quando('palavra', 1, fim * .5);
plano('comece', 0, fim, async p => {
  await p.mundo({ ceu: ['#b9c6d8', '#f2dcc0', '#5a4636'], fundo: ['#39454f', '#8a6a4c'], luzCeu: .8 });
  p.sol({ de: [-2, 1.3, .8], cor: '#fff0dc', forca: 5, suave: 1.5, recorte: 'persiana' });
  const vaso = torno([[0, 0], [.07, 0], [.1, .05], [.105, .11], [.075, .18], [.04, .22], [.045, .25], [.052, .26], [.044, .26], [.036, .22], [0, .2]], esmalte('#2f6f73'));
  p.por(chao(fosco('#b98d62', { manchas: .5, granulo: .4 }), { lado: 12 }), vaso);
  p.camera({ lente: 60, abertura: .03, foco: vaso, trilho: [{ t: 0, ...vista(vaso, [-.5, .35, 1], .42, 60) }, { t: fim, ...vista(vaso, [.35, .25, 1], .6, 60) }], mao: .2 });
  p.cadaQuadro(t => { vaso.rotation.y = mistura(0, .8, prog(t, vira, .8, E.vai)); });
});
