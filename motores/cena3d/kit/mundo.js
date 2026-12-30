// Lugar e luz. Unidade: 1 = tudo o que o ceu ilumina; sol({forca: 4}) e quatro vezes isso (contraste de cinema: 3 a 8).
import { THREE, V, cor, falha, nasce, passo, ponto, prende, sorte, valor } from './util.js';
import { Plano, R, posicionar, rascunho, semPlaca } from './nucleo.js';
import { lerCeu } from './ceu.js';
import { comum, derivar, luminoso, quantoMetal } from './material.js';

const dirDe = (de, P) => { if (de === 'ceu') return P._ceu.sol.clone().applyAxisAngle(V(0, 1, 0), P._ceu.giro); const v = ponto(de, V()); if (v.lengthSq() < 1e-9) falha('luz: de nao pode ser [0,0,0]'); return v.normalize(); };

// p.mundo({ceu, luzCeu, giro, fundo, alcance, contato}) - obrigatorio e com await
Plano.prototype.mundo = async function ({ ceu, luzCeu = 1, giro = 0, fundo, fundoForca = 1, fundoDesfoque = 0, alcance, centro, contato = .9, rebate, sombraBaixo = .5, refletor = true } = {}) {
  if (!ceu) falha("p.mundo({ceu}): escolha o lugar. Um HDRI por nome (node cena3d.mjs buscar ceu studio) ou ['#topo','#horizonte','#chao']");
  if (fundo === undefined) falha("p.mundo({fundo}): 'ceu' mostra o ceu, '#cor' ou ['#cima','#baixo'] para cor (use uma cor do seu assunto)");
  const c = await lerCeu(ceu), g = THREE.MathUtils.degToRad(giro), k = .318 / Math.max(c.media, 1e-5) * luzCeu; this._ceu = { ...c, giro: g, k, luzCeu }; this._refletor = refletor;
  Object.assign(this._luz, { alcance, centro, contato, fundo: sombraBaixo }); this.cena.environmentIntensity = 1;
  const esc = typeof fundo === 'string' && fundo !== 'ceu' ? [fundo, fundo] : fundo;
  const m = new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, depthTest: false, uniforms: { ...comum, uC: { value: c.tex }, uK: { value: fundo === 'ceu' ? k / luzCeu * fundoForca : 0 }, uG: { value: g }, uB: { value: fundoDesfoque * 8 }, a: { value: new THREE.Color(0) }, b: { value: new THREE.Color(0) }, uGan: { value: 1 } },
    vertexShader: 'varying vec3 d;varying vec4 s;void main(){d=position;vec4 q=projectionMatrix*vec4(mat3(viewMatrix)*position,1.);gl_Position=q.xyww;s=q;}',
    fragmentShader: `varying vec3 d;varying vec4 s;uniform sampler2D uC;uniform float uK,uG,uB;uniform vec3 a,b;uniform float uGan;void main(){if(uK>0.){vec3 v=normalize(d);float c=cos(uG),e=sin(uG);v.xz=mat2(c,e,-e,c)*v.xz;vec2 q=vec2(atan(v.z,v.x)*.15915494+.5,asin(clamp(v.y,-1.,1.))*.31830989+.5);
      vec2 dx=dFdx(q),dy=dFdy(q);dx.x-=floor(dx.x+.5);dy.x-=floor(dy.x+.5);float f=exp2(uB);gl_FragColor=vec4(min(textureGrad(uC,q,dx*f,dy*f).rgb*uK,vec3(40.)),1.);}else{float y=s.y/s.w*.5+.5;gl_FragColor=vec4(mix(b,a,smoothstep(0.,1.,y))*uGan,1.);}}` });
  if (fundo !== 'ceu') this._fundo = { hex: esc, u: [m.uniforms.a.value, m.uniforms.b.value], ganho: m.uniforms.uGan, forca: fundoForca };   // a cor sai na tela como foi pedida, seja qual for a exposicao
  const o = new THREE.Mesh(new THREE.SphereGeometry(1, 32, 16), m); o.frustumCulled = false; o.renderOrder = -1e6; o.userData.foraDaCaixa = true; this.cena.add(o);
  if (rebate) { const h = new THREE.HemisphereLight(0x000000, cor(rebate), 1.1); this.cena.add(h); }
  return this;
};

