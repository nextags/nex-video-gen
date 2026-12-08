---
name: nex-recriar
description: Recria o formato visual de um vídeo de referência quando ele não existe no catálogo do nex-video-gen. Mede a referência (planos, quadros, paleta, ritmo), escreve a ficha do estilo, constrói o formato em código num estúdio sob medida (HTML, CSS, GSAP e three.js), compara lado a lado com a referência até bater, e salva como formato reutilizável. Use na pergunta de formato do /novo-video quando o usuário anexar um vídeo e nenhum formato existente servir, e quando ele disser "recria esse vídeo", "quero exatamente esse estilo", "faz igual a esse", "cria um formato novo a partir desse vídeo" ou "nenhum desses formatos, quero como esse".
---

# nex-recriar

```
 vídeo anexado na pergunta do formato
        │
        ▼
 1. EXISTE NO CATÁLOGO? ── sim ─► usa o formato existente (fim)
        │ não
        ▼
 2. ESTUDAR ─────► planos, 2 quadros por plano, paleta, ritmo  +  ESTUDO.md
        │
        ▼
 3. FICHA ───────► zonas da tela · cores · letras · componentes · movimento   (números, não adjetivos)
        │
        ▼
 4. CONSTRUIR ───► estúdio sob medida: estilo.css + componentes + cenas com o conteúdo do usuário
        │
        ▼
 5. LADO A LADO ─► referência x nosso, nota 0-10 por área ─┐
        ▲                                                   │ alguma área < 9
        └────────────── corrigir o que a nota apontou ◄─────┘
        │ todas ≥ 9
        ▼
 6. SALVAR ──────► formatos/sob-medida/<nome>  (vira opção de formato nos próximos vídeos)
```

O que esta skill recria é o **formato**: a estrutura da tela, as cores, as letras, os componentes, o ritmo e o jeito de mexer. O conteúdo é do usuário. A régua de "ficou igual" não é opinião: é a comparação lado a lado, área por área.

## Primeiro uso

```bash
NEX="python3 <pasta base desta skill>/scripts/nex.py"
$NEX doutor       # os motores de animação precisam estar preparados; se não: $NEX preparar
```

## Passo 1: precisa mesmo de formato novo?

Rode `$NEX formatos` e olhe a referência (o passo 2 gera as folhas). Decida com honestidade:

| A referência é… | Caminho |
|---|---|
| texto, números e cartões simples | formato de texto + `estilo.json` (skill nex-video); não precisa recriar |
| boneco-palito, cartum 3D ou desenho animado no estilo dos motores | o estúdio daquele motor |
| um formato já salvo em `formatos/sob-medida/` | `$NEX estudio <projeto> sobmedida --formato <nome>` |
| **outra coisa**: painéis de interface, layout próprio, HUD, mistura de 2D e 3D, estética que nenhum formato tem | **esta skill** |

Diga ao usuário em uma linha qual caminho tomou e por quê.

## Passo 2: estudar a referência

```bash
$NEX estudar <projeto> <vídeo>
```

Gera em `referencia/estudo/`: `folha-N.jpg` (dois quadros por plano: logo depois da entrada e perto do fim, com o segundo de cada um), `planos/` (os mesmos quadros em tamanho grande), `estudo.json` (duração, resolução, lista de planos com início e fim, duração mediana do plano, paleta) e a ficha `ESTUDO.md` já com a parte medida.

**Abra todas as folhas.** Depois abra em tamanho grande pelo menos um quadro de cada tipo de tela diferente. O par de quadros de cada plano mostra o movimento: o que entrou, de onde, o que mudou.

Se o vídeo não tem corte seco (um plano contínuo com elementos trocando), o motor amostra a cada ~3 s: os "planos" da lista são amostras, e as trocas reais você marca olhando.

## Passo 3: a ficha (ESTUDO.md)

Preencha as oito seções da ficha **com número e nome, nunca com adjetivo**. "Moderno e limpo" não se constrói; "cartão #0c0c0e, borda #26262a de 3 px, raio 30, título 50 px peso 700 caixa alta" se constrói.

