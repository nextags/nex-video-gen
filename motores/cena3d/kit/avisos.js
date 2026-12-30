// Avisos do rascunho: assunto cortado, texto cortado, peca estourada, metal preto, faixa preta de fundo, cena inteira escura. So no rascunho; o final nao muda nem fica mais lento.
// Cada aviso traz o nome da peca (o da variavel no plano), o segundo do filme e o que fazer.
import { THREE, V, caixaLocal, centro, nomeDe, ponto, valor } from './util.js';
import { A, H, L, R, W, aplicarDesvio, planos, posicionar } from './nucleo.js';
import { quantoMetal } from './material.js';

const casos = new Map(), junta = (P, tipo, obj, t, extra) => { const k = P.id + tipo + obj.uuid; let c = casos.get(k); if (!c) casos.set(k, c = { P, tipo, obj, ts: [], extra }); c.ts.push(t); if (extra && (!c.extra?.peso || extra.peso > c.extra.peso)) c.extra = extra; };
const aparece = o => { for (let x = o; x; x = x.parent) if (!x.visible) return false; return true; }, guardaV = new WeakMap(), q = V(), inv = new THREE.Matrix4();
const pontosDe = m => { let l = guardaV.get(m.geometry); if (!l) { const a = m.geometry.attributes.position, s = Math.max(1, Math.floor(a.count / 160)); l = []; for (let i = 0; i < a.count; i += s) l.push(V().fromBufferAttribute(a, i)); guardaV.set(m.geometry, l); } return l; };
// caixa do objeto na tela, em fracao do quadro (0 a 1, y para cima)
export function naTela(o, cam) {
  const b = { x0: 9, x1: -9, y0: 9, y1: -9, atras: 0, n: 0 }; o.updateWorldMatrix(true, true);
  o.traverse(m => { if (!m.isMesh || m.userData.foraDaCaixa || !aparece(m) || m.material?.colorWrite === false) return; const l = m.isInstancedMesh ? (m.computeBoundingBox(), [m.boundingBox.min.clone(), m.boundingBox.max.clone()]) : pontosDe(m); for (const v of l) { b.n++; q.copy(v).applyMatrix4(m.matrixWorld).applyMatrix4(cam.matrixWorldInverse); if (q.z > -cam.near) { b.atras++; continue; } q.applyMatrix4(cam.projectionMatrix); const x = q.x / 2 + .5, y = q.y / 2 + .5; b.x0 = Math.min(b.x0, x); b.x1 = Math.max(b.x1, x); b.y0 = Math.min(b.y0, y); b.y1 = Math.max(b.y1, y); } });
  return b.n && b.atras < b.n ? b : b.n ? { ...b, fora: true } : null;
}
// maior do que o quadro num eixo e escolha (macro); cabe e mesmo assim passa da borda e corte
function corte(b, folga = .05) {
  if (!b) return null; if (b.fora || b.x1 < .01 || b.x0 > .99 || b.y1 < .01 || b.y0 > .99) return { fora: true }; const l = b.x1 - b.x0, a = b.y1 - b.y0, s = [];
  if (l <= 1) { if (-b.x0 > folga * l + .004) s.push(['a esquerda', -b.x0 / l]); if (b.x1 - 1 > folga * l + .004) s.push(['a direita', (b.x1 - 1) / l]); }
  if (a <= 1) { if (-b.y0 > folga * a + .003) s.push(['embaixo', -b.y0 / a]); if (b.y1 - 1 > folga * a + .003) s.push(['em cima', (b.y1 - 1) / a]); }
  const fino = Math.max(l / 1.78, a) / Math.min(l / 1.78, a) > 4;                    // barra, cabo, tabua que sai por um lado so: composicao, nao erro
  if (s.length === 1 && fino && s[0][1] < .6) return null;
  return s.length ? { lado: s.map(x => x[0]).join(' e '), quanto: Math.max(...s.map(x => x[1])) } : null;
}
function assunto(P, tp) {
  const ch = P._cam.chaves; let i = 0; while (i < ch.length - 1 && tp > (ch[i].t + ch[i + 1].t) / 2) i++; let f = valor(ch[i].foco ?? ch[i].olha ?? P._cam.segue?.objeto, tp); if (f?.isObject3D) return f; if (!f || typeof f === 'number') return null;
  const c = ponto(f, V()), l = V(); let bom = null, nota = P.foco * .02;          // foco num ponto: o assunto e a peca que esta ali (a menor, se varias se encostam)
  P.cena.traverseVisible(m => { if (!m.isMesh || m.isInstancedMesh || m.userData.foraDaCaixa || !m.geometry) return; const b = caixaLocal(m); l.copy(c).applyMatrix4(inv.copy(m.matrixWorld).invert()); const e = m.matrixWorld.getMaxScaleOnAxis(), d = b.distanceToPoint(l) * e, tam = b.getSize(q).length() * e, k = d + tam * .002; if (d < P.foco * .02 && k < nota) { nota = k; bom = m; } });
  return bom;
}
export function enquadrar(P) {
  const n = Math.min(60, Math.max(4, Math.round(P.dur / .2))), textos = [], vistos = new Map(), maior = new Map(), mede = (o, b) => { if (b && !b.fora) { const m = maior.get(o) || [0, 0]; maior.set(o, [Math.max(m[0], b.x1 - b.x0), Math.max(m[1], b.y1 - b.y0)]); } return b; }; P.cena.traverse(o => o.userData.texto && textos.push(o));
  for (let i = 0; i <= n; i++) { const tp = Math.min(P.dur - 1e-3, P.dur * i / n); posicionar(P, tp); if (P._desvio) aplicarDesvio(P, tp); const cam = P.lente, a = assunto(P, tp), lista = new Map(); if (a && aparece(a)) lista.set(a, corte(mede(a, naTela(a, cam))));
    for (const o of textos) { if (lista.has(o) || !aparece(o)) continue; const b = naTela(o, cam), c = corte(b, .02); lista.set(o, c && !c.fora && b.x1 - b.x0 > .12 ? { ...c, texto: true } : null); }
    for (const [o, c] of lista) { if (!vistos.has(o)) vistos.set(o, []); vistos.get(o).push([tp, c]); } }
  for (const [o, l] of vistos) { const g = maior.get(o) || [0, 0]; for (const x of l) if (x[1]?.lado && !x[1].texto && ((/esq|dir/.test(x[1].lado) && g[0] > 1) || (/cima|baixo/.test(x[1].lado) && g[1] > 1))) x[1] = null;      // a camera chega tao perto que a peca passa do quadro: e macro, nao erro
    const ruins = l.map(x => !!x[1]), bons = ruins.filter(x => !x).length / l.length, passo = P.dur / n;
    for (let i = 0; i < l.length; i++) { if (!ruins[i]) continue; let j = i; while (j + 1 < l.length && ruins[j + 1]) j++; const dura = l[j][0] - l[i][0] + passo, ponta = i === 0 || j === l.length - 1;       // entrar ou sair de cena no comeco e no fim e normal
      if (dura >= .39 && !(ponta && dura < .9 && bons > .6)) for (let k = i; k <= j; k++) { const c = l[k][1]; junta(P, c.fora ? 'fora' : c.texto ? 'texto' : 'corte', o, P.de + l[k][0], c.fora ? null : { ...c, peso: c.quanto }); } i = j; } }
}

