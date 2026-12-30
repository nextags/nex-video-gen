# Entonação: como preparar o texto para a voz (ElevenLabs e parecidas)

A voz sintética não lê intenção: lê pontuação. O mesmo texto com pontuação diferente sai com outra atuação. Este guia serve tanto para o roteiro de colar no site quanto para o campo `fala` usado pela API.

## 1. Pontuação é direção de ator

| Você escreve | A voz faz |
|---|---|
| Ponto final | pausa completa, tom desce |
| Vírgula | meia pausa |
| Reticências… | hesita, cria suspense |
| Interrogação | sobe no fim |
| Exclamação | mais energia (use pouco: três seguidas viram grito) |
| Frase curta depois de uma longa | peso na curta |
| Quebra de linha | respiro maior entre ideias |

A pontuação acompanha o texto aprovado, escrito pelo padrão de `../../nex-roteiro/references/escrita.md`. Para mudar a atuação, ajuste a pontuação sem picar a frase.

- **Hook**: o assunto vem no começo, sem pausa antes dele.
- **Virada do "mas"**: vírgula ou ponto antes. "Você faz tudo certo, mas mesmo assim a venda não vem."
- **Número importante**: deixe no fim da frase. "Quem vai embora sem pagar são sete em cada dez."
- **CTA**: sem exclamação dupla.

## 2. Ênfase

- MAIÚSCULAS em UMA palavra dão ênfase em vários modelos ("Você perde TREZENTOS reais"). Teste: em alguns ela soletra. Uma por frase, no máximo.
- Mais confiável que maiúscula: pôr a palavra no fim da frase ou sozinha depois de um ponto.

## 3. O que a voz erra (conserte no texto)

| Problema | Escreva assim |
|---|---|
| Números | por extenso: "trezentos reais", "setenta por cento", "dois mil e vinte e seis" |
| Siglas | como se fala: "pê-dê-efe", "cê-ene-pê-jota"; siglas que se leem como palavra ficam (Pix, Enem) |
| Palavra estrangeira | grafia aportuguesada do som, ou troque ("e-commerce" costuma sair bem; "checkout" teste) |
| Símbolos | por extenso: "por cento", "reais", "arroba" |
| Abreviações | por extenso: "por exemplo", não "p. ex." |
| Nome de marca difícil | escreva o som e teste só essa frase |

## 4. Tags de entonação (só nos modelos que aceitam)

Modelos mais novos e expressivos (na tabela do motor, a opção `elevenlabs-v3`) entendem marcações entre colchetes no meio do texto. Os outros (Multilingual v2, Flash, Turbo) **leem a tag em voz alta**: neles, use a versão sem tags.

As tags funcionam melhor em inglês, mesmo com o texto em português:

| Quero | Tag |
|---|---|
| animado | `[excited]` |
| sussurro, segredo | `[whispers]` |
| sério | `[serious]` |
| curioso | `[curious]` |
| riso leve | `[laughs]` ou `[chuckles]` |
| suspiro | `[sighs]` |
| pausa | `[pause]` ou `[short pause]` |

Como usar: uma tag no começo da frase que ela afeta; no máximo uma a cada duas ou três frases; nunca duas emoções opostas seguidas. No `roteiro.json`, ponha no campo `entonacao` do bloco (`"entonacao": "excited"`); o comando `colar` monta a versão com tags e a versão sem. Os nomes e o suporte de tags mudam entre versões do modelo: se uma tag for lida em voz alta, tire.

## 5. Configuração sugerida no site

| Ajuste | Para anúncio/hook forte | Para explicação calma |
|---|---|---|
| Estabilidade | 35-45% (mais atuação) | 50-65% |
| Semelhança | 75% | 75% |
| Estilo / exagero | 20-40% | 0-15% |
| Velocidade | 1.05-1.15 | 1.0 |

Estabilidade baixa demais faz a voz mudar de humor no meio; alta demais deixa monótona. Gere o **hook duas ou três vezes** e escolha a melhor tomada: é a parte que mais pesa e a mais barata.

## 6. Roteiro de teste rápido (antes de gastar no body)

1. Gere só o hook.
2. Ouça: o assunto ficou claro nos dois primeiros segundos? A ênfase caiu na palavra certa?
3. Ajuste pontuação, não configuração, primeiro.
4. Só então gere body e CTA com a mesma voz e os mesmos ajustes.

## 7. Entregando o texto ao usuário (caminho de colar)

Mande assim, uma parte por mensagem ou bloco, pronta para copiar:

```
HOOK (cole, gere, baixe como hook.mp3)
Você perde trezentos reais por dia e nem percebe.
```

Diga a voz indicada, o modelo e os quatro ajustes da tabela. Peça os arquivos de volta com os nomes `hook`, `body` e `cta`.
