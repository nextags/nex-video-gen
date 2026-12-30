// Ceu por HDRI (Poly Haven) ou por degrade: ilumina, reflete e, se pedido, aparece no fundo.
import { RGBELoader } from 'three/addons/loaders/RGBELoader.js';
import { THREE, V, cor, falha, mistura, passo } from './util.js';
import { buscar } from './material.js';
export const rgbDe = c => { const x = cor(c); return [x.r, x.g, x.b]; };
const guardados = {};
const acabar = t => { t.mapping = THREE.EquirectangularReflectionMapping; t.wrapS = THREE.RepeatWrapping; t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.needsUpdate = true; return t; };
export async function lerCeu(ceu) {
  const k = JSON.stringify(ceu); if (guardados[k]) return guardados[k];
  return (guardados[k] = (async () => {
    if (typeof ceu === 'string' && !ceu.startsWith('#')) {
      const base = `materiais/ceu/${ceu}/`, info = await (await buscar(base + 'info.json', `ceu '${ceu}' nao baixado: rode  node cena3d.mjs baixar`)).json();
      const t = await new RGBELoader().setDataType(THREE.FloatType).loadAsync(base + info.arquivo), d = t.image.data, w = t.image.width, h = t.image.height;
      // onde esta a luz mais forte (sol ou janela) e quanto o ceu ilumina em media
      const am = []; for (let i = 0; i < d.length; i += 4 * 997) am.push(.2126 * d[i] + .7152 * d[i + 1] + .0722 * d[i + 2]); am.sort((p, q) => p - q); const teto = Math.max(1e-4, am[am.length >> 1] * 14);      // o disco do sol nao entra na media
      let s = 0, sw = 0; const bx = 64, by = 32, g = new Float64Array(bx * by); const pulo = Math.max(1, Math.round(w / 1024));
      for (let y = 0; y < h; y += pulo) { const pol = Math.sin((y + .5) / h * Math.PI); for (let x = 0; x < w; x += pulo) { const i = (y * w + x) * 4, l = .2126 * d[i] + .7152 * d[i + 1] + .0722 * d[i + 2]; s += Math.min(l, teto) * pol; sw += pol; g[Math.floor(y / h * by) * bx + Math.floor(x / w * bx)] += l * pol; } }
      let m = 0; for (let i = 1; i < g.length; i++) if (g[i] > g[m]) m = i; const u = (m % bx + .5) / bx, v = (Math.floor(m / bx) + .5) / by, th = (u - .5) * 2 * Math.PI, ph = v * Math.PI;
      const mapa = new Float32Array(bx * by), mc = new Float32Array(bx * by); for (let y = 0; y < h; y += pulo) for (let x = 0; x < w; x += pulo) { const i = (y * w + x) * 4, q = Math.floor(y / h * by) * bx + Math.floor(x / w * bx); mapa[q] += Math.min(80, .2126 * d[i] + .7152 * d[i + 1] + .0722 * d[i + 2]); mc[q]++; } mapa.forEach((v, i) => { mapa[i] = v / mc[i]; });
      const meio = new Uint16Array(d.length); for (let i = 0; i < d.length; i++) meio[i] = THREE.DataUtils.toHalfFloat(Math.min(d[i], 6000)); t.image.data = meio; t.type = THREE.HalfFloatType;
      return { tex: acabar(t), mapa, media: s / sw, sol: V(Math.sin(ph) * Math.cos(th), Math.cos(ph), Math.sin(ph) * Math.sin(th)) };
    }
    const c = [ceu].flat(); if (c.length < 2) falha("ceu: nome de um HDRI ('kloofendal_48d') ou ['#topo', '#horizonte', '#chao']"); const [a, b, e] = [c[0], c[1], c[2] || c[1]].map(rgbDe), w = 64, h = 128, d = new Uint16Array(w * h * 4);
    for (let y = 0; y < h; y++) { const v = 1 - (y + .5) / h, cima = passo(.5, .95, v), baixo = passo(.5, .30, v); for (let x = 0; x < w; x++) for (let j = 0; j < 3; j++) d[(y * w + x) * 4 + j] = THREE.DataUtils.toHalfFloat(mistura(mistura(b[j], a[j], cima), e[j], baixo)); for (let x = 0; x < w; x++) d[(y * w + x) * 4 + 3] = THREE.DataUtils.toHalfFloat(1); }
    const mapa = new Float32Array(64 * 32); for (let y = 0; y < 32; y++) { const v = 1 - (y + .5) / 32, l = [a, b, e].map(q => .2126 * q[0] + .7152 * q[1] + .0722 * q[2]); mapa.fill(mistura(mistura(l[1], l[0], passo(.5, .95, v)), l[2], passo(.5, .30, v)), y * 64, y * 64 + 64); }
    const t = new THREE.DataTexture(d, w, h, THREE.RGBAFormat, THREE.HalfFloatType); t.flipY = true; return { tex: acabar(t), mapa, media: .5 * (a[1] + b[1]), sol: V(.4, .8, .45) };
  })());
}