Como medir:
- **Posição e tamanho:** nos quadros grandes (720 px de largura), meça em pixels e multiplique por 1,5 para a tela de 1080. Anote y de início e fim de cada zona.
- **Cores:** a paleta medida dá as dominantes; cores pequenas (destaque, selo, borda) você lê no quadro grande. Fundo quase preto raramente é #000: use o valor medido.
- **Letras:** família mais parecida entre as disponíveis (Poppins, Anton, Archivo Black, Lora, Comic Relief; outra fonte só com arquivo de licença aberta que o usuário forneça), peso, caixa, tamanho em px, espaçamento. Diga a diferença que sobra.
- **Zonas fixas x o que muda:** quase todo formato tem moldura fixa (cabeçalho, barra de progresso, personagem, legenda) e um miolo que troca. Separar isso é meio caminho.
- **Componentes:** dê nome a cada peça que se repete (cartão de item, balão, lista com selo, cronômetro, diagrama de nós, janela de app). Cada uma vira uma função.
- **Movimento:** compare os dois quadros de cada plano e, se precisar, peça mais quadros (`ffmpeg -ss`) em volta de uma entrada. Anote direção, distância, duração e se tem ricochete. Sem conseguir medir, escolha o padrão do tipo de vídeo (entrada de 0,3-0,45 s, subindo 40-60 px, desaceleração forte) e marque como estimado.
- **Legenda:** posição, tamanho, quantas palavras por vez, como marca a palavra dita.

**O que não se recria** (seção 7 da ficha, obrigatória): logotipo, nome de marca, rosto, personagem, avatar, mascote, música, locução e texto de outra pessoa. Para cada um, escreva o que entra no lugar: a marca do usuário, um personagem próprio, um ícone neutro. Um formato pode ter "um apresentador embaixo"; não pode ter o apresentador DELES. Se o usuário pedir para o vídeo parecer ser da marca ou da pessoa da referência, não faça: ofereça a mesma estrutura com a identidade dele.

Mostre ao usuário um resumo da ficha em 6-8 linhas e o que será substituído. Siga com o ok.

## Passo 4: construir no estúdio sob medida

```bash
$NEX estudio <projeto> sobmedida        # copia o estúdio em branco + voz e tempos do projeto
```

O estúdio (`<projeto>/estudio/sobmedida/web/`) é uma página 1080x1920:

| Arquivo | O que vai nele |
|---|---|
| `estilo.css` | **toda a ficha vira variável e classe aqui**: cores, fontes, raio, posição da legenda, estilo de cada componente |
| `cenas.js` | as zonas fixas, os componentes e as cenas com o conteúdo do usuário |
| `base.js` | o motor (não edite): registra cenas, sincroniza com a voz, desenha a legenda |
| `vendor/` | GSAP e three.js (`vendor/three.module.js`, para cena 3D: importe com `<script type="module">`) |

Como escrever (leia `references/motor-sob-medida.md` antes: a API, os padrões de componente e as armadilhas; e use `../nex-video/references/qualidade.md` como barra de qualidade de personagens, ritmo, câmera, transições, lettering, efeitos e som). Os formatos `dialogo-3d` e `nanquim` em `formatos/sob-medida/` são os modelos de um formato bem feito e guiado pelo roteiro: leia o `cenas.js` do mais parecido com a referência antes de começar do zero.

Regras de construção:

1. **Primeiro a moldura fixa** (cabeçalho, barra, personagem, legenda) e UMA cena. Fotos. Lado a lado com a referência. Só siga quando a moldura bater.
2. **Depois os componentes**, um por tipo de tela da referência, cada um como função que recebe dados.
3. **Por fim as cenas do roteiro do usuário**: `NEX.cena(id, inicio, fim, (raiz, tl, ctx) => {...})`, com início e fim tirados do `PLANO.md` e cada entrada amarrada à palavra que a dispara (`NEX.quando('palavra')`).
4. Separe **dados de desenho**: as cenas leem uma lista de dados no topo do arquivo. É isso que torna o formato reutilizável.

Regra de ouro do motor: **tudo é função do tempo.** Animação só pela linha do tempo `tl` da cena ou pela função `quadro(tCena, tVideo)`; nada de `setTimeout`, `requestAnimationFrame`, animação CSS ou `Math.random()` sem semente. O mesmo instante tem que desenhar o mesmo quadro.

O roteiro para um formato sob medida segue o de animação (bloco com `fala` + `plano`); no `plano`, diga qual componente aparece e com que dados.

## Passo 5: lado a lado até bater

```bash
$NEX estudio-fotos <projeto> sobmedida 1.5,7,16                    # só o nosso
$NEX comparar <projeto> sobmedida --ref 11.6,60 --nosso 16,7       # referência x nosso, mesmos tipos de tela
```

