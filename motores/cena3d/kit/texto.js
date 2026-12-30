// Texto que mora na cena: tem corpo, recebe luz e sombra. Fontes: arquivos .ttf de fonts/ pelo nome.
import { TTFLoader } from 'three/addons/loaders/TTFLoader.js';
import { Font } from 'three/addons/loaders/FontLoader.js';
import { TextGeometry } from 'three/addons/geometries/TextGeometry.js';
import { THREE, V, cor, falha, nasce, valor } from './util.js';
import { Plano } from './nucleo.js';
import { buscar, imagem, papel, textura } from './material.js';
import { caixa, peca } from './pecas.js';

const fontes = {}, faces = {};
const urlFonte = n => (n.includes('/') ? n : 'fonts/' + n) + (/\.(ttf|otf)$/.test(n) ? '' : '.ttf');
const abrirFonte = n => (fontes[n] ||= (async () => { await buscar(urlFonte(n), `fonte '${n}' nao esta em web/fonts/`); return new Font(await new TTFLoader().loadAsync(urlFonte(n))); })());
const faceDe = async n => { if (!faces[n]) { faces[n] = 'c3d-' + n.replace(/\W/g, ''); const f = new FontFace(faces[n], `url(${urlFonte(n)})`); await f.load().catch(() => falha(`fonte '${n}' nao esta em web/fonts/`)); document.fonts.add(f); } return faces[n]; };

// letra solida. devolve um grupo; .letras = cada letra (para animar uma a uma). \n quebra a linha
export async function letra(txt, mat, { fonte, altura = 1, espessura = altura * .22, chanfro = altura * .014, entre = 0, linha = 1.18 } = {}) {
  if (!fonte) falha("letra(texto, material, {fonte}): escolha a fonte (arquivo de web/fonts/, ex.: 'Anton-Regular')");
  const f = await abrirFonte(fonte), g = new THREE.Group(), esc = f.data.resolution, linhas = String(txt).split('\n'); g.letras = [];
  const op = { font: f, size: altura, depth: espessura - 2 * chanfro, curveSegments: 14, bevelEnabled: true, bevelSize: chanfro, bevelThickness: chanfro, bevelSegments: 4 }, H = new TextGeometry('H', { ...op, bevelEnabled: false }); H.computeBoundingBox(); const k = altura / (H.boundingBox.max.y || altura);
  linhas.forEach((l, li) => { let x = 0; const desta = []; for (const ch of l) { const gl = f.data.glyphs[ch] || f.data.glyphs['?'], av = (gl?.ha || esc * .5) / esc * altura * k + entre * altura; if (ch.trim()) { const m = peca(new TextGeometry(ch, { ...op, size: altura * k }).translate(0, 0, -espessura / 2 + chanfro), mat, { base: false }); m.geometry.computeBoundingBox(); const c = (m.geometry.boundingBox.min.x + m.geometry.boundingBox.max.x) / 2; m.geometry.translate(-c, 0, 0); m.position.set(x + c, (linhas.length - 1 - li) * altura * linha, 0); desta.push(m); } x += av; }
    const larg = x - entre * altura; for (const m of desta) { delete m.userData.nasceu; m.position.x -= larg / 2; m.userData.casa = m.position.clone(); g.add(m); g.letras.push(m); } });
  g.userData.texto = true; return nasce(g, `letra '${String(txt).split('\n')[0]}'`);
}

// desenho livre (canvas 2D) que vira textura: rotulo, tela de aplicativo, cartaz, mapa. desenha(ctx, largura, altura)
export function desenho(largura, altura, desenha) { const c = document.createElement('canvas'); c.width = largura; c.height = altura; const g = c.getContext('2d'); desenha(g, largura, altura); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 16; t.refaz = d => { g.clearRect(0, 0, largura, altura); d(g, largura, altura); t.needsUpdate = true; }; return t; }
// texto ajustado a uma area (px): maior corpo que cabe
export async function escrito(txt, { fonte, cor: c, fundo = null, tam = [1, 1], margem = .08, alinha = 'center', px = 1400 } = {}) {
  if (!fonte || !c) falha('texto impresso: escolha fonte e cor'); const fam = await faceDe(fonte), W = Math.round(px * Math.min(1, tam[0] / tam[1])), H = Math.round(W * tam[1] / tam[0]), L = String(txt).split('\n');
  return desenho(W, H, (g, w, h) => { if (fundo) { g.fillStyle = fundo; g.fillRect(0, 0, w, h); } g.fillStyle = c; g.textAlign = alinha; g.textBaseline = 'middle'; const m = Math.min(w, h) * margem; let s = (h - 2 * m) / L.length / 1.12; g.font = `${s}px ${fam}`; s *= Math.min(1, (w - 2 * m) / Math.max(...L.map(l => g.measureText(l).width))); g.font = `${s}px ${fam}`; L.forEach((l, i) => g.fillText(l, alinha === 'center' ? w / 2 : alinha === 'left' ? m : w - m, h / 2 + (i - (L.length - 1) / 2) * s * 1.12 + s * .04)); });
}
const impresso = (t, o = {}) => new THREE.MeshPhysicalMaterial({ map: t, roughness: .7, specularIntensity: .4, alphaHash: true, ...o });

