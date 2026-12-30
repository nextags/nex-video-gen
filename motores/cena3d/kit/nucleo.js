// Nucleo: um renderizador e uma camera de lente. Cada quadro e a media de N amostras; em cada uma a camera anda dentro da
// abertura, o tempo anda dentro do obturador, o sol anda dentro do proprio disco e uma luz de ceu procura o que esta tapado.
// Tudo e funcao de t: o mesmo t desenha o mesmo quadro.
import { THREE, V, cor, mistura, passo, ponto, prende, falha, sorte, valor, caixaLocal, centro, raio, onda, RUIDO } from './util.js';
import { remendar, vestir } from './material.js';
import { rgbDe } from './ceu.js';

remendar();
const q = new URLSearchParams(location.search);
// o quadro e o da janela: 1080x1920, 1920x1080 ou 1080x1080. A lente conta no lado maior (36 mm), como camera de verdade virada
export const L = window.innerWidth, A = window.innerHeight, MEIO = 18 * A / Math.max(L, A);
let canvas = window.CENA3D_CANVAS || document.getElementById('filme');               // no video longo, o motor diz em qual desenhar
if (!canvas) { canvas = document.createElement('canvas'); canvas.id = 'filme'; document.body.prepend(canvas); }
Object.assign(canvas.style, { position: 'absolute', left: 0, top: 0, width: L + 'px', height: A + 'px', display: 'block' });
export const R = new THREE.WebGLRenderer({ canvas, antialias: false, preserveDrawingBuffer: true, powerPreference: 'high-performance' });
const gl = R.getContext(), dbg = gl.getExtension('WEBGL_debug_renderer_info');
export const placa = dbg ? gl.getParameter(dbg.UNMASKED_RENDERER_WEBGL) : 'desconhecida';
export const semPlaca = /swiftshader|llvmpipe|softpipe|basic render/i.test(placa);
const px = Math.min(2, Number(q.get('px')) || (window.devicePixelRatio || 1) * (semPlaca ? .5 : 1));      // sem placa: metade da resolucao por dentro, a saida continua no tamanho pedido
export const W = Math.round(L * px), H = Math.round(A * px);
if (semPlaca) console.warn(`[cena3d] navegador sem placa de video (${placa}): imagem de conferencia, varios segundos por quadro. Veja "Placa de video" no LEIA.md`);
R.setPixelRatio(1); R.setSize(W, H, false);
R.shadowMap.enabled = true; R.shadowMap.type = THREE.PCFShadowMap; R.shadowMap.autoUpdate = false;
R.toneMapping = THREE.NoToneMapping; R.outputColorSpace = THREE.LinearSRGBColorSpace;
// qualidade: 1080 de largura = final; menos que isso (render.mjs --largura 540) = rascunho. Sem placa de video, sempre rascunho.
const pedida = window.CENA3D_QUALIDADE || q.get('qualidade') || (px >= 1 ? 'final' : 'rascunho');
export const N = Number(window.CENA3D_AMOSTRAS || q.get('n')) || (semPlaca ? 5 : pedida === 'final' ? 40 : 14);
export const rascunho = pedida !== 'final' || semPlaca;
export const FPS = Number(window.CENA3D_FPS || 30);

// ------------------------------------------------------------------ passes de tela
const tela = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1), cheio = new THREE.Mesh(new THREE.PlaneGeometry(2, 2)), cenaTela = new THREE.Scene(); cenaTela.add(cheio); cheio.frustumCulled = false; cenaTela.matrixWorldAutoUpdate = false;
const vs = 'varying vec2 u;void main(){u=uv;gl_Position=vec4(position.xy,0.,1.);}';
const passe = (fs, un, extra = {}) => new THREE.ShaderMaterial({ vertexShader: vs, fragmentShader: fs, uniforms: un, depthTest: false, depthWrite: false, ...extra });
const alvo = (w, h, type = THREE.HalfFloatType, o = {}) => new THREE.WebGLRenderTarget(w, h, { type, depthBuffer: false, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, ...o });
const comProf = () => alvo(W, H, THREE.HalfFloatType, { generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter, depthBuffer: true, depthTexture: new THREE.DepthTexture(W, H, THREE.UnsignedIntType) });
const bruto = comProf(), soma = alvo(W, H, gl.getExtension('EXT_float_blend') ? THREE.FloatType : THREE.HalfFloatType);
let brutoB = null, brutoC = null;                                                    // segunda cena, so quando uma passagem precisa
const niveis = []; for (let i = 0, w = W >> 1, h = H >> 1; i < 7; i++, w = Math.max(4, w >> 1), h = Math.max(4, h >> 1)) niveis.push([alvo(w, h), alvo(w, h)]);
// soma uma amostra: seis toques no circulo de confusao fecham os buracos do bokeh; a nevoa procura o sol no mapa de sombra
const mSoma = passe(`#include <packing>
 varying vec2 u;uniform sampler2D c,d,sSol;uniform float peso,foco,lente,near,far,ap,sem,temSol,fim,fora,busca;uniform vec2 pxl;uniform vec3 olho,corNev,corSol,dirSol;uniform vec4 nev;uniform mat4 inv,mSol;${RUIDO}
 float z(vec2 q){float x=texture2D(d,q).x*2.-1.;return 2.*near*far/(far+near-x*(far-near));}
 float coc(float zz){return min(lente*abs(zz-foco)/max(zz,1e-5),ap);}
 void main(){float a=6.2831*azar(sem*13.),z0=z(u),r0=coc(z0),R=r0;
  if(busca>1.5)for(int i=0;i<4;i++){float t=a*1.7+float(i)*1.5708;float zq=z(u+vec2(cos(t),sin(t))*busca*sqrt((float(i)+azar(sem*11.+.2))*.25)*pxl);if(zq<z0*.98)R=max(R,coc(zq));}
  float nivel=max(0.,log2(max(R,1.)*.7));vec3 s=min(textureLod(c,u,r0<1.?0.:nivel).rgb,vec3(60.));float w=1.;
  for(int i=0;i<6;i++){float r=sqrt((float(i)+.7)/6.),t=a+float(i)*2.39996;vec2 q=u+vec2(cos(t),sin(t))*r*max(R,1.)*pxl;float zq=z(q),rq=coc(zq),k=smoothstep(r*R-1.,r*R+.5,rq);k*=zq<z0-.02*z0&&rq<R*.4?0.:1.;
   s+=min(textureLod(c,q,nivel).rgb,vec3(60.))*k;w+=k;}
  s/=w;
  if(nev.x>0.){float pr=texture2D(d,u).x;vec4 h=inv*vec4(u*2.-1.,pr*2.-1.,1.);vec3 dir=h.xyz/h.w-olho;float dist=length(dir);dir/=dist;bool ceu=pr>=.99999;dist=ceu?fim:min(dist,fim);
   float T=exp(-nev.x*dist*(ceu?nev.w:1.)),j=azar(sem+.37),g=nev.z,cs=dot(dir,dirSol),fase=(1.-g*g)/pow(1.+g*g-2.*g*cs,1.5)*.25,lz=0.;
   if(temSol>0.)for(int i=0;i<4;i++){float x=(float(i)+j)/4.;x=x*x;float l=x*min(dist,fim*.6);vec4 q=mSol*vec4(olho+dir*l,1.);vec3 e=q.xyz/q.w;float v=fora;
     if(all(greaterThan(e.xy,vec2(0.)))&&all(lessThan(e.xy,vec2(1.)))&&e.z<1.)v=step(e.z-.002,unpackRGBAToDepth(texture2D(sSol,e.xy)));
     lz+=v*exp(-nev.x*l)*2.*sqrt(x+1e-4)*min(dist,fim*.6)*.25;}
   s=s*T+corNev*(1.-T)+corSol*lz*nev.x*fase*nev.y;}
  gl_FragColor=vec4(s*peso,1.);}`,
  { c: { value: null }, d: { value: null }, sSol: { value: null }, peso: { value: 1 }, foco: { value: 5 }, lente: { value: 0 }, sem: { value: 0 }, near: { value: .1 }, far: { value: 100 }, ap: { value: 40 * Math.max(px, .5) }, temSol: { value: 0 }, fora: { value: 1 }, busca: { value: 0 }, fim: { value: 100 },
    pxl: { value: new THREE.Vector2(1 / W, 1 / H) }, olho: { value: V() }, corNev: { value: V() }, corSol: { value: V() }, dirSol: { value: V(0, 1, 0) }, nev: { value: new THREE.Vector4() }, inv: { value: new THREE.Matrix4() }, mSol: { value: new THREE.Matrix4() } },
  { blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, transparent: true });
