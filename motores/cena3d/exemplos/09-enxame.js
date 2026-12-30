// Acao: enxame que se arruma num desenho. (abelhas e favo)
import { desenho, fosco, plano } from '../cena3d/cena3d.js';
plano('enxame', 0, 4, async p => {
  await p.mundo({ ceu: 'kloofendal_48d_partly_cloudy_puresky', fundo: ['#f7c64a', '#dd7f1c'] });
  p.sol({ de: [-1, 1.2, 1.9], cor: '#fff3d6', forca: 6, suave: 3 });
  const favo = desenho(700, 700, (g, w, h) => { g.lineWidth = 26; g.strokeStyle = '#5a2c0a'; for (const [cx, cy] of [[0, 0], [1.5, .866], [-1.5, .866], [1.5, -.866], [-1.5, -.866], [0, 1.732], [0, -1.732]]) { g.beginPath(); for (let i = 0; i < 7; i++) { const a = i * Math.PI / 3; g.lineTo(w / 2 + (cx + Math.cos(a)) * 118, h / 2 + (cy + Math.sin(a)) * 118); } g.closePath(); g.stroke(); } });
  await p.enxame({ forma: { tex: favo }, tam: [1.3, 1.3], em: [0, .1, 0], de: [-1.2, .3, -.8], espalha: 1.1, n: 5200, t: .2, dura: 2.2, grao: .0085, material: fosco('#ffffff', { manchas: .3 }), corDaFoto: false, cores: ['#f6b21b', '#3a1d08', '#e08d12'] });
  p.camera({ lente: 50, abertura: .03, foco: [0, .75, 0], trilho: [{ t: 0, de: [.9, .6, 3.4], olha: [0, .75, 0] }, { t: 4, de: [-.35, .75, 2.9], olha: [0, .75, 0] }] });
});
