// Materia: textura completa por nome, solidos com imperfeicao, vidro, agua, tecido, pele, tela.
// Todo material do kit passa por vestir(): sombra de contato, transparencia por sorteio e grao de superficie.
import { THREE, RUIDO, V, cor, falha, mistura, nuvem3, passo, ruido3 } from './util.js';

export const comum = { uT: { value: 0 }, uSem: { value: 0 }, uLente: { value: new THREE.Vector4() }, uPortal: { value: null }, uTela: { value: new THREE.Vector2(1080, 1920) }, uGanhoB: { value: 1 } };

// remendos nos pedacos de shader do three.js r169 (antes de qualquer compilacao)
export function remendar() {
  const C = THREE.ShaderChunk, troca = (nome, de, para, ultimo = false) => { const i = ultimo ? C[nome].lastIndexOf(de) : C[nome].indexOf(de); if (i < 0) falha(`three.js diferente do esperado em ${nome}: use a versao fixada no package.json`); C[nome] = C[nome].slice(0, i) + para + C[nome].slice(i + de.length); };
  if (C.lights_fragment_begin.includes('domoD')) return;
  const RE = 'RE_Direct( directLight, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight );';
  const TR = `${RE}
  #ifdef TRANSLUCIDO
   {float nl=dot(geometryNormal,directLight.direction),tr=.8*pow(saturate(dot(geometryViewDir,-normalize(directLight.direction+geometryNormal*.3))),3.)+.42*(saturate((nl+.55)/1.55)-saturate(nl));reflectedLight.directDiffuse+=mix(directLight.color,luzCheia,.55)*tr*uTrans.rgb*mix(vec3(1.),material.diffuseColor,uTrans.a)*RECIPROCAL_PI;}
  #endif`;
  // a primeira luz direcional e o "domo": mede quanto do ceu o ponto enxerga e pesa a luz ambiente
  troca('lights_fragment_begin', RE, `
  #if UNROLLED_LOOP_INDEX == 0
   {vec3 dm=directionalLight.color;float vd=directLight.color.r/max(dm.r,1e-4),bx=.5-.5*inverseTransformDirection(geometryNormal,viewMatrix).y,ed=dm.g*vd*max(dot(geometryNormal,directLight.direction),0.);
    domoD=mix(1.,ed+bx*dm.b,dm.r);domoE=mix(1.,ed+bx,dm.r);}
  #else
   ${TR}
  #endif`, true);
  let i = C.lights_fragment_begin.indexOf(RE); while (i >= 0 && i < C.lights_fragment_begin.indexOf('NUM_DIR_LIGHTS')) { C.lights_fragment_begin = C.lights_fragment_begin.slice(0, i) + TR + C.lights_fragment_begin.slice(i + RE.length); i = C.lights_fragment_begin.indexOf(RE, i + TR.length); }
  troca('envmap_physical_pars_fragment', 'reflectVec = inverseTransformDirection( reflectVec, viewMatrix );', 'reflectVec = inverseTransformDirection( reflectVec, viewMatrix );\n#ifdef PERTO\nreflectVec=normalize(reflectVec+((-vViewPosition)*mat3(viewMatrix)+cameraPosition-uPerto.xyz)*uPerto.w);\n#endif');      // refletor perto da peca: cada ponto dela reflete uma parte dele
  for (const l of ['getPointLightInfo( pointLight, geometryPosition, directLight );', 'getSpotLightInfo( spotLight, geometryPosition, directLight );', 'getDirectionalLightInfo( directionalLight, directLight );']) troca('lights_fragment_begin', l, `${l}\n#ifdef LUZ_SO\ndirectLight.color*=${l.includes('Point') ? 'uSoP' : l.includes('Spot') ? 'uSoS' : 'uSoD'}[UNROLLED_LOOP_INDEX];\n#endif\nluzCheia=directLight.color;`);
  C.lights_fragment_begin = 'float domoD=1.,domoE=1.;vec3 luzCheia=vec3(0.);\n' + C.lights_fragment_begin;
  C.lights_fragment_maps += `
  #if defined( RE_IndirectDiffuse )
   irradiance*=domoD;iblIrradiance*=domoD;
  #endif
  #if defined( RE_IndirectSpecular )
   radiance*=domoE;clearcoatRadiance*=domoE;
  #endif`;
  // luz com tamanho: o brilho direto nunca e um ponto (o reflexo nitido vem do ceu e dos paineis)
  troca('lights_physical_pars_fragment', 'reflectedLight.directSpecular += irradiance * BRDF_GGX( directLight.direction, geometryViewDir, geometryNormal, material );', 'PhysicalMaterial mLuz=material;mLuz.roughness=max(material.roughness,.2);reflectedLight.directSpecular += irradiance * BRDF_GGX( directLight.direction, geometryViewDir, geometryNormal, mLuz );');
}

