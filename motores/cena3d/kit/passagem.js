// Passagens. As que ligam dois planos vao nas opcoes do plano que ENTRA: {casa: {com, de, para, dura}} e {funde: segundos}.
// p.atravessa(objeto, 'plano seguinte', dura): o objeto vira janela para o proximo plano; leve a camera ate ele encher o quadro no corte.
import { E, THREE, V, falha, ponto } from './util.js';
import { A, L, MEIO, Plano } from './nucleo.js';
import { portal } from './material.js';
Plano.prototype.atravessa = function (malha, para, dura = 1) {
  if (!malha?.isMesh || !para) falha("p.atravessa(malha, 'id do proximo plano', segundos)"); this._portal = { malha, para, dura }; const fora = malha.material, dentro = portal(); dentro.side = THREE.DoubleSide;
  this.cadaQuadro(tp => { malha.material = tp >= this.dur - dura ? dentro : malha.userData.material || fora; });
};
// recuo de escala: distancia cresce em razao constante (de centimetros a centenas de metros). devolve o `de:` da camera
export function recuo({ alvo = [0, 0, 0], direcao, de, ate, t = 0, dura, curva = E.vai, sobe = 0 } = {}) {
  if (!direcao || !(de > 0) || !(ate > 0) || !dura) falha('recuo({alvo, direcao:[x,y,z], de: distancia, ate: distancia, dura})'); const d = V(...direcao).normalize(), o = V();
  return tp => { const k = curva(Math.min(1, Math.max(0, (tp - t) / dura))), dist = Math.exp(Math.log(de) + (Math.log(ate) - Math.log(de)) * k); ponto(typeof alvo === 'function' ? alvo(tp) : alvo, o); const v = d.clone(); if (sobe) v.lerp(V(0, 1, .001), sobe * k).normalize(); return [o.x + v.x * dist, o.y + v.y * dist, o.z + v.z * dist]; };
}

// vista: poe a camera onde o assunto ocupa a fracao pedida do quadro (largura ou altura, o que encostar antes). Vale em pe e deitado.
// {t: 0, ...vista(objeto, [.3, .2, 1], .6, 50)}   direcao = de que lado a camera olha; sobe = desloca o assunto (+ poe mais para baixo no quadro)
export function vista(alvo, direcao = [0, .2, 1], ocupa = .65, lente = 50, { sobe = 0, lado = 0 } = {}) {
  const c = new THREE.Box3(); for (const o of [alvo].flat()) { o.updateWorldMatrix(true, true); c.union(new THREE.Box3().setFromObject(o, true)); } if (c.isEmpty()) falha('vista(objeto): objeto vazio');
  const m = c.getCenter(V()), d = V(...direcao).normalize(), x = V().crossVectors(Math.abs(d.y) > .98 ? V(0, 0, -1) : V(0, 1, 0), d).normalize(), y = V().crossVectors(d, x), ty = MEIO / lente, tx = ty * L / A, q = []; for (let i = 0; i < 8; i++) q.push(V(i & 1 ? c.max.x : c.min.x, i & 2 ? c.max.y : c.min.y, i & 4 ? c.max.z : c.min.z).sub(m));
  let k = 0; for (const v of q) k = Math.max(k, v.dot(d) + Math.max(Math.abs(v.dot(x)) / tx, Math.abs(v.dot(y)) / ty) / ocupa);
  const a = m.clone().addScaledVector(y, sobe * k * ty).addScaledVector(x, lado * k * tx); return { de: a.clone().addScaledVector(d, k).toArray(), olha: a.toArray(), lente };
}