// monta o reflexo do lugar: ceu + paineis de luz (o metal e o vidro enxergam os refletores)
function ambiente(P, luzes, cartao, freio = 1) {
  const est = new THREE.Scene(), C = P._ceu;
  const bola = new THREE.Mesh(new THREE.SphereGeometry(50, 48, 24), new THREE.ShaderMaterial({ side: THREE.BackSide, uniforms: { uC: { value: C.tex }, uK: { value: C.k } }, vertexShader: 'varying vec3 d;void main(){d=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
    fragmentShader: 'varying vec3 d;uniform sampler2D uC;uniform float uK;void main(){vec3 v=normalize(d);gl_FragColor=vec4(min(textureLod(uC,vec2(atan(v.z,v.x)*.15915494+.5,asin(v.y)*.31830989+.5),1.).rgb*uK,vec3(80.)),1.);}' })); est.add(bola);
  for (const l of luzes) if (l.reflexo) { const m = l.reflexo(); m.material.color.multiplyScalar(freio); m.position.applyAxisAngle(V(0, 1, 0), -C.giro); m.lookAt(0, 0, 0); est.add(m); }
  if (cartao?.dir) est.add(new THREE.Mesh(new THREE.SphereGeometry(40, 48, 24), new THREE.ShaderMaterial({ side: THREE.BackSide, transparent: true, depthTest: false, blending: THREE.AdditiveBlending, uniforms: { uD: { value: cartao.dir.clone().applyAxisAngle(V(0, 1, 0), -C.giro) }, uA: { value: V(cartao.abre - cartao.borda, cartao.abre + cartao.borda, 0) }, uL: { value: cartao.luz } }, vertexShader: 'varying vec3 d;void main(){d=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}', fragmentShader: 'varying vec3 d;uniform vec3 uD,uL,uA;void main(){float a=acos(clamp(dot(normalize(d),uD),-1.,1.));gl_FragColor=vec4(uL*(1.-smoothstep(uA.x,uA.y,a)),1.);}' })));
  const g = new THREE.PMREMGenerator(R), alvo = R.getRenderTarget(), t = g.fromScene(est, 0, .1, 100).texture; R.setRenderTarget(alvo); g.dispose(); return t;
}
export async function prontos(P) {
  if (!P._ceu) falha(`plano '${P.id}': faltou await p.mundo({ceu, fundo})`);
  P.cena.environment = ambiente(P, P.luzes.filter(l => !l.so)); P.cena.environmentRotation.set(0, P._ceu.giro, 0); separar(P);
  if (!P.luzes.length && !P._semLuz) console.warn(`[cena3d] plano '${P.id}' sem p.sol() nem p.painel(): so a luz do ceu deixa a imagem chapada`);
}

