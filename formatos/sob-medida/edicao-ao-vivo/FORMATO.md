# Formato sob medida: edicao-ao-vivo

**Quando usar:** fala sobre edição ou IA editando, com vídeo de pessoa falando (4 a 8 s).

**Como adaptar a outro assunto:** título, botões e carimbo passam a dizer o assunto da fala. Título, subtítulo e carimbo ficam em `dados.js`; nomes e ícones dos botões, em `cenas.js`. Um cursor só, sem o vídeo cru.

**Falta** `amostra.jpg`, com material livre.

## Direção de arte
Mesa verde-petróleo com pontos; título creme com palavra amarela; tela editada grande (68% da largura, 48% da altura) com o rosto em destaque; vídeo cru e quatro ferramentas numa coluna à esquerda; linha do tempo sem rótulos. Uma cor por cursor: CORTE amarelo, TEXTO ciano, COR rosa, EFEITO lilás.

## Ritmo
Cada mudança acontece no quadro do clique, em cima da palavra falada (`cliques` em `dados.js`). Cada cursor descansa no seu canto; só o que age vai até a coisa que muda dentro do vídeo, clica nela (o botão acende junto) e volta. No fecho a tela cresce, os quatro cursores se juntam e carimbam "pronto".

## Legenda
Só aparece enquanto não há palavra gigante no ar.

## Tipografia
Anton (título e palavras atrás), Lora itálica (subtítulo), Poppins 700 (legenda, ferramentas, cursores; nada lido abaixo de 34 px).

## Som
Os momentos das cenas viram `eventos.json`. Efeito real só com `--sfx` (regra do som na nex-direcao).

## Como trocar o conteúdo
1. Antes: `roteiro.json` com a fala, `nex.py audio <projeto> video.mp4` e `sincronizar`; depois `nex.py estudio <projeto> sobmedida --formato edicao-ao-vivo`
2. `nex.py recorte <projeto> video.mp4 apresentador`
3. Em `web/dados.js`: título, subtítulo, legendas (as palavras na ordem da fala), cliques, as quatro palavras e `quadro` (enquadramento e zoom do corte).
4. Se mudar o enquadramento, confira em `cenas.js` os pontos `ALVO` (onde cada cursor clica) e a moldura de corte no CSS.

## Erros comuns
- Legenda com número de palavras diferente da fala: os tempos deslizam.
- Cliques muito próximos (menos de 0,3 s) não dão tempo de viagem ao cursor.
- Cursor parado em cima do rosto ou de outra etiqueta: confira as fotos.
- Não invente pedido, prompt ou resultado no título e no rodapé.