// placa: corpo solido (material seu) com o texto pintado na frente
export async function placa(txt, mat, { tam = [2, 1], espessura = Math.min(...tam) * .08, fonte, cor: c, margem, chanfro } = {}) {
  const g = new THREE.Group(), b = caixa([tam[0], tam[1], espessura], mat, { chanfro }), f = new THREE.Mesh(new THREE.PlaneGeometry(...tam), impresso(await escrito(txt, { fonte, cor: c, tam, margem }))); f.position.set(0, tam[1] / 2, espessura / 2 + Math.min(...tam) * .0008); f.receiveShadow = true; delete b.userData.nasceu; g.add(b, f); g.userData.texto = true; return nasce(g, `placa '${String(txt).split('\n')[0]}'`);
}
// etiqueta de papel. raio > 0 enrola em volta de um cilindro de eixo vertical (garrafa, pote); tex = desenho proprio
export async function etiqueta(txt, { tam = [1, .6], raio = 0, fonte, cor: c, fundo, tex, margem } = {}) {
  if (!tex && !fundo) falha('etiqueta: escolha fundo (cor do papel)'); const t = tex || await escrito(txt, { fonte, cor: c, fundo, tam, margem }), g = new THREE.PlaneGeometry(tam[0], tam[1], 64, 4), a = g.attributes.position;
  if (raio) { for (let i = 0; i < a.count; i++) { const w = a.getX(i) / raio; a.setXYZ(i, Math.sin(w) * raio, a.getY(i), Math.cos(w) * raio); } g.computeVertexNormals(); } const m = papel('#ffffff', { manchas: .03 }); m.map = t; m.userData.k3.translucido.value.set(0, 0, 0, 0); const e = nasce(peca(g, m), `etiqueta '${String(txt).split('\n')[0]}'`); e.userData.texto = true; return e;
}
// fita com texto correndo ao longo de uma curva; ate(t) 0..1 desenrola. torce = voltas ao longo do caminho
Plano.prototype.fita = async function (txt, pontos, { larg = .2, cor: c, corTexto, fonte, ate = 1, repete = 1, torce = 0, material } = {}) {
  if (!c) falha('p.fita: escolha cor'); const curva = new THREE.CatmullRomCurve3(pontos.map(q => V(q))), comp = curva.getLength(), n = 220, m = material || tecido1(c); if (txt) { const tam = [comp / repete, larg]; m.map = await escrito(txt, { fonte, cor: corTexto, fundo: c, tam, margem: .14, px: 4096 }); m.color.set('#fff'); m.map.wrapS = THREE.RepeatWrapping; m.map.repeat.x = repete; }
  const g = new THREE.PlaneGeometry(1, 1, n, 6), a = g.attributes.position, uv = g.attributes.uv, q = V(), tg = V(), lado = V(), up = V(0, 1, 0), me = peca(g, m, { base: false }); m.side = THREE.DoubleSide; me.frustumCulled = false; me.userData.foraDaCaixa = true;
  this.cadaQuadro(t => { const k = Math.max(1e-4, valor(ate, t)); for (let i = 0; i <= n; i++) { const u = i / n * k; curva.getPointAt(u, q); curva.getTangentAt(u, tg); lado.copy(up).addScaledVector(tg, -up.dot(tg)).normalize().applyAxisAngle(tg, torce * u * 6.283 + Math.sin(u * 9 + t * 1.6) * .16); for (let j = 0; j <= 6; j++) { const id = j * (n + 1) + i, s = (.5 - j / 6) * larg; a.setXYZ(id, q.x + lado.x * s, q.y + lado.y * s, q.z + lado.z * s); uv.setXY(id, u, 1 - j / 6); } } a.needsUpdate = uv.needsUpdate = true; g.computeVertexNormals(); });
  this.por(me); return me;
};
const tecido1 = c => { const m = new THREE.MeshPhysicalMaterial({ color: cor(c), roughness: .55, sheen: .6, sheenRoughness: .4, sheenColor: cor(c), side: THREE.DoubleSide }); return m; };