// 200 pontos espalhados pela area da peca (a face grande da caixa sao dois triangulos: contar triangulos so veria as quinas)
const areas = new WeakMap();
function porArea(g, n = 200) {
  if (areas.has(g)) return areas.get(g); const a = g.attributes.position, b = g.attributes.normal, ix = g.index, nt = Math.floor((ix ? ix.count : a.count) / 3), ac = new Float64Array(nt), id = (i, k) => (ix ? ix.getX(i * 3 + k) : i * 3 + k), A = V(), B = V(), C = V(), am = []; let s = 0;
  for (let i = 0; i < nt; i++) { A.fromBufferAttribute(a, id(i, 0)); B.fromBufferAttribute(a, id(i, 1)).sub(A); C.fromBufferAttribute(a, id(i, 2)).sub(A); s += B.cross(C).length() / 2; ac[i] = s; }
  for (let k = 0, i = 0; k < n; k++) { while (i < nt - 1 && ac[i] < (k + .5) / n * s) i++; let u = (k * .7548776662) % 1, v = (k * .5698402909) % 1; if (u + v > 1) { u = 1 - u; v = 1 - v; } const w = [1 - u - v, u, v], p = V(), no = V(); for (let j = 0; j < 3; j++) { p.addScaledVector(A.fromBufferAttribute(a, id(i, j)), w[j]); no.addScaledVector(A.fromBufferAttribute(b, id(i, j)), w[j]); } am.push([p, no.normalize(), s / n]); }
  areas.set(g, am); return am;
}
// quanto brilha o que esta numa direcao (ceu + paineis): e o que o metal vai mostrar
const inv = new THREE.Matrix4(), dq = V();
function brilhoEm(P, dir, cartoes, rug) {
  const C = P._ceu; dq.copy(dir).applyAxisAngle(V(0, 1, 0), -C.giro); const u = Math.atan2(dq.z, dq.x) / 6.28318 + .5, v = Math.acos(prende(dq.y, -1, 1)) / Math.PI; let l = C.mapa[Math.min(31, Math.floor(v * 32)) * 64 + Math.floor(u * 63.999)] * C.k;
  for (const m of cartoes) { m.userData.n ||= V(0, 0, 1).applyQuaternion(m.quaternion); const t = m.position.dot(m.userData.n) / dir.dot(m.userData.n); if (!(t > 0)) continue; dq.copy(dir).multiplyScalar(t).applyMatrix4(inv.copy(m.matrixWorld).invert()); const { width: w, height: h } = m.geometry.parameters, fora = Math.hypot(Math.max(0, Math.abs(dq.x) - w / 2), Math.max(0, Math.abs(dq.y) - h / 2)) * m.scale.x / t, pega = (1 - passo(0, .08 + rug * .5, fora)); if (pega > 0) l += pega * (.2126 * m.material.color.r + .7152 * m.material.color.g + .0722 * m.material.color.b); }
  return l;
}
// brilho direto do painel, do lugar onde a peca esta (o cartao do reflexo e visto do meio da cena)
function brilhoDireto(q, dir, planos, rug) {
  let l = 0; for (const r of planos) { const t = dq.copy(r.c).sub(q).dot(r.Z) / dir.dot(r.Z); if (!(t > 0)) continue; dq.copy(dir).multiplyScalar(t).add(q).sub(r.c); const fora = Math.hypot(Math.max(0, Math.abs(dq.dot(r.X)) - r.w / 2), Math.max(0, Math.abs(dq.dot(r.Y)) - r.h / 2)) / t; l += r.l * (1 - passo(0, .08 + rug * .6, fora)); } return l;
}
// metal so mostra o que esta na direcao do reflexo. mede o que cada peca de metal enxerga ao longo do plano: se for escuro, poe um refletor fraco e largo ali;
// se for um refletor em cheio (chapa plana de frente para o painel), baixa o brilho dele. so no reflexo dessas pecas: o resto da cena nao muda. p.mundo({refletor: false}) desliga
function semReflexo(P, daPeca) {
  const pecas = []; P.cena.traverse(m => { if (!m.isMesh || m.userData.foraDaCaixa || !m.geometry?.attributes.normal) return; const mt = [m.material].flat()[0]; if (!mt || mt.transmission > 0 || quantoMetal(mt) < .5 || (mt.roughness > .8 && !mt.roughnessMap && !mt.userData.k3?.tri)) return;
    pecas.push({ m, am: porArea(m.geometry), w: 0, l: 0, dir: V(), c: V(), c2: 0, rug: mt.userData.k3?.tri ? .4 : mt.roughness + .25 * (mt.userData.k3?.metalico?.uEscova.value || 0), pl: daPeca(m).filter(x => x.plano).map(x => x.plano(P.dur / 2)), cart: daPeca(m).filter(x => x.reflexo).map(x => { const c = x.reflexo(); c.lookAt(0, 0, 0); c.updateMatrixWorld(); return c; }) }); });
  if (!pecas.length) return []; const q = V(), n = V(), v = V(), nm = new THREE.Matrix3(), tela = V();
  for (const f of [.04, .28, .5, .72, .96]) { posicionar(P, P.dur * f); const cam = P.lente; for (const p of pecas) { let vis = true; for (let x = p.m; x; x = x.parent) vis &&= x.visible; if (!vis) continue; nm.getNormalMatrix(p.m.matrixWorld); const e2 = p.m.matrixWorld.getMaxScaleOnAxis() ** 2;
    for (const [c, no, ar] of p.am) { q.copy(c).applyMatrix4(p.m.matrixWorld); n.copy(no).applyMatrix3(nm).normalize(); v.copy(cam.position).sub(q); const d2 = v.lengthSq(); v.normalize(); const co = n.dot(v); if (co < .04) continue; tela.copy(q).project(cam); if (Math.abs(tela.x) > 1.05 || Math.abs(tela.y) > 1.05 || tela.z > 1) continue; const w = ar * e2 * co / d2; v.negate().reflect(n); p.w += w; p.l += w * (brilhoEm(P, v, p.cart, p.rug) + brilhoDireto(q, v, p.pl, p.rug)); p.dir.addScaledVector(v, w); p.c.addScaledVector(q, w); p.c2 += w * q.lengthSq(); } } }
  const E0 = P._ceu.luzCeu + P.luzes.reduce((a, l) => a + (l.peso ?? 1) * valor(l.forca, P.dur / 2, 0), 0), branco = .318 * E0, grupos = [], forte = [...P.luzes].sort((a, b) => valor(b.forca, P.dur / 2, 0) - valor(a.forca, P.dur / 2, 0))[0];
  const fortes = []; for (const p of pecas.sort((a, b) => b.w - a.w)) { if (!(p.w > 1e-5)) continue; const l = p.l / p.w; if (l > 1.5 * branco) { const f = Math.round(prende(1.05 * branco / l, .1, 1) * 8) / 8 || .1; let g = fortes.find(x => x.freio === f); if (!g) fortes.push(g = { freio: f, malhas: [] }); g.malhas.push(p.m); continue; } if (l > .30 * branco) continue; const foco = p.dir.length() / p.w; p.dir.normalize(); let g = grupos.find(x => x.eixo.dot(p.dir) > .7); if (!g && grupos.length < 4) grupos.push(g = { eixo: p.dir.clone(), foco, malhas: [] }); g ||= grupos.reduce((a, x) => (x.eixo.dot(p.dir) > a.eixo.dot(p.dir) ? x : a)); g.malhas.push(p.m); g.w = (g.w || 0) + p.w; (g.c ||= V()).add(p.c); g.c2 = (g.c2 || 0) + p.c2; g.l = (g.l || 0) + p.l; }
  // o refletor fica perto da peca (perto = meio dela e 1/distancia) e a borda macia dele passa pelo meio dela: a chapa plana ganha degrade, e nao um tom so
  for (const g of grupos) { const lado = V(0, 1, 0).addScaledVector(g.eixo, -g.eixo.y); if (lado.lengthSq() < .05) lado.set(1, 0, 0).addScaledVector(g.eixo, -g.eixo.x); const f = forte ? cor(forte.luz.color) : cor('#fff'), my = Math.max(f.r, f.g, f.b, 1e-3); lado.normalize(); if (forte?.direcao) { const s = V().crossVectors(lado, g.eixo).normalize(); lado.addScaledVector(s, .7 * Math.sign(forte.direcao().dot(s) || 1)).normalize(); } g.c.divideScalar(g.w); const raioG = 1.8 * Math.sqrt(Math.max(1e-10, g.c2 / g.w - g.c.lengthSq())); g.perto = new THREE.Vector4(g.c.x, g.c.y, g.c.z, .85 / raioG); g.abre = .85; g.borda = prende(.30 + .6 * Math.acos(prende(g.foco, 0, 1)), .3, .8); g.dir = g.eixo.clone().multiplyScalar(Math.cos(g.abre)).addScaledVector(lado.addScaledVector(g.eixo, -lado.dot(g.eixo)).normalize(), Math.sin(g.abre)).normalize(); g.luz = V(.68 + .32 * f.r / my, .68 + .32 * f.g / my, .68 + .32 * f.b / my).multiplyScalar(branco * .9 * prende(1 - g.l / g.w / (.42 * branco), .3, 1)); P.notas.push({ tipo: 'refletor', malhas: g.malhas }); }
  if (fortes.length) P.notas.push({ tipo: 'freio', malhas: fortes.flatMap(g => g.malhas) }); return [...grupos, ...fortes];
}
// luz com so: [pecas] e metal sem reflexo: cada grupo de pecas enxerga as suas luzes e o seu reflexo
function separar(P) {
  const com = P.luzes.filter(l => l.so), de = new Map(com.map(l => { const s = new Set(); for (const o of [l.so].flat(3)) { if (!o?.isObject3D) falha('so: recebe a peca ou uma lista de pecas'); o.traverse(m => m.isMesh && s.add(m)); } if (![...s].some(m => { let x = m; while (x.parent) x = x.parent; return x === P.cena; })) falha(`plano '${P.id}': a peca de so: ainda nao esta na cena (p.por antes)`); return [l, s]; }));
  const minhas = m => P.luzes.filter(l => !l.so || de.get(l).has(m)), grupos = P._refletor ? semReflexo(P, minhas) : [], ord = []; if (!com.length && !grupos.length) return;
  P.cena.traverse(o => { if (o.isLight) ord.push(o); }); ord.sort((a, b) => (b.castShadow ? 2 : 0) - (a.castShadow ? 2 : 0) + (b.map ? 1 : 0) - (a.map ? 1 : 0));      // a ordem em que o three.js numera as luzes
  const lugar = l => { const t = ord.filter(o => o.type === l.luz.type); return [{ DirectionalLight: 'uSoD', SpotLight: 'uSoS', PointLight: 'uSoP' }[l.luz.type], t.indexOf(l.luz), t.length]; }, tipos = {}, novos = new Map(); if (com.length) for (const l of P.luzes) { const [t, , n] = lugar(l); if (n > { uSoD: 8, uSoS: 14, uSoP: 8 }[t]) falha('luzes demais para usar so:'); }
  P.cena.traverse(m => { if (!m.isMesh || !m.material) return; const g = grupos.findIndex(x => x.malhas.includes(m)), luz = minhas(m); if (!com.length && g < 0) return; const k = luz.map(l => P.luzes.indexOf(l)).join('.') + '|' + g;
    const t = (tipos[k] ||= (() => { const freio = grupos[g]?.freio ?? 1; let mascara; if (com.length || freio < 1) { mascara = { uSoD: { value: Array(8).fill(1) }, uSoS: { value: Array(14).fill(1) }, uSoP: { value: Array(8).fill(1) } }; for (const l of P.luzes) { const [t, i] = lugar(l); mascara[t].value[i] = !luz.includes(l) ? 0 : t === 'uSoD' ? 1 : freio; } } return { mascara, reflexo: g >= 0 || luz.some(l => l.so && l.reflexo) ? ambiente(P, luz, grupos[g], freio) : null, perto: grupos[g]?.perto, giro: P._ceu.giro }; })());
    const troca = x => { if (!x?.isMeshStandardMaterial) return x; const c = x.uuid + k; if (!novos.has(c)) novos.set(c, derivar(x, t)); return novos.get(c); }; m.userData.material = m.material = Array.isArray(m.material) ? m.material.map(troca) : troca(m.material); });
}

