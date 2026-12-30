# Método do roteiro longo

A escrita de cada frase segue `../../nex-roteiro/references/escrita.md`. Os tempos vêm de `anatomia.md`: são ponto de partida, não medida de retenção.

**O centro:** quem assiste vê uma coisa ficar pronta, percebe o que ela ainda não resolve e quer a próxima. O resultado aparece no começo; ninguém segura a resposta para o fim.

## 1. O tema aguenta?

Antes de qualquer frase, liste as **entregas completas** em `entregas.md`. Entrega é o que o público passa a conseguir fazer, prever ou explicar diante de um caso que ele vê ("o celular toca com o pedido"), e não um conselho nem um passo do menu.

- **Cada entrega costuma sustentar perto de um minuto.** Ensaie a fala com as imagens e as pausas. Sobrou tempo? Procure uma dúvida real que o caso deixou aberta; se não houver, proponha o vídeo menor. Nunca estique com suspeito falso, personagem que só atrasa ou mais explicação.
- **Tema simples responde cedo.** Se a resposta cabe em uma frase, ela sai no primeiro minuto, e o vídeo vive do que ela não resolve. Se não sobra nada, ele é curto.
- **Um ganho só** para quem assiste. Entrega que serve a outro ganho vira outro vídeo (`ideias.md`).

**A escada.** Cada entrega termina no limite que pede a próxima. Entre as duas tem de caber **"mas"** ou **"por isso"** (as palavras não precisam aparecer na fala). Se só cabe "e então", corte ou troque a ordem:

> A TV pega bem na sala, **mas** trava no quarto. O repetidor enche as barrinhas, **mas** está ligado onde o sinal já chega ruim, **por isso** muda de tomada.

## 2. O caso

Alguém concreto usa essas entregas na frente do espectador, do começo ao fim. De onde vem, nesta ordem: **experiência** de quem fala ("conta uma vez em que isso aconteceu com você"); **demonstração** feita para o vídeo; **caso público** com fonte; **exemplo**, dito como exemplo na fala.

Nunca conte como acontecido o que não aconteceu. Demonstração é feita antes da gravação, e o que sair diferente muda a fala. Número ainda não medido vai como `[medir: 3]` ou `[medir]`, e o conferidor lista em `medir.md`. Um sintoma com várias causas não ganha culpado único.

## 3. A abertura (até 30 segundos)

O problema já acontecendo e **o resultado funcionando**, com um detalhe que só o vídeo explica. Sem saudação, apresentação ou pedido. A cena escolhida precisa poder voltar no fim.

## 4. A fala

1. **Comece no instante em que incomoda.** Não "quando o vídeo trava, muita gente..."; e sim "o cara corre pra bater o pênalti e a imagem para".
2. **Faça, não anuncie.** Corte "antes de testar, quero saber" e "a primeira coisa que". A tela já mostra o clique; a fala diz o motivo, a surpresa e a consequência.
3. **A explicação entra quando a dúvida já existe**, em uma ou duas frases, e volta para a cena.
4. **Detalhe que revela hábito** vale mais que gíria: "deitei deste lado, que é onde fica a tomada".
5. **A desconfiança de quem assiste vira teste**: "e se a internet só melhorou sozinha?" pede guardar o roteador de novo.
6. **O que acabou de acontecer provoca o que vem.** Nada de "agora vamos ao próximo".
7. **Pare na consequência.** Sem moral, resumo ou conclusão explicada depois da cena.

**Cara de texto de IA, para cortar:** frases curtas em fila, "não é X, é Y", pergunta atrás de pergunta, "só que" repetido, adjetivo que serve para tudo.

**Blocos vizinhos têm formas diferentes** (`forma` no arquivo, nome livre): cena, conversa, tela funcionando, lado a lado, explicação direta, descoberta que contraria o esperado, porquê, provocação (tentar derrubar o que funcionou), silêncio. "Problema, tentativa, número" repetido vira fórmula, mesmo com bons fatos. Nem toda configuração merece reviravolta: a que não surpreende se diz direto, numa frase. Um número por bloco, só o que muda uma decisão.

## 5. Promessas, pedido e fim

- **Promessas** (`## Loops`) são as que atravessam blocos. Pelo menos uma abre na abertura, no máximo três ficam abertas juntas, uma ainda está viva na metade, e a resposta é a que foi prometida.
- **Pedido no meio: um só, e ele não interrompe raciocínio.** O melhor é um passo do próprio vídeo ("o texto está na descrição; manda hoje, porque a aprovação leva um dia"). Comentário só quando a resposta muda o conteúdo, logo depois de uma entrega. O bloco termina no que acontece em seguida, nunca no pedido.
- **Fim único, que volta à abertura** com a situação resolvida e acaba na cena. Outro vídeo só se ele existe e responde ao que ficou de pé. Patrocínio ou produto próprio se diz.

## 6. A tela

Cada bloco tem **Aparece:** com a intenção; a direção decide o desenho. Texto na tela resume a fala em poucas palavras, fica e depois muda; nunca a transcreve, nem mostra número solto. Na opinião e na confissão, escreva "a pessoa, sem nada por cima".

## 7. O espectador impaciente

Rode o conferidor com `--impaciente`, leia como quem está com o dedo no próximo vídeo e preencha a tabela com sinceridade:

| Segundo | O que vê e ouve | Sairia? | Por quê | Conserto |
|---|---|---|---|---|

- Olhe sempre três pontos: a **entrada da marca ou do produto** (virou propaganda?), a **metade** (a dúvida ainda está aberta?) e o **pedido**.
- "O assunto continua" não é motivo para ficar. Motivo é algo prestes a acontecer.
- Conserte e releia o texto todo até a coluna "Sairia?" ficar vazia. Conserto é cortar, trocar a ordem ou mostrar antes; quase nunca é explicar mais. A tabela é palpite de quem escreveu; a retenção real corrige.

Depois, leia só `fala.txt` em voz alta: frase que você não diria a um amigo sai, e quem só ouve precisa entender tudo. Todo número, preço e nome de botão tem linha em `fatos.md`.

## 8. O arquivo

A duração sai das palavras na voz do canal (sem vídeo, 150 por minuto) mais as pausas. Bloco é uma ideia, de 15 a 55 palavras.

~~~markdown
---
titulo: ...
ppm: 150
---
## Caso
- quem: ...
- onde: ...
- origem: experiência | demonstração | público | exemplo
- fonte: (só para público)

## Entregas
- E1: o que fica pronto | mas: o que ainda falta
- E2: o que fica pronto | por isso: o que vem
- E3: o que fica pronto

## Loops
- L1: a promessa da abertura

## Abertura
### B01 · forma cena, abre L1
Aparece: ...
> Fala corrida.

## Capítulo 1: Nome
### B02 · forma tela, entrega E1, pausa 3s
~~~

Marcas: `forma ...`, `entrega E1` (no bloco em que ela fica pronta), `abre L1`, `fecha L1`, `cta passo|pergunta|ponte|final`, `retoma` (o fim volta à abertura), `pausa 6s`, `plano único` (bloco maior que é uma imagem contínua). Toda seção `##` depois de Loops é um capítulo do YouTube; a primeira é Abertura.
