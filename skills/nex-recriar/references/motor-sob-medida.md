# O motor sob medida: API, padrões e armadilhas

## A API (web/base.js)

```js
NEX.opcoes({ legenda: true, porTrecho: 2, maxLetras: 14 });   // legenda: ligada?, palavras por vez, limite de letras
NEX.textoLegenda = w => w.toUpperCase();                       // opcional: transforma cada palavra da legenda

NEX.cena('id', inicio, fim, (raiz, tl, ctx) => {
  // raiz: <section class="cena"> de 1080x1920, visível só durante a cena
  // tl:   linha do tempo GSAP pausada; as posições são segundos DA CENA
  // ctx:  { dur, inicio, rel(segundoDoVideo) → segundo da cena }
});

NEX.quando('palavra', n = 1, padrao = 0)   // segundo do VÍDEO em que a palavra é dita (n-ésima vez); ignora acento e pontuação
NEX.el(tag, classe, html, pai)             // cria e anexa um elemento
NEX.cenas.at(-1).quadro = (tCena, tVideo) => {...}   // chamado a cada quadro: contadores, canvas, three.js
```

`window.WORDS` tem as palavras da voz: `[{w, s, e, line}]` (`line` = número do bloco do roteiro).

## Padrões

**Zona fixa repetida em todas as cenas.** Escreva uma função `moldura(raiz, dados)` e chame no começo de cada cena. Não ponha a moldura fora das cenas: cada cena é independente.

**Entrada amarrada à voz.**
```js
const t0 = Math.max(0.05, ctx.rel(NEX.quando('lembrete', 1, ctx.inicio)) - 0.1);   // 0,1 s antes da palavra
tl.from(cartao, { y: 60, opacity: 0, duration: 0.4, ease: 'power3.out' }, t0);
```

**Escalonado.** `tl.from(itens, { y: 40, opacity: 0, duration: 0.35, stagger: 0.12 }, 0.2)`.

**Contador / cronômetro / barra.** Na função `quadro`, calcule o valor a partir do tempo e escreva no elemento. Nunca incremente uma variável a cada quadro.

**Saída da cena.** `tl.to(raiz, { opacity: 0, duration: 0.2 }, ctx.dur - 0.2)` para fade; nada, para corte seco.

**Movimento contínuo (flutuar, pulsar).** `tl.to(el, { y: -10, duration: 0.9, ease: 'sine.inOut', yoyo: true, repeat: Math.ceil(ctx.dur / 0.9) }, 0)`.

**Digitação.** Calcule em `quadro` quantas letras mostrar: `el.textContent = texto.slice(0, Math.floor(tCena * 28))`.

**Linha que se desenha (SVG).** `stroke-dasharray` igual ao comprimento e `tl.fromTo(path, { strokeDashoffset: L }, { strokeDashoffset: 0, duration: 0.8 }, t0)`.

**Diagrama de nós.** Caixas posicionadas em absoluto + um `<svg>` por baixo com as linhas; anime caixas com `from` e linhas com o padrão acima.

**Ícones.** SVG embutido como texto. Emoji não renderiza de forma confiável.

**Imagem do usuário.** Ponha em `web/img/` e use `<img src="img/…">`; ela é salva junto com o formato.

**Cena 3D (three.js).** Crie um `<canvas>` na cena, monte `scene`/`camera`/`renderer` uma vez, e em `quadro(tCena)` posicione tudo em função de `tCena` e chame `renderer.render`. Importe com `import * as THREE from './vendor/three.module.js'` num `<script type="module">` que registra a cena antes de `NEX.pronto()` (mova a chamada de `pronto` para o fim desse módulo).

## Armadilhas

- `setTimeout`, `setInterval`, `requestAnimationFrame`, `transition`/`animation` do CSS e vídeo/GIF tocando sozinho: o render pula de instante em instante e não espera nada disso.
- `Math.random()` solto: o quadro muda a cada render. Use valores fixos ou um gerador com semente.
- Medir texto antes de a fonte carregar: o motor espera as fontes, mas declare todas no `estilo.css`.
- Elemento importante fora da área segura (x 100-980, y 220-1500) ou atrás da legenda.
- Conteúdo dentro do desenho: cada texto que muda de vídeo para vídeo vai nos dados do topo do arquivo.
- Cena que depende de estado deixado por outra: cada cena monta tudo o que mostra.

## Do estudo ao CSS (cola rápida)

| Na ficha | No código |
|---|---|
| fundo, texto, destaque | `--fundo`, `--texto`, `--destaque` |
| cartão: preenchimento, borda, raio | classe do componente (`background`, `border`, `border-radius`) |
| título N px, peso, caixa | `font: 700 Npx/1 var(--fonte-titulo); text-transform: uppercase` |
| posição da legenda | `--legenda-y`, `--legenda-tam`; palavras por vez em `NEX.opcoes` |
| zona de y1 a y2 | `position: absolute; top: y1px; height: (y2-y1)px` |
| entrada: sobe D px em T s | `tl.from(el, { y: D, opacity: 0, duration: T, ease: 'power3.out' }, t0)` |
| ricochete | `ease: 'back.out(1.7)'` |
| brilho | `box-shadow: 0 0 40px cor` ou `filter: drop-shadow(...)` |