// ------------------------------------------------------------------ tela acesa e pessoa gravada (quadro exato, por tempo)
function quadros(P, id, { corte = 0, velocidade = 1, recorte = false, repete = false }, usa) {
  const m = (window.MIDIA || {})[id]; if (!m) falha(`midia '${id}' nao preparada: node cena3d.mjs video arquivo.mp4 ${id}  (ou nex.py midia / nex.py recorte)`); if (recorte && !m.pessoa) falha(`midia '${id}' sem recorte: use nex.py recorte, ou node cena3d.mjs video com um arquivo que ja tenha alfa`);
  let atual = -1; const guarda = new Map();
  P.midias.push(async tp => { let f = Math.floor((Math.max(0, tp) * velocidade + corte) * m.fps + 1e-4); f = repete ? f % m.n : Math.max(0, Math.min(m.n - 1, f)); if (f === atual) return; atual = f; let im = guarda.get(f); if (!im) { im = new Image(); im.src = `midia/${id}/${recorte ? 'p' : 'f'}/${String(f + 1).padStart(5, '0')}.${recorte ? m.ext || 'webp' : 'jpg'}`; await im.decode().catch(() => falha('quadro nao carregou: ' + im.src)); guarda.set(f, im); if (guarda.size > 12) guarda.delete(guarda.keys().next().value); } usa(im); });
  return m;
}
const texVideo = () => { const t = new THREE.Texture(); t.colorSpace = THREE.SRGBColorSpace; t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; t.anisotropy = 16; return t; };
// tela que acende de verdade: video ('id'), imagem ('foto.jpg') ou desenho(). ilumina = quanto clareia o que esta em volta
Plano.prototype.tela = async function ({ video, foto, tex, tam, brilho = 1, ilumina = 0, corte, velocidade, repete = true, canto = .04, corpo } = {}) {
  let t = tex, prop = 9 / 16; if (video) { t = texVideo(); const m = quadros(this, video, { corte, velocidade, repete }, im => { t.image = im; t.needsUpdate = true; }); prop = m.w / m.h; } else if (foto) { const im = await imagem(foto); t = textura(im, { srgb: true }); prop = im.width / im.height; } else if (tex) prop = tex.image.width / tex.image.height; else falha("p.tela({video:'id'} ou {foto:'arquivo'} ou {tex: desenho(...)})");
  const [l, a] = tam || [1, 1 / prop], g = new THREE.Group(), s = new THREE.Shape(), r = Math.min(l, a) * canto, x = -l / 2, y = 0; s.moveTo(x + r, y).lineTo(x + l - r, y).quadraticCurveTo(x + l, y, x + l, y + r).lineTo(x + l, y + a - r).quadraticCurveTo(x + l, y + a, x + l - r, y + a).lineTo(x + r, y + a).quadraticCurveTo(x, y + a, x, y + a - r).lineTo(x, y + r).quadraticCurveTo(x, y, x + r, y);
  const sg = new THREE.ShapeGeometry(s, 12), pa = sg.attributes.position, u = sg.attributes.uv, pi = l / a; for (let i = 0; i < pa.count; i++) { let ux = pa.getX(i) / l + .5, uy = pa.getY(i) / a; if (prop > pi) ux = (ux - .5) * pi / prop + .5; else uy = (uy - .5) * prop / pi + .5; u.setXY(i, ux, uy); }
  const m = new THREE.MeshPhysicalMaterial({ color: '#000', emissive: '#fff', emissiveMap: t, emissiveIntensity: .55 * brilho, roughness: .12, clearcoat: 1, clearcoatRoughness: .04, specularIntensity: .5 }), f = new THREE.Mesh(sg, m); f.receiveShadow = true; g.add(f); g.face = f; let br = brilho; g.brilho = v => { br = v; }; this.cadaQuadro(tp => { m.emissiveIntensity = .55 * valor(br, tp) / this.ganhoAgora(tp); });      // brilho 1 = a imagem aparece como ela e, em qualquer exposicao
  if (corpo) { const e = Math.min(l, a) * .05, b = caixa([l + e, a + e, e], corpo, { chanfro: e * .45 }); b.position.set(0, -e / 2, -e / 2 - e * .02); g.add(b); }
  if (ilumina) { const c = document.createElement('canvas'); c.width = c.height = 1; const x2 = c.getContext('2d', { willReadFrequently: true }), lz = this.painel({ de: () => { g.updateWorldMatrix(true, false); return V(0, a / 2, Math.min(l, a) * .3).applyMatrix4(g.matrixWorld); }, olha: () => V(0, a / 2, Math.max(l, a) * 1.3).applyMatrix4(g.matrixWorld), tam: [l, a], cor: '#fff', forca: ilumina }); lz.peso = .06; lz.reflexo = null; this.cadaQuadro(() => { const im = t.image; if (!im) return; x2.drawImage(im, 0, 0, 1, 1); const d = x2.getImageData(0, 0, 1, 1).data; lz.luz.color.setRGB(d[0] / 255, d[1] / 255, d[2] / 255, THREE.SRGBColorSpace); }); }
  return g;
};
// pessoa filmada e recortada, em pe na cena: recebe a luz do lugar, projeta sombra e fica entre as camadas.
// luz 0..1 = quanto a luz do lugar manda sobre a luz da gravacao
Plano.prototype.pessoa = function (id, { altura = 1.75, luz = .7, corte, velocidade, encara = true, volume = 1 } = {}) {
  const t = texVideo(); t.premultiplyAlpha = false; const mi = quadros(this, id, { corte, velocidade, recorte: true }, im => { t.image = im; t.needsUpdate = true; }), l = altura * mi.w / mi.h, g = new THREE.Group();
  const m = new THREE.MeshPhysicalMaterial({ map: t, emissive: '#fff', emissiveMap: t, emissiveIntensity: .34 * (1 - luz), roughness: .75, specularIntensity: .25, alphaHash: true, side: THREE.DoubleSide }); m.color.setScalar(1.15 * luz + .1);
  m.userData.k3 = { extra: { nome: 'pessoa', uniforms: { uVol: { value: volume } }, f: f => ('uniform float uVol;\n' + f).replace('#include <map_fragment>', '#include <map_fragment>\ndiffuseColor.a=smoothstep(.30,.80,diffuseColor.a);').replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
    {vec2 e=vec2(.012,0.),r=vec2(.045,0.);vec2 g1=vec2(textureLod(map,vMapUv-e.xy,5.).a-textureLod(map,vMapUv+e.xy,5.).a,textureLod(map,vMapUv-e.yx,5.).a-textureLod(map,vMapUv+e.yx,5.).a),g2=vec2(textureLod(map,vMapUv-r.xy,6.5).a-textureLod(map,vMapUv+r.xy,6.5).a,textureLod(map,vMapUv-r.yx,6.5).a-textureLod(map,vMapUv+r.yx,6.5).a);
     float lr=dot(textureLod(map,vMapUv-vec2(.006,0.),2.).rgb-textureLod(map,vMapUv+vec2(.006,0.),2.).rgb,vec3(.33)),lb=dot(textureLod(map,vMapUv-vec2(0.,.006),2.).rgb-textureLod(map,vMapUv+vec2(0.,.006),2.).rgb,vec3(.33));
     normal=normalize(normal+uVol*(vMN[0]*(g1.x*.9+g2.x*1.3+lr*.5)+vMN[1]*(g1.y*.5+g2.y*.8+lb*.35)));}`) } };
  const cartao = new THREE.Mesh(new THREE.PlaneGeometry(l, altura).translate(0, altura / 2, 0), m); cartao.receiveShadow = true; g.add(cartao); g.cartao = cartao;
  // quem faz a sombra e uma copia invisivel virada para o sol (um cartao de lado faria um risco)
  const so = new THREE.Mesh(cartao.geometry, new THREE.MeshBasicMaterial({ colorWrite: false, depthWrite: false })); so.castShadow = true; so.customDepthMaterial = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking, map: t, alphaTest: .5, side: THREE.DoubleSide }); g.add(so);
  this.depois.push(() => { g.updateWorldMatrix(true, false); if (encara) { const q = V().setFromMatrixPosition(g.matrixWorld), ca = this.lente.position; g.rotation.y = Math.atan2(ca.x - q.x, ca.z - q.z); }
    const s = this.luzes.find(x => x.ehSol) || this.luzes.find(x => x.direcao); if (s) { const d = s.direcao(), a = Math.atan2(d.x, d.z) - g.rotation.y; so.rotation.y = a; so.position.set(-Math.sin(a) * l * .3, 0, -Math.cos(a) * l * .3); } });
  return g;
};
