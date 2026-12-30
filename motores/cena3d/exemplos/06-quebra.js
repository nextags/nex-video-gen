// Acao: um vaso oco se parte onde o golpe acerta. (ceramica)
import { chao, esfera, esmalte, fosco, materia, metal, p as prog, plano, torno } from '../cena3d/cena3d.js';
plano('quebra', 0, 4, async p => {
  await p.mundo({ ceu: 'studio_small_08', fundo: ['#d9c7b0', '#a58f78'] });
  p.sol({ de: [2, 1.6, .8], cor: '#fff0dc', forca: 5, suave: 2 });
  const fora = [[.001, 0], [.075, .004], [.10, .05], [.135, .14], [.12, .23], [.06, .29], [.05, .32], [.07, .345]], perfil = [...fora, [.064, .345], [.043, .32], [.053, .287], [.112, .228], [.127, .14], [.092, .055], [.001, .014]];
  const vaso = torno(perfil, esmalte('#1f5f8b', { manchas: .25 })), bola = esfera(.035, metal('#6d6a66', { rugoso: .45 }), { centro: true });
  p.por(chao(await materia('concrete_floor_worn_001', { tamanho: 1.6, cor: '#e8d9c4' }), { lado: 8 }), vaso, bola);
  p.cadaQuadro(t => { const k = prog(t, .6, .4, x => x); bola.position.set(1.3 - 1.42 * k - Math.max(0, t - 1) * 1.6, .2 - Math.max(0, t - 1) ** 2 * .7, .02); bola.visible = t < 1.45; });
  await p.quebrar(vaso, { t: .97, pedacos: 60, ponto: [.12, .19, .02], forca: 1.5, oco: true, dentro: fosco('#d8c3a5'), curva: k => k * (.35 + .65 * k) });
  p.camera({ lente: 55, abertura: .015, foco: [0, .15, .08], trilho: [{ t: 0, de: [-.25, .33, 1.35], olha: [0, .15, 0] }, { t: 4, de: [.15, .28, 1.15], olha: [0, .10, 0] }] });
});