const mDesce = passe(`varying vec2 u;uniform sampler2D c;uniform vec2 pxl;uniform float corte;
 void main(){vec3 s=vec3(0.);float w=0.;for(int x=-2;x<=2;x++)for(int y=-2;y<=2;y++){float k=exp(-float(x*x+y*y)*.35);vec3 a=min(texture2D(c,u+vec2(x,y)*pxl).rgb,vec3(40.));
  if(corte>0.){float l=max(a.r,max(a.g,a.b));a*=smoothstep(corte,corte*2.2,l);}s+=a*k;w+=k;}gl_FragColor=vec4(s/w,1.);}`, { c: { value: null }, pxl: { value: new THREE.Vector2() }, corte: { value: 0 } });
const mSobe = passe(`varying vec2 u;uniform sampler2D c,b;uniform vec2 pxl;uniform float k;
 void main(){vec3 s=texture2D(c,u).rgb*4.;s+=(texture2D(c,u+vec2(pxl.x,0)).rgb+texture2D(c,u-vec2(pxl.x,0)).rgb+texture2D(c,u+vec2(0,pxl.y)).rgb+texture2D(c,u-vec2(0,pxl.y)).rgb)*2.;
 s+=texture2D(c,u+pxl).rgb+texture2D(c,u-pxl).rgb+texture2D(c,u+vec2(pxl.x,-pxl.y)).rgb+texture2D(c,u+vec2(-pxl.x,pxl.y)).rgb;gl_FragColor=vec4(s/16.*k+texture2D(b,u).rgb,1.);}`, { c: { value: null }, b: { value: null }, pxl: { value: new THREE.Vector2() }, k: { value: .9 } });
// revelacao: brilho, curva de filme (AgX, Troy Sobotka/Blender, ajuste de Benjamin Wrensch), divisao de tons, vinheta e grao
const mFim = passe(`varying vec2 u;uniform sampler2D c,b;uniform float br,con,sat,vin,gr,sem,abe,pre;uniform vec3 fr,qu;uniform vec2 tam;
 vec3 agx(vec3 v){const mat3 I=mat3(.842479062253094,.0423282422610123,.0423756549057051,.0784335999999992,.878468636469772,.0784336,.0792237451477643,.0791661274605434,.879142973793104);
  v=max(I*v,vec3(1e-10));v=clamp((log2(v)+12.47393)/(4.026069+12.47393),0.,1.);vec3 x2=v*v,x4=x2*x2;
  v=15.5*x4*x2-40.14*x4*v+31.96*x4-6.868*x2*v+.4298*x2+.1191*v-.00232;
  v=pow(max(v,0.),vec3(1.12));float l=dot(v,vec3(.2126,.7152,.0722));v=l+(v-l)*1.12;
  const mat3 O=mat3(1.19687900512017,-.0528968517574562,-.0529716355144438,-.0980208811401368,1.15190312990417,-.0980434501171241,-.0990297440797205,-.0989611768448433,1.15107367264116);
  return clamp(O*v,0.,1.);}
 float hz(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031+sem);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
 void main(){vec2 d=u-.5;vec3 h=vec3(texture2D(c,u+d*abe).r,texture2D(c,u).g,texture2D(c,u-d*abe).b);
  h=h+texture2D(b,u).rgb*br;float v=dot(d*vec2(1.,1.25),d*vec2(1.,1.25));h*=1.-vin*smoothstep(.06,.62,v);
  vec3 x=agx(h);float l=dot(x,vec3(.2126,.7152,.0722));x*=mix(fr,qu,smoothstep(.12,.72,l));x=mix(vec3(dot(x,vec3(.2126,.7152,.0722))),x,sat);
  l=dot(x,vec3(.2126,.7152,.0722));{float y=clamp(l,0.,1.),k=mix(y,y*y*(3.-2.*y),(con-1.)*1.6);x=mix(x*k/max(l,1e-4),x+k-l,.45);}x=clamp(x,0.,1.);vec2 g=floor(gl_FragCoord.xy/tam*vec2(${L}.,${A}.));x+=(hz(g)+hz(g+17.)-1.)*gr*(1.-.6*l);x*=1.-pre;gl_FragColor=vec4(x,1.);}`,
  { c: { value: soma.texture }, b: { value: niveis[0][1].texture }, br: { value: .2 }, con: { value: 1 }, sat: { value: 1 }, vin: { value: .5 }, gr: { value: .03 }, sem: { value: 0 }, abe: { value: 0 }, pre: { value: 0 }, fr: { value: V(1, 1, 1) }, qu: { value: V(1, 1, 1) }, tam: { value: new THREE.Vector2(W, H) } });
