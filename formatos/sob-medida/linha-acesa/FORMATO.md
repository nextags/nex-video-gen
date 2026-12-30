# Estilo Linha Acesa

Um desenho de giz no escuro, riscado enquanto a pessoa explica. Todo traço nasce em brasa e esfria. Só o traço que responde à pergunta continua aceso.

**Serve para** causa e efeito, como funciona, por que falha, estrutura, caminho, relação entre partes. Tom calmo, de quem entende do assunto.

**Curto:** `nex.py estudio <projeto> sobmedida --formato linha-acesa`. **Longo:** canal criado com `--base linha-acesa`; as peças chegam em `longo/web/`, e a cena usa `c.camadas.frente` como raiz e `NEX.aoTempo(raiz, t => ...)` a cada quadro. O que atravessa cenas é um objeto: `OBJETOS['desenho'] = {criar(raiz) {...}, desenhar(o, s) {...}}`, desenhado por `s.tVideo`, o segundo do vídeo. Vale deitado e em pé: as medidas são frações do lado menor do quadro. Números em `tokens.json`.

**O `cenas.js` ensina a técnica e se apaga.** A cena é a da sua `CENA.md`.

## Sistema
- **Fundo:** quase preto, com uma luz morna bem fraca atrás do desenho e grão mínimo, para não formar faixas.
- **Traço:** giz quente de 0,24% a 0,43%, irregular como mão e fixo: não treme depois de pronto.
- **Hierarquia por brilho:** principal 90%, apoio 40 a 80%, descartado 45%. Nada de segunda cor.
- **Título:** Newsreader, 9%, no alto à esquerda. É a pergunta, não o tópico, e fica enquanto o desenho muda.
- **Rótulo:** Newsreader itálica, 5,5%; a resposta, 7%, na cor da brasa.
- **Pessoa:** reserve um canto inferior de 15% x 36%, sempre o mesmo.

## Movimento
1. **Entra:** corte seco para o escuro com o primeiro traço já andando. Com a pessoa no canto, apague e acenda só o fundo, 0,1 s cada.
2. **Constrói:** na ordem física da coisa, de 0,2 a 1 s por traço. O desenho fecha na palavra.
3. **Experimenta o erro:** mexa na causa que todos supõem e mostre que nada muda. Risque o nome.
4. **Mexe na causa certa:** as partes ligadas respondem juntas, com 0,2 s de atraso. É a mesma peça, esticada, não outro desenho.
5. **Acende:** a resposta em 0,55 s, saída rápida, logo depois da palavra. Fica em brasa.
6. **Descansa:** 1,2 s ou mais. Só continua vivo o que é vivo, como a água.
7. **Sai:** corte seco para a pessoa, ou o desenho fica e o próximo nasce dele.

## Peças (`pecas.js`)

| Chamada | O que faz |
|---|---|
| `GIZ.tela(raiz)` | o quadro escuro; `limpa()` no começo de cada quadro, depois desenhe em `c` |
| `GIZ.risca(c, caminho, {t, ini, dur, w, a, acesa, semente})` | um traço por caminho SVG; semente igual, mesma mão |
| `GIZ.texto(raiz, classe, x, y, partes)` | `la-titulo`, `la-rotulo` ou `la-rotulo la-resposta`, palavra por palavra |
| `GIZ.pr`, `mix`, `ruido`, `E` | progresso, mistura, irregularidade e as curvas do estilo |

## Quando não usar
Emoção, relato pessoal, humor de gesto: deixe o rosto. Produto que vende por aparência: mostre o produto. Quantidade e acúmulo: use o Mesa de Papel. Mais de sete partes visíveis: divida.

## Armadilhas
- Tudo aceso é nada aceso. Um traço em brasa por cena, no fim.
- Brilho de letreiro. A luz é curta; se manchar o traço vizinho, reduza.
- Ícone pronto no lugar de desenho. Se não dá para mexer numa parte, é ícone.
- Desenho bonito e mecanismo errado. Confira a física antes de riscar.
- Pontos soltos no início: comece cada traço apoiado em algo que já existe.

Fonte Newsreader, SIL OFL 1.1 (licença em `web/fonts/`).