const TRI = `
uniform sampler2D tCor,tNor,tRug,tAO,tMet;uniform float uTam,uRel,uRug,uMolha,uTinge,uVaria,uTemMet,uMedia,uGira,uVira;uniform vec3 uTinta;
vec2 tU,tX,tY;vec3 tT,tB;
void escolhe(){
#ifdef POR_UV
 tU=vUk/uTam;tX=dFdx(tU);tY=dFdy(tU);vec3 a=dFdx(-vViewPosition),b=dFdy(-vViewPosition);vec3 n=normalize(vNormal),p1=cross(b,n),p2=cross(n,a);tT=p1*tX.x+p2*tY.x;tB=p1*tX.y+p2*tY.y;float d=max(dot(tT,tT),dot(tB,tB));d=d==0.?0.:inversesqrt(d);tT*=d;tB*=d;
#else
 vec3 q=vOb/uTam+vSo*vec3(17.3,9.1,23.7),w=pow(abs(normalize(vNo)),vec3(8.));w/=w.x+w.y+w.z;float a=azar(uSem);vec3 dx=dFdx(q),dy=dFdy(q);
 if(a<w.x){tU=q.zy;tX=dx.zy;tY=dy.zy;tT=vMN[2];tB=vMN[1];}else if(a<w.x+w.y){tU=q.xz*vec2(1.,-1.);tX=dx.xz*vec2(1.,-1.);tY=dy.xz*vec2(1.,-1.);tT=vMN[0];tB=-vMN[2];}else{tU=q.xy;tX=dx.xy;tY=dy.xy;tT=vMN[0];tB=vMN[1];}
#endif
 if(uVira>.5){tU=vec2(-tU.y,tU.x);tX=vec2(-tX.y,tX.x);tY=vec2(-tY.y,tY.x);vec3 o=tT;tT=-tB;tB=o;}
 if(uGira>.5&&azar(uSem*11.+.31)<smoothstep(.42,.58,rn(vec3(tU*.8,3.)))){mat2 r=mat2(.6,.8,-.8,.6);tU=r*tU*.87+.37;tX=r*tX*.87;tY=r*tY*.87;vec3 o=tT;tT=.6*o-.8*tB;tB=.8*o+.6*tB;}
}
vec4 le(sampler2D m){return textureGrad(m,tU,tX,tY);}`;
const MICRO = 'uniform float uEsc,uManchas,uGranulo,uOndula;';
// metal vivido: patina nas baixadas, risquinhos finos em varias direcoes, quina polida pelo uso; escovado = riscos num sentido so (o brilho estica atravessado)
const METALICO = `uniform float uGasto,uEscova,uPe;uniform vec3 uPatina;
 vec2 plano2(){vec3 a=abs(vNo),q=vOb/uEsc+vSo*3.;return a.x>a.y&&a.x>a.z?q.zy:a.y>a.z?q.xz:q.xy;}
 float riscos(vec2 q){float v=0.;for(int i=0;i<4;i++){float a=float(i)*1.17+.35,c=cos(a),s=sin(a);vec2 p=mat2(c,s,-s,c)*q+float(i)*7.3;float f=rn(vec3(p.x*(150.+float(i)*40.),p.y*(2.+float(i)*1.3),float(i)*3.));v=max(v,smoothstep(.86,.97,f)*smoothstep(.42,.66,rn(vec3(p*2.7,float(i)*9.+4.))));}return v;}`;
// poros: furos esfericos cortados pela superficie; o raio do olhar entra e encontra a parede do fundo (miolo de pao, esponja, pedra-pomes, queijo)
const PORO = `uniform vec3 uPoro;vec3 pN=vec3(0.);float pM=0.,pS=0.;
 void fura(vec3 q,vec3 rd,float esc){vec3 b=floor(q-.5),mc=vec3(0.);float md=1e9,mr=1.;for(int i=0;i<8;i++){vec3 c=b+vec3(float(i&1),float((i>>1)&1),float((i>>2)&1));float h=h31(c+3.7),r=(.13+.44*pow(fract(h*31.7),1.6))*uPoro.z;c+=.5+(vec3(h,fract(h*57.3),fract(h*113.7))-.5)*.62;vec3 e=q-c;float d=length(e+ (rn(q*5.)-.5)*.16*r)/max(r,1e-4);if(d<md){md=d;mc=e;mr=r;}}
  float m=1.-smoothstep(.9,1.,md);if(m<=pM)return;float k=dot(mc,rd),s=-k+sqrt(max(0.,k*k-dot(mc,mc)+mr*mr));pN=normalize(-(mc+rd*s));pS=clamp(s/mr*.5,0.,1.);pM=m;}`;
const CIMA = 'uniform vec4 uCima;uniform vec2 uAlt;';

const VAZIOS = {}; const vazio = (r, g, b) => (VAZIOS[[r, g, b]] ||= (() => { const t = new THREE.DataTexture(new Uint8Array([r, g, b, 255]), 1, 1); t.needsUpdate = true; return t; })());