const passar = (m, destino) => { cheio.material = m; R.setRenderTarget(destino); R.render(cenaTela, tela); };

// uniformes comuns a todos os materiais: tempo, sorteio da amostra e a imagem do plano que aparece num portal
export { comum } from './material.js';
import { comum } from './material.js';

// ------------------------------------------------------------------ planos
export const planos = [];
let erroGuardado = null, liberar; const montado = new Promise(ok => { liberar = ok; });

// plano(id, de, ate, async p => { ...monta...; return t => {...a cada amostra, t em segundos do plano...} }, {passagem, casa})
export function plano(id, de, ate, monta, op = {}) {
  if (typeof monta !== 'function' || !(ate > de)) falha(`plano('${id}', de, ate, async p => {...}): tempos em segundos do filme, ate maior que de`);
  if (planos.some(s => s.id === id)) falha(`dois planos com o nome '${id}'`);
  planos.push({ id, de, ate, monta, op });
}

const FILME = { exposicao: 'auto', clima: 'media', brilho: .4, contraste: 1.3, satura: 1, sombras: null, luzes: null, vinheta: .5, grao: .03, aberra: .001, escuro: false };
const CLIMA = { clara: [.42, 2.2, 2.9], media: [.20, 1.25, 1.6], escura: [.075, .5, .65] };   // [meio-tom medido, luz alta medida, quanto a luz incidente vale]
const tom = (c, k) => { if (!c) return V(1, 1, 1); const x = cor(c), l = .2126 * x.r + .7152 * x.g + .0722 * x.b || 1; return V(mistura(1, prende(x.r / l, .3, 2.2), k), mistura(1, prende(x.g / l, .3, 2.2), k), mistura(1, prende(x.b / l, .3, 2.2), k)); };

class Plano {
  ganhoAgora(tp) { return this._ganhoMedindo || (this.ganhoEm ? this.ganhoEm(tp) : 1); }
  constructor(s) {
    Object.assign(this, { id: s.id, de: s.de, ate: s.ate, dur: s.ate - s.de, op: s.op, cena: new THREE.Scene(), luzes: [], fns: [], depois: [], midias: [], marcas: {}, ganho: null, notas: [], _filme: { ...FILME }, _luz: { contato: .85, rebate: null }, alvoLuz: V(), raioLuz: 1 });
    this.lente = new THREE.PerspectiveCamera(40, L / A, .1, 1000); this.cena.add(this.lente);
    // luz de ceu: nao ilumina; mede quanto do ceu cada ponto enxerga (sombra de contato e cantos fechados)
    const d = this.domo = new THREE.DirectionalLight(0xffffff, 1); d.castShadow = true; d.shadow.mapSize.setScalar(semPlaca ? 512 : rascunho ? 768 : 1536); d.name = 'domo'; this.cena.add(d, d.target);
  }
  por(...os) { for (const o of os.flat()) { if (!o?.isObject3D) falha('p.por() recebe objetos do three.js ou pecas do kit (faltou um await?)'); this.cena.add(o); } return os[0]; }
  cadaQuadro(f) { this.fns.push(f); return f; }
  marca(nome, obj) { this.marcas[nome] = obj; return obj; }
  filme(o = {}) { for (const k in o) if (!(k in FILME)) falha(`p.filme: nao conheco '${k}'. Existem: ${Object.keys(FILME).join(', ')}`); if (o.clima && !CLIMA[o.clima]) falha(`clima: ${Object.keys(CLIMA).join(', ')}`); Object.assign(this._filme, o); }
  camera(o) {
    if (this._cam) falha(`plano '${this.id}': p.camera() uma vez por plano; para mudar no tempo use trilho ou funcoes de t`);
    if (!o || !o.lente) falha('p.camera({lente: mm, foco, abertura, trilho}): escolha a lente (24 lugar inteiro, 35 cena, 50 objeto, 85 detalhe)');
    if (!o.trilho && !o.de) falha('p.camera precisa de trilho: [{t, de:[x,y,z], olha:[x,y,z] ou objeto}, ...] ou de: e olha:');
    const fixo = { de: o.de, olha: o.olha, foco: o.foco, lente: o.lente, abertura: o.abertura ?? .025, giro: o.giro ?? 0 };
    const chaves = (o.trilho || [{ t: 0 }]).map(k => ({ ...fixo, ...k }));
    if (chaves.some(k => !k.de && !o.segue)) falha('trilho: a primeira chave precisa de de:[x,y,z]');
    for (let i = 1; i < chaves.length; i++) if (!(chaves[i].t > chaves[i - 1].t)) falha('trilho: os tempos t precisam crescer');
    this._cam = { ...o, chaves, obturador: o.obturador ?? .5, mao: o.mao ?? 0, suave: !!o.suave }; return this._cam;
  }
}