// sol, lua ou refletor distante. de = direcao de onde vem ([x,y,z]) ou 'ceu' (a do HDRI). suave = graus (0.5 sol limpo, 3 nevoa, 10 janela grande)
// recorte: 'janela' | 'persiana' | 'folhas' | Object3D, com {tam, dist, giro}: desenha a sombra do que esta fora do quadro
Plano.prototype.sol = function ({ de, cor: c, forca = 4, suave = 1.2, sombra = true, recorte, mapa } = {}) {
  if (!de || !c) falha("p.sol({de:[x,y,z] ou 'ceu', cor}): de onde vem a luz e de que cor ela e");
  const l = new THREE.DirectionalLight(cor(c), 1); l.castShadow = sombra; l.shadow.mapSize.setScalar(mapa || (semPlaca ? 512 : rascunho ? 1024 : 2048)); l.shadow.radius = 1; this.cena.add(l, l.target);
  const P = this, U = V(), W = V(); let rec = null;
  if (recorte) { rec = fazerRecorte(typeof recorte === 'object' && !recorte.isObject3D ? recorte : { tipo: recorte }, P); this.cena.add(rec.obj); }
  const it = { luz: l, ehSol: true, forca, recorte: !!rec, chega: () => ({ f: valor(forca, comum.uT.value), dir: dirDe(valor(de, comum.uT.value), P) }), direcao: () => dirDe(valor(de, comum.uT.value), P), amostra(s, ct, r) {
    if (!this.d || typeof de === 'function') this.d = this.direcao();
    const d = this.d, k = Math.tan(THREE.MathUtils.degToRad(valor(suave, comum.uT.value))), D = Math.max(r * 4, rec ? rec.dist * 1.5 + r : 0, P._vultos ? P._vultos + r : 0); U.set(0, 1, 0); if (Math.abs(d.y) > .98) U.set(0, 0, 1); W.crossVectors(U, d).normalize(); U.crossVectors(d, W);
    l.target.position.copy(ct); l.position.copy(d).addScaledVector(W, s.sol[0] * k).addScaledVector(U, s.sol[1] * k).normalize().multiplyScalar(D).add(ct); l.intensity = valor(forca, comum.uT.value);
    const q = l.shadow.camera, a = Math.max(r * 1.15, rec || P._nevoa ? P.raioLuz * 2 : 0); q.left = q.bottom = -a; q.right = q.top = a; q.near = 0; q.far = D + r * 5; q.updateProjectionMatrix(); l.shadow.normalBias = a * 2 / l.shadow.mapSize.x * 1.4; l.shadow.bias = -.0004; l.target.updateMatrixWorld(); l.updateMatrixWorld();
    if (rec && !rec.posto) { rec.posto = true; rec.obj.position.copy(d).multiplyScalar(rec.dist).add(ponto(rec.centro)); rec.obj.up.copy(U); rec.obj.lookAt(ponto(rec.centro)); rec.obj.rotateZ(rec.giro); rec.obj.updateMatrixWorld(true); }
  } }; this.luzes.push(nasce(it, 'p.sol')); return it;
};