export function vestirMaterial(m, malha) {
  if (!m || m.userData._vestido || m.isShaderMaterial) return; m.userData._vestido = true;
  if (m.transparent && m.blending !== THREE.AdditiveBlending && !m.isMeshBasicMaterial && !(m.transmission > 0)) { m.transparent = false; m.alphaHash = true; m.depthWrite = true; }
  if (m.shadowSide === null) m.shadowSide = THREE.DoubleSide;                // sombra encosta no pe do objeto
  const d = m.userData.k3 || {}, tri = d.tri, mic = d.micro, tr = d.translucido, extra = d.extra;
  if (mic && !mic.uEsc.value && d.metalico) mic.uEsc.value = Math.max(0, ...usos(m)) * .8;
  if (mic && !mic.uEsc.value) { malha?.geometry?.computeBoundingSphere(); mic.uEsc.value = (malha?.geometry?.boundingSphere?.radius || 1); }
  if (d.cima && malha?.geometry) { malha.geometry.computeBoundingBox(); const b = malha.geometry.boundingBox; d.cima.uAlt.value.set(b.min.y, Math.max(b.max.y - b.min.y, 1e-6)); }
  if (!(m.isMeshStandardMaterial || m.isMeshBasicMaterial)) return;
  const antes = m.userData._cru = m.onBeforeCompile;
  m.onBeforeCompile = (s, r) => {
    antes?.call(m, s, r); Object.assign(s.uniforms, comum, tri || {}, mic || {}, d.metalico || {}, d.mascara || {}, d.perto || {}, d.poro || {}, d.cima || {}, tr ? { uTrans: tr } : {}, extra?.uniforms || {});
    s.vertexShader = `\n#ifdef SOME\nattribute float aSome;varying float vSome;\n#endif\nvarying vec3 vOb,vNo;varying mat3 vMN;varying float vSo,vEs;varying vec2 vUk;\n` + s.vertexShader.replace('#include <begin_vertex>', `#include <begin_vertex>
      {mat3 mi=mat3(1.);vec3 es=vec3(length(modelMatrix[0].xyz),length(modelMatrix[1].xyz),length(modelMatrix[2].xyz));vSo=0.;
      #ifdef USE_INSTANCING
       mi=mat3(instanceMatrix);vec3 ei=vec3(length(mi[0]),length(mi[1]),length(mi[2]));es*=ei;mi[0]/=max(ei.x,1e-9);mi[1]/=max(ei.y,1e-9);mi[2]/=max(ei.z,1e-9);vSo=fract(float(gl_InstanceID)*.6180339+.1);
      #endif
      
      #ifdef SOME
       vSome=aSome;
      #endif
      vOb=position*es;vEs=(es.x+es.y+es.z)/3.;vNo=normal;vUk=uv;mat3 nm=normalMatrix*mi;vMN=mat3(normalize(nm[0]),normalize(nm[1]),normalize(nm[2]));}`);
    let f = s.fragmentShader; const poe = (onde, cod) => { f = f.replace(`#include <${onde}>`, `#include <${onde}>\n${cod}`); };
    f = `\n#ifdef SOME\nvarying float vSome;\n#endif\nvarying vec3 vOb,vNo;varying mat3 vMN;varying float vSo,vEs;varying vec2 vUk;uniform float uT,uSem;${tr ? 'uniform vec4 uTrans;' : ''}\n${RUIDO}\n${mic ? MICRO : ''}\n${d.metalico ? METALICO : ''}\n${d.mascara ? 'uniform float uSoD[8],uSoS[14],uSoP[8];' : ''}\n${d.perto ? 'uniform vec4 uPerto;' : ''}\n${d.poro ? PORO : ''}\n${d.cima ? CIMA : ''}\n` + f;
    if (tri) f = f.replace('#include <packing>', '#include <packing>\n' + TRI.replace(/vNormal/g, 'normalize(cross(dFdx(-vViewPosition),dFdy(-vViewPosition)))'));
    if (tri) poe('color_fragment', `escolhe();{vec3 c=le(tCor).rgb;float l=dot(c,vec3(.2126,.7152,.0722))/max(uMedia,.01);c=mix(c*uTinta,uTinta*l,uTinge);c*=1.+.35*uVaria*(fbm(vec3(tU*.37,7.))-.47);c*=mix(1.,.5,uMolha);diffuseColor.rgb*=c;}`);
    // poe() entra logo depois do include: quem e chamado antes fica por ultimo no shader
    if (d.poro) poe('color_fragment', '{vec3 rd=normalize(-vViewPosition)*vMN;fura(vOb/uPoro.x*.5+vSo*9.,rd,1.);if(pM<.5)fura(vOb/uPoro.x*1.2+vSo*9.+31.,rd,.4);if(pM<.5)fura(vOb/uPoro.x*2.9+vSo*9.+57.,rd,.2);diffuseColor.rgb*=mix(1.,mix(1.,.30,uPoro.y*(.35+.65*pS)),pM);}');
    if (d.cima) poe('color_fragment', 'diffuseColor.rgb=mix(diffuseColor.rgb,uCima.rgb*(.8+.45*mB),uCima.a*smoothstep(.12,.95,(vOb.y/vEs-uAlt.x)/uAlt.y*.8+(mA-.47)*.9+vNo.y*.28));');
    if (d.poro) poe('normal_fragment_maps', 'normal=normalize(mix(normal,vMN*pN,pM));');
    if (d.metalico) poe('color_fragment', '{vec2 q=plano2();mPat=smoothstep(.46,.74,mA*.62+mB*.40+.03)*uGasto;mRis=riscos(q)*min(1.,uGasto*1.6);float cu=length(fwidth(normalize(vNormal)))/max(length(fwidth(vOb/uEsc)),1e-6);mQui=smoothstep(5.,26.,cu)*uGasto;diffuseColor.rgb=mix(diffuseColor.rgb,uPatina,mPat*.62);diffuseColor.rgb=mix(diffuseColor.rgb,min(diffuseColor.rgb*1.18+.02,1.),max(mQui*.8,mRis*.25));}');
    if (mic) poe('color_fragment', `float mA=fbm(vOb/uEsc*1.7+vSo*31.),mB=fbm(vOb/uEsc*7.+vSo*17.+9.);diffuseColor.rgb*=1.+uManchas*((mA-.47)*1.1+(mB-.47)*.7);`);
    if (tri) poe('roughnessmap_fragment', 'roughnessFactor=clamp(le(tRug).g*uRug,.03,1.);roughnessFactor=mix(roughnessFactor,.14,uMolha);');
    if (mic) poe('roughnessmap_fragment', 'roughnessFactor=clamp(roughnessFactor*(1.+uManchas*2.2*((mB-.47)+(mA-.47)*.6)),.03,1.);');
    if (d.metalico) poe('roughnessmap_fragment', 'roughnessFactor=clamp(roughnessFactor+mPat*.26+mRis*.20-mQui*.10,.04,1.);');
    if (tri) poe('metalnessmap_fragment', 'if(uTemMet>.5)metalnessFactor=le(tMet).r;');
    if (tri) poe('normal_fragment_maps', '{vec2 n=le(tNor).xy*2.-1.;normal=normalize(normal+(tT*n.x+tB*n.y)*uRel*mix(1.,.45,uMolha));}');
    if (mic) poe('normal_fragment_maps', 'if(uOndula>0.){vec3 q=vOb/uEsc*1.3+vSo*7.;float e=.2,n0=rn(q);vec3 g=vec3(rn(q+vec3(e,0,0)),rn(q+vec3(0,e,0)),rn(q+vec3(0,0,e)))-n0;normal=normalize(normal-vMN*g/e*uOndula);}if(uGranulo>0.){vec3 q=vOb/uEsc*46.+vSo*13.;float e=.35,n0=rn(q)+.5*rn(q*2.7);vec3 g=vec3(rn(q+vec3(e,0,0))+.5*rn((q+vec3(e,0,0))*2.7),rn(q+vec3(0,e,0))+.5*rn((q+vec3(0,e,0))*2.7),rn(q+vec3(0,0,e))+.5*rn((q+vec3(0,0,e))*2.7))-n0;normal=normalize(normal-vMN*g*uGranulo);}');
    if (d.metalico) poe('normal_fragment_maps', '{vec2 q=plano2();if(uEscova>0.){vec3 a=abs(vNo),eixo=uPe>.5?(a.x>a.y&&a.x>a.z?vec3(0,0,1):vec3(1,0,0)):(a.y>a.x&&a.y>a.z?vec3(0,0,1):vec3(0,1,0));float x=uPe>.5?q.x:q.y,y=uPe>.5?q.y:q.x,l=rn(vec3(x*210.,y*1.6,1.))+.6*rn(vec3(x*520.,y*3.,5.))-.8;normal=normalize(normal+vMN*eixo*uEscova*(l*.10+(azar(uSem*23.+.17)-.5)*.42));}normal=normalize(normal+vMN*vec3(mRis,-mRis,mRis)*.05);}');
    if (tri) poe('aomap_fragment', '{float ao=le(tAO).r;reflectedLight.indirectDiffuse*=ao;reflectedLight.indirectSpecular*=ao;reflectedLight.directDiffuse*=mix(1.,ao,.35);}');
    f = f.replace('#include <alphahash_fragment>', '#ifdef USE_ALPHAHASH\nif(diffuseColor.a<azar(uSem*13.+.11)+.001)discard;diffuseColor.a=1.;\n#endif\n#ifdef SOME\nif(vSome>azar(uSem*17.+.37)+.001)discard;\n#endif');
    if (d.metalico) f = f.replace('void main() {', 'float mPat=0.,mRis=0.,mQui=0.;\nvoid main() {'); s.fragmentShader = f; if (extra?.f) s.fragmentShader = extra.f(s.fragmentShader); if (extra?.v) s.vertexShader = extra.v(s.vertexShader);
  };
  m.defines = { ...(m.defines || {}), ...(d.mascara ? { LUZ_SO: '' } : {}), ...(d.perto ? { PERTO: '' } : {}), ...(tr ? { TRANSLUCIDO: '' } : {}), ...(d.uv ? { POR_UV: '' } : {}) };
  m.customProgramCacheKey = () => [!!tri, !!mic, !!d.metalico, !!d.mascara, !!d.perto, !!tr, !!d.uv, !!d.poro, !!d.cima, extra?.nome || ''].join();
  m.needsUpdate = true;
}
// o mesmo latao na placa grande e no parafuso: o tamanho dos riscos segue a maior peca
const pecasDe = new WeakMap(), usos = m => (pecasDe.get(m.userData.k3) || []);
export function vestir(raiz) { raiz.traverse(o => { if (o.isMesh) for (const m of [o.material].flat()) if (m?.userData?.k3?.metalico) { o.geometry.computeBoundingSphere(); const k = m.userData.k3, l = pecasDe.get(k) || []; l.push(o.geometry.boundingSphere.radius); pecasDe.set(k, l); } }); raiz.traverse(o => { if (o.material) for (const m of [o.material].flat()) vestirMaterial(m, o); }); }

