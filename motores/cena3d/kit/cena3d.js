// Entrada unica do kit: import { plano, filme, ... } from '../cena3d/cena3d.js'
export { THREE, E, V, p, passo, mistura, prende, sorte, onda, ruido3, nuvem3, centro, raio, cor } from './util.js';
export { plano, filme } from './nucleo.js';
export { materia, fosco, esmalte, plastico, metal, papel, tecido, organico, luminoso, vidro, gelo, agua, portal, textura, imagem } from './material.js';
export { peca, caixa, esfera, cilindro, torno, tubo, massa, silhueta, chao, parede, ciclorama, deslocar, cortar } from './pecas.js';
export { letra, placa, etiqueta, desenho, escrito } from './texto.js';
export { modelo } from './modelos.js';
export { recuo, vista } from './passagem.js';
import './mundo.js';
import './acao.js';
import './gente.js';