function fazerRecorte({ tipo, tam = 1, dist = 4, giro = 0, centro = [0, 0, 0], semente = 5, denso = .5 }, P) {
  let g; const so = new THREE.MeshBasicMaterial({ colorWrite: false, depthWrite: false, side: THREE.DoubleSide });
  if (tipo?.isObject3D) g = tipo; else {
    const F = new THREE.Shape(), G = 40 * tam, ret = (x, y, w, h) => new THREE.Path().moveTo(x, y).lineTo(x + w, y).lineTo(x + w, y + h).lineTo(x, y + h).closePath(); F.moveTo(-G, -G).lineTo(G, -G).lineTo(G, G).lineTo(-G, G).closePath();
    if (tipo === 'janela') { for (let i = 0; i < 2; i++) for (let j = 0; j < 3; j++) F.holes.push(ret((i - 1) * tam * .56 + .03 * tam, (j - 1.5) * tam * .56 + .03 * tam, tam * .5, tam * .5)); g = new THREE.Mesh(new THREE.ShapeGeometry(F), so); }
    else if (tipo === 'persiana') { g = new THREE.InstancedMesh(new THREE.PlaneGeometry(G * 2, tam * .13), so, 160); const m = new THREE.Matrix4(); for (let i = 0; i < 160; i++) g.setMatrixAt(i, m.makeTranslation(0, (i - 80) * tam * .22, 0)); }
    else if (tipo === 'folhas') { const n = Math.round(1500 * denso), r = sorte(semente), f = new THREE.Shape().moveTo(0, -.5).quadraticCurveTo(.34, -.1, 0, .5).quadraticCurveTo(-.34, -.1, 0, -.5); g = new THREE.InstancedMesh(new THREE.ShapeGeometry(f, 5), so, n); const m = new THREE.Matrix4(), q = new THREE.Quaternion(), e = new THREE.Euler(); for (let i = 0; i < n; i++) { const a = r() * 6.283, d = Math.sqrt(r()) * 5 * tam, gx = Math.floor(r() * 60) * 1.7; q.setFromEuler(e.set(r() * 1.6 - .8, r() * 1.6 - .8, r() * 6.283)); m.compose(V(Math.cos(a) * d + Math.sin(gx) * tam * .3, Math.sin(a) * d + Math.cos(gx * 2) * tam * .3, (r() - .5) * tam), q, V(1, 1, 1).multiplyScalar(tam * (.25 + r() * .35))); g.setMatrixAt(i, m); } }
    else falha("recorte: 'janela', 'persiana', 'folhas' ou um objeto");
  }
  // so o sol enxerga o recorte: some da camera e da medida de ceu aberto
  const uSo = { value: 1 }; g.traverse(o => { if (!o.isMesh) return; if (tipo?.isObject3D) o.material = so; o.castShadow = true; o.receiveShadow = false; o.frustumCulled = false; o.userData.foraDaCaixa = true; so.userData._vestido = true;
    const d = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking, side: THREE.DoubleSide }); d.onBeforeCompile = s => { s.uniforms.uSo = uSo; s.vertexShader = 'uniform float uSo;\n' + s.vertexShader.replace('#include <clipping_planes_vertex>', '#include <clipping_planes_vertex>\nif(uSo<.5)gl_Position=vec4(9.,9.,9.,1.);'); }; o.customDepthMaterial = d;
    o.onBeforeShadow = (r, ob, cam, sc) => { uSo.value = sc === P.domo.shadow.camera ? 0 : 1; }; });
  const caixa = new THREE.Group(); caixa.add(g); return { obj: caixa, dist, giro: THREE.MathUtils.degToRad(giro), centro };
}

