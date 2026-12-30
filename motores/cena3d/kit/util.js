// Curvas, acaso com semente, ruido e valores que aceitam funcao do tempo.
import * as THREE from 'three';
export { THREE };

export const prende = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
export const mistura = (a, b, k) => a + (b - a) * k;
export const passo = (a, b, x) => { const k = prende((x - a) / (b - a)); return k * k * (3 - 2 * k); };
export const E = {
  reta: k => k, sai: k => 1 - (1 - k) ** 3, sai5: k => 1 - (1 - k) ** 5, entra: k => k * k * k, entra2: k => k * k,
  vai: k => (k < .5 ? 4 * k ** 3 : 1 - (-2 * k + 2) ** 3 / 2), macio: k => k * k * (3 - 2 * k),
  mola: k => (k >= 1 ? 1 : 1 - Math.exp(-6 * k) * Math.cos(11 * k)), passa: k => 1 + 2.7 * (k - 1) ** 3 + 1.7 * (k - 1) ** 2
};
// progresso 0..1 de uma acao que comeca em t0 e dura d
export const p = (t, t0, d = .5, e = E.sai) => (t <= t0 ? 0 : t >= t0 + d ? 1 : e((t - t0) / d));
export const sorte = (s = 1) => { s = (Math.floor(Math.abs(s) * 7919) % 2147483646) + 1; for (let i = 0; i < 3; i++) s = (s * 16807) % 2147483647; return () => ((s = (s * 16807) % 2147483647) - 1) / 2147483646; };
// ruido suave de uma variavel (-1..1), para tremor e deriva
export const onda = (x, s = 0) => Math.sin(x * 1.0 + s * 12.9) * .5 + Math.sin(x * 2.3 + s * 78.2 + 1.3) * .3 + Math.sin(x * 4.1 + s * 37.7 + 4.2) * .2;
export const V = (x = 0, y = 0, z = 0) => (Array.isArray(x) ? new THREE.Vector3(...x) : x?.isVector3 ? x.clone() : new THREE.Vector3(x, y, z));
export const cor = c => (c?.isColor ? c.clone() : Array.isArray(c) ? new THREE.Color().setRGB(...c) : new THREE.Color(c));
export const valor = (v, t, padrao) => (v === undefined || v === null ? padrao : typeof v === 'function' ? v(t) : v);
export const falha = m => { throw new Error('[cena3d] ' + m); };

// caixa local de um objeto (guardada) e centro/raio no mundo
const caixas = new WeakMap(), tmpM = new THREE.Matrix4(), tmpB = new THREE.Box3();
export function caixaLocal(o) {
  let b = caixas.get(o);
  if (!b) {
    b = new THREE.Box3(); o.updateWorldMatrix(true, true); const inv = o.matrixWorld.clone().invert();
    o.traverse(m => {
      if (!m.geometry || m.userData.foraDaCaixa) return;
      if (m.isInstancedMesh) { m.computeBoundingBox(); tmpB.copy(m.boundingBox); } else { m.geometry.computeBoundingBox(); tmpB.copy(m.geometry.boundingBox); }
      if (!tmpB.isEmpty()) b.union(tmpB.clone().applyMatrix4(tmpM.multiplyMatrices(inv, m.matrixWorld)));
    });
    if (b.isEmpty()) b.set(V(-.01, -.01, -.01), V(.01, .01, .01));
    if (!o.userData.muda) caixas.set(o, b);
  }
  return b;
}
export const esqueceCaixa = o => caixas.delete(o);
export function centro(o, alvo = new THREE.Vector3()) { const b = caixaLocal(o); o.updateWorldMatrix(true, false); return b.getCenter(alvo).applyMatrix4(o.matrixWorld); }
export function raio(o) { const b = caixaLocal(o), s = new THREE.Vector3(); o.updateWorldMatrix(true, false); b.getSize(s); const k = new THREE.Vector3().setFromMatrixScale(o.matrixWorld); return s.multiply(k).length() / 2; }
// ponto de um lugar qualquer: [x,y,z], Vector3 ou objeto (centro dele agora)
export const ponto = (q, alvo = new THREE.Vector3()) => (q?.isObject3D ? centro(q, alvo) : Array.isArray(q) ? alvo.set(...q) : q?.isVector3 ? alvo.copy(q) : falha('esperava [x,y,z] ou um objeto, veio ' + JSON.stringify(q)));

