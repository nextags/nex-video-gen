// Modelos prontos (.glb/.gltf) por nome, normalizados: base em y=0, centrados, com a altura pedida.
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { THREE, V, falha, nasce } from './util.js';
import { buscar } from './material.js';
const lidos = {};
export async function modelo(nome, { altura, maior, giro = 0, material, centro = false, parte } = {}) {   // parte: pedaco do nome da malha, quando o arquivo traz varias pecas
  const pr = (lidos[nome] ||= (async () => { let url = nome; if (!/\.(glb|gltf)$/i.test(nome)) { const base = `materiais/modelo/${nome}/`; url = base + (await (await buscar(base + 'info.json', `modelo '${nome}' nao baixado: rode  node cena3d.mjs baixar`)).json()).arquivo; } if (new URL(url, location.href).origin !== location.origin) falha(`modelo '${nome}' e de fora do projeto. Baixe o arquivo para a pasta do projeto e use o caminho dele`); const g = await new GLTFLoader().loadAsync(url).catch(e => falha(`modelo '${nome}' nao abriu: ${e.message || 'arquivo ausente ou compactado (Draco/meshopt: exporte sem compressao)'}`)); return g.scene; })());
  const o = (await pr).clone(true); if (parte) { const nomes = [], fora = []; o.traverse(m => { if (m.isMesh) { nomes.push(m.name); if (!m.name.includes(parte)) fora.push(m); } }); if (fora.length === nomes.length) falha(`modelo '${nome}': nao ha parte '${parte}'. Existem: ${nomes.join(', ')}`); fora.forEach(m => m.removeFromParent()); }
  const g = new THREE.Group(), b = new THREE.Box3().setFromObject(o), s = b.getSize(V()), c = b.getCenter(V()), k = altura ? altura / s.y : maior ? maior / Math.max(s.x, s.y, s.z) : 1;
  o.position.sub(V(c.x, centro ? c.y : b.min.y, c.z)); const d = new THREE.Group(); d.add(o); d.scale.setScalar(k); d.rotation.y = THREE.MathUtils.degToRad(giro); g.add(d);
  g.traverse(m => { if (!m.isMesh) return; m.castShadow = m.receiveShadow = true; if (material) m.material = material; for (const x of [m.material].flat()) for (const n of ['map', 'normalMap', 'roughnessMap']) if (x[n]) x[n].anisotropy = 16; }); g.tamanho = s.multiplyScalar(k); return nasce(g, `modelo '${nome}'`);
}