// painel de luz (janela, refletor de estudio, letreiro): tem tamanho, faz sombra macia de verdade e aparece nos reflexos
// so: [pecas] = so elas recebem esta luz e o reflexo dela (para clarear o rosto sem estourar o que esta na frente)
Plano.prototype.painel = function ({ de, olha = [0, 0, 0], tam = [1, 1], cor: c, forca = 3, visivel = false, sombra = true, abre = 62, so } = {}) {
  if (!de || !c) falha('p.painel({de:[x,y,z], olha, tam:[larg,alt], cor, forca}): onde fica e de que cor e');
  const l = new THREE.SpotLight(cor(c), 1, 0, THREE.MathUtils.degToRad(abre), .9, 2); l.castShadow = sombra; l.shadow.mapSize.setScalar(semPlaca ? 384 : rascunho ? 768 : 1024); l.shadow.radius = 1.5; this.cena.add(l, l.target);
  const ref = new THREE.Object3D(), X = V(), Y = V(), Z = V(); let vis = null; const L = cor(c);
  const por = () => { ref.position.copy(ponto(valor(de, comum.uT.value), V())); ref.lookAt(ponto(valor(olha, comum.uT.value), V())); ref.updateMatrixWorld(true); ref.matrixWorld.extractBasis(X, Y, Z); };
  por(); const dist = () => ref.position.distanceTo(ponto(valor(olha, comum.uT.value), V())), brilhoDe = f => f * dist() ** 2 / Math.max(1e-6, tam[0] * tam[1]);
  if (visivel) { vis = new THREE.Mesh(new THREE.PlaneGeometry(...tam), new THREE.MeshBasicMaterial({ side: THREE.DoubleSide })); vis.userData.foraDaCaixa = true; this.cena.add(vis); }
  const it = { luz: l, painel: vis, forca, so, peso: .85 * (so ? .3 : 1), plano: t => { por(); return { c: ref.position.clone(), X: X.clone(), Y: Y.clone(), Z: Z.clone(), w: tam[0], h: tam[1], l: Math.min(60, brilhoDe(valor(forca, t))) * .35 * (.2126 * L.r + .7152 * L.g + .0722 * L.b) }; }, chega: q => { por(); const d = q.clone().sub(ref.position), r = d.length(); d.normalize(); return { f: valor(forca, comum.uT.value) * dist() ** 2 / Math.max(r * r, 1e-9) * passo(Math.cos(l.angle), Math.cos(l.angle) * .1 + .9, d.dot(Z)), dir: d.negate() }; }, direcao: () => { por(); return Z.clone().negate(); }, reflexo: () => { por(); const f = valor(forca, 0), m = new THREE.Mesh(new THREE.PlaneGeometry(...tam), new THREE.MeshBasicMaterial({ color: L.clone().multiplyScalar(Math.min(60, brilhoDe(f)) * .35), side: THREE.DoubleSide })); const o = ponto(valor(olha, 0), V()); m.position.copy(ref.position).sub(o).multiplyScalar(5 / Math.max(.01, dist())); m.scale.setScalar(5 / Math.max(.01, dist())); return m; },
    amostra(s, ct, r) { por(); const f = valor(forca, comum.uT.value), d = dist(); l.position.copy(ref.position).addScaledVector(X, s.painel[0] * tam[0] / 2).addScaledVector(Y, s.painel[1] * tam[1] / 2); l.target.position.copy(ref.position).addScaledVector(Z, d); l.intensity = f * d * d; const q = l.shadow.camera; q.near = d * .03; q.far = d * 6; l.shadow.normalBias = d * .003; l.shadow.bias = -.002; l.target.updateMatrixWorld(); l.updateMatrixWorld();
      if (vis) { vis.position.copy(ref.position); vis.quaternion.copy(ref.quaternion); vis.material.color.copy(L).multiplyScalar(Math.min(25, brilhoDe(f))); vis.updateMatrixWorld(); } } };
  this.luzes.push(nasce(it, 'p.painel')); return it;
};