// ruido 3D no processador (mesma ideia do GLSL)
const fr = v => v - Math.floor(v);
const h3 = (x, y, z) => { x = fr(x * .1031); y = fr(y * .1031); z = fr(z * .1031); const d = x * (z + 31.32) + y * (y + 31.32) + z * (x + 31.32); x += d; y += d; z += d; return fr((x + y) * z); };
export function ruido3(x, y, z) {
  const i = Math.floor(x), j = Math.floor(y), k = Math.floor(z), f = x - i, g = y - j, h = z - k, u = f * f * (3 - 2 * f), v = g * g * (3 - 2 * g), w = h * h * (3 - 2 * h);
  const L = mistura; return L(L(L(h3(i, j, k), h3(i + 1, j, k), u), L(h3(i, j + 1, k), h3(i + 1, j + 1, k), u), v), L(L(h3(i, j, k + 1), h3(i + 1, j, k + 1), u), L(h3(i, j + 1, k + 1), h3(i + 1, j + 1, k + 1), u), v), w);
}
export const nuvem3 = (x, y, z, n = 4) => { let a = .5, s = 0; for (let i = 0; i < n; i++) { s += a * ruido3(x, y, z); x = x * 2.03 + 7.1; y = y * 2.03 + 7.1; z = z * 2.03 + 7.1; a *= .5; } return s; };

export const RUIDO = `
float h31(vec3 p){p=fract(p*.1031);p+=dot(p,p.zyx+31.32);return fract((p.x+p.y)*p.z);}
float rn(vec3 x){vec3 i=floor(x),f=fract(x);f=f*f*(3.-2.*f);
 return mix(mix(mix(h31(i),h31(i+vec3(1,0,0)),f.x),mix(h31(i+vec3(0,1,0)),h31(i+vec3(1,1,0)),f.x),f.y),
            mix(mix(h31(i+vec3(0,0,1)),h31(i+vec3(1,0,1)),f.x),mix(h31(i+vec3(0,1,1)),h31(i+vec3(1,1,1)),f.x),f.y),f.z);}
float fbm(vec3 x){float a=.5,s=0.;for(int i=0;i<4;i++){s+=a*rn(x);x=x*2.03+7.1;a*=.5;}return s;}
float azar(float s){return fract(fract(52.9829189*fract(dot(floor(gl_FragCoord.xy),vec2(.06711056,.00583715))))+s);}`;

// de onde veio cada peca: a linha do plano que a criou. Num aviso ela aparece com o nome da variavel ('macaneta', 1-porta.js:23)
const doKit = x => /\/cena3d(-[ab])?\/|\/longo\.js:/.test(x);              // -a e -b: no video longo, um kit por cena da emenda
export function nasce(o, tipo) {
  const u = (o.userData ||= {}); u.tipo = tipo; if (u.nasceu) return o;
  const p = (new Error().stack || '').split('\n').filter(x => /:\d+:\d+\)?$/.test(x)), i = p.findIndex(x => !doKit(x)), f = p.findIndex((x, k) => k > i && doKit(x));      // do kit para o plano, ate voltar ao kit (quem chama o plano e filme())
  const l = (i < 0 ? [] : p.slice(i, f < 0 ? undefined : f)).map(x => x.match(/((?:https?|file):[^\s)]+?):(\d+):(\d+)\)?$/)).filter(Boolean).map(m => ({ url: m[1], linha: +m[2], coluna: +m[3] }));
  u.nasceu = l.length ? { ...l.at(-1), dentro: l } : {}; return o;       // a linha do plano que pediu a peca; dentro = o caminho por funcoes do proprio plano
}
const fontesJs = {};
export async function nomeDe(o, marcas = {}) {
  for (const [k, v] of Object.entries(marcas)) for (let x = o; x; x = x.parent) if (x === v) return `'${k}'`;
  let x = o; while (x && !x.userData?.nasceu) x = x.parent;
  if (!x) { let f = null; o.traverse?.(m => { if (!f && m !== o && m.userData?.nasceu) f = m; }); return o.name ? `'${o.name}'` : f ? `grupo de ${await nomeDe(f)}` : o.type || 'peca'; }
  if (x.name) return `'${x.name}'`; const { url, linha, dentro } = x.userData.nasceu, tipo = x.userData.tipo || 'peca'; if (!url) return tipo;
  let v; for (const d of [...dentro].reverse()) { const t = await (fontesJs[d.url] ||= fetch(d.url).then(r => (r.ok ? r.text() : '')).catch(() => '')), antes = ((t.split('\n')[d.linha - 1] || '').slice(0, d.coluna - 1)).split(';').pop(); v = [...antes.matchAll(/([\p{L}_$][\p{L}\d_$]*)\s*=(?![=>])/gu)].pop()?.[1]; if (v) break; }
  return `${v ? `'${v}'` : tipo} (${url.split('?')[0].split('/').pop()}:${linha})`;
}
