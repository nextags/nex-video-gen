# Roteiro para os formatos prontos: dialogo-3d e nanquim

Nestes dois formatos o filme sai inteiro do `roteiro.json`: não há cena para programar. Por isso a qualidade do vídeo é decidida aqui. Cada campo que você deixa de preencher é um plano mais pobre na tela.

Modelos completos para copiar: `exemplos/dialogo-3d/roteiro.json` e `exemplos/nanquim/roteiro.json`. A lista de campos está em `formatos/sob-medida/<formato>/FORMATO.md`.

## dialogo-3d (você pergunta, a IA responde)

Duas personagens, um corte por fala. O público se vê na pessoa: ela faz a pergunta que ele faria, com a desconfiança que ele tem.

**Estrutura que funciona (8 a 16 falas, 25 a 80 s):**

| Parte | Quem | O que acontece | Campos que carregam o plano |
|---|---|---|---|
| hook | você | a dúvida real, com um número ou um "dá pra…?" | `emocao: desconfiado`, 1-2 `selos` com o problema |
| body 1 | IA | a resposta curta e surpreendente | `emocao: feliz`, `destaque` na palavra da virada |
| body 2 | você | "como?" (2 a 4 palavras; vira close) | `emocao: surpreso` |
| body 3 | IA | o passo a passo | `painel` tipo `lista` ou `fluxo`, 3 itens |
| body 4 | você | a objeção ("e se…?") | `emocao: desconfiado` |
| body 5 | IA | a prova | `painel` tipo `numero` ou `barras` |
| cta | você, depois IA | a decisão e a chamada | `emocao: feliz`; `chip` do topo repete a chamada |

**Regras:**
- Fala de 6 a 16 palavras. A IA nunca faz monólogo: se a explicação tem três partes, são três falas ou um painel.
- A pessoa fala como gente ("tá, mas e se o cliente xingar?"). A IA fala claro e curto, sem jargão e sem vender.
- Um painel a cada 2 ou 3 falas. O `titulo` do painel é a pergunta que ele responde; cada item tem até 5 palavras e contém uma palavra que a fala diz (é ela que dispara a entrada do item).
- `selos`: até 3 palavras cada, no máximo 2 por fala. São o b-roll do close.
- `capitulos`: 3 nomes de 1 ou 2 palavras (problema, método, resultado). Marque `capitulo` no bloco em que cada um começa.
- Varie `emocao` ao longo do vídeo. Oito falas em `neutro` é um vídeo morto.
- Personalize `personagens`: nome, cabelo e roupa da pessoa parecidos com a persona do brief; cor do robô na cor da marca. Nunca peça para copiar o mascote de uma empresa nem o rosto de alguém.

## nanquim (história em tinta)

Um narrador conta uma história com lição. Cada frase é um plano; as palavras aparecem na tela. Funciona com texto de ensaio: frases com imagem, ritmo e uma virada.

**Estrutura que funciona (8 a 30 planos, 30 a 150 s):**

| Momento | Tipo de plano | Personagem |
|---|---|---|
| abertura: a pessoa e o mundo dela | `paisagem` com `sol` e `letreiro` | `andando` |
| o peso: o que ela carrega | `objetos` (cada item é dito na fala) | sem |
| o dado que incomoda | `numero` | sem |
| a rotina que prende | `roda` | `pensando` |
| a virada: o que ela percebe | `icones` ou `texto` | `aponta` |
| a regra, o plano, a oferta | `cartaz` (com `preco` se houver) | sem |
| a cena humana | `baloes` | sem |
| fecho e chamada | `paisagem` com `casas` | `comemora` |

**Regras:**
- Escreva para o ouvido: frases de 8 a 16 palavras, concretas. "Aluguel, fornecedor, anúncio" rende três objetos caindo; "os custos são muitos" não rende nada.
- Nunca dois planos seguidos do mesmo `tipo`.
- `destaque`: uma ou duas palavras por plano, as que carregam o sentido. É o único vermelho no texto.
- Em `objetos` e `icones`, use nomes de ícone que existem (lista no FORMATO.md) e faça a fala dizer o rótulo.
- Um `letreiro` no máximo a cada 4 planos, com uma ou duas palavras.
- Mude a pose da personagem quando a história vira: quem começa `andando` e `pensando` termina em `comemora`.
- O `numero` precisa de fonte. Dado inventado derruba o vídeo inteiro.

## Antes de entregar o roteiro

- `nex.py validar <projeto>` acusa bloco sem `quem` ou sem `tipo`, fala longa e painel cheio.
- Leia em voz alta marcando o tempo: cada plano deve durar de 2,5 a 5 s. Menos que isso a letra não se lê; mais que isso o plano morre.
