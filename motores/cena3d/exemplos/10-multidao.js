// Acao: multidao com variacao boiando no mar; uma nao e igual as outras. (patinhos)
import { fosco, modelo, plano } from '../cena3d/cena3d.js';
plano('multidao', 0, 4, async p => {
  await p.mundo({ ceu: 'kloofendal_48d_partly_cloudy_puresky', fundo: 'ceu' }); p.sol({ de: 'ceu', cor: '#ffe7c2', forca: 5, suave: 1 });
  const mar = p.mar({ cor: '#0b5a63', onda: .28, escala: 1.1, lado: 120, vento: 60 }), pato = await modelo('rubber_duck_toy', { altura: .2 }), azul = await modelo('rubber_duck_toy', { altura: .26, material: fosco('#2f7fd6', { manchas: .05 }) });
  const boia = (x, z, t) => { const y = mar.alturaEm(x, z, t), e = .12; return { y: y - .035, inclina: (mar.alturaEm(x + e, z, t) - y) / e, arfa: -(mar.alturaEm(x, z + e, t) - y) / e }; };
  p.multidao(pato, 360, { onde: (i, r) => { const x = (i % 18 - 8.5 + (r[0] - .5) * .7) * .36, z = (Math.floor(i / 18) - 9.5 + (r[1] - .5) * .7) * .36, d = Math.hypot(x - .1, z - 1.5); return [x, 0, z, (r[2] - .5) * 6.3, d < .3 || (z > 1.6 && Math.abs(x) < .3) ? 0 : 1]; }, varia: .18, anima: (t, i, r, [x, , z]) => { const b = boia(x, z, t); return { y: b.y, inclina: b.arfa, rola: b.inclina }; } });
  p.por(azul); p.cadaQuadro(t => { const b = boia(.1, 1.5, t); azul.position.set(.1, b.y, 1.5); azul.rotation.set(b.arfa, -.5 + t * .12, b.inclina); });
  p.camera({ lente: 50, abertura: .03, foco: azul, trilho: [{ t: 0, de: [-.35, .42, 2.9], olha: [.05, .14, 1.4] }, { t: 4, de: [.2, 1.25, 3.4], olha: [.08, .05, 1.1] }] });
});
