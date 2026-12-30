// Acao: vapor contra a luz. (cha da manha)
import { agua, chao, cilindro, materia, modelo, plano } from '../cena3d/cena3d.js';
plano('vapor', 0, 4, async p => {
  await p.mundo({ ceu: 'brown_photostudio_02', fundo: ['#2c3626', '#11150d'], luzCeu: .8 });
  p.sol({ de: [1.4, 1.1, -1.8], cor: '#ffe2ae', forca: 7, suave: 2, recorte: { tipo: 'folhas', tam: .35, dist: 3, denso: .35 } });
  const xic = await modelo('tea_set_01', { maior: .13, parte: 'cup_small_01', giro: -50 }), pires = await modelo('tea_set_01', { maior: .16, parte: 'saucer_circular_03' }), bule = await modelo('tea_set_01', { altura: .2, parte: 'teapot', giro: 60 }); xic.position.y = .008; bule.position.set(-.13, 0, -.2);
  const cha = cilindro(.036, .004, agua({ cor: '#8a3d10', funda: .05 })); cha.position.y = .058;
  p.por(chao(await materia('wood_table_worn', { tamanho: .9, cor: '#c9b79c' }), { lado: 6 }), xic, pires, bule, cha);
  p.nuvem({ em: [0, .065, 0], cor: '#ffffff', n: 70, tam: .032, sobe: .2, abre: .03, denso: .2, vento: [.02, 0], t: -3 });
  p.camera({ lente: 70, abertura: .035, foco: xic, trilho: [{ t: 0, de: [-.16, .17, .52], olha: [-.01, .085, 0] }, { t: 4, de: [-.04, .15, .46], olha: [0, .085, 0] }] });
});