// copia que obedece a original (cor, brilho, molhado mudam juntos) e so troca o que enxerga: luzes proprias e reflexo proprio
export function derivar(m, { mascara, reflexo, perto, giro = 0 }) {
  const c = Object.create(m); Object.defineProperty(c, 'id', { value: new THREE.Material().id }); c.uuid = THREE.MathUtils.generateUUID(); c.version = 0; c.defines = { ...(m.defines || {}) };
  c.userData = { ...m.userData, _vestido: false, k3: { ...(m.userData.k3 || {}), ...(mascara ? { mascara } : {}), ...(perto ? { perto: { uPerto: { value: perto } } } : {}) } }; c.onBeforeCompile = m.userData._cru || m.onBeforeCompile; if (pecasDe.has(m.userData.k3)) pecasDe.set(c.userData.k3, pecasDe.get(m.userData.k3));
  if (reflexo) { c.envMap = reflexo; c.envMapRotation = new THREE.Euler(0, giro, 0); } return c;
}

// ------------------------------------------------------------------ texturas por nome
// a imagem tem direcao (veio, tabua, risco, tijolo)? mede para que lado as bordas dela apontam, em tres tamanhos de detalhe, e confere com o nome e as etiquetas
const LISTRAS = /wood|plank|parquet|veneer|timber|bark|brick|tile|fabric|denim|woven|weave|knit|corduroy|herringbone|corrugat|shutter|shingle|paver|slat|bamboo|hessian|wicker|straw|thatch|brushed|roof/i, SOLTO = /chip|mulch|gravel|ground|dirt|terrain|sand/i;
export function direcaoDe(im, info = {}) {
  const n = 256, c = document.createElement('canvas'); c.width = c.height = n; const g = c.getContext('2d', { willReadFrequently: true }); g.imageSmoothingQuality = 'high'; g.drawImage(im, 0, 0, n, n); const d = g.getImageData(0, 0, n, n).data; let s = 0, X = 0, Y = 0;
  for (const k of [1, 2, 4]) { const m = n / k, b = new Float32Array(m * m); for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) { const i = (y * n + x) * 4; b[Math.floor(y / k) * m + Math.floor(x / k)] += .2126 * d[i] + .7152 * d[i + 1] + .0722 * d[i + 2]; } let xx = 0, yy = 0, xy = 0; for (let y = 1; y < m - 1; y++) for (let x = 1; x < m - 1; x++) { const i = y * m + x, a = b[i + 1] - b[i - 1], e = b[i + m] - b[i - m]; xx += a * a; yy += e * e; xy += a * e; } const t = xx + yy + 1e-6; s += Math.hypot(xx - yy, 2 * xy) / t / 3; X += xx / t; Y += yy / t; }
  const nome = `${info.nome || ''} ${(info.etiquetas || []).join(' ')}`; return { forca: s, tem: s > .22 || (LISTRAS.test(nome) && !SOLTO.test(info.nome || '')), linhas: X > Y ? 'em pe' : 'deitado' };      // borda que varia para os lados = linha em pe
}
const media1 = im => { const c = document.createElement('canvas'); c.width = c.height = 8; const g = c.getContext('2d', { willReadFrequently: true }); g.drawImage(im, 0, 0, 8, 8); const d = g.getImageData(0, 0, 8, 8).data, s = [0, 0, 0]; for (let i = 0; i < 256; i++) if (i % 4 < 3) s[i % 4] += d[i] / 255 / 64; return s; };
// quanto do material e metal, 0 a 1 (le o mapa quando existe)
export function quantoMetal(m) { if (!m?.isMeshStandardMaterial) return 0; const k = m.userData.k3?.tri; if (k) return k.uTemMet.value > .5 ? m.userData.metal ?? 0 : m.metalness; if (m.metalnessMap?.image) return (m.userData._metal ??= media1(m.metalnessMap.image)[2]) * m.metalness; return m.metalness; }
const guardadas = {}, imagens = {};
export const buscar = async (url, oque) => { const r = await fetch(url).catch(() => null); if (!r || !r.ok) falha(oque); return r; };
export async function imagem(url, oque = `imagem nao encontrada: ${url}`) { return (imagens[url] ||= (async () => { const im = new Image(); im.src = url; try { await im.decode(); } catch { falha(oque); } return im; })()); }
export function textura(im, { srgb = false } = {}) { const t = new THREE.Texture(im); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 16; if (srgb) t.colorSpace = THREE.SRGBColorSpace; t.needsUpdate = true; return t; }
function leitor(im) {                                                 // altura 0..1 do mapa, para mexer a malha de verdade
  const n = 1024, c = document.createElement('canvas'); c.width = c.height = n; const g = c.getContext('2d', { willReadFrequently: true }); g.drawImage(im, 0, 0, n, n); const px = g.getImageData(0, 0, n, n).data, d = new Float32Array(n * n); let mi = 1, ma = 0;
  for (let i = 0; i < n * n; i++) { d[i] = px[i * 4] / 255; mi = Math.min(mi, d[i]); ma = Math.max(ma, d[i]); } const k = 1 / Math.max(.05, ma - mi); for (let i = 0; i < n * n; i++) d[i] = (d[i] - mi) * k;
  return (u, v) => { const x = (u - Math.floor(u)) * n - .5, y = (1 - (v - Math.floor(v))) * n - .5, x0 = Math.floor(x), y0 = Math.floor(y), fx = x - x0, fy = y - y0, a = (i, j) => d[((j + n) % n) * n + ((i + n) % n)]; return (a(x0, y0) * (1 - fx) + a(x0 + 1, y0) * fx) * (1 - fy) + (a(x0, y0 + 1) * (1 - fx) + a(x0 + 1, y0 + 1) * fx) * fy; };
}
async function conjuntoTex(nome) {
  return (guardadas[nome] ||= (async () => {
    const base = `materiais/textura/${nome}/`, info = await (await buscar(base + 'info.json', `textura '${nome}' nao baixada: rode  node cena3d.mjs baixar`)).json(), T = {};
    await Promise.all(Object.entries(info.mapas).map(async ([k, f]) => { const im = await imagem(base + f); T[k] = textura(im, { srgb: k === 'cor' }); if (k === 'alt') T.le = leitor(im); if (k === 'met') T.metal = media1(im)[0]; if (k === 'cor') T.dir = direcaoDe(im, info); if (k === 'cor') { const c = document.createElement('canvas'); c.width = c.height = 32; const g = c.getContext('2d'); g.drawImage(im, 0, 0, 32, 32); const d = g.getImageData(0, 0, 32, 32).data; let s = 0; for (let i = 0; i < d.length; i += 4) s += .2126 * (d[i] / 255) ** 2.2 + .7152 * (d[i + 1] / 255) ** 2.2 + .0722 * (d[i + 2] / 255) ** 2.2; T.media = s / 1024; } }));
    return { ...T, info };
  })());
}

