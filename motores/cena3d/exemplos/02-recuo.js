// Camera: recuo de escala, de uma vela a centenas delas. (vigilia no campo)
import { E, THREE, cilindro, chao, fosco, luminoso, materia, organico, plano, recuo, sorte, torno } from '../cena3d/cena3d.js';
plano('recuo', 0, 5, async p => {
  await p.mundo({ ceu: ['#0b1730', '#2a3358', '#050608'], fundo: ['#0a1430', '#31365c'], luzCeu: .12 });
  p.nevoa({ cor: '#141a33', densidade: .3, alcance: 90 });
  p.por(chao(await materia('forrest_ground_01', { tamanho: 2, cor: '#8f9a80' }), { lado: 400, relevo: .05 }));
  const v = new THREE.Group(), chama = torno([[.0005, 0], [.0065, .006], [.0085, .014], [.006, .028], [.0025, .042], [.0005, .052]], luminoso('#ff9a3c', 8)), pavio = cilindro(.0012, .014, fosco('#1a0f08')); chama.position.y = .126; pavio.position.y = .118; v.add(pavio, cilindro(.019, .12, organico('#f3e2c0', { translucido: 1.4 })), chama);
  const lugar = (i, r) => { if (!i) return [0, 0, 0, 0, 1]; const k = Math.sqrt(i / 900), a = k * 19, d = k * 17 + (r[0] - .5) * .5; return [Math.cos(a) * d, 0, Math.sin(a) * d, 0, 1 + r[2] * .5]; };
  const m = p.multidao(v, 900, { onde: lugar, varia: .2, anima: (t, i, r) => ({ escala: 1 + .06 * Math.sin(t * 13 + r[4] * 40) }) }); const g = sorte(3)() * 6;
  p.lampada({ em: [0, .16, .0], cor: '#ff9340', forca: t => 2.4 + .3 * Math.sin(t * 17 + g), alcance: .22, visivel: false, sombra: false });
  p.camera({ lente: 40, abertura: .03, de: recuo({ alvo: [0, .1, 0], direcao: [.25, .28, 1], de: .5, ate: 95, t: .5, dura: 4.2, curva: E.macio, sobe: .8 }), olha: [0, .1, 0], giro: t => 6 - t * 1.2 });
  p.filme({ clima: 'escura', escuro: true, brilho: .7, sombras: '#8fa0d8' }); void m;
});
