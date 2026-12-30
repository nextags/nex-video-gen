// Pecas basicas. Origem sempre na BASE (y=0 encosta no chao); {centro:true} poe a origem no meio. Todas com quina quebrada.
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { THREE, V, cor, falha, mistura, nasce, nuvem3, passo, sorte } from './util.js';
import { rascunho, semPlaca } from './nucleo.js';

export function peca(geo, mat, { centro = false, base = true } = {}) {
  if (!mat?.isMaterial && !Array.isArray(mat)) falha('peca sem material: passe fosco(cor), metal(cor), await materia(nome)... (faltou um await?)');
  geo.computeBoundingBox(); const b = geo.boundingBox; if (centro) geo.translate(-(b.min.x + b.max.x) / 2, -(b.min.y + b.max.y) / 2, -(b.min.z + b.max.z) / 2); else if (base) geo.translate(0, -b.min.y, 0);
  const m = new THREE.Mesh(geo, mat); m.castShadow = m.receiveShadow = true; return nasce(m, 'peca');
}
export const caixa = ([l, a, p], mat, { chanfro, ...o } = {}) => nasce(peca(new RoundedBoxGeometry(l, a, p, 5, Math.min(chanfro ?? Math.min(l, a, p) * .06, Math.min(l, a, p) * .499)), mat, o), 'caixa');
export const esfera = (r, mat, o = {}) => nasce(peca(new THREE.SphereGeometry(r, 96, 64), mat, o), 'esfera');
// perfil: [[raio, altura], ...] de baixo para cima, girado em volta do eixo. vaso, copo, garrafa, prato, piao
export function torno(perfil, mat, { liso = true, voltas = 128, ...o } = {}) {
  let q = perfil.map(([r, h]) => new THREE.Vector2(Math.max(r, 0), h)); if (liso) q = new THREE.SplineCurve(q).getPoints(Math.max(60, perfil.length * 14)).map(v => new THREE.Vector2(Math.max(v.x, 0), v.y));
  return peca(new THREE.LatheGeometry(q, voltas), mat, { base: false, ...o });
}
export function cilindro(r, h, mat, { topo = r, chanfro = Math.min(r, h, topo || r) * .08, ...o } = {}) {
  const q = [[0, 0]], arco = (cx, cy, a0, a1) => { for (let i = 0; i <= 6; i++) { const a = mistura(a0, a1, i / 6); q.push([cx + Math.cos(a) * chanfro, cy + Math.sin(a) * chanfro]); } };
  arco(r - chanfro, chanfro, -Math.PI / 2, 0); if (topo > chanfro) arco(topo - chanfro, h - chanfro, 0, Math.PI / 2); q.push([0, h]); return torno(q, mat, { liso: false, ...o });
}
// tubo por uma lista de pontos; afina: [no comeco, no fim] (0 fecha em ponta)
export function tubo(pontos, r, mat, { afina = [1, 1], fechado = false, seg = Math.max(48, pontos.length * 16), lados = 16, ...o } = {}) {
  const c = new THREE.CatmullRomCurve3(pontos.map(q => V(q)), fechado), g = new THREE.TubeGeometry(c, seg, r, lados, fechado), a = g.attributes.position, q = V();
  if (!fechado) for (let i = 0; i <= seg; i++) { const u = i / seg, k = mistura(afina[0], afina[1], u) * Math.sqrt(Math.max(0, 1 - Math.max(0, (Math.abs(u - .5) * 2 - 1 + 4 / seg) * seg / 4) ** 2)); c.getPointAt(u, q); for (let j = 0; j <= lados; j++) { const n = i * (lados + 1) + j; a.setXYZ(n, mistura(q.x, a.getX(n), k), mistura(q.y, a.getY(n), k), mistura(q.z, a.getZ(n), k)); } }
  return peca(g, mat, { base: false, ...o });
}
// massa organica: pedra, pao, nuvem, fruta. irregular 0..1, estica [x,y,z], assenta = achata embaixo (0..1)
export function massa(r, mat, { irregular = .2, estica = [1, 1, 1], assenta = .25, semente = 1, detalhe = 1.4, fino = 48, ...o } = {}) {
  const g = new THREE.IcosahedronGeometry(1, fino), a = g.attributes.position, s = sorte(semente), d = [s() * 50, s() * 50, s() * 50], v = V();
  for (let i = 0; i < a.count; i++) { v.fromBufferAttribute(a, i).normalize(); const k = 1 + irregular * 1.6 * (nuvem3(v.x * detalhe + d[0], v.y * detalhe + d[1], v.z * detalhe + d[2], 4) - .47); let y = v.y * k; if (y < 0) y *= 1 - assenta * .8 * passo(0, -.7, y); a.setXYZ(i, v.x * k * r * estica[0], y * r * estica[1], v.z * k * r * estica[2]); }
  g.deleteAttribute('normal'); g.deleteAttribute('uv'); const u = juntar(g); u.setAttribute('uv', new THREE.BufferAttribute(new Float32Array(u.attributes.position.count * 2), 2)); u.computeVertexNormals(); return peca(u, mat, o);
}
function juntar(g) { const a = g.attributes.position, m = new Map(), ix = [], p = []; for (let i = 0; i < a.count; i++) { const k = [a.getX(i), a.getY(i), a.getZ(i)].map(v => Math.round(v * 1e5)).join(); let j = m.get(k); if (j === undefined) { j = p.length / 3; m.set(k, j); p.push(a.getX(i), a.getY(i), a.getZ(i)); } ix.push(j); } const n = new THREE.BufferGeometry(); n.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); n.setIndex(ix); return n; }
// silhueta com espessura: desenha(shape) recebe um THREE.Shape (moveTo, lineTo, bezierCurveTo...)
export function silhueta(desenha, espessura, mat, { chanfro = espessura * .12, ...o } = {}) { const s = new THREE.Shape(); desenha(s); return peca(new THREE.ExtrudeGeometry(s, { depth: espessura - 2 * chanfro, bevelSize: chanfro, bevelThickness: chanfro, bevelSegments: 4, curveSegments: 40 }).translate(0, 0, -espessura / 2 + chanfro), mat, o); }

