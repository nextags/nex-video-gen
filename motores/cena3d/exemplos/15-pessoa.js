// Pessoa gravada entre camadas 3D, com a luz e a sombra do lugar. (vinheta de programa)
// Vem sem a gravacao. Ponha a sua: um video da pessoa da cintura para cima, de frente, e rode  nex.py recorte <projeto> video.mp4 pessoa
// (cria web/midia/pessoa). Sem ele, este plano nao monta.
import { caixa, chao, fosco, letra, materia, modelo, parede, plano } from '../cena3d/cena3d.js';
plano('pessoa', 0, 4, async p => {
  await p.mundo({ ceu: 'studio_small_08', fundo: ['#f0592a', '#b5301a'] });
  p.sol({ de: [-2, 1.4, 1.5], cor: '#ffe9cf', forca: 4, suave: 1.2, recorte: { tipo: 'janela', tam: 2.4, dist: 4, giro: -8 } }); p.contorno({ cor: '#ffb27a', forca: 4, lado: 1 });
  const fundo = parede(await materia('beige_wall_001', { tamanho: 2.4, cor: '#f2683c', tinge: .8 }), { largura: 12, z: -1.3 });
  const l = await letra('NO\nAR', fosco('#ffe2c4'), { fonte: 'Anton-Regular', altura: .62, espessura: .2, linha: 1.12 }); l.position.set(0, .98, -.7);
  const eu = p.pessoa('pessoa', { altura: 1.75, luz: .75 }); eu.position.set(.02, -.32, 0);
  const planta = await modelo('calathea_orbifolia_01', { altura: .8, parte: '_01_a' }); planta.position.set(.62, -.28, .85);
  const mesa = caixa([3, .5, .7], await materia('dark_wood', { tamanho: 1.2 }), { chanfro: .02 }); mesa.position.set(0, -.42, .5); planta.position.set(.62, .08, .5);
  p.por(fundo, l, eu, planta, mesa); p.camera({ lente: 50, abertura: .035, foco: eu, trilho: [{ t: 0, de: [-.45, .95, 4.1], olha: [.02, .92, 0] }, { t: 4, de: [.3, .95, 3.6], olha: [.02, .92, 0] }], mao: .3 });
});
