// Acao: liquido que enche um copo. (suco de uva)
import { agua, chao, fosco, plano, prende, torno, vidro } from '../cena3d/cena3d.js';
plano('liquido', 0, 4, async p => {
  await p.mundo({ ceu: 'studio_small_08', fundo: ['#f4b8c4', '#e58ba0'], fundoForca: 1.1 });
  p.painel({ de: [.5, .5, -.6], olha: [0, .08, 0], tam: [.5, .7], cor: '#fff4ee', forca: 5 }); p.painel({ de: [-.7, .3, .4], olha: [0, .08, 0], tam: [.2, .6], cor: '#ffffff', forca: 2 });
  const dentro = [[.001, .008], [.026, .010], [.031, .05], [.036, .10], [.040, .145]], copo = torno([[.001, 0], [.029, 0], [.034, .05], [.039, .10], [.0432, .147], [.0412, .148], [.0375, .10], [.0325, .05], [.0275, .012], [.001, .010]], vidro({ fino: true }));
  p.por(copo, chao(fosco('#f0a3b4', { manchas: .05 }), { lado: 2.4, some: .02 }));
  p.encher({ perfil: dentro, nivel: t => .010 + .098 * prende((t - .35) / 2.6), material: agua({ cor: '#7a1040', funda: .035 }), onda: t => .03 * prende(3.6 - t), jorro: { de: [.012, .30, 0], raio: .0055, t: .2, ate: 2.95 } });
  p.camera({ lente: 85, abertura: .03, foco: copo, trilho: [{ t: 0, de: [-.1, .16, .55], olha: [0, .085, 0] }, { t: 4, de: [.06, .13, .5], olha: [0, .08, 0] }] });
  p.filme({ clima: 'clara' });
});
