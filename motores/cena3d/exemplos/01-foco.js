// Camera: o foco passa de uma peca para outra enquanto o trilho avanca. (xadrez)
import { plano, modelo } from '../cena3d/cena3d.js';
plano('foco', 0, 4, async p => {
  await p.mundo({ ceu: 'studio_small_08', fundo: ['#1c2b2a', '#070b0b'], luzCeu: .8 });
  p.painel({ de: [-.7, .7, -.3], olha: [0, .05, 0], tam: [.5, .7], cor: '#ffe3b8', forca: 5 });
  p.contorno({ cor: '#8fd0ff', forca: 3, lado: 1 });
  p.por(await modelo('chess_set', { maior: .6 }));
  const perto = [.0, .05, .16], longe = [.05, .06, -.18];
  p.camera({ lente: 70, abertura: .05, mao: .4, trilho: [{ t: 0, de: [-.16, .14, .62], olha: [.0, .05, 0], foco: perto }, { t: 1.6, de: [-.12, .135, .56], olha: [.0, .05, 0], foco: perto }, { t: 2.6, de: [-.09, .13, .52], olha: [.01, .055, 0], foco: longe }, { t: 4, de: [-.05, .125, .47], olha: [.02, .055, 0], foco: longe }] });
});
