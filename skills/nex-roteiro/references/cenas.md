# Texto animado: os campos do roteiro.json (consulta)

Só para os formatos `impacto`, `limpo`, `editorial`, `neon`, `caderno` e `pop`. Aqui o motor desenha cartões, e cartão não é cena: o mundo contínuo se perde, e o usuário precisa saber disso ao escolher.

Para perder o mínimo: escolha **uma coisa** que atravessa o vídeo e muda (o mesmo número que cresce e depois cai, a mesma conversa que avança, a mesma foto vista de mais perto) e deixe os cartões contarem o que aconteceu com ela. Uma frase pode atravessar blocos, e um bloco pode levar mais de uma frase. Não troque palavra por componente: "três motivos" não pede uma lista só porque são três.

Cartão que transcreve a fala sai. Fica o que a resume em poucas palavras e que os próximos completam, riscam ou revelam. Onde a cena pede movimento de verdade, use `clipe` ou proponha outro formato.

## 0. Comandos

```bash
nex quadros <projeto> [--formato pop]     # fotos; também mostra o mesmo vídeo em outro formato
nex render <projeto> [--trilha musica.mp3] [--sem-legenda | --com-legenda] [--formato neon] [--rascunho]
nex estilo <projeto> <arquivo>            # copia cores e clima de uma referência para o estilo.json
```

`estilo.json` aceita `base`, `fundo`, `texto`, `destaque`, `realce` (cor, caixa, marca, sublinha, brilho), `anim` (pop, sobe, fade, esq, cai), `transicao` (corte, fade, desliza), `maiusculas`, `legenda` e `rodizio`. Prévia muda, sem voz: `nex sincronizar <projeto> --estimar` e `nex render <projeto> --rascunho`.

## 1. Estrutura

```json
{
  "titulo": "Nome do vídeo",
  "formato": "limpo",
  "legendas": true,
  "blocos": [ { ...bloco 1... }, { ...bloco 2... } ]
}
```

- `formato`: `impacto`, `limpo`, `editorial`, `neon`, `caderno` ou `pop`. Se faltar, vale o do brief.
- `legendas` (opcional): `true`/`false` força ligar ou desligar a legenda palavra a palavra. Sem o campo, vale o padrão do formato (desligada no `impacto`, ligada nos outros).
- `blocos`: na ordem do vídeo. Os tempos NÃO se escrevem: vêm da voz.

## 2. Campos comuns

| Campo | Obrigatório | O que é |
|---|---|---|
| `parte` | sim | `"hook"`, `"body"` ou `"cta"`. Ordem fixa: todos os de hook, depois body, depois cta. |
| `fala` | sim | o que a voz diz neste bloco. Números por extenso. |
| `cena` | não (padrão `frase`) | o tipo de cena (abaixo) |
| `entonacao` | não | direção de voz em 1-2 palavras, em inglês ("excited"). Vira tag `[excited]` só onde o modelo aceita. |
| `nota` | não | anotação sua; o motor ignora |

## 3. Os onze tipos de cena

### `titulo`: letras grandes (hook, viradas)
```json
{"parte": "hook", "fala": "Você perde trezentos reais por dia e nem percebe.",
 "cena": "titulo", "tela": "Você perde *R$ 300* por dia", "rotulo": "Loja online"}
```
`tela` (obrigatório, até 9 palavras) · `rotulo` (etiqueta pequena acima, até 5 palavras) · `destaque` (lista de palavras, alternativa aos asteriscos)

### `frase`: texto médio
```json
{"parte": "body", "fala": "E o motivo não é o seu anúncio.", "cena": "frase", "tela": "O motivo *não* é o seu anúncio"}
```
`tela` (obrigatório, até 16 palavras) · `rotulo` · `destaque`

### `lista`: itens que entram na palavra de cada um
```json
{"parte": "body", "fala": "São três passos. Conecta a loja, escolhe a mensagem e liga o automático.",
 "cena": "lista", "titulo": "Três passos", "itens": ["Conecta a loja", "Escolhe a mensagem", "Liga o automático"], "marcador": "numero"}
```
`itens` (obrigatório, 2 a 5, até 9 palavras cada) · `titulo` · `marcador`: `numero` (padrão), `check`, `x`, `ponto`. Cada item aparece quando a voz diz a primeira palavra dele: comece o item com a palavra que a voz fala.

### `numero`: um número grande que conta
```json
{"parte": "body", "fala": "Sete em cada dez pessoas abandonam o carrinho.",
 "cena": "numero", "valor": 70, "sufixo": "%", "rotulo": "abandonam o carrinho"}
```
`valor` (obrigatório, número puro) · `prefixo` ("R$ ") · `sufixo` ("%", " mil") · `rotulo` (linha embaixo) · `de` (de onde começa a contar, padrão 0) · `casas` (casas decimais)

