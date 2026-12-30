# Formato sob medida: nanquim

História narrada em papel creme, tinta preta e **um** vermelho. Montanhas em aguada, objetos de traço grosso, uma personagem pequena de cachecol vermelho que atravessa o filme, e as palavras da narração entrando na tela em três vozes tipográficas. Recriado da estrutura de um vídeo de referência de 152 s (paleta creme #EBE9DE, preto e um acento vermelho). A personagem, as ilustrações e os textos são desenho próprio.

O filme inteiro sai do `roteiro.json`. Não é preciso mexer em código para fazer um vídeo novo.

## Como usar

No roteiro: `"formato": "sob-medida"`, `"formato_salvo": "nanquim"`. Depois `nex.py estudio <projeto> sobmedida --formato nanquim`, `estudio-sinc`, `estudio-fotos`, `estudio-render`.

### Campos do topo do roteiro

| Campo | O que faz |
|---|---|
| `acento` | a única cor do filme (padrão #c8201c). Uma só |
| `personagem` | `cachecol` (cor), `chapeu` (true/false) |

### Campos de cada bloco (um bloco = um plano; pode levar mais de uma frase)

| Campo | Para quê |
|---|---|
| `tipo` | o plano (tabela abaixo) |
| `personagem` | `{pose, x, escala}` ou `false`. Poses: `parado`, `andando`, `feliz`, `bravo`, `pensando`, `comemora`, `aponta` |
| `destaque` | palavras da fala que ficam vermelhas (uma ou duas por plano) |
| `itens` | o conteúdo do plano (ícones, rótulos, balões) |
| `letreiro` | palavra gigante e apagada que desliza no rodapé |
| `rotulo` | legenda pequena em caixa alta |
| `transicao` | `chicote`, `tinta`, `zoom`, `corte`. Sem o campo, alterna sozinho |
| `letras` | `false` tira as palavras da tela neste plano; `letras_y` muda a altura |

### Tipos de plano

| `tipo` | O que aparece | Serve quando a história… |
|---|---|---|
| `paisagem` | montanhas em aguada com paralaxe, chão de pincel, a personagem; `sol: true`, `casas: true` | abre, fecha ou respira |
| `objetos` | até 6 ícones que caem e quicam, cada um na palavra que o cita | enumera coisas |
| `icones` | grade 2x2 de ícone + rótulo (`"relogio\|tempo"`) | organiza conceitos |
| `roda` | um círculo de pincel que se desenha, com 4 rótulos | fala de ciclo, rotina, repetição |
| `cartaz` | um cartão que entra girando: `titulo`, `icone`, `texto`, `preco` (selo vermelho) | apresenta a oferta, o plano, a regra |
| `baloes` | duas pessoas à mesa sob uma lâmpada, dois balões de fala | mostra uma conversa ou negociação |
| `numero` | um número grande que conta até `valor` (`prefixo`, `sufixo`, `rotulo`) | dá um dado |
| `texto` | só as palavras sobre uma mancha de tinta | é a frase que precisa ficar |

Ícones disponíveis: casa, martelo, conta, moeda, celular, lampada, seta, grafico, relogio, coracao, estrela, video, megafone, codigo, carrinho, saco, pessoa, mesa, certo, errado. Para um ícone novo, acrescente um desenho de 100x100 em `ICONES` no `web/cenas.js`, no mesmo traço.

## O que o formato já faz sozinho (não desligue sem motivo)

- **Letras**: as palavras entram no tempo exato em que são ditas, em grupos de até 4, alternando caixa alta condensada, itálico serifado e caixa alta espaçada. É essa troca de voz que dá o ritmo de leitura.
- **Movimento**: todo plano tem empurrão lento de câmera; as montanhas andam em três camadas; a personagem pisca, respira, anda com passo e o cachecol balança.
- **Transições**: chicote com desfoque, mancha de tinta que fecha, soco de zoom e corte seco, alternados para não cansar.
- **Textura**: grão de papel, vinheta e traço tremido de pincel por cima de tudo.
- **Som**: `window.SONS` vira `eventos.json`; efeito real só com `--sfx` (regra do som na nex-direcao).

## Regras de roteiro para este formato

A história é a da `CENA.md` do projeto; o que o vídeo de exemplo conta não é para copiar.

1. A frase pode atravessar dois planos, sem ser picada. Escolha algo que passa de um plano ao outro (a personagem, um objeto, a palavra desenhada) e mostre o que mudou nele.
2. O `tipo` vem do que acontece, não de um rodízio. O validador avisa quando dois seguidos são iguais: confira se é de propósito.
3. A personagem muda de pose quando algo mudou para ela.
4. O vermelho é raro: se tudo é vermelho, nada é.
5. Em `objetos` e `icones`, o nome ou rótulo do item deve ser uma palavra dita na fala: é ela que dispara a entrada.

## Notas da conferência
Conferido por fotos nos 8 tipos de plano e em 4 momentos de transição. Letras, número e roda passaram por duas rodadas de ajuste.