// chao ou parede com relevo de verdade: mais malha perto do centro. relevo = altura em unidades do mundo (usa o mapa da textura)
// some: onde o chao comeca a derreter no fundo (fracao do lado); tira a linha dura do horizonte. some: false para parede
export function chao(mat, { lado = 20, some = .1, relevo = 0, centro = [0, 0, 0], malha = semPlaca ? 100 : rascunho ? 240 : 380 } = {}) {
  const n = malha + 1, P = new Float32Array(n * n * 3), U = new Float32Array(n * n * 2), ix = new Uint32Array(malha * malha * 6), f = mat?.userData?.altura; if (relevo && !f) falha('chao({relevo}) precisa de await materia(nome) com mapa de altura');
  const e = i => { const u = i / malha * 2 - 1; return Math.sign(u) * Math.abs(u) ** (relevo ? 2 : 1) * lado / 2; };
  for (let j = 0, k = 0; j < n; j++) for (let i = 0; i < n; i++, k++) { const x = e(i) + centro[0], z = e(j) + centro[2]; P.set([x, relevo ? (f(x, 0, z, 0, 1, 0) - .5) * relevo : 0, z], k * 3); U.set([x, -z], k * 2); }
  for (let j = 0, k = 0; j < malha; j++) for (let i = 0; i < malha; i++) { const a = j * n + i; ix.set([a, a + n, a + 1, a + 1, a + n, a + n + 1], k); k += 6; }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(P, 3)); g.setAttribute('uv', new THREE.BufferAttribute(U, 2)); g.setIndex(new THREE.BufferAttribute(ix, 1)); g.computeVertexNormals(); const N = g.attributes.normal; for (let i = 0; i < N.count; i++) { const v = V(N.getX(i) * .55, N.getY(i), N.getZ(i) * .55).normalize(); N.setXYZ(i, v.x, v.y, v.z); }
  if (some !== false) { const q = new Float32Array(n * n); for (let k = 0; k < n * n; k++) { const u = Math.hypot(P[k * 3] - centro[0], P[k * 3 + 2] - centro[2]) / lado; q[k] = u >= .495 ? 1.1 : passo(some, .49, u) ** 1.4; } g.setAttribute('aSome', new THREE.BufferAttribute(q, 1)); mat.defines = { ...(mat.defines || {}), SOME: '' }; }
  const m = peca(g, mat, { base: false }); m.position.y = centro[1]; m.userData.foraDaCaixa = true; nasce(m, 'chao'); m.alturaEm = (x, z) => centro[1] + (relevo ? (f(x, 0, z, 0, 1, 0) - .5) * relevo : 0); return m;
}
export function parede(mat, { largura = 12, z = 0, ...o } = {}) { const m = chao(mat, { lado: largura, some: false, ...o }); m.rotation.x = Math.PI / 2; m.position.z = z; return nasce(m, 'parede'); }
// fundo infinito de estudio: chao que sobe em curva atras do assunto
export function ciclorama(mat, { largura = 12, frente = 5, fundo = 3, altura = 6, curva = 1.5 } = {}) {
  const q = [[0, frente], [0, 0], [0, -fundo + curva]]; for (let i = 1; i <= 16; i++) { const a = i / 16 * Math.PI / 2; q.push([curva - Math.cos(a) * curva, -fundo + curva - Math.sin(a) * curva]); } q.push([altura, -fundo]);
  const P = [], I = [], U = [], c = 24; q.forEach(([y, z], i) => { for (let j = 0; j <= c; j++) { const x = (j / c - .5) * largura; P.push(x, y, z); U.push(x, i); if (i && j) { const k = i * (c + 1) + j; I.push(k - c - 2, k - c - 1, k - 1, k - 1, k - c - 1, k); } } });
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(U, 2)); g.setIndex(I); g.computeVertexNormals(); const m = peca(g, mat, { base: false }); mat.side = THREE.DoubleSide; m.userData.foraDaCaixa = true; return m;
}
// mexe a malha pela altura da textura (casca, rachadura, pedra): a silhueta e a sombra acompanham
export function deslocar(malha, quanto) { const f = malha.material.userData.altura; if (!f) falha('deslocar: o material precisa vir de materia(nome) com mapa de altura'); const g = malha.geometry, a = g.attributes.position, n = g.attributes.normal, s = malha.scale; for (let i = 0; i < a.count; i++) { const h = (f(a.getX(i) * s.x, a.getY(i) * s.y, a.getZ(i) * s.z, n.getX(i), n.getY(i), n.getZ(i)) - .5) * quanto; a.setXYZ(i, a.getX(i) + n.getX(i) * h, a.getY(i) + n.getY(i) * h, a.getZ(i) + n.getZ(i) * h); } a.needsUpdate = true; g.computeBoundingSphere(); return malha; }