const fisico = o => new THREE.MeshPhysicalMaterial({ specularIntensity: .6, ...o });
// textura de verdade. tamanho = quanto do mundo uma volta da imagem cobre (padrao: o tamanho real dela em metros)
// veio: 'em pe' ou 'deitado' (madeira, tabua, metal riscado). textura com direcao nunca e girada; a sem direcao e girada por manchas, para nao repetir
export async function materia(nome, { tamanho, cor: c = '#ffffff', tinge = 0, relevo = 1, rugoso = 1, molhado = 0, varia = .6, veio, uv = false, verniz = 0, translucido = 0, ...resto } = {}) {
  const T = await conjuntoTex(nome), quer = veio && semAcento(veio); if (veio && !['em pe', 'deitado'].includes(quer)) falha("materia({veio}): 'em pe' ou 'deitado'"); const gira = varia > 0 && !T.dir?.tem, vira = !!quer && quer !== T.dir?.linhas, tam = tamanho ?? T.info.tamanho ?? 1, m = fisico({ roughness: 1, clearcoat: verniz, clearcoatRoughness: .18, ...resto });
  m.userData.k3 = { uv, tri: { tCor: { value: T.cor }, tNor: { value: T.nor || vazio(128, 128, 255) }, tRug: { value: T.rug || vazio(180, 180, 180) }, tAO: { value: T.ao || vazio(255, 255, 255) }, tMet: { value: T.met || vazio(0, 0, 0) }, uTemMet: { value: T.met ? 1 : 0 }, uTam: { value: tam }, uRel: { value: relevo }, uRug: { value: rugoso }, uMolha: { value: molhado }, uTinge: { value: tinge }, uVaria: { value: varia }, uGira: { value: gira ? 1 : 0 }, uVira: { value: vira ? 1 : 0 }, uMedia: { value: T.media || .3 }, uTinta: { value: cor(c) } }, ...(translucido ? { translucido: { value: new THREE.Vector4(translucido, translucido, translucido, 1) } } : {}) };
  m.userData.direcao = T.dir; m.userData.metal = T.metal;
  const giro = (u, v) => [(.6 * u - .8 * v) * .87 + .37, (.8 * u + .6 * v) * .87 + .37];
  const h1 = (u, v) => { if (vira) [u, v] = [-v, u]; const h = T.le(u, v); if (!gira) return h; const w = passo(.42, .58, ruido3(u * .8, v * .8, 3)); if (w <= 0) return h; const [a, b] = giro(u, v); return mistura(h, T.le(a, b), w); };
  m.userData.altura = !T.le ? null : (x, y, z, nx, ny, nz) => { const a = Math.abs(nx) ** 8, b = Math.abs(ny) ** 8, c2 = Math.abs(nz) ** 8, s = a + b + c2 || 1; x /= tam; y /= tam; z /= tam; return ((a > .01 * s ? a * h1(z, y) : 0) + (b > .01 * s ? b * h1(x, -z) : 0) + (c2 > .01 * s ? c2 * h1(x, y) : 0)) / s; };
  const tin = m.userData.k3.tri.uTinta.value; m.tinta = c => { tin.copy(cor(c)); };      // muda a cor no tempo: p.cadaQuadro(t => mat.tinta('#...'))
  m.molhado = v => { m.userData.k3.tri.uMolha.value = v; }; return m;
}
const solido = (c, o, { manchas = .12, granulo = .03, ondula = .02, escala = 0, translucido = 0, brilhoInterno, poros, cima } = {}) => { const m = fisico({ color: cor(c), ...o }); m.userData.k3 = { micro: { uEsc: { value: escala }, uManchas: { value: manchas }, uGranulo: { value: granulo }, uOndula: { value: ondula } }, ...(translucido ? { translucido: { value: brilhoInterno ? new THREE.Vector4(...cor(brilhoInterno).clone().multiplyScalar(translucido).toArray(), 0) : new THREE.Vector4(translucido, translucido, translucido, 1) } } : {}), ...(poros ? { poro: { uPoro: { value: V(poros.tam || poros, poros.funda ?? .8, 1) } } } : {}), ...(cima ? { cima: { uCima: { value: new THREE.Vector4(...cor(cima).toArray(), 1) }, uAlt: { value: new THREE.Vector2(0, 1) } } } : {}) };
  m.poros = v => { m.userData.k3.poro.uPoro.value.z = v; }; m.cima = v => { m.userData.k3.cima.uCima.value.w = v; }; return m; };
