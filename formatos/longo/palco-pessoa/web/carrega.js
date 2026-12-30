// Carrega o three (MIT, em vendor/), as fontes e depois os scripts do formato, na ordem.
// A pagina precisa de um importmap com "three" e de window.PP_SCRIPTS (lista) antes deste modulo.
import * as THREE from 'three';
import { TTFLoader } from './vendor/TTFLoader.js';
import { Font } from './vendor/FontLoader.js';
import { TextGeometry } from './vendor/TextGeometry.js';
import { RoomEnvironment } from './vendor/RoomEnvironment.js';

window.THREE = Object.assign({}, THREE, { TextGeometry, RoomEnvironment });

const base = new URL('.', import.meta.url);
const faces = [['PPTitulo', 800, 'InterTight-800'], ['PPTitulo', 700, 'InterTight-700'], ['PPTexto', 500, 'InterTight-500'], ['PPTexto', 600, 'InterTight-600']];
await Promise.all(faces.map(async ([f, w, a]) => {
  const face = new FontFace(f, `url(${new URL('fontes/' + a + '.ttf', base)})`, { weight: String(w) });
  document.fonts.add(await face.load());
}));
const ttf = await new TTFLoader().loadAsync(String(new URL('fontes/InterTight-800.ttf', base)));
window.PP_FONTE3D = new Font(ttf);

for (const src of window.PP_SCRIPTS) {
  await new Promise((ok, erro) => {
    const s = document.createElement('script');
    s.src = src; s.onload = ok; s.onerror = () => erro(new Error('nao carregou ' + src));
    document.body.appendChild(s);
  });
}
