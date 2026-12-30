// Luz: sol de fim de tarde por uma persiana, poeira no ar. (ukulele na parede)
import { caixa, chao, fosco, materia, modelo, parede, plano } from '../cena3d/cena3d.js';
plano('luz', 0, 4, async p => {
  await p.mundo({ ceu: 'brown_photostudio_02', fundo: '#1a0f0c', luzCeu: .55 });
  p.sol({ de: t => [-2.2 + t * .08, 1.5, 1.7], cor: '#ffb066', forca: 9, suave: .5, recorte: { tipo: 'persiana', tam: .55, dist: 3, giro: 8 } });
  p.nevoa({ cor: '#2a1a14', densidade: .22, raios: 1.2 }); p.poeira({ n: 420, area: .8, em: [0, .4, .4] });
  const fundo = parede(await materia('beige_wall_001', { tamanho: 1.6, cor: '#c98f6a' }), { largura: 6, z: -.12 });
  const uku = await modelo('Ukulele_01', { altura: .72 }); uku.rotation.set(-.12, .35, .10);
  p.por(fundo, chao(await materia('wood_floor', { tamanho: 1.2 }), { lado: 6 }), uku); const rod = caixa([6, .09, .02], fosco('#d9c3ad')); rod.position.z = -.11; p.por(rod);
  p.camera({ lente: 45, abertura: .02, foco: uku, trilho: [{ t: 0, de: [.45, .42, 1.55], olha: [.02, .36, 0] }, { t: 4, de: [.1, .46, 1.35], olha: [.0, .38, 0] }] });
});