const exige = (c, f) => c ?? falha(`${f}: escolha a cor`);
export const fosco = (c, o = {}) => solido(exige(c, 'fosco(cor)'), { roughness: o.rugoso ?? .78 }, o);
export const esmalte = (c, o = {}) => solido(exige(c, 'esmalte(cor)'), { roughness: o.rugoso ?? .42, clearcoat: .9, clearcoatRoughness: .08 }, { manchas: .06, granulo: .012, ondula: .04, ...o });
export const plastico = (c, o = {}) => solido(exige(c, 'plastico(cor)'), { roughness: o.rugoso ?? .38, specularIntensity: 1 }, { manchas: .10, granulo: .02, ...o });
const semAcento = s => String(s).normalize('NFD').replace(/\p{M}/gu, '').toLowerCase().trim();
// refletancia medida de cada metal [cor], cor da patina, aspereza de fabrica
const METAIS = { latao: [[.88, .53, .13], [.30, .15, .035], .24], cobre: [[.93, .50, .33], [.24, .085, .04], .26], ouro: [[1, .69, .25], [.62, .34, .10], .17], aco: [[.58, .585, .60], [.25, .24, .235], .28], prata: [[.94, .92, .87], [.34, .30, .25], .2], bronze: [[.64, .40, .20], [.17, .10, .05], .34], ferro: [[.36, .35, .34], [.13, .10, .08], .5], cromo: [[.62, .63, .65], [.4, .4, .4], .06] };
// metal('latao') pronto, com desgaste discreto; metal('#cor') liso. gasto 0..1; escovado 0..1 no sentido do veio ('em pe' ou 'deitado')
export function metal(c, o = {}) {
  const M = typeof c === 'string' && !c.startsWith('#') ? METAIS[semAcento(c)] : null; if (typeof c === 'string' && /^[a-zà-ú]/i.test(c) && !M) falha(`metal('${c}'): use uma cor '#...' ou ${Object.keys(METAIS).join(', ')}`);
  const m = solido(M ? M[0] : exige(c, 'metal(cor)'), { metalness: 1, roughness: o.rugoso ?? (M ? M[2] : .28) }, { manchas: M ? .10 : .16, granulo: M ? 0 : .008, ondula: M ? .10 : .2, ...o }), gasto = o.gasto ?? (M ? .35 : 0);
  if (gasto > 0 || o.escovado) m.userData.k3.metalico = { uGasto: { value: gasto }, uEscova: { value: o.escovado ?? 0 }, uPe: { value: o.veio && semAcento(o.veio) === 'em pe' ? 1 : 0 }, uPatina: { value: M ? cor(M[1]) : cor(c).multiplyScalar(.35) } }; return m;
}
export const papel = (c, o = {}) => solido(exige(c, 'papel(cor)'), { roughness: .92, specularIntensity: .25, side: THREE.DoubleSide }, { manchas: .05, granulo: .10, translucido: .25, ...o });
export const tecido = (c, o = {}) => solido(exige(c, 'tecido(cor)'), { roughness: 1, specularIntensity: .1, sheen: 1, sheenRoughness: .45, sheenColor: cor(c).lerp(new THREE.Color(1, 1, 1), .45), side: THREE.DoubleSide }, { manchas: .14, granulo: .28, ...o });
export const organico = (c, o = {}) => solido(exige(c, 'organico(cor)'), { roughness: o.rugoso ?? .55, sheen: .25, sheenRoughness: .5, sheenColor: cor(c) }, { manchas: .22, granulo: .07, translucido: .55, ...o });
export const luminoso = (c, forca = 4) => new THREE.MeshBasicMaterial({ color: cor(exige(c, 'luminoso(cor)')).multiplyScalar(forca) });