### `comparacao`: dois cartões, antes e depois
```json
{"parte": "body", "fala": "Antes, o cliente sumia. Agora, ele recebe um lembrete e volta.", "cena": "comparacao",
 "antes": {"titulo": "Sem lembrete", "texto": "Cliente some e compra do concorrente"},
 "depois": {"titulo": "Com lembrete", "texto": "Volta em *10 minutos* e fecha"}}
```
`antes` e `depois` (obrigatórios; texto simples ou `{titulo, texto}`) · `titulo` (acima dos cartões). O primeiro cartão leva um X; o segundo, um check.

### `grafico`: uma linha que se desenha
```json
{"parte": "body", "fala": "Olha o que acontece com as vendas.", "cena": "grafico", "titulo": "Vendas recuperadas",
 "valores": [2, 3, 3, 5, 9, 14, 22], "rotulos": ["Seg", "Ter", "Qua", "Qui", "Sex", "Sáb", "Dom"], "prefixo": "R$ ", "sufixo": " mil"}
```
`valores` (obrigatório, 2 ou mais números) · `rotulos` · `titulo` · `prefixo` · `sufixo` · `casas`. **Só com dados reais do usuário.** Sem os pontos do meio, peça; não invente a curva.

### `prova`: depoimento
```json
{"parte": "body", "fala": "A Marina recuperou quatro mil reais na primeira semana.", "cena": "prova",
 "texto": "Recuperei R$ 4 mil na primeira semana sem mexer em anúncio.", "autor": "Marina, loja de semijoias", "estrelas": 5}
```
`texto` (obrigatório) · `autor` · `estrelas` (0 a 5). **Só depoimento real, com autorização.** Sem depoimento real, use outra cena.

### `imagem`: foto, print ou produto do usuário
```json
{"parte": "body", "fala": "E o painel mostra tudo em tempo real.", "cena": "imagem", "arquivo": "midia/painel.png", "tela": "Tudo em *tempo real*"}
```
`arquivo` (obrigatório; PNG ou JPG dentro da pasta do projeto, de preferência em `midia/`) · `tela`. A imagem preenche um cartão, com zoom lento. De onde tirar a imagem: `../../nex-referencia/references/materiais.md`.

### `chat`: balões de conversa
```json
{"parte": "body", "fala": "Esqueceu algo? Nossa, esqueci! Segura aqui o seu cupom.", "cena": "chat",
 "mensagens": [{"de": "eu", "texto": "Esqueceu algo no carrinho?"}, {"de": "eles", "texto": "Nossa, esqueci!"}, {"de": "eu", "texto": "Segura aqui seu cupom de 10%"}]}
```
`mensagens` (obrigatório, até 5; `de`: `"eu"` à direita, `"eles"` à esquerda) · `titulo`. Conversa ilustrativa, não print falso de conversa real.

### `cta`: chamada final com botão
```json
{"parte": "cta", "fala": "Comenta lembrete que eu te mando o passo a passo.", "cena": "cta",
 "tela": "Comenta *LEMBRETE*", "botao": "Quero o passo a passo", "sub": "Mando no seu direct"}
```
`tela` (obrigatório, até 9 palavras) · `botao` (até 4 palavras; pulsa) · `sub` (linha pequena)

### `clipe`: um clipe de animação em tela cheia
```json
{"parte": "body", "fala": "Olha o caminho que o seu pedido faz.", "cena": "clipe", "arquivo": "anim/map-route.mp4", "ajuste": "esticar"}
```
`arquivo` (obrigatório; um MP4 dentro da pasta do projeto, normalmente gerado pela skill nex-video com um estilo rápido: low-poly, minecraft, kurzgesagt, dan-koe, minimalistic-graphics, graph, map-route, breakdown) · `ajuste`: `esticar` (acelera ou desacelera para durar a fala), `parar` (congela no último quadro) ou `repetir`. O clipe dura de 4 a 8 s; conte com isso ao distribuir a fala. O validador exige que o arquivo exista: gere o clipe antes de validar, ou valide depois.

## 4. Destaque

Marque com asteriscos: `"Você perde *R$ 300* por dia"`. Dá para destacar mais de uma palavra seguida (`*10 minutos*`). Cada formato desenha o destaque do seu jeito (cor, etiqueta, marca-texto, sublinhado, brilho).

## 5. Limites de texto

| Onde | Ideal |
|---|---|
| `tela` em `titulo` e `cta` | até 9 palavras (no hook, até 7) |
| `tela` em `frase` | até 16 palavras |
| `titulo` de lista/gráfico/comparação | até 8 palavras |
| item de `lista` | até 9 palavras |
| `botao` | até 4 palavras |
| `rotulo` | até 5 palavras |
| `fala` de um bloco | até ~30 palavras; a frase pode seguir no bloco seguinte |

O texto sempre encolhe para caber, mas texto demais fica pequeno. Se nem encolhendo couber, a etapa de vídeo avisa qual bloco encurtar. Emoji não aparece.

## 6. Exemplo completo

`exemplos/carrinho/roteiro.json`, na raiz do repositório: 9 blocos, ~40 s, usando oito tipos de cena.
