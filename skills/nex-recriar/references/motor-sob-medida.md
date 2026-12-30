# O motor sob medida

Uma página em `<projeto>/estudio/sobmedida/web/`, no tamanho do `perfil.proporcao` do `brief.json`: 1080x1920 (padrão), 1920x1080 (`16:9`) ou 1080x1080 (`1:1`). Grave a proporção antes de desenhar: `estilo.css` (cores, fontes, classes), `cenas.js` (o filme), `base.js` (o motor, não edite), `vendor/` (GSAP e three.js), `img/` (seus arquivos). `ROTEIRO` e `WORDS` trazem o roteiro e o tempo de cada palavra.

**Tudo é função do tempo.** Anime só pela linha do tempo `tl` ou por `quadro(tCena, tVideo)`: o render pula de instante em instante.

## Um lugar, uma `NEX.cena`

`NEX.cena` é um lugar, não uma frase nem um bloco. Um filme de 15 s num mundo só é uma `NEX.cena` do começo ao fim, e as passagens acontecem dentro dela.

```js
NEX.cena('cozinha', 0, ROTEIRO.duracao, (raiz, tl, ctx) => {     // raiz: <section>; tl: GSAP pausada, em segundos da cena
  const mundo = NEX.el('div', 'mundo', null, raiz);               // a câmera move isto: fundo, meio e frente dentro dele
  const panela = NEX.el('div', 'panela', null, mundo);
  const virada = ctx.rel(NEX.quando('vapor', 1, 3));              // segundo em que "vapor" é dito pela 1ª vez (3 se não achar)
  tl.to(panela, { rotate: 2, duration: 0.09, yoyo: true, repeat: 11 }, virada - 1.1);           // a pressão cresce antes
  tl.to(mundo, { scale: 2.6, duration: 1.3, ease: 'power3.inOut' }, virada - 0.2);               // entrar nela revela a causa
});
NEX.cenas.at(-1).quadro = (tCena, tVideo) => { /* canvas, three.js, contador: calcule tudo a partir do tempo */ };
```

Precisa mesmo de dois lugares? O que atravessa o corte (objeto, posição, estado) é desenhado por uma função comum às duas cenas, porque nenhuma enxerga a outra.

## API

| Chamada | O que faz |
|---|---|
| `NEX.quando(palavra, n, padrao)` | segundo do vídeo em que a palavra é dita; ignora acento e pontuação |
| `ctx.rel(s)`, `ctx.dur`, `ctx.inicio` | segundo do vídeo em segundo da cena; duração e começo dela |
| `NEX.el(tag, classe, html, pai)` | cria e anexa um elemento |
| `NEX.W`, `NEX.H` | largura e altura do quadro: posicione por elas |
| `NEX.opcoes({legenda: true, porTrecho, maxLetras})` | liga a legenda, que vem desligada (quando usar: **nex-video**, "Som e legenda"); palavras por vez, limite de letras. Letra, cor e lugar são os da cena, no `estilo.css` |
| `NEX.textoLegenda = w => …` | transforma cada palavra da legenda |

Pessoa gravada: `nex.py pessoa cenario <projeto> --camadas --formato 9:16` antes de `nex.py estudio <projeto> sobmedida`, e o estúdio abre com ela na sala (`kit/LEIA.md`, "A pessoa na sala").

Peças prontas (vídeo em camadas, pessoa recortada, texto, câmera, janela, cursor, grão): `motores/sob-medida/kit/LEIA.md`, na raiz do repositório. Abra quando for usar uma.

## Técnica

- **Linha que se desenha:** `stroke-dasharray` igual ao comprimento e `tl.fromTo(path, {strokeDashoffset: L}, {strokeDashoffset: 0, duration: 0.8}, t)`.
- **Movimento contínuo:** `yoyo: true, repeat: Math.ceil(ctx.dur / 0.9)`.
- **Digitação e contador:** em `quadro`, a partir de `tCena`; nunca some a cada quadro.
- **Cena 3D com lugar, luz e matéria:** `nex.py estudio <projeto> cena3d` e `motores/cena3d/LEIA.md`. Não monte three.js do zero.
- **three.js, para um objeto simples:** num `<script type="module">`, `import * as THREE from './vendor/three.module.js'`; monte uma vez, posicione tudo em `quadro` e chame `renderer.render`. Leve `NEX.pronto()` do `index.html` para o fim desse módulo.
- **Ícones:** SVG embutido; emoji falha.

## Armadilhas

- `setTimeout`, `requestAnimationFrame`, `transition` ou `animation` do CSS e GIF não funcionam no render. `Math.random()` sem semente muda a cada quadro.
- Declare as fontes no `estilo.css`, com arquivo em `fonts/`.
- Em pé, texto e rosto importantes entre x 100 e 980, y 220 e 1500 (a classe `.area` traz a margem de cada proporção); a legenda fica em `--legenda-y`.
- "As cenas foram desenhadas em…": o formato é de outra proporção. Troque a proporção ou reposicione as peças.
- Para o formato virar reutilizável, o que muda por vídeo fica numa lista no topo do `cenas.js`.