// corta a peca e mostra o recheio. dentro = material do interior; onde = altura do corte no eixo (0 = meio da peca); borda = casca vista no corte {larg, cor}
export function cortar(malha, dentro, { eixo = 'z', onde = 0, borda } = {}) {
  if (!malha?.isMesh || !dentro?.isMaterial) falha('cortar(malha, materialDeDentro, {eixo, onde, borda:{larg, cor}})');
  const g = malha.geometry.index ? malha.geometry.toNonIndexed() : malha.geometry, P = g.attributes.position, N = g.attributes.normal, k = 'xyz'.indexOf(eixo), F = [[], []], D = [[], []], C = [], ver = i => ({ p: [P.getX(i), P.getY(i), P.getZ(i)], n: [N.getX(i), N.getY(i), N.getZ(i)] }), cb = borda && cor(borda.cor);
  g.computeBoundingBox(); const meio = (g.boundingBox.min.getComponent(k) + g.boundingBox.max.getComponent(k)) / 2 + onde, topo = g.boundingBox.max.getComponent(k) - meio;
  const corta = (t, lado) => { const o = []; for (let i = 0; i < 3; i++) { const a = t[i], b = t[(i + 1) % 3], da = (a.p[k] - meio) * lado, db = (b.p[k] - meio) * lado; if (da >= 0) o.push(a); if (da * db < 0) { const f = da / (da - db); o.push({ p: a.p.map((v, j) => mistura(v, b.p[j], f)), n: a.n.map((v, j) => mistura(v, b.n[j], f)) }); } } return o; };
  for (let i = 0; i < P.count; i += 3) { const t = [ver(i), ver(i + 1), ver(i + 2)]; const a = corta(t, -1), b = corta(t, 1);
    for (let j = 2; j < a.length; j++) for (const v of [a[0], a[j - 1], a[j]]) { F[0].push(...v.p); F[1].push(...v.n); }
    for (let j = 2; j < b.length; j++) for (const v of [b[0], b[j - 1], b[j]]) { const q = [...v.p], h = (q[k] - meio) / topo, n = [0, 0, 0]; q[k] = meio; n[k] = 1; D[0].push(...q); D[1].push(...n); C.push(1 - Math.sqrt(Math.max(0, 1 - h * h))); } }
  const nf = F[0].length / 3, nd = D[0].length / 3, G = new THREE.BufferGeometry(), cv = new Float32Array((nf + nd) * 3).fill(1); G.setAttribute('position', new THREE.Float32BufferAttribute(F[0].concat(D[0]), 3)); G.setAttribute('normal', new THREE.Float32BufferAttribute(F[1].concat(D[1]), 3)); G.setAttribute('uv', new THREE.BufferAttribute(new Float32Array((nf + nd) * 2), 2));
  if (cb) { const w = borda.larg ?? .05, c = dentro.color; for (let i = 0; i < nd; i++) { const m = 1 - passo(w * .35, w, C[i]); [cb.r / Math.max(c.r, .01), cb.g / Math.max(c.g, .01), cb.b / Math.max(c.b, .01)].forEach((v, j) => { cv[(nf + i) * 3 + j] = mistura(1, v, m); }); } G.setAttribute('color', new THREE.BufferAttribute(cv, 3)); dentro.vertexColors = true; }
  G.addGroup(0, nf, 0); G.addGroup(nf, nd, 1); malha.geometry = G; malha.material = [malha.material, dentro]; return malha;
}
