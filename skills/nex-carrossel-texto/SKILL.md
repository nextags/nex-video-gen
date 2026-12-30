---
name: nex-carrossel-texto
description: Escreve o texto de um carrossel cartão a cartão, da ideia à legenda, para uma persona e um objetivo. Entrega 5 capas diferentes, depois 2 versões completas, e escolhe a sequência (passo a passo, história, tese, comparação, lista, antes e depois e outras) pelo que a pessoa precisa entender. Use na etapa de texto do /novo-carrossel e quando o usuário pedir "escreve o texto do carrossel", "capas de carrossel", "melhora esse carrossel", "a copy do carrossel", "legenda do carrossel" ou mandar um carrossel para modelar.
---

# nex-carrossel-texto

Leia antes de escrever: **`../nex-roteiro/references/escrita.md`** (o padrão de todo texto; onde diz "fala", leia "texto") e **`references/escrita-carrossel.md`** (o que muda quando a pessoa lê e passa o dedo).

| Consulta | Quando abrir |
|---|---|
| `references/formatos.md` | para escolher a sequência |
| `references/modelar.md` | a pessoa mandou um carrossel, print ou link de referência |
| `references/por-que-funciona.md` | perguntaram por que, quantos cartões, que tamanho; ou você ia afirmar algo sobre alcance |
| `../nex-roteiro/references/copy-avancada.md`, seções 1 a 5 e 7 | o carrossel vende |
| `../nex-roteiro/references/revisao.md`, seção 4 | saúde, dinheiro, estética, crédito |

## 1. Contexto, em cinco linhas

Escreva para você, antes de qualquer frase:

1. **Pessoa e momento.** Quem da persona vai parar neste, fazendo o quê, sentindo o quê. O perfil é amplo; o carrossel fala com um momento dela.
2. **O que ela já sabe.** Não sabe do problema, sente o problema, conhece soluções, conhece o produto ou está pronta. Decide por onde a capa entra e quando o produto pode aparecer.
3. **A ideia.** Uma frase que alguém contaria a um amigo, com um lado: o que muda na cabeça dela entre a capa e o fim.
4. **O material.** O fato, caso, número, foto ou opinião que só esta marca tem. Sem isso sai um carrossel que qualquer concorrente assinaria. O perfil não traz? Veja a seção 2.
5. **O gesto.** Um só: mandar para alguém, guardar, comentar, seguir, comprar. **Por que ela faria isso?** Mandar é "isso é você" ou "você precisa ver"; guardar é "vou usar"; comentar é "eu tenho lado nisso"; comprar é "é para mim e agora dá".

## 2. Quem sabe do ofício é a pessoa

Faltou material: faça **uma** pergunta que só quem vive aquilo responde, sobre este tema, com dois exemplos do tipo de resposta que ajuda. "O que você vê dar errado que o cliente nem imagina?", "Qual foi a última vez que isso aconteceu aí?", "O que os outros fazem e você se recusa a fazer?". Uma resposta de duas linhas muda o carrossel inteiro.

Ela não respondeu ou disse "decide você": pesquise como o ofício funciona de verdade, em fonte confiável, e escreva o que é fato **afirmando**. O que só a marca pode confirmar fica marcado para ela conferir, fora do texto. **Texto cheio de "pode", "talvez" e "se" é sinal de que falta apuração**, não de cuidado.

Cena de exemplo e mensagem modelo podem ser inventadas quando fica claro que são exemplo. Caso, número, depoimento e conversa apresentados como reais, não. O que você acrescentou ou deduziu do que a pessoa contou vai para ela conferir, em uma linha depois das versões. História de cliente vai sem nome e sem detalhe que identifique, e com a pergunta: "pode contar essa?".

## 3. A sequência

Escolha em `formatos.md` pela ideia e pelo gesto, não pelo costume. Os formatos são pontos de partida: cruze dois, corte cartões, invente outro se a ideia pedir. Ela precisa de um motivo para existir em cartões: ordem, acúmulo, comparação, revelação. Se cabe inteira numa frase, é um post de uma imagem; diga isso.

Não repita o formato nem o tipo de capa do último carrossel da marca: `nex carrossel perfil <marca>` mostra os que já foram feitos.

**O número de cartões é o que a ideia pede.** Conte os passos do raciocínio, não encha até 10.

## 4. Cinco capas

Cinco entradas diferentes de verdade para a mesma ideia, cada uma com o que se vê e o cartão 2, porque é ele que mostra se a capa se paga. Siga a **nex-roteiro**, `escolha.md`, Etapa A: escreva mais de cinco, corte as que repetem a mesma informação, mostre em ordem embaralhada, recomende uma no fim com o motivo. A recomendada é a que faz parar quem **não** estava pensando no assunto: a cena que a pessoa vê sem esforço ganha da pergunta que ela teria de pensar para responder. Se o pedido é para quem **já procura** (compara, está em dúvida), ganha a que diz o nome da dúvida.

```
**1. <nome simples da entrada>**
> <título da capa>
> <apoio, se houver>
Na imagem: <o que se vê>
Cartão 2: <a primeira frase>
```

Termine com as três saídas: **avançar** com uma, **ajustar** ou **ver outras**.

## 5. Duas versões completas

Com a capa escolhida, dois caminhos diferentes até o último cartão (o cartão 2 mostrado com a capa vale para um deles; o outro pode começar de outro jeito): explicar ou contar, mostrar o erro ou mostrar o certo, uma pessoa ou um método. Mostre cartão a cartão, do jeito que será lido:

```
**Versão A: <o caminho em poucas palavras>** · <n> cartões

**1** <título>
**2** **<título>** <texto>
...
**Legenda:** <texto>
```

Uma linha "Na imagem:" só nos cartões em que a imagem conta parte da história. De novo: avançar, ajustar ou ver outras. Mistura de A com B: reescreva a passagem entre elas e mostre inteira.

Guarde em `opcoes.md`, na pasta do carrossel, tudo o que foi mostrado e o que a pessoa disse. Só o "avançar", ou um "decide você" no pedido, marca o escolhido.

## 6. Antes de mostrar

Faça os cinco testes da `escrita-carrossel.md`, seção 6. Falhou, reescreva; não mostre com ressalva.

## 7. Gravar

Passe o texto aprovado, sem mudar palavra, para o `carrossel.json`: `titulo`, `texto`, `itens`, `papel` (`capa`, `miolo`, `final`), além de `formato`, `tipo_de_capa`, `objetivo`, `nivel`, `legenda` e `pedido_final`. O que se vê em cada cartão (`imagem`) é com a **nex-carrossel-arte**. `nex carrossel conferir <pasta>` aponta o que passou do limite.
