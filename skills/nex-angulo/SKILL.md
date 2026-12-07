---
name: nex-angulo
description: Encontra o ângulo de um vídeo ou anúncio, gerando candidatos por dois caminhos (direto, com a linguagem do cliente, e translocado, com uma ideia emprestada de outro assunto), dando nota e entregando os 3 melhores em fichas prontas para virar hook. Use na pergunta de ângulo do briefing do nex-video-gen e sempre que o usuário pedir "ângulos para", "ideias de vídeo para", "big idea", "um jeito novo de vender", "já testei tudo", ou quando um criativo cansou e precisa de outra porta de entrada.
---

# nex-angulo

```
 brief (produto · nicho · persona)
      │
      ├─► DIRETO: dores, objeções e desejos nas palavras do cliente
      │
      └─► TRANSLOCADO: um fato verdadeiro de OUTRO assunto ─► ponte ─► o produto
      │
      ▼
 8-12 fichas ─► nota 0-10 ─► corta sem dó ─► OS 3 MELHORES
```

**Ângulo** é a porta por onde o vídeo entra na cabeça da pessoa: a crença que ele quebra, o inimigo que ele nomeia, o mecanismo que ele revela ou a história que ele conta. O produto é o mesmo; a porta muda tudo. A maioria das contas morre rodando os mesmos três ângulos com imagem nova. Esta skill existe para achar o quarto.

O resultado certo são **dois ou três ângulos fortes**, não uma pilha. Gere muito, corte quase tudo.

## Entradas

Leia o `brief.json`: produto, nicho, persona e nível de consciência. Pergunte UMA coisa se ainda não souber: "Que abordagens você já usou ou já viu demais nesse mercado?" (ângulo queimado não se repete). Se o usuário não souber, siga.

## Os seis tipos de ângulo

| Tipo | A ideia | Exemplo (app de recuperação de carrinho) |
|---|---|---|
| **Causa escondida** | o motivo real do problema, que ninguém contou | "Você não tem problema de tráfego. Tem um buraco no carrinho." |
| **Contrário** | o oposto do que o mercado repete | "Pare de buscar cliente novo." |
| **Identidade** | quem a pessoa é ou quer ser | "Loja pequena que vende como loja grande." |
| **Jeito ou hora** | o mesmo objetivo por outro como ou quando | "Os 10 minutos depois do abandono valem mais que o dia inteiro." |
| **Falta** | algo que a pessoa não tem e não sabia que importava | "Sua loja não tem a mensagem que as grandes mandam." |
| **Diferença** | por que este produto e não a categoria | "Recupera pelo WhatsApp, onde seu cliente responde." |

## Os dois caminhos

**Direto.** Parta do que o cliente diz. Fontes, da melhor para a pior: respostas de pesquisa pós-compra, comentários nos anúncios, mensagens de atendimento e avaliações que o usuário colar; depois avaliações de concorrentes e fóruns (se houver ferramenta de busca); por último seu conhecimento do nicho, marcado como hipótese. Agrupe em **dor, objeção, desejo, gatilho** e escreva os ângulos em cima do que mais se repete, com as palavras do cliente. Toda objeção repetida é um vídeo esperando para responder.

**Translocado.** Pegue um fato **verdadeiro e verificável** de um assunto que não tem nada a ver com o produto (física, esporte, história, biologia, trânsito, cozinha) e responda: "o que isso tem a ver com o que vendemos?". A resposta é o ângulo, e o estranhamento é a curiosidade. Ex.: "Companhia aérea vende mais passagem do que tem assento porque sabe que 5% some. Sua loja perde 70% e ninguém faz conta." O fato tem que ser real: se não tiver certeza, verifique com busca ou não use.

Gere 4-6 de cada caminho, cobrindo pelo menos 4 dos 6 tipos.

## A ficha (formato fixo)

```markdown
### N. <o ângulo como uma frase que para o dedo>
Tipo: <um dos seis> · Caminho: <direto | translocado> · Distância: <segura | média | ousada> · Nota: <0-10>
- Base: <a fala do cliente ou o fato de onde saiu, com a fonte; ou "hipótese">
- Ponte: <como isso liga a ESTE produto>
- Ideia: <a frase que a pessoa nunca ouviu>
- Abertura de exemplo: <2-3 frases faladas, no tom da persona>
- Atenção: <número, causa ou resultado que vai além do que a base sustenta; ou "nada">
```

## Nota e corte

Dê nota de 0 a 10 pela média de três perguntas:
1. **Dá para acreditar?** (a persona engole sem revirar os olhos)
2. **É novo para ESTE mercado?** (ela já viu isso dez vezes?)
3. **É para ESTA persona?** (casa com o nível de consciência: inconsciente pede história ou causa escondida; produto/pronta pede diferença e prova)

Seja duro: a maioria das fichas é mediana, e o trabalho deu certo se duas ou três não forem. Abaixo de 7 não sobe.

## Checagem de exagero

O ângulo afiado quase sempre diz mais do que a base sustenta. Em cada finalista, compare a frase com a base e escreva no campo **Atenção** todo número, promessa ou "causa" que passou do ponto. Em saúde, dinheiro e emagrecimento, isso não é detalhe: é o que derruba anúncio. Se o ângulo só funciona com o exagero, ele cai.

## Entrega

- No briefing: os **3 melhores** viram as três opções da pergunta de ângulo (nome + ideia + abertura de exemplo, duas linhas cada).
- Grave o baralho inteiro em `angulos.md` na pasta do projeto, com os 3 melhores no topo. Nas variações, a skill nex-finalizar volta nesse arquivo para pegar o próximo sem repetir.
- No `brief.json`, grave o escolhido: `"angulo": "<frase> (tipo: ...; base: ...)"`.

## Disciplina

- Dois ou três ótimos valem mais que doze bons.
- Não deixe todas as fichas voltarem para "nosso produto é bom". Ângulo é sobre a pessoa.
- Entre uma fala real de cliente e uma ideia esperta, a fala ganha para persona consciente; a ideia translocada ganha para persona inconsciente.
- Nunca invente a base. "Hipótese" é uma resposta honesta.
- Não regere ângulo queimado.
