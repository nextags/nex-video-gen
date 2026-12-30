// Video dentro da cena, quadro exato por tempo. Os quadros (e a mascara da pessoa) sao preparados antes:
//   nex.py midia <projeto> video.mp4 [id]      |      nex.py recorte <projeto> video.mp4 [id]
(() => {
  const pendentes = [];
  window.CLIPES = window.CLIPES || [];
  window.NEX_ESPERA = async () => { await Promise.all(pendentes.splice(0)); };
  function quadroDe(m, t, o) {
    const f = Math.floor((t * (o.velocidade ?? 1) + (o.corte ?? 0)) * m.fps + 1e-4);
    return Math.max(0, Math.min(m.n - 1, f)) + 1;
  }
  function criar(raiz, id, o, pessoa) {
    const m = (window.MIDIA || {})[id];
    if (!m) throw new Error(`midia "${id}" nao preparada: rode  nex.py ${pessoa ? 'recorte' : 'midia'} <projeto> <video> ${id}`);
    if (pessoa && !m.pessoa) throw new Error(`midia "${id}" sem recorte: rode  nex.py recorte <projeto> <video> ${id}`);
    const vel = o.velocidade ?? 1;
    if (!(Number.isFinite(vel) && vel >= 0)) throw new Error(`midia "${id}": velocidade ${vel} nao existe. Use 1 (normal), 0.5 (metade) ou 0 (quadro parado, sem som)`);
    const L = o.w ?? NEX.W, A = o.h ?? Math.round(L * m.h / m.w);
    const caixa = NEX.el('div', 'nx-midia', null, raiz);
    Object.assign(caixa.style, { left: (o.x ?? 0) + 'px', top: (o.y ?? 0) + 'px', width: L + 'px', height: A + 'px' });
    const novo = cls => { const i = NEX.el('img', cls, null, caixa); i.decoding = 'sync'; return i; };
    const imgs = [novo('nx-quadro')];
    if (o.estende) imgs.push(novo('nx-quadro nx-estende'));          // topo espelhado, para descer o video sem buraco
    // o audio do clipe entra no filme com o mesmo corte e velocidade; {som: false} descarta
    const t0 = NEX.inicioDe(caixa), t1 = Number(caixa.closest('.cena')?.dataset.fim || window.DUR || 0);
    if (m.audio && o.som !== false && vel > 0 && t1 > t0 && !window.CLIPES.some(c => c.id === id && c.t === t0))
      window.CLIPES.push({ id, t: t0, dur: t1 - t0, ini: o.corte ?? 0, vel });
    let atual = '';
    NEX.aoTempo(caixa, tc => {
      const nome = String(quadroDe(m, tc, o)).padStart(5, '0');
      const src = `midia/${id}/${pessoa ? 'p' : 'f'}/${nome}.${pessoa ? 'webp' : 'jpg'}`;
      if (src !== atual) {
        atual = src;
        for (const i of imgs) { i.src = src; pendentes.push(i.decode().catch(() => { throw new Error('quadro nao carregou: ' + src); })); }
      }
    });
    // zoom: {zoom: 1.2, foco: [x%, y%]} fixo, ou anime com NEX.camera
    if (o.zoom) { caixa.style.transformOrigin = (o.foco ?? [50, 35]).map(v => v + '%').join(' '); caixa.style.transform = `scale(${o.zoom})`; }
    return caixa;
  }
  NEX.video = (raiz, id, o = {}) => criar(raiz, id, o, false);
  NEX.pessoa = (raiz, id, o = {}) => criar(raiz, id, o, true);
})();