// valor de um campo do trilho em t: curva continua que passa por todas as chaves (velocidade nao quebra); fora do trilho segue reto
const ehPonto = v => Array.isArray(v) || v?.isObject3D || v?.isVector3;
function campo(ch, nome, t, suave) {
  const n = ch.length, le = i => { let v = valor(ch[i][nome], t); return ehPonto(v) ? ponto(v).toArray() : [v]; };
  if (n === 1) return le(0);
  const T = i => ch[i].t;
  let i = 0; while (i < n - 2 && t >= T(i + 1)) i++;
  const a = le(i), b = le(i + 1), h = T(i + 1) - T(i), k = (t - T(i)) / h;
  const incl = j => { if (suave && (j === 0 || j === n - 1)) return a.map(() => 0); const e = Math.max(0, j - 1), d = Math.min(n - 1, j + 1), x = le(e), y = le(d); if (j > 0 && j < n - 1) { const m = le(j); return m.map((_, q) => { const s0 = (m[q] - x[q]) / (T(j) - T(e)), s1 = (y[q] - m[q]) / (T(d) - T(j)); return s0 * s1 <= 0 ? 0 : (s0 + s1) / 2; }); } return x.map((_, q) => (y[q] - x[q]) / (T(d) - T(e))); };
  const m0 = incl(i), m1 = incl(i + 1);
  if (k < 0) return a.map((v, q) => v + m0[q] * (t - T(i)));
  if (k > 1) return b.map((v, q) => v + m1[q] * (t - T(i + 1)));
  const k2 = k * k, k3 = k2 * k;
  return a.map((v, q) => (2 * k3 - 3 * k2 + 1) * v + (k3 - 2 * k2 + k) * h * m0[q] + (3 * k2 - 2 * k3) * b[q] + (k3 - k2) * h * m1[q]);
}

const eX = V(), eY = V(), eZ = V(), aux = V(), aux2 = V();
// distancia de foco ate a face do objeto virada para a camera (entre a frente e o centro da caixa dele)
const raioF = new THREE.Ray(), invF = new THREE.Matrix4(), bateF = V();
function ateObjeto(o, cam) {
  const c = centro(o, V()), b = caixaLocal(o); raioF.origin.copy(cam); raioF.direction.copy(c).sub(cam).normalize();
  invF.copy(o.matrixWorld).invert(); const lr = raioF.clone().applyMatrix4(invF), h = b.containsPoint(lr.origin) ? null : lr.intersectBox(b, bateF);
  return h ? h.applyMatrix4(o.matrixWorld).lerp(c, .3) : c;
}
// move a cena e a camera para o instante tp do plano
function posicionar(P, tp) {
  const C = P._cam, cam = P.lente;
  if (C.segue?.atraso) { for (const f of P.fns) f(tp - C.segue.atraso, P); P._antes = centro(C.segue.objeto, V()); }
  for (const f of P.fns) f(tp, P);
  P.cena.updateMatrixWorld();
  const pega = n => campo(C.chaves, n, tp, C.suave);
  let olha = C.chaves[0].olha !== undefined ? V(pega('olha')) : null;
  if (C.segue) { const alvoS = P._antes || centro(C.segue.objeto, V()); cam.position.copy(alvoS).add(V(...valor(C.segue.longe, tp))); olha = olha || centro(C.segue.objeto, V()); } else cam.position.set(...pega('de'));
  if (!olha) falha(`plano '${P.id}': diga para onde a camera olha (olha: [x,y,z] ou um objeto)`);
  cam.up.set(...(C.cima || [0, 1, 0])); cam.lookAt(olha);
  const mm = pega('lente')[0], dist = Math.max(1e-6, cam.position.distanceTo(olha));
  cam.rotateZ(THREE.MathUtils.degToRad(pega('giro')[0]));
  const mao = valor(C.mao, tp, 0);
  if (mao) { const s = P.semente, g = .0075 * mao * (50 / mm) ** .5; cam.rotateX(onda(tp * 2.1, s) * g); cam.rotateY(onda(tp * 1.7, s + 1) * g); cam.rotateZ(onda(tp * 1.3, s + 2) * g * .8); cam.position.add(aux.set(onda(tp * 1.5, s + 3), onda(tp * 1.9, s + 4), onda(tp * 1.2, s + 5)).multiplyScalar(dist * .008 * mao)); }
  cam.fov = 2 * Math.atan(MEIO / mm) * 57.29578; cam.updateMatrixWorld(true); cam.matrixWorld.extractBasis(eX, eY, eZ);
  const fv = C.chaves[0].foco === undefined ? olha : null; let foco;
  if (fv) foco = dist; else {
    const v0 = valor(C.chaves[0].foco, tp);
    if (v0?.isObject3D && C.chaves.every(k => k.foco === v0)) foco = -aux.copy(ateObjeto(v0, cam.position)).sub(cam.position).dot(eZ);
    else { const ch = C.chaves.map(k => { const v = valor(k.foco, tp); return { t: k.t, foco: ehPonto(v) ? -aux.copy(v.isObject3D ? ateObjeto(v, cam.position) : ponto(v, aux2)).sub(cam.position).dot(eZ) : v }; }); foco = campo(ch, 'foco', tp, C.suave)[0]; }
  }
  for (const f of P.depois) f(tp, P);                                // o que depende da camera (pessoa que encara, contorno)
  if (!Number.isFinite(foco)) falha(`plano '${P.id}': foco invalido em t=${tp.toFixed(2)}`);
  P.foco = Math.max(foco, dist * .001, 1e-6); P.desfoque = Math.max(0, pega('abertura')[0]);
  cam.near = P.foco * (C.perto ?? .02); cam.far = Math.max(P.foco * 5000, C.longe || 0); cam.updateProjectionMatrix();
  // regiao iluminada com sombra: o que a camera enquadra em volta do foco
  P.raioLuz = valor(P._luz.alcance, tp) ?? P.foco / Math.min(cam.projectionMatrix.elements[0], cam.projectionMatrix.elements[5]) * 1.15; P.alvoLuz.copy(P._luz.centro ? ponto(valor(P._luz.centro, tp)) : aux.copy(cam.position).addScaledVector(eZ, -P.foco));
  P.raioSombra = P._luz.alcance !== undefined || P._luz.centro ? P.raioLuz : sombraAte(P, cam);
}
// quem aparece fora do foco (o limao que rola para o fundo) tambem precisa de sombra: a regiao cresce ate 2,6 vezes para alcanca-lo, sem salto quando ele entra ou sai
const esf = new THREE.Sphere(), qv = V();
function sombraAte(P, cam) {
  const b = P.raioLuz, m = cam.projectionMatrix.elements; let r = b;
  P.cena.traverseVisible(o => {
    if (!o.isMesh || !(o.castShadow || o.userData.sombraClara) || o.isInstancedMesh || o.userData.foraDaCaixa || !o.geometry) return;
    if (!o.geometry.boundingSphere) o.geometry.computeBoundingSphere(); esf.copy(o.geometry.boundingSphere).applyMatrix4(o.matrixWorld);
    const z = -qv.copy(esf.center).sub(cam.position).dot(eZ); if (z <= 0 || !(esf.radius < b * 3)) return;
    const fx = (Math.abs(qv.dot(eX)) - esf.radius) * m[0] / z, fy = (Math.abs(qv.dot(eY)) - esf.radius) * m[5] / z, dentro = 1 - passo(1, 1.35, Math.max(fx, fy)); if (dentro <= 0) return;
    const k = (esf.center.distanceTo(P.alvoLuz) + esf.radius) / b, quer = k <= 2.6 ? k : 2.6 - 1.6 * passo(2.6, 3.6, k); r = Math.max(r, b * (1 + (quer - 1) * dentro));
  });
  return r;
}