// ------------------------------------------------------------------ peca por peca na foto pronta: quem estourou, quem ficou preto
const lado = 270, alto = Math.round(lado * A / L), idAlvo = new THREE.WebGLRenderTarget(lado, alto, { minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter }), ids = [], nada = new THREE.MeshBasicMaterial({ colorWrite: false, depthWrite: false });
const corId = i => (ids[i] ||= new THREE.MeshBasicMaterial({ side: THREE.DoubleSide, color: new THREE.Color().setRGB((i & 255) / 255, (i >> 8) / 255, 0) }));
export function olhar(P, t) {
  const tp = t - P.de, troca = [], donos = [null], de = new Map(); posicionar(P, tp); if (P._desvio) aplicarDesvio(P, tp);
  P.cena.traverseVisible(m => { if (!m.isMesh && !m.isPoints) return; const mt = [m.material].flat()[0]; let i = 0; if (mt?.isMeshStandardMaterial && !(mt.transmission > 0) && !mt.alphaHash && mt.colorWrite !== false && !mt.transparent && !mt.userData.aceso && m.renderOrder > -1e5 && mt.userData.k3?.sombra === undefined && !(mt.emissiveIntensity > 0 && mt.emissive.getHex() && mt.emissiveMap)) { let d = m; while (d && !d.userData.nasceu) d = d.parent; d ||= m; if (!de.has(d)) { de.set(d, donos.length); donos.push({ d, n: 0, alto: 0, preto: 0, metal: quantoMetal(mt) > .5 }); } i = de.get(d); } troca.push([m, m.material]); m.material = i ? corId(i) : (mt?.isMeshBasicMaterial || mt?.emissiveMap) && mt.colorWrite !== false && !mt.transparent ? corId(0) : nada; });
  const gl = R.getContext(), a = new Uint8Array(lado * alto * 4), b = new Uint8Array(W * H * 4), fundo = P.cena.background; R.setRenderTarget(null); gl.readPixels(0, 0, W, H, gl.RGBA, gl.UNSIGNED_BYTE, b); R.setRenderTarget(idAlvo); R.setClearColor(0x0000ff, 1); R.clear(); R.render(P.cena, P.lente); R.readRenderTargetPixels(idAlvo, 0, 0, lado, alto, a); R.setRenderTarget(null); R.setClearColor(0, 1); medeEscuro(P, t, b); medeVazio(P, t, a, b); P.cena.background = fundo; for (const [m, x] of troca) m.material = x;
  for (let y = 0; y < alto; y++) for (let x = 0; x < lado; x++) { const i = (y * lado + x) * 4, k = donos[a[i] + a[i + 1] * 256]; if (!k) continue; const j = (Math.floor((y + .5) * H / alto) * W + Math.floor((x + .5) * W / lado)) * 4, r = b[j], g = b[j + 1], z = b[j + 2], mx = Math.max(r, g, z), l = .2126 * r + .7152 * g + .0722 * z; k.n++; if (l > 236 || (mx > 250 && l > 170)) k.alto++; if (mx < 16) k.preto++; }
  for (const k of donos) { if (!k || k.n < 180) continue; const e = k.alto / k.n;
    if (e > (k.metal ? .55 : .35)) { const c = centro(k.d, V()), v = P.lente.position.clone().sub(c).normalize(); let culpa = null, f = 0; for (const l of P.luzes) { if (!l.chega || (l.so && ![l.so].flat(3).some(o => { let s = false; o.traverse(x => { s ||= x === k.d; }); return s; }))) continue; const x = l.chega(c), w = x.f * Math.max(.08, x.dir.dot(v)); if (w > f) { f = w; culpa = l; } } junta(P, 'estouro', k.d, t, { peso: e, culpa }); }
    else if (k.metal && k.preto / k.n > .8) junta(P, 'preto', k.d, t, { peso: k.preto / k.n }); }
}