Escolha pares do **mesmo tipo de tela** (o tempo não precisa ser o mesmo). Abra a imagem `saida/lado-a-lado-NN.jpg` e dê nota de 0 a 10 por área, anotando na seção 8 da ficha:

| Área | Pergunta |
|---|---|
| Estrutura | as zonas estão nos mesmos lugares e proporções? |
| Cores | fundo, texto, destaque, cartões e bordas batem? |
| Letras | peso, tamanho, caixa e espaçamento batem? |
| Componentes | cada peça tem as mesmas partes, na mesma ordem e tamanho? |
| Movimento | entra, sai e se mexe do mesmo jeito e no mesmo ritmo? |

Para cada área abaixo de 9: escreva a diferença concreta ("título 6 px menor", "cartão 20 px mais alto", "borda mais clara"), corrija no `estilo.css` ou no componente, compare de novo. Cada rodada gera um arquivo novo, então dá para ver a evolução. Pare quando todas estiverem em 9 ou mais, ou quando o que falta for só o que foi substituído de propósito (seção 7).

Envie ao usuário o último lado a lado com as notas e o que ficou diferente. Não diga "ficou idêntico": diga as notas.

Depois: `$NEX estudio-render <projeto> sobmedida`, `$NEX qa <projeto>`, entrega pela **nex-video**.

## Passo 6: salvar o formato

```bash
$NEX salvar-formato <projeto> <nome-curto>
```

Antes, escreva `estudio/sobmedida/FORMATO.md`: a ficha final resumida (estrutura, cores, movimento), como trocar o conteúdo e as notas da última comparação. O comando guarda estilo, componentes, cenas-modelo, ficha e amostra em `formatos/sob-medida/<nome>/`. A partir daí o formato aparece em `$NEX formatos` e abre em qualquer projeto com `--formato <nome>`. Há um exemplo salvo: `formatos/sob-medida/painel-escuro/`.

No brief do projeto: `"formato": "sob-medida"` e `"formato_salvo": "<nome>"`.

## Limites (diga antes de começar)

- **"Igual" tem medida.** Estrutura, cor, letra e componente chegam a 9 de 10 com duas a quatro rodadas. Movimento chega perto; idêntico quadro a quadro, não.
- **Personagem 3D, ilustração e filmagem** da referência não são copiados: entra um equivalente próprio, mais simples, ou um arquivo do usuário.
- **Fonte exata** só se for de licença aberta e o arquivo estiver disponível.
- É uma **sessão de trabalho** (estudo, construção, rodadas de comparação). O segundo vídeo no mesmo formato é rápido: só trocar os dados.

## Consertos

| Sintoma | Causa | Conserto |
|---|---|---|
| "a página não carregou as cenas" + mensagem | erro de JavaScript em `cenas.js` | a mensagem traz o erro; conserte e repita as fotos |
| "arquivo não encontrado: …" | caminho de fonte, imagem ou script errado | os arquivos ficam dentro de `web/`; caminhos relativos |
| Elemento "pula" ou some entre fotos | animação fora da linha do tempo (CSS, timer) | mova para `tl` ou para `quadro()` |
| Cartão entra na hora errada | palavra não encontrada (acento, pontuação) | `NEX.quando` ignora acento e pontuação; confira a grafia no `PLANO.md` e passe o padrão no terceiro argumento |
| Texto com outra fonte | fonte não carregou | declare `@font-face` apontando para `fonts/…` |
| Emoji vira quadrado | o navegador do render não tem fonte de emoji | use SVG embutido |
| 3D preto | sem placa de vídeo | `$NEX preparar --gl swiftshader` |
| "40 planos" num vídeo sem cortes | amostragem automática | marque as trocas reais olhando as folhas |
| Notas não sobem depois de três rodadas | diferença estrutural, não de detalhe | volte à ficha: a zona ou o componente foi entendido errado |

## Checklist

- [ ] Conferi que nenhum formato existente servia.
- [ ] A ficha tem números em todas as seções, e a lista do que não será recriado.
- [ ] Moldura fixa aprovada no lado a lado antes das cenas.
- [ ] Todas as áreas com nota 9 ou mais, ou a diferença explicada ao usuário.
- [ ] Nenhum logotipo, marca, rosto, personagem ou texto da referência no vídeo.
- [ ] `FORMATO.md` escrito e formato salvo.
