// Gente sem manequim: so a sombra na parede ou o vulto atras do vidro fosco. O corpo e desenhado por formula (ossos com carne, que se fundem),
// respira, troca o peso de perna e anda sem escorregar. Quem esta perto do vidro sai nitido; quem esta longe, borrado.
import { THREE, RUIDO, V, cor, falha, mistura, nasce, onda, passo, ponto, prende, valor } from './util.js';
import { Plano } from './nucleo.js';

const MAX = 48, POSES = ['parado', 'batendo', 'mao', 'telefone', 'andando'], CABELO = ['curto', 'longo', 'coque', 'bone'];
// cada osso: [ax, ay, bx, by, raio em a, raio em b, camada (0 corpo, .5 antebraco perto do vidro, 1 mao no vidro), tom (0 roupa, 1 pele, 2 cabelo)]. metros, pe em y = 0, pessoa de 1,75
function ossos(pose, t, { cabelo, toques, anda }) {
  const o = [], b = (ax, ay, bx, by, ra, rb = ra, c = 0, tom = 0) => o.push([ax, ay, bx, by, ra, rb, c, tom]), res = Math.sin(t * 1.5) * .004, bal = onda(t * .55, 2) * .012;
  if (pose === 'andando') {                                          // de perfil, olhando para +x
    const f = t * anda / 1.36 * 6.2832, y = .012 * Math.cos(2 * f), q = [0, .915 + y], om = [.020, 1.395 + y];
    b(-.012, .93 + y, .002, 1.10 + y, .112, .100); b(.002, 1.10 + y, .022, 1.29 + y, .102, .118); b(-.004, 1.33 + y, .010, 1.40 + y, .092, .066); b(-.030, .90 + y, -.016, .97 + y, .100, .096);      // tronco, costas, quadril
    for (const s of [0, Math.PI]) {
      const a = f + s, cx = .38 * Math.sin(a) + .05, jo = .10 + .64 * Math.max(0, Math.cos(a + .10)) ** 1.6, j = [q[0] + Math.sin(cx) * .43, q[1] - Math.cos(cx) * .43], c2 = cx - jo, to = [j[0] + Math.sin(c2) * .42, j[1] - Math.cos(c2) * .42], pe = c2 * .75 + .10 * Math.max(0, Math.sin(a));
      b(q[0] - .006, q[1] - .02, ...j, .098, .071); b(...j, ...to, .069, .051); b(to[0] - .036, to[1] - .030, to[0] + Math.cos(pe) * .160, to[1] - .044 + Math.sin(pe) * .160, .038, .026);
      const br = -.40 * Math.sin(a) - .10, co = [om[0] + Math.sin(br) * .29, om[1] - Math.cos(br) * .29], b2 = br + .20 + .30 * Math.max(0, -Math.sin(a)), pu = [co[0] + Math.sin(b2) * .245, co[1] - Math.cos(b2) * .245];
      b(...om, ...co, .060, .050); b(...co, ...pu, .048, .036); b(...pu, pu[0] + Math.sin(b2 + .12) * .070, pu[1] - Math.cos(b2 + .12) * .070, .037, .034, 0, 1); b(pu[0] + Math.sin(b2 + .12) * .070, pu[1] - Math.cos(b2 + .12) * .070, pu[0] + Math.sin(b2 - .10) * .112, pu[1] - Math.cos(b2 - .10) * .112, .030, .021, 0, 1);
    }
    b(.018, 1.42 + y, .042, 1.53 + y, .058, .053, 0, 1); b(.062, 1.560 + y, .046, 1.650 + y, .057, .082, 0, 1); b(.020, 1.640 + y, .012, 1.668 + y, .088, .092, 0, 2); b(.052, 1.700 + y, .074, 1.692 + y, .055, .045, 0, 2);      // pescoco, rosto, cabelo, franja
    b(.118, 1.622 + y, .139, 1.596 + y, .013, .012, 0, 1); b(.096, 1.520 + y, .104, 1.528 + y, .024, .020, 0, 1); b(.112, 1.566 + y, .118, 1.562 + y, .014, .013, 0, 1);                                                                 // nariz, queixo, boca
    if (cabelo === 'longo') { b(-.030, 1.64 + y, -.070, 1.46 + y, .078, .058, 0, 2); b(-.060, 1.50 + y, -.095 - .02 * Math.sin(f), 1.34 + y, .060, .028, 0, 2); }
    if (cabelo === 'coque') { b(-.094, 1.690 + y, -.098, 1.694 + y, .052, .052, 0, 2); }
    if (cabelo === 'bone') { b(-.01, 1.690 + y, .06, 1.694 + y, .078, .066, 0, 2); b(.10, 1.672 + y, .205, 1.652 + y, .012, .007, 0, 2); }
    return o;
  }
  // de frente: peso numa perna, ombro mais baixo do mesmo lado do quadril alto, cabeca um pouco inclinada
  const h = .020 + bal, y = res, inc = .03 + bal * .8, cx = h * .4 + inc * .15;
  b(h * .6, 1.34 + y, h, 1.12, .112, .098); b(h, 1.12, h * 1.4, .90, .098, .104);                                                                                                                          // miolo do tronco, para a luz nao vazar no meio
  for (const s of [-1, 1]) { b(s * .090 + h * .6, 1.325 + y, s * .070 + h, 1.12, .092, .084); b(s * .070 + h, 1.12, s * .078 + h * 1.4, .92, .084, .098); b(s * .078 + h * 1.4, .92, s * .080 + h * 1.4, .84, .098, .099); }
  b(cx - .03, 1.442 + y, -.148 + h * .5, 1.386 + y, .048, .060); b(cx + .03, 1.442 + y, .150 + h * .5, 1.378 + y, .048, .060);
  b(-.070 + h * 1.4, .84, -.066, .49, .096, .074); b(-.066, .49, -.062, .11, .073, .059); b(-.062, .050, -.084, .038, .048, .040); b(.078 + h * 1.4, .84, .108, .50, .096, .073); b(.108, .50, .136, .11, .071, .057); b(.136, .050, .176, .038, .046, .037);
  const om = [[-.172 + h * .5, 1.372 + y], [.174 + h * .5, 1.364 + y]], braco = (i, co, pu, c = 0) => { b(...om[i], ...co, .062, .052); b(...co, ...pu, .050, .037, c); };
  const solto = (i, s) => { const co = [s * .222 + h * .5, 1.105 + y * .5], pu = [s * .214 + bal * .8, .875]; braco(i, co, pu); b(...pu, pu[0] - s * .008, pu[1] - .092, .038, .029, 0, 1); b(pu[0] - s * .016, pu[1] - .05, pu[0] - s * .036, pu[1] - .098, .015, .012, 0, 1); };
  solto(0, -1);
  if (pose === 'batendo') {
    let g = 0; for (const x of toques) g = Math.max(g, 1 - passo(0, .07, Math.abs(t - x))); const m = [.205 - .006 * g, 1.470 + .010 * g], c = .5 + .5 * passo(.02, .5, g);
    braco(1, [.300, 1.165], [m[0] + .018, m[1] - .066], .5); b(m[0] - .018, m[1] - .012, m[0] + .020, m[1] - .008, .036, .036, c, 1); [-.030, -.010, .011, .031].forEach((dx, k) => b(m[0] + dx, m[1] + .010, m[0] + dx, m[1] + .026 - k * .002, .0125, .0125, c, 1)); b(m[0] - .040, m[1] - .020, m[0] - .012, m[1] - .004, .013, .012, c, 1);
  } else if (pose === 'mao') {
    const m = [.292 + bal * .2, 1.470]; braco(1, [.322, 1.150], [m[0] + .006, m[1] - .082], .5); b(m[0] + .004, m[1] - .076, m[0], m[1] - .035, .029, .033, .5, 1); b(m[0], m[1] - .036, m[0], m[1] + .004, .035, .039, 1, 1);
    [[-.030, .098, .0100], [-.010, .112, .0106], [.011, .108, .0104], [.031, .088, .0092]].forEach(([dx, L, r]) => b(m[0] + dx * .92, m[1] + .025, m[0] + dx * 1.45, m[1] + L, r * 1.12, r, 1, 1)); b(m[0] - .026, m[1] - .032, m[0] - .078, m[1] + .026, .0150, .0104, 1, 1);
  } else if (pose === 'telefone') {
    const m = [cx + .104, 1.560 + y]; braco(1, [.300, 1.175 + y], [m[0] + .026, m[1] - .066]); b(m[0] + .012, m[1] - .038, m[0] + .004, m[1] + .030, .036, .028, 0, 1); b(m[0] - .012, m[1] - .060, m[0] - .004, m[1] + .070, .011, .011, 0, 2);
  } else solto(1, 1);
  const g = (dx, dy) => [cx + dx + dy * inc, 1.50 + y + dy - dx * inc]; b(cx, 1.43 + y, ...g(0, .03), .057, .053, 0, 1); b(...g(0, .046), ...g(0, .148), .056, .080, 0, 1); b(...g(-.010, .165), ...g(.012, .170), .085, .084, 0, 2); for (const s of [-1, 1]) b(...g(s * .080, .100), ...g(s * .083, .122), .012, .013, 0, 1);       // pescoco, rosto, cabelo, orelhas
  if (cabelo === 'longo') for (const s of [-1, 1]) { b(...g(s * .056, .150), ...g(s * .078, .02), .052, .050, 0, 2); b(...g(s * .078, .03), ...g(s * .084, -.125), .050, .030, 0, 2); }
  if (cabelo === 'coque') b(...g(.004, .262), ...g(.010, .266), .043, .042, 0, 2); if (cabelo === 'bone') { b(...g(-.030, .188), ...g(.030, .190), .068, .066, 0, 2); b(...g(-.066, .142), ...g(.066, .142), .014, .014, 0, 2); }
  return o;
}
const FIGURA = `uniform vec4 uOa[${MAX}],uOb[${MAX}];uniform int uON;
 float h21(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
 float vn(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h21(i),h21(i+vec2(1,0)),f.x),mix(h21(i+vec2(0,1)),h21(i+vec2(1,1)),f.x),f.y);}
 // desfoque de verdade: cada amostra olha um ponto sorteado em volta (o), e o osso perto do vidro sorteia menos. volta distancia, pele, cabelo, encostado
 vec4 figura(vec2 p,vec2 o){float d=9.;vec3 tom=vec3(0);vec2 g=(vec2(vn(p*9.),vn(p*9.+40.))-.5)*.010+(vec2(vn(p*27.),vn(p*27.+9.))-.5)*.004;
  for(int i=0;i<${MAX};i++){if(i>=uON)break;vec4 a=uOa[i],b=uOb[i];vec2 v=a.zw-a.xy,u=p-a.xy;float vv=max(dot(v,v),1e-8),n=b.z<.1?0.:b.z>.9?.985:mix(.25,.90,clamp(dot(u,v)/vv,0.,1.));
   u+=o*(1.-n)+g*step(b.z,.1)*step(b.w,.5);float h=clamp(dot(u,v)/vv,0.,1.),e=length(u-v*h)-mix(b.x,b.y,h),k=b.z>.9?.008:.020,w=clamp(.5+.5*(d-e)/k,0.,1.);d=mix(d,e,w)-k*w*(1.-w);
   tom=mix(tom,vec3(b.w>.5&&b.w<1.5,b.w>1.5,b.z>.9),b.z>.9?step(e,.004):w);}
  return vec4(d,tom);}
`;
const guardaOssos = () => ({ uOa: { value: Array.from({ length: MAX }, () => new THREE.Vector4()) }, uOb: { value: Array.from({ length: MAX }, () => new THREE.Vector4()) }, uON: { value: 0 } });
const escreve = (u, l) => { l.forEach((x, i) => { u.uOa.value[i].set(x[0], x[1], x[2], x[3]); u.uOb.value[i].set(x[4], x[5], x[6], x[7]); }); u.uON.value = l.length; };