// faixa preta: acima do chao so ha o fundo (azul no mapa das pecas), e ele e quase preto. Peca solta no escuro nao conta; preto de proposito: p.filme({escuro:true})
function medeVazio(P, t, a, b) {
  let chao = false; P.cena.traverseVisible(o => { chao ||= o.userData.tipo === 'chao'; }); if (!chao || valor(P._filme.escuro, t - P.de)) return;
  const linha = y => { let n = 0, s = 0; for (let x = 0; x < lado; x++) { const j = (Math.floor((y + .5) * H / alto) * W + Math.floor((x + .5) * W / lado)) * 4, l = .2126 * b[j] + .7152 * b[j + 1] + .0722 * b[j + 2]; s += l; if (a[(y * lado + x) * 4 + 2] && l < 30) n++; } return { vazia: n > lado * .85, luz: s / lado }; };
  let k = 0, luz = 0; while (k < alto && linha(alto - 1 - k).vazia) k++; if (k < alto * .12 || k === alto) return;
  for (let i = k; i < Math.min(alto, k + alto * .1); i++) luz = Math.max(luz, linha(alto - 1 - i).luz); if (luz > 55) junta(P, 'vazio', P.cena, t, { peso: k / alto });
}

// a cena inteira escura: metade do quadro ou mais quase preta, por 1 s ou mais. Noite de proposito: p.filme({escuro:true})
const escuros = new Map();
function medeEscuro(P, t, b) {
  if (valor(P._filme.escuro, t - P.de)) return; const h = new Uint32Array(256); let n = 0; for (let i = 0; i < b.length; i += 28) { const l = .2126 * b[i] + .7152 * b[i + 1] + .0722 * b[i + 2]; h[l | 0]++; n++; }
  let k = 0, s = 0; while ((s += h[k]) < n / 2) k++; if (!escuros.has(P)) escuros.set(P, new Map()); escuros.get(P).set(t, k < 16);
}
function trechosEscuros() {
  const out = []; for (const [P, m] of escuros) { let ini = null, fim = null; for (const [t, escuro] of [...[...m].sort((a, b) => a[0] - b[0]), [Infinity, false]]) { if (escuro) { ini ??= t; fim = t; } else { if (ini !== null && fim - ini >= .95) out.push({ P, ini, fim }); ini = null; } } } return out;
}