// lampada, vela, brasa: luz de ponto com bulbo visivel. forca = quanto chega a `alcance` de distancia
Plano.prototype.lampada = function ({ em, cor: c, forca = 1.5, alcance = 1, raio = .04, visivel = true, sombra = false, so } = {}) {
  if (!em || !c) falha('p.lampada({em:[x,y,z], cor, forca, alcance})');
  const l = new THREE.PointLight(cor(c), 1, 0, 2); l.castShadow = sombra; l.shadow.mapSize.setScalar(512); l.shadow.bias = -.004; this.cena.add(l); let vis = null; if (visivel) { vis = new THREE.Mesh(new THREE.SphereGeometry(raio, 24, 16), luminoso(c, 1)); vis.userData.foraDaCaixa = true; this.cena.add(vis); }
  const q = V(), L = cor(c), it = { luz: l, bulbo: vis, forca, so, peso: .5 * (so ? .3 : 1), chega: a => { const d = ponto(valor(em, comum.uT.value), V()).sub(a), r2 = d.lengthSq(); return { f: valor(forca, comum.uT.value) * alcance ** 2 / Math.max(r2, 1e-9), dir: d.normalize() }; }, amostra(s) { const f = valor(forca, comum.uT.value); ponto(valor(em, comum.uT.value), q); l.position.copy(q).add(V(s.sol[0], s.painel[0], s.sol[1]).multiplyScalar(raio)); l.intensity = f * alcance ** 2; l.updateMatrixWorld(); if (vis) { vis.position.copy(q); vis.material.color.copy(L).multiplyScalar(4 + 6 * f); vis.updateMatrixWorld(); } } };
  this.luzes.push(nasce(it, 'p.lampada')); return it;
};

