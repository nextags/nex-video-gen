---
name: nex-hook
description: Escreve e audita os primeiros 2 segundos de um vídeo curto (a fala e o texto de tela do hook), com três variantes de mecanismos diferentes e uma auditoria contra os quatro assassinos de hook. Use na pergunta de hook do briefing do nex-video-gen, nas variações de hook, e sempre que o usuário pedir "ganchos", "hooks", "abertura do vídeo", "primeira frase", disser que o começo está fraco ou que as pessoas pulam o vídeo.
---

# nex-hook

O hook tem um trabalho só: fazer a pessoa certa decidir continuar. Para isso ele entrega **duas coisas, nos dois primeiros segundos**:

1. **Assunto claro**: a pessoa sabe do que é o vídeo.
2. **Curiosidade na direção certa**: ela sente que é com ela e fica com uma pergunta aberta.

Esperto e confuso falha. Claro e morno falha. Os dois, ou não está pronto.

## Os quatro assassinos

Todo hook fraco morre de uma destas quatro causas. Diagnostique qual e aplique o conserto.

| Assassino | O que é | Ruim | Bom | Conserto |
|---|---|---|---|---|
| **ATRASO** | o assunto chega tarde | "Gente, isso aqui é uma das coisas mais loucas que eu já vi, olha só..." | "Sua marmita de domingo é o motivo de você pedir delivery na quinta." | corte tudo antes do assunto: sem saudação, sem "deixa eu te contar" |
| **CONFUSÃO** | precisa reler | "A razão pela qual a constância alimentar tende a falhar é que os sistemas de fim de semana não consideram a fadiga de decisão." | "Você prepara tudo no domingo. Na quarta já desandou. Não é falta de disciplina." | menos palavras, palavras simples, voz ativa, uma ideia por frase |
| **NÃO É COMIGO** | claro, mas a pessoa não se vê | "Eu sempre tive dificuldade com constância." | "Se você recomeçou a mesma rotina cinco vezes esse ano, o motivo é esse." | troque eu/meu por você/seu e monte em cima de uma dor que ela já sente |
| **TANTO FAZ** | claro, é comigo, e mesmo assim dá para pular | "Hoje vou falar de marmita." | "Meus alunos mais constantes não seguem cardápio nenhum." | crie contraste: o que ela acredita (A) contra o que você afirma (B). Sem distância entre A e B não há curiosidade |

Exceção do "não é comigo": história em primeira pessoa (confissão, "parei de fazer X") pode começar com "eu", desde que a dor seja claramente a da pessoa e o "você" apareça ainda no hook ou na batida seguinte.

## No vídeo, o hook são DUAS coisas

A **fala** (o que a voz diz) e a **tela** (o que aparece escrito). O olho é mais rápido que o ouvido: a tela precisa ser legível em meio segundo.

- Fala: até ~18 palavras, 1 a 3 frases curtas. Frase 1 = assunto. Frases 2-3 = contraste.
- Tela: até 7 palavras, com UMA palavra ou número em destaque (`*assim*`). Não é a fala inteira: é a manchete.
- Na cena `titulo` do motor, a tela aparece palavra por palavra junto com a voz. Com `rotulo` você põe uma etiqueta pequena acima (ex.: o nicho), que ajuda no "é comigo".

## Como escrever (modo escrita)

1. Leia o brief: persona, nível de consciência, ângulo, plataforma.
2. Escolha **três mecanismos diferentes** do `references/banco-de-hooks.md`. Cada variante empilha 2-3 alavancas: um padrão + o ângulo + um multiplicador (número quebrado, tempo, nome específico).
3. Escreva cada uma e passe pelo checklist.
4. Entregue as três neste formato, com o rótulo do mecanismo, para o usuário aprender o porquê:

```
1. [número + perda invisível]
   Fala: "Você perde trezentos reais por dia e nem percebe."
   Tela: Você perde *R$ 300* por dia
2. [contrário]
   ...
```

Três variantes que são a mesma ideia com sinônimos não são três variantes. Varie o MECANISMO.

Na fala, número vai por extenso ("trezentos reais"); na tela, em algarismo ("R$ 300"). A voz sintética lê melhor assim.

## Como auditar (modo auditoria)

Dê o veredito por assassino, **citando as palavras exatas** que causaram a falha, e reescreva.

```
AUDITORIA DO HOOK: "sua marmita está te atrapalhando, deixa eu te explicar por quê"
  Atraso:       FALHA: "deixa eu te explicar por quê" adia a resposta
  Confusão:     ok
  Não é comigo: ok ("sua")
  Tanto faz:    FALHA: não há contraste; qual é o A contra o B?
  Reescrita: "Sua marmita de domingo é o motivo de você desistir na quinta. O conserto não é mais disciplina: é preparar menos."
```

Nunca aponte falha sem citar as palavras. Nunca reescreva mudando a promessa.

## Aberturas proibidas

Sempre caem, porque só gastam o tempo do assunto: "Oi gente", "Fala pessoal", "Hoje eu vim falar de", "Nesse vídeo eu vou", "Deixa eu te explicar", "Vamos falar sobre", "Você não vai acreditar", "Espera até ver isso", "Ninguém fala sobre isso" (sem dizer o quê), "Você sabia que" seguido de fato morno, e CTA na abertura ("Comenta X para..."). CTA fecha, não abre. O validador do motor avisa quando o roteiro começa com uma delas.

## Checklist (todo hook, antes de seguir)

- [ ] O assunto está claro em 2 segundos?
- [ ] Dá para entender de primeira, sem reler?
- [ ] Fala com "você" em cima de uma dor que a pessoa já sente (ou tem a virada para "você" no próprio hook)?
- [ ] Tem contraste A contra B que abre uma pergunta de verdade?
- [ ] O body vai ENTREGAR o que o hook promete? (hook que promete e não entrega derruba a retenção no meio)
- [ ] A promessa cabe no que o produto prova? (sem número inventado, sem cura, sem ganho garantido)
- [ ] A tela tem até 7 palavras e uma em destaque?

## Erros comuns

| Erro | Por que falha |
|---|---|
| Choque acima do que dá para acreditar | contraste só funciona dentro do que a pessoa aceita; "o truque que os médicos odeiam" nasce morto |
| Hook para todo mundo | não para ninguém; nomeie a pessoa ("se você recomeçou cinco vezes") |
| Polir a gramática até endurecer | hook falado tem ritmo de fala; leia em voz alta |
| Contraste oco ("não é sobre tática, é sobre mentalidade") | o B precisa ser concreto: um número, um caso, um mecanismo |