// frases prontas, em ordem de tempo. chamado por  node cena3d.mjs conferir  e escrito no console do navegador
export async function frases() {
  const s = v => v.toFixed(1).replace('.', ','), out = [];
  for (const c of [...casos.values()].sort((a, b) => a.ts[0] - b.ts[0])) { const t0 = Math.min(...c.ts), t1 = Math.max(...c.ts), nome = await nomeDe(c.obj, c.P.marcas), pc = c.extra?.quanto ? ` (${Math.round(Math.min(1, c.extra.quanto) * 100)}% dela fora)` : '', quando = t1 - t0 > .15 ? `${s(t0)} a ${s(t1)} s` : `${s(t0)} s`;
    const oque = { fora: `${nome} esta em foco e fora do quadro. Aponte a camera para ela: ...vista(peca, [direcao], ocupa, lente) em cada ponto do trilho`, corte: `${nome} esta em foco e sai cortada ${c.extra?.lado}${pc}. Afaste a camera ou use ...vista(peca, [direcao], ocupa, lente)`, texto: `${nome} tem texto cortado ${c.extra?.lado}${pc}. Afaste a camera ou diminua o texto`,
      estouro: `${nome} estourou (${Math.round((c.extra?.peso || 0) * 100)}% dela sem detalhe). ${c.extra?.culpa ? `A luz mais forte ali e ${await nomeDe(c.extra.culpa)}: se foi feita para outra peca, use so:[a outra peca] nela; senao, baixe a forca` : 'Baixe a exposicao em p.filme'}`, preto: `${nome} e metal e ficou preta: nada para refletir. Ponha um p.painel fraco e largo do lado para onde ela aponta`,
      vazio: `o fundo aparece como faixa preta em cima (${Math.round((c.extra?.peso || 0) * 100)}% do quadro). Ponha parede() ou ciclorama() atras, clareie o fundo do p.mundo ou aponte a camera para o chao. Se o preto e de proposito: p.filme({escuro:true})` }[c.tipo]; out.push({ tipo: c.tipo, t: t0, texto: `${quando}, plano '${c.P.id}': ${oque}` }); }
  for (const { P, ini, fim } of trechosEscuros()) out.push({ tipo: 'escuro', t: ini, texto: `${s(ini)} a ${s(fim)} s, plano '${P.id}': a imagem inteira esta escura demais. Suba a luzCeu do mundo, a forca de uma luz de lado ou p.filme({exposicao:'auto+1'}). Se a noite ou o apagao e de proposito: p.filme({escuro:true})` });
  out.sort((a, b) => a.t - b.t);
  for (const s of planos) for (const n of s.P?.notas || []) { const nomes = [...new Set(await Promise.all(n.malhas.map(m => nomeDe(m, s.P.marcas))))]; out.push({ tipo: 'nota', t: s.de, texto: `plano '${s.id}': ${nomes.slice(0, 4).join(', ')}${nomes.length > 4 ? ` e mais ${nomes.length - 4}` : ''}: ${n.tipo === 'freio' ? 'metal de frente para um refletor; o kit baixou o brilho dele so nesse reflexo' : 'metal sem nada claro para refletir; o kit pos um refletor fraco so nesse reflexo'} (p.mundo({refletor:false}) desliga)` }); }
  return out;
}