// luz de contorno: vem de tras do assunto, do lado escolhido, acompanha a camera e descola a figura do fundo
Plano.prototype.contorno = function ({ cor: c, forca = 3, lado = 1, altura = .7, sombra = true, so } = {}) {
  if (!c) falha('p.contorno({cor, forca, lado: -1 ou 1})'); const P = this, X = V(), Y = V(), Z = V();
  const it = this.sol({ de: () => { P.lente.matrixWorld.extractBasis(X, Y, Z); return Z.multiplyScalar(-1).addScaledVector(X, .75 * lado).addScaledVector(Y, altura); }, cor: c, forca, suave: 4, sombra, mapa: 1024 }); it.ehSol = false; it.so = so; it.peso = so ? .08 : .25; return nasce(it, 'p.contorno');
};

// ar com materia: apaga o longe e desenha os raios do sol onde ele passa. densidade = quanto some a `alcance` de distancia (0 a 1)
Plano.prototype.nevoa = function ({ cor: c, densidade = .25, raios = 1, alcance, ceu = .3 } = {}) { if (!c) falha('p.nevoa({cor, densidade, raios})'); this._nevoa = { _c: cor(c), densidade, raios: raios * .8, alcance, ceu }; };

// poeira em suspensao: so aparece onde a luz bate; o desfoque e calculado (disco), por isso fica liso com qualquer numero de amostras
const PO = { nome: 'po', v: s => ('uniform vec4 uLente;varying float vPo;varying vec2 vDi;' + s).replace('#include <project_vertex>', `vec4 mvPosition=viewMatrix*modelMatrix*instanceMatrix*vec4(0.,0.,0.,1.);{float z=-mvPosition.z,r=length(instanceMatrix[0].xyz),a=uLente.w*abs(1.-z/uLente.z),R=sqrt(r*r+a*a);vPo=r*r/(R*R)*smoothstep(uLente.z*.12,uLente.z*.3,z);vDi=position.xy;mvPosition.xy+=uLente.xy*(1.-z/uLente.z)+position.xy*R;}gl_Position=projectionMatrix*mvPosition;`),
  f: s => ('varying float vPo;varying vec2 vDi;' + s).replace('#include <normal_fragment_maps>', '#include <normal_fragment_maps>\n#if NUM_DIR_LIGHTS > 1\nnormal=directionalLights[1].direction;\n#endif\n').replace('#include <opaque_fragment>', 'diffuseColor.a=vPo*smoothstep(1.,.8,length(vDi));\n#include <opaque_fragment>') };
Plano.prototype.poeira = function ({ n = 320, cor: c = '#fff4e0', area = 1, em = [0, 0, 0], tam = .0016 * Math.min(1, area), vento = [.02, .015, 0], semente = 9 } = {}) {
  const r = sorte(semente), mt = new THREE.MeshStandardMaterial({ color: cor(c).multiplyScalar(2.6), roughness: 1, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending }); mt.userData.k3 = { extra: PO };
  const m = new THREE.InstancedMesh(new THREE.PlaneGeometry(2.1, 2.1), mt, n), g = Array.from({ length: n }, () => [r(), r(), r(), .4 + r() ** 3 * 1.8, r() * 6.28, .5 + r()]), M = new THREE.Matrix4(), o = V(...em); m.frustumCulled = false; m.receiveShadow = true; m.castShadow = false; m.userData.foraDaCaixa = m.userData.semSombra = true; this.por(m); m.castShadow = false;
  const f1 = v => v - Math.floor(v) - .5; this.cadaQuadro(t => { g.forEach(([x, y, z, s, f, v], i) => { const e = tam * area * s; M.makeScale(e, e, e); M.setPosition(o.x + f1(x + t * vento[0] * v + Math.sin(t * .4 + f) * .01) * area * 2, o.y + f1(y + t * vento[1] * v + Math.cos(t * .5 + f) * .012) * area * 2, o.z + f1(z + t * vento[2] * v) * area * 2); m.setMatrixAt(i, M); }); m.instanceMatrix.needsUpdate = true; }); return m;
};