// p.vulto({em:[x,y,z], pose, dist})  sombra de alguem fora do quadro: em = pe da parede onde a sombra cai; dist = metros entre a pessoa e a parede. precisa de p.sol ou p.painel
// p.vulto({vidro:[larg,alt], luz:'#', pose})  devolve a folha de vidro fosco acesa por tras, com a pessoa do outro lado: ponha na cena com p.por
// pose: parado, batendo (toques:[segundos]), mao (palma no vidro), telefone, andando (anda: metros por segundo). cabelo: curto, longo, coque, bone. lado: -1 espelha
Plano.prototype.vulto = function ({ em = [0, 0, 0], pose = 'parado', cabelo = 'curto', altura = 1.72, dist = .7, lado = 1, anda = 1.1, toques = [.5, .75, 1.0], vidro, luz = '#dfe9f2', forca = 1.1, roupa = '#39434f', longe = .22, passa = 0, canelado = 0, entra } = {}) {
  if (!POSES.includes(pose) || !CABELO.includes(cabelo)) falha(`p.vulto: pose ${POSES.join(', ')}; cabelo ${CABELO.join(', ')}`); if (Math.max(...toques, 0) && toques.length > 12) falha('p.vulto: ate 12 toques');
  const u = guardaOssos(), k = altura / 1.75, op = { cabelo, toques, anda }, x0 = t => (pose === 'andando' ? lado * anda * (t - passa) : 0) + (entra ? valor(entra, t) : 0);
  if (vidro) {
    const [L, A] = vidro, un = { ...u, uFig: { value: new THREE.Vector4(0, 0, k, lado) }, uLuzV: { value: cor(luz).multiplyScalar(.55 * forca) }, uRoupa: { value: cor(roupa) }, uLonge: { value: new THREE.Vector3(longe, canelado, A) } };
    const m = new THREE.MeshPhysicalMaterial({ color: cor(luz).multiplyScalar(.16), roughness: .42, specularIntensity: .7, clearcoat: canelado ? .5 : 0, clearcoatRoughness: .2 }); m.userData.aceso = true;
    m.userData.k3 = { extra: { nome: 'vulto', uniforms: un, f: f => (FIGURA + 'uniform vec4 uFig;uniform vec3 uLuzV,uRoupa,uLonge;\n' + f).replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
      {vec2 q=vOb.xy;float gr=vn(q*900.)*.5+vn(q*2300.)*.5;if(uLonge.y>0.){float c=fract(q.x/uLonge.y)-.5;q.x+=c*uLonge.y*2.6;}q+=(vec2(vn(q*340.),vn(q*340.+70.))-.5)*.0014;
       vec2 p=(q-uFig.xy)/uFig.z;p.x*=uFig.w;float raio=(.006+uLonge.x*.115)*sqrt(-2.*log(1.-.985*azar(uSem*19.+.07))),an=6.2832*azar(uSem*29.+.53);vec4 g=figura(p,raio*vec2(cos(an),sin(an)));float c1=smoothstep(.006,-.006,g.x);
       vec2 lz=(vOb.xy-vec2(uFig.x*.4,uLonge.z*.66))/vec2(.75,.95);float fundo=(.62+.38*exp(-dot(lz,lz)))*(.93+.14*gr);
       vec3 pele=vec3(.50,.30,.21),tom=mix(mix(uRoupa,pele,g.y),vec3(.055,.042,.036),g.z)*.17;float some=mix(.95,.70,smoothstep(.1,1.2,uLonge.x));
       vec3 c=mix(vec3(fundo),tom,c1*some*(1.-g.w));c=mix(c,pele*vec3(.86,1.,1.05)*(.22+.05*gr+.14*smoothstep(-.010,-.030,g.x)),c1*g.w*.95);totalEmissiveRadiance+=c*uLuzV;}`) } };
    if (canelado) { const f0 = m.userData.k3.extra.f; m.userData.k3.extra.nome = 'vultoc'; m.userData.k3.extra.f = f => f0(f).replace('#include <normal_fragment_maps>', '#include <normal_fragment_maps>\n{float c=fract(vOb.x/uLonge.y)-.5;normal=normalize(normal+vMN[0]*c*.9);}'); }
    const g = new THREE.Mesh(new THREE.BoxGeometry(L, A, Math.min(.006, L * .02)).translate(0, A / 2, 0), m); g.receiveShadow = true; g.castShadow = true;
    this.cadaQuadro(t => { escreve(u, ossos(pose, t, op)); const e = valor(em, t) || [0, 0, 0]; un.uFig.value.set(e[0] + x0(t), e[1] || 0, k, lado); un.uLuzV.value.copy(cor(luz)).multiplyScalar(.55 * valor(forca, t)); }); return nasce(g, 'p.vulto');
  }
  // sombra: um cartao invisivel no caminho da luz, sempre de frente para ela; so a luz principal o enxerga
  const so = { value: 1 }, l = 1.5 * k, a = 2.05 * k, d = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking, side: THREE.DoubleSide });
  d.onBeforeCompile = s => { Object.assign(s.uniforms, u, { uSo: so }); s.vertexShader = 'varying vec2 vFg;uniform float uSo;\n' + s.vertexShader.replace('#include <clipping_planes_vertex>', '#include <clipping_planes_vertex>\nvFg=position.xy;if(uSo<.5)gl_Position=vec4(9.,9.,9.,1.);'); s.fragmentShader = 'varying vec2 vFg;\n' + FIGURA + s.fragmentShader.replace('void main() {', 'void main() {\nif(figura(vFg,vec2(0)).x>0.)discard;'); };
  const m = new THREE.Mesh(new THREE.PlaneGeometry(l / k, a / k).translate(0, a / k / 2 - .02, 0), new THREE.MeshBasicMaterial({ colorWrite: false, depthWrite: false, side: THREE.DoubleSide })); m.material.userData._vestido = true; m.customDepthMaterial = d; m.castShadow = true; m.frustumCulled = false; m.userData.foraDaCaixa = true; m.onBeforeShadow = (r, o, cam) => { so.value = cam === this.domo.shadow.camera ? 0 : 1; };
  this._vultos = Math.max(this._vultos || 0, dist * 1.3 + a); this.cena.add(m); const D = V();
  this.depois.push(t => { escreve(u, ossos(pose, t, op)); const s = this.luzes.find(x => x.ehSol) || this.luzes.find(x => x.direcao) || falha('p.vulto: precisa de p.sol ou p.painel para fazer sombra'); D.copy(s.direcao()); const e = ponto(valor(em, t), V()), hz = Math.hypot(D.x, D.z) || 1e-6, ang = Math.atan2(D.x, D.z); m.position.set(e.x + D.x / hz * dist + Math.cos(ang) * x0(t), e.y, e.z + D.z / hz * dist - Math.sin(ang) * x0(t)); m.rotation.set(0, ang, 0); m.scale.set(k * lado, k, k); m.updateMatrixWorld(true); });
  return m;
};
