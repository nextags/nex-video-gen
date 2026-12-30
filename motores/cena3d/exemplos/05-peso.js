// Acao: corpos com peso caem, batem e assentam numa tigela. (limoes)
import { chao, materia, modelo, plano, sorte } from '../cena3d/cena3d.js';
plano('peso', 0, 4, async p => {
  await p.mundo({ ceu: 'brown_photostudio_02', fundo: ['#5fb0c4', '#2f7f98'], fundoForca: 1.1 });
  p.sol({ de: [-1.6, 2.2, 1.1], cor: '#fff1d2', forca: 5, suave: 5 });
  const mesa = chao(await materia('concrete_wall_008', { tamanho: 1.5, cor: '#bfe3ea', tinge: .8 }), { lado: 8 }), tigela = await modelo('wooden_bowl_01', { maior: .36 });
  const r = sorte(8), limoes = []; for (let i = 0; i < 15; i++) { const l = await modelo('lemon', { maior: .1 }); l.position.set((r() - .5) * .16, .55 + i * .13, (r() - .5) * .16); l.rotation.set(r() * 6, r() * 6, r() * 6); limoes.push(l); }
  p.por(mesa, tigela, ...limoes); await p.cair(limoes, { obstaculos: [tigela], quique: .3, gira: (i, q) => [q() * 6 - 3, 0, q() * 6 - 3] });
  p.camera({ lente: 60, abertura: .02, foco: tigela, trilho: [{ t: 0, de: [.3, .52, 1.25], olha: [0, .14, 0] }, { t: 4, de: [-.05, .48, 1.1], olha: [0, .10, 0] }], mao: .3 });
  p.filme({ clima: 'clara' });
});