// bola, gota, lente: o raio entra, atravessa e sai dobrado (a paisagem aparece de cabeca para baixo); fora do quadro ele encontra o ceu
const REDONDO = { nome: 'redondo', f: f => f.replace('#include <transmission_pars_fragment>', THREE.ShaderChunk.transmission_pars_fragment.replace('vec4 transmittedLight;', `vec4 transmittedLight;
  {vec3 cc=vec3(0.);float R=thickness*.5*vEs,cam=0.;for(int i=0;i<3;i++){float io=ior+(float(i)-1.)*(ior-1.)*.018*dispersion;vec3 a=refract(-v,n,1./io);float s=2.*R*max(-dot(a,n),0.);cam=s;vec3 p2=position+a*s,n2=normalize(p2-position+n*R),b=refract(a,-n2,io);if(dot(b,b)<.01)b=reflect(a,-n2);
    vec4 h=projMatrix*viewMatrix*vec4(p2+b*R*9.,1.);vec2 q=h.xy/h.w*.5+.5;vec2 m=min(q,1.-q);float dentro=h.w>0.?smoothstep(-.02,.06,min(m.x,m.y)):0.;vec3 k=vec3(0.);if(dentro>0.)k=getTransmissionSample(clamp(q,.002,.998),roughness,io).rgb*dentro;
    #ifdef ENVMAP_TYPE_CUBE_UV
     if(dentro<1.)k+=textureCubeUV(envMap,envMapRotation*b,roughness).rgb*envMapIntensity*(1.-dentro);
    #endif
    cc[i]=k[i];}
   vec3 F0=EnvironmentBRDF(n,v,specularColor,specularF90,roughness);return vec4((1.-F0)*cc*diffuseColor*volumeAttenuation(cam,attenuationColor,attenuationDistance*vEs),1.);}`)) };

