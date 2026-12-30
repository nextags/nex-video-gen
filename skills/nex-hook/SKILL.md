---
name: nex-hook
description: Escreve e audita os primeiros 2 segundos de um vídeo curto (a fala e o que se vê no hook), com cinco opções de formas bem diferentes e uma auditoria contra os quatro assassinos de hook. Use na escolha de hook da etapa de roteiro do nex-video-gen, nas variações de hook, e sempre que o usuário pedir "ganchos", "hooks", "abertura do vídeo", "primeira frase", disser que o começo está fraco ou que as pessoas pulam o vídeo.
---

# nex-hook

O hook faz a pessoa certa decidir continuar: o assunto fica claro nos primeiros 2 segundos, ela sente que é com ela e sobra uma pergunta aberta. O hook inteiro pode durar mais que isso. Com referência, ela manda (**nex-referencia**, "O que deve permanecer").

Dentro do /novo-video, a **nex-roteiro** já pede os cinco hooks; esta skill entra quando o começo está fraco, na auditoria e nas variações. Usada sozinha, leia antes `../nex-roteiro/references/escrita.md` e a etapa A de `../nex-roteiro/references/escolha.md`.

## Os quatro assassinos

| Assassino | O que é | Ruim | Bom | Conserto |
|---|---|---|---|---|
| **ATRASO** | o assunto chega tarde | "Gente, isso aqui é uma das coisas mais loucas que eu já vi, olha só..." | "O delivery que você pede na quinta começa na marmita que você fez grande demais no domingo." | corte o que vem antes do assunto |
| **CONFUSÃO** | precisa reler | "A constância alimentar tende a falhar porque os sistemas de fim de semana não consideram a fadiga de decisão." | "Você prepara tudo no domingo e na quarta já desandou, mas o motivo pode não ser falta de disciplina." | palavras simples, quem faz o quê |
| **NÃO É COMIGO** | claro, mas a pessoa não se vê | "Eu sempre tive dificuldade com constância." | "Se você já recomeçou a mesma rotina cinco vezes este ano, talvez o problema esteja na rotina." | parta de uma situação que ela já vive |
| **TANTO FAZ** | claro, é comigo, e dá para pular | "Hoje vou falar de marmita." | "Dá pra comer bem a semana inteira sem seguir cardápio, desde que você decida três coisas no domingo." | afaste o que ela acredita do que você mostra |

História real em primeira pessoa pode começar com "eu", desde que a situação seja claramente a de quem assiste.

## A fala e a imagem

- **Fala:** uma ou duas frases ligadas, com o assunto logo no começo.
- **Imagem:** a primeira imagem da `CENA.md`, já no meio da ação, contando algo que a fala não disse.
- **Texto na tela:** mora na cena ou é a cena (regra em `../nex-direcao/references/cena.md`, "Texto na tela"). Na abertura, até 7 palavras e um destaque (`*assim*`), número em algarismo.

Para variar a forma: `references/banco-de-hooks.md` (consulta).

## Auditoria

Um veredito por assassino, citando as palavras exatas, e a reescrita sem mudar a promessa.

```
AUDITORIA DO HOOK: "sua marmita está te atrapalhando, deixa eu te explicar por quê"
  Atraso:       FALHA: "deixa eu te explicar por quê" adia a resposta
  Confusão:     ok
  Não é comigo: ok ("sua")
  Tanto faz:    FALHA: não há contraste; qual é o A contra o B?
  Reescrita: "Sua marmita pode estar te fazendo desistir na quinta, porque quem cozinha demais no domingo enjoa antes do fim da semana."
```

## Nunca

- "Oi gente", "Hoje eu vim falar de", "Nesse vídeo eu vou", "Você não vai acreditar", "Ninguém fala sobre isso", "Você sabia que" com fato morno, e pedido na abertura. O validador avisa.
- Choque acima do que dá para acreditar, ou promessa que o body não entrega e o produto não prova.
- Contraste oco ("não é sobre tática, é sobre mentalidade"): troque por um fato, um caso ou o motivo.