// uma amostra: conjuntos bem espalhados e embaralhados entre si, iguais em todos os quadros (nao pisca)
const conjuntos = {};
function conjunto(n) {
  if (conjuntos[n]) return conjuntos[n];
  const r = sorte(n + 11), emb = () => { const a = Array.from({ length: n }, (_, i) => i); for (let i = n - 1; i > 0; i--) { const j = Math.floor(r() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; } return a; };
  const disco = (i, g) => { const k = Math.sqrt((i + .5) / n), a = i * 2.39996 + g; return [Math.cos(a) * k, Math.sin(a) * k]; }, e = [emb(), emb(), emb(), emb(), emb(), emb()], out = [];
  for (let i = 0; i < n; i++) {
    const [d0, d1] = disco(e[3][i], .7), k = (e[4][i] + .5) / n, c = 1 - k * .985, s = Math.sqrt(1 - c * c), a = e[4][i] * 2.39996;   // meia esfera uniforme
    out.push({ lente: disco(i, 0), tempo: (e[0][i] + .5) / n, sol: [d0, d1], painel: [((e[1][i] + .5) / n) * 2 - 1, ((e[2][i] * .7548776662) % 1) * 2 - 1], serra: [((e[2][i] + .5) / n) - .5, ((e[1][i] * .7548776662) % 1) - .5], ceu: V(Math.cos(a) * s, c, Math.sin(a) * s), sem: (e[5][i] + .5) / n, vez: (i * .6180339887 + .5) % 1 });      // sem: as N fracoes exatas; com sequencia solta a conta varia entre vizinhos e vira listra
  }
  return (conjuntos[n] = out);
}

// casar: a imagem que entra comeca com o objeto no mesmo lugar, tamanho e velocidade do objeto que sai
function medir(P, obj, tp) {
  posicionar(P, tp); const cam = P.lente, c = centro(obj, V()), r = raio(obj), z = -aux.copy(c).sub(cam.position).dot(eZ); c.project(cam);
  if (P._desvio) aplicarDesvio(P, tp);
  return [c.x, c.y, Math.log(Math.max(1e-9, r * cam.projectionMatrix.elements[5] / Math.max(z, 1e-9)))];
}
function prepararCasa(P) {
  const o = P.op.casa; if (!o) return; const A0 = planos.find(s => s.id === o.com)?.P; if (!A0) falha(`plano '${P.id}': casa.com '${o.com}' nao existe`);
  const oa = A0.marcas[o.de], ob = P.marcas[o.para]; if (!oa || !ob) falha(`casa: marque os objetos com p.marca('${o.de}', objeto) no plano '${o.com}' e p.marca('${o.para}', objeto) no plano '${P.id}'`);
  const h = .04, a1 = medir(A0, oa, P.de - A0.de), a0 = medir(A0, oa, P.de - A0.de - h), b0 = medir(P, ob, 0), b1 = medir(P, ob, h);
  P._desvio = { d: a1.map((v, i) => v - b0[i]), v: a1.map((v, i) => (v - a0[i]) / h - (b1[i] - b0[i]) / h), dura: o.dura ?? .7, obj: ob };
}
function aplicarDesvio(P, tp) {
  const s = P._desvio, D = s.dura, k = tp / D; if (k >= 1 || k < 0) return;
  const h0 = 2 * k ** 3 - 3 * k * k + 1, h1 = (k ** 3 - 2 * k * k + k) * D, [dx, dy, dl] = s.d.map((v, i) => v * h0 + s.v[i] * h1);
  const c = centro(s.obj, V()).project(P.lente), g = Math.exp(dl), e = P.lente.projectionMatrix.elements, sx = c.x + dx - c.x * g, sy = c.y + dy - c.y * g;
  for (const i of [0, 4, 8]) e[i] *= g; for (const i of [1, 5, 9]) e[i] *= g; e[8] -= sx; e[9] -= sy;
}

function iluminar(P, s, n) {
  const c = P.alvoLuz, r = P.raioSombra * 1.05;
  const d = P.domo, L0 = P._luz;                                         // meia esfera uniforme: peso 2
  d.target.position.copy(c); d.position.copy(c).addScaledVector(s.ceu, r * 2.4); d.color.setRGB(L0.contato, 2, L0.fundo ?? .5);
  const sc = d.shadow.camera; sc.left = sc.bottom = -r * 1.15; sc.right = sc.top = r * 1.15; sc.near = 0; sc.far = r * 6; sc.updateProjectionMatrix(); d.shadow.normalBias = r * 2.3 / d.shadow.mapSize.x * 2.2; d.shadow.bias = -.0012; d.shadow.radius = 1.6;
  d.target.updateMatrixWorld(); d.updateMatrixWorld();
  for (const l of P.luzes) l.amostra(s, c, r, P, n);
}

// desenha a cena de um plano (uma amostra) num alvo
function amostra(P, tp, s, n, destino) {
  comum.uT.value = tp; comum.uSem.value = s.sem;
  posicionar(P, tp); const cam = P.lente; if (P._desvio) aplicarDesvio(P, tp);
  const e = cam.projectionMatrix.elements, P0 = e[0], P1 = e[5], ap = P.desfoque * P.foco / Math.max(P0, P1), dx = s.lente[0] * ap, dy = s.lente[1] * ap;
  aux.copy(cam.position); cam.position.addScaledVector(eX, dx).addScaledVector(eY, dy); cam.updateMatrixWorld(true);
  e[8] += -P0 * dx / P.foco + s.serra[0] * 2 / W; e[9] += -P1 * dy / P.foco + s.serra[1] * 2 / H; cam.projectionMatrixInverse.copy(cam.projectionMatrix).invert();
  comum.uLente.value.set(dx, dy, P.foco, ap); if (P._fundo) P._fundo.ganho.value = 1 / P.ganhoAgora(tp); iluminar(P, s, n);
  // vidro, agua e gelo deixam passar luz: a peca so faz sombra em parte das amostras (a media da uma sombra clara)
  P.cena.traverse(o => { const c = o.isMesh && (o.material.length ? o.material[0] : o.material)?.userData?.k3?.sombra; if (c === undefined || c === false || o.userData.semSombra) return; o.userData.sombraClara ??= o.castShadow; if (o.userData.sombraClara) o.castShadow = s.vez < c; });
  R.shadowMap.needsUpdate = true; R.setRenderTarget(destino); R.setClearColor(0, 1); R.clear(); R.render(P.cena, cam);
  const m = mSoma.uniforms, nv = P._nevoa;
  m.c.value = destino.texture; m.d.value = destino.depthTexture; m.foco.value = P.foco; m.sem.value = s.sem; m.near.value = cam.near; m.far.value = cam.far; m.lente.value = P.desfoque * Math.min(W, H) / 2 * 1.9 / Math.sqrt(n); m.busca.value = Math.min(m.lente.value * 3, 26 * Math.min(W, H) / 1080);
  if (nv) {
    const sol = P.luzes.find(l => l.ehSol && l.luz.castShadow), al = nv.alcance ?? P.raioLuz * 4, dens = -Math.log(1 - prende(valor(nv.densidade, tp), 0, .995)) / al;
    m.nev.value.set(dens, nv.raios, .55, nv.ceu); m.fim.value = al * 1.6; const gn = 1 / P.ganhoAgora(tp); m.corNev.value.set(...nv._tela).multiplyScalar(gn); m.olho.value.copy(cam.position); m.inv.value.multiplyMatrices(cam.matrixWorld, cam.projectionMatrixInverse); m.temSol.value = sol ? 1 : 0;
    if (sol) { m.fora.value = sol.recorte ? 0 : 1; m.sSol.value = sol.luz.shadow.map.texture; m.mSol.value.copy(sol.luz.shadow.matrix); m.dirSol.value.copy(sol.luz.position).sub(sol.luz.target.position).normalize(); const f = sol.luz.intensity; m.corSol.value.set(sol.luz.color.r * f, sol.luz.color.g * f, sol.luz.color.b * f); }
  } else m.nev.value.set(0, 0, 0, 0);
  cam.position.copy(aux);
}

// quantas amostras este instante pede: camera rapida ou fundo muito desfocado precisam de mais
function amostrasDe(P, tp) {
  const d = P._cam.obturador / FPS, g = (t) => { posicionar(P, t); return [V(0, 0, -1), V(.8, .8, -1), V(-.8, -.8, -1)].map(q => q.set(q.x * P.foco / P.lente.projectionMatrix.elements[0], q.y * P.foco / P.lente.projectionMatrix.elements[5], -P.foco).applyMatrix4(P.lente.matrixWorld)); };
  const a = g(tp), m = new THREE.Matrix4().multiplyMatrices(P.lente.projectionMatrix, P.lente.matrixWorldInverse); posicionar(P, tp + d);
  const m2 = new THREE.Matrix4().multiplyMatrices(P.lente.projectionMatrix, P.lente.matrixWorldInverse); let mx = 0;
  for (const q of a) { const x = q.clone().applyMatrix4(m), y = q.clone().applyMatrix4(m2); mx = Math.max(mx, Math.hypot((x.x - y.x) * L / 2, (x.y - y.y) * A / 2)); }
  const pede = Math.max(1, mx / 28, P.desfoque / .06) * valor(P._cam.amostras, tp, 1);
  return Math.round(N * ([1, 1.5, 2, 3].find(k => k >= pede - .05) || 3));
}

const passagemEm = t => { for (const s of planos) { const f = s.op.funde; if (f && t >= s.de - f / 2 && t < s.de + f / 2) return { b: s, k: passo(s.de - f / 2, s.de + f / 2, t) }; } return null; };
function acumular(lista, n) {
  R.setRenderTarget(soma); R.setClearColor(0, 1); R.clear();
  const S = conjunto(n);
  for (let i = 0; i < n; i++) {
    const { P, t, sub } = lista(i, n), ob = sub ? 0 : P._cam.obturador, tp = Math.min(t + S[i].tempo * ob / FPS, t < P.ate ? P.ate - 1e-4 : 1e9) - P.de;
    const portal = P._portal; comum.uPortal.value = null;
    if (portal && t >= P.ate - portal.dura) { const B = planos.find(s => s.id === portal.para)?.P || falha(`portal: o plano '${portal.para}' nao existe`); brutoB ||= comProf(); amostra(B, tp + P.de - B.de, S[i], n, brutoB); brutoC ||= alvo(W, H); mSoma.uniforms.peso.value = 1; R.setRenderTarget(brutoC); R.setClearColor(0, 1); R.clear(); R.autoClear = false; passar(mSoma, brutoC); R.autoClear = true; comum.uPortal.value = brutoC.texture; comum.uTela.value.set(W, H); comum.uGanhoB.value = B.ganhoEm(tp + P.de - B.de) / (P._ganhoMedindo || P.ganhoEm(tp)); }
    amostra(P, tp, S[i], n, bruto);
    mSoma.uniforms.peso.value = P.ganhoEm(tp) / n;
    R.autoClear = false; passar(mSoma, soma); R.autoClear = true;
  }
}
export let ultimoDesenho = null; let avisos = null, ultimoOlhar = -9;
export function desenhar(t) {
  if (!planos.length) return;
  t = Math.max(0, t);
  const sub = Math.abs(t * FPS - Math.round(t * FPS)) > .02 && (window.BORRAO || []).some(([a, b]) => t + .5 / FPS > a && t < b), quadro = Math.round(t * FPS);        // subquadro do borrao do motor (so nas faixas que a pagina declarou): sai barato
  const s = planos.find(x => t >= x.de && t < x.ate) || (t < planos[0].de ? planos[0] : planos[planos.length - 1]), f = passagemEm(t);
  let n = amostrasDe(s.P, t - s.de); if (sub) n = Math.max(6, Math.ceil(n / 5));
  const outro = f && (f.b === s ? planos.filter(x => x.ate <= s.de + 1e-6).at(-1) : f.b), ka = f ? (f.b === s ? f.k : 1 - f.k) : 1;
  acumular(i => ({ P: f && ((i * .6180339887) % 1) >= ka ? outro.P : s.P, t, sub }), n);
  const F = (P, k) => valor(P._filme[k], t - P.de), k = {}, corteB = 1.1;
  for (const c of ['brilho', 'contraste', 'satura', 'vinheta', 'grao', 'aberra']) k[c] = f ? mistura(F(outro.P, c), F(s.P, c), ka) : F(s.P, c);
  let fonte = soma; niveis.forEach(([a], i) => { mDesce.uniforms.c.value = fonte.texture; mDesce.uniforms.pxl.value.set(1 / fonte.width, 1 / fonte.height); mDesce.uniforms.corte.value = i ? 0 : corteB; passar(mDesce, a); fonte = a; });
  for (let i = niveis.length - 1; i >= 0; i--) { if (i === niveis.length - 1) { mDesce.uniforms.c.value = niveis[i][0].texture; mDesce.uniforms.corte.value = 0; passar(mDesce, niveis[i][1]); continue; } const c = niveis[i + 1][1]; mSobe.uniforms.c.value = c.texture; mSobe.uniforms.b.value = niveis[i][0].texture; mSobe.uniforms.pxl.value.set(1 / c.width, 1 / c.height); passar(mSobe, niveis[i][1]); }
  const u = mFim.uniforms; u.br.value = k.brilho * .25; u.con.value = k.contraste; u.sat.value = k.satura; u.vin.value = k.vinheta; u.gr.value = k.grao; u.sem.value = (quadro % 613) * .0173; u.abe.value = k.aberra;
  u.fr.value.copy(tom(F(s.P, 'sombras'), .55)); u.qu.value.copy(tom(F(s.P, 'luzes'), .4));
  passar(mFim, null); gl.finish(); ultimoDesenho = t; if (window.CENA3D) window.CENA3D.feitas = n;
  if (avisos && !sub && !f && Math.abs(t - ultimoOlhar) > .45) { ultimoOlhar = t; avisos.olhar(s.P, Math.min(t, s.ate - 1e-3)); }                 // de meio em meio segundo, e so no rascunho
}

// exposicao automatica: mede o plano no comeco, no meio e no fim e segue uma curva suave entre as medidas
const mMede = passe('varying vec2 u;uniform sampler2D c;void main(){vec3 s=vec3(0.);for(int x=0;x<4;x++)for(int y=0;y<4;y++)s+=min(texture2D(c,u+(vec2(x,y)-1.5)*vec2(1./128.,1./224.)).rgb,vec3(30.));gl_FragColor=vec4(s/16.,1.);}', { c: { value: null } }), pequeno = alvo(32, 56, THREE.FloatType);
function luminancia(P, t) {
  P.ganhoEm = () => 1; acumular(() => ({ P, t, sub: true }), 6);
  mMede.uniforms.c.value = soma.texture; passar(mMede, pequeno); const d = new Float32Array(32 * 56 * 4); R.readRenderTargetPixels(pequeno, 0, 0, 32, 56, d);
  const v = []; let s = 0, w = 0; for (let y = 0; y < 56; y++) for (let x = 0; x < 32; x++) { const i = (y * 32 + x) * 4, l = .2126 * d[i] + .7152 * d[i + 1] + .0722 * d[i + 2], k = Math.exp(-(((x - 15.5) / 14) ** 2) - ((y - 27.5) / 24) ** 2); s += Math.log(l + 1e-4) * k; w += k; v.push(l); }
  v.sort((a, b) => a - b); return { media: Math.exp(s / w), alto: v[Math.floor(v.length * .92)] };
}
// a mesma revelacao em JS, e a conta inversa: que luz faz a cor pedida aparecer na tela
function revela(v, con, sat) {
  const I = [[.842479062253094, .0784335999999992, .0792237451477643], [.0423282422610123, .878468636469772, .0791661274605434], [.0423756549057051, .0784336, .879142973793104]], O = [[1.19687900512017, -.0980208811401368, -.0990297440797205], [-.0528968517574562, 1.15190312990417, -.0989611768448433], [-.0529716355144438, -.0980434501171241, 1.15107367264116]], X = (M, a) => M.map(r => r[0] * a[0] + r[1] * a[1] + r[2] * a[2]), Y = a => .2126 * a[0] + .7152 * a[1] + .0722 * a[2];
  let x = X(I, v).map(c => { const q = prende((Math.log2(Math.max(c, 1e-10)) + 12.47393) / 16.500, 0, 1), a = q * q, b = a * a; return Math.max(15.5 * b * a - 40.14 * b * q + 31.96 * b - 6.868 * a * q + .4298 * a + .1191 * q - .00232, 0) ** 1.12; });
  let l = Y(x); x = X(O, x.map(c => l + (c - l) * 1.12)).map(c => prende(c, 0, 1)); l = Y(x); x = x.map(c => l + (c - l) * sat); l = Y(x); const k = mistura(l, l * l * (3 - 2 * l), (con - 1) * 1.6); return x.map(c => prende(mistura(c + k - l, c * k / Math.max(l, 1e-4), .55), 0, 1));
}
function daTela(hex, con, sat) {
  const c = cor(hex).clone().convertLinearToSRGB(), alvo = [c.r, c.g, c.b].map(v => prende(v, .012, .95)), x = cor(hex).toArray().map(v => Math.max(v, .002));
  for (let i = 0; i < 60; i++) { const y = revela(x, con, sat); for (let j = 0; j < 3; j++) x[j] = prende(x[j] * ((alvo[j] + .004) / (y[j] + .004)) ** 1.3, 1e-4, 40); } return x;
}
async function expor(P) {
  const con = valor(P._filme.contraste, 0), sat = valor(P._filme.satura, 0); if (P._nevoa) P._nevoa._tela = daTela(P._nevoa._c, con, sat);
  if (P._fundo) { P._fundo.hex.forEach((h, i) => P._fundo.u[i].setRGB(...daTela(h, con, sat)).multiplyScalar(P._fundo.forca)); }
  const ex = P._filme.exposicao;
  if (ex !== 'auto' && typeof ex !== 'string') { P.ganhoEm = tp => valor(ex, tp); return; }
  const mais = 2 ** Number(ex.replace('auto', '') || 0), [chave, teto, inc] = CLIMA[P._filme.clima], pts = [];
  // como o fotometro na mao: manda a luz que chega no assunto (preto continua preto); a imagem medida so corrige
  const E0 = P._ceu.luzCeu + P.luzes.reduce((a, l) => a + (l.peso ?? 1) * valor(l.forca, P.dur / 2, 0), 0), gi = Math.PI / Math.max(E0, .02) * inc;
  P._ganhoMedindo = gi; for (const k of [.02, .5, .98]) { const t = P.de + P.dur * k; await midiasEm(P, t - P.de); const m = luminancia(P, t); pts.push(.65 * Math.log(gi) + .35 * Math.log(prende(Math.min(chave / m.media, teto / Math.max(m.alto, 1e-4)), .02, 400))); }
  P.ganhoEm = tp => { const k = prende(tp / P.dur) * 2, i = Math.min(1, Math.floor(k)); return Math.exp(mistura(pts[i], pts[i + 1], passo(0, 1, k - i))) * mais; };
  P._ganhoMedindo = 0; P.exposicaoMedida = pts.map(Math.exp);
}

// ------------------------------------------------------------------ midia que precisa carregar antes do desenho (telas, pessoas)
const midiasEm = (P, tp) => Promise.all(P.midias.map(f => f(tp)));
async function preparar(t) {
  const usa = planos.filter(s => t >= s.de - Math.max(s.op.funde || 0, 0) && t <= s.ate + .001 || (s === planos.at(-1) && t >= s.ate) || planos.some(o => o.P?._portal?.para === s.id && t > o.ate - o.P._portal.dura && t < o.ate));
  for (const s of usa) await midiasEm(s.P, t - s.de);
}

// ------------------------------------------------------------------ ligacao com o motor (window.DUR, renderAt, NEX_ESPERA)
let pedido = 0, relogio = null, outraEspera = window.NEX_ESPERA;
Object.defineProperty(window, 'NEX_ESPERA', { configurable: true, get: () => espera, set: f => { outraEspera = f; } });   // midia.js do motor tambem usa este nome
let vez = Promise.resolve();
// um pedido por vez: em paralelo, a imagem de um pedido antigo podia chegar depois e trocar o quadro da pessoa ou da tela
function espera() {
  clearTimeout(relogio);
  const r = vez.then(async () => {
    await montado; if (erroGuardado) throw erroGuardado;
    if (outraEspera) await outraEspera();
    while (ultimoDesenho !== pedido) { const t = pedido; await preparar(t); desenhar(t); }
  });
  vez = r.catch(() => {}); return r;
}
export async function filme() {
  try {
    if (!planos.length) falha('nenhum plano: importe os arquivos de planos/ antes de chamar filme()');
    planos.sort((a, b) => a.de - b.de);
    await Promise.all([...document.fonts].map(f => f.load().catch(() => null)));
    const { prontos } = await import('./mundo.js');
    for (const [i, s] of planos.entries()) {
      const P = s.P = new Plano(s); P.semente = i * 7 + 3;
      const f = await s.monta(P); if (typeof f === 'function') P.fns.push(f);
      if (!P._cam) falha(`plano '${s.id}': faltou p.camera({...})`);
      await prontos(P); vestir(P.cena);
    }
    for (const s of planos) prepararCasa(s.P);
    for (const s of [...planos].reverse()) await expor(s.P);      // de tras para a frente: quem atravessa para outro plano ja o encontra medido
    const base = window.renderAt, fim = planos.at(-1).ate;
    if (!base && window.NEX?.cenas?.length) window.NEX.pronto();
    const nex = window.renderAt; window.DUR = Math.max(window.DUR || 0, fim);
    window.renderAt = t => { if (nex) nex(t); pedido = t; clearTimeout(relogio); relogio = setTimeout(() => espera().catch(() => {}), 0); };
    if (rascunho && !q.has('semavisos')) { avisos = await import('./avisos.js'); for (const s of planos) avisos.enquadrar(s.P); }
    window.CENA3D = { planos, placa, amostras: N, rascunho, desenhar, avisos: async () => (avisos ? avisos.frases() : []) }; if (avisos) for (const a of await avisos.frases()) console.warn('[cena3d] ' + a.texto);
    if (semPlaca) console.warn('[cena3d] sem placa de video: amostras reduzidas a ' + N);
    window.renderAt(0);
  } catch (e) { erroGuardado = e; window.renderAt ||= () => {}; window.DUR ||= 0; console.error(e.message); }
  liberar();
}
export { Plano, aplicarDesvio, midiasEm, posicionar, rgbDe };