// vidro: grosso refrata o que esta atras (garrafa, lente, gelo); fino so reflete nas bordas (copo, janela, tampa) e deixa ver o liquido
export function vidro({ cor: c = '#ffffff', fino = false, espessura = .1, rugoso = .02, indice = 1.5, redondo = false } = {}) {
  if (!fino) return comRedondo(redondo, fisico({ color: cor(c), roughness: rugoso, transmission: 1, thickness: espessura, ior: indice, attenuationColor: cor(c), attenuationDistance: espessura * 3, specularIntensity: 1, dispersion: redondo ? 1 : .25 }));
  const m = fisico({ color: cor(c).multiplyScalar(.12), roughness: rugoso, specularIntensity: 1, side: THREE.DoubleSide, alphaHash: true, clearcoat: 1, clearcoatRoughness: rugoso, depthWrite: true });
  m.userData.k3 = { sombra: .16, extra: { nome: 'fino', f: f => f.replace('#include <opaque_fragment>', `{float c=abs(dot(normalize(normal),normalize(vViewPosition))),b=pow(1.-c,3.);float br=max(outgoingLight.r,max(outgoingLight.g,outgoingLight.b));if(clamp(.03+.85*b+smoothstep(.5,2.5,br),0.,1.)<azar(uSem*13.+.11))discard;outgoingLight*=1.6;}\n#include <opaque_fragment>`) } };
  m.alphaHash = false; return m;
}
// gelo, cristal, plastico translucido: aparece DENTRO de agua e atras de vidro (peca refratante nao enxerga outra refratante). tam = tamanho da peca
export function gelo({ cor: c = '#eaf6ff', turvo = .3, tam = .03, rugoso = .1 } = {}) {
  const m = fisico({ color: cor(c), roughness: rugoso, specularIntensity: 1, clearcoat: 1, clearcoatRoughness: .04, side: THREE.DoubleSide });
  m.userData.k3 = { sombra: .35, extra: { nome: 'gelo', uniforms: { uGelo: { value: new THREE.Vector2(tam, turvo) } }, f: f => 'uniform vec2 uGelo;\n' + f.replace('#include <opaque_fragment>', `{vec3 rd=normalize(-vViewPosition)*vMN;float nu=0.;for(int i=1;i<5;i++)nu+=smoothstep(.50,.74,fbm(vOb/uGelo.x*3.4+rd*float(i)*.55+vSo*9.))*.30;float c=abs(dot(normalize(normal),normalize(vViewPosition))),br=max(outgoingLight.r,max(outgoingLight.g,outgoingLight.b));if(clamp(.05+.6*pow(1.-c,2.)+uGelo.y*nu+smoothstep(.6,2.5,br)*.6,0.,1.)<azar(uSem*13.+.11))discard;outgoingLight*=1.15;}\n#include <opaque_fragment>`) } };
  return m;
}
const comRedondo = (r, m) => { m.userData.k3 = { sombra: .4, ...(r ? { extra: REDONDO } : {}) }; return m; };
// agua, suco, azeite: refrata e ganha cor com a profundidade (funda = distancia em que a cor fecha)
export const agua = ({ cor: c = '#dff1f5', funda = 1, rugoso = .01, indice = 1.33, turva = 0, redondo = false } = {}) => { const m = fisico({ color: '#ffffff', roughness: rugoso, transmission: 1 - turva, thickness: funda * .5, ior: indice, attenuationColor: cor(c), attenuationDistance: funda, specularIntensity: 1 }); if (turva) m.color = cor(c); if (redondo) { m.thickness = funda; m.dispersion = 1; } return comRedondo(redondo, m); };

// superficie que mostra outro plano ainda antes do corte: a camera avanca ate ela encher o quadro e o corte some
export function portal() {
  return new THREE.ShaderMaterial({ uniforms: comum, vertexShader: 'void main(){vec4 q=vec4(position,1.);\n#ifdef USE_INSTANCING\nq=instanceMatrix*q;\n#endif\ngl_Position=projectionMatrix*modelViewMatrix*q;}', fragmentShader: 'uniform sampler2D uPortal;uniform vec2 uTela;uniform float uGanhoB;void main(){gl_FragColor=vec4(min(texture2D(uPortal,gl_FragCoord.xy/uTela).rgb,vec3(60.))*uGanhoB,1.);}' });
}
export { nuvem3 };
