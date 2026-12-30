# Formato sob medida: dialogo-3d

Conversa entre duas personagens em 3D low-poly com luz neon: **você** (uma pessoa) pergunta, **a IA** (um robô) responde. Cada fala é um plano; a câmera corta entre os dois cenários e abre para painéis de informação. Recriado da estrutura de um vídeo de referência de 79 s (16 planos, mediana de 3,9 s por plano). As personagens são desenho próprio: o mascote e o apresentador da referência não foram copiados, e não devem ser.

O filme inteiro sai do `roteiro.json`. Não é preciso mexer em código para fazer um vídeo novo.

## Como usar

No roteiro: `"formato": "sob-medida"`, `"formato_salvo": "dialogo-3d"`. Depois `nex.py estudio <projeto> sobmedida --formato dialogo-3d`, `estudio-sinc`, `estudio-fotos`, `estudio-render`.

### Campos do topo do roteiro

| Campo | O que faz |
|---|---|
| `personagens.voce` | `nome` (etiqueta da legenda), `pele`, `cabelo`, `cabelo_estilo` (cacheado, liso, coque, bone, careca), `roupa` |
| `personagens.ia` | `nome`, `cor` (corpo do robô), `olhos` |
| `capitulos` | 2 a 4 nomes curtos; viram a barra de capítulos embaixo |
| `chip` | texto do selo sobre a barra (a chamada do CTA, por exemplo "Comenta TESTE") |
| `no_ar` | `true` mostra o selo NO AR no alto |
| `tema` | cores: `neon1`, `neon2`, `amarelo` |

### Campos de cada bloco (uma fala = um plano)

| Campo | Valores | Para quê |
|---|---|---|
| `quem` | `voce`, `ia` | quem fala; decide o cenário, a etiqueta e a cor da legenda |
| `camera` | `close`, `medio`, `aberto`, `painel` | enquadramento. Sem o campo, o formato alterna sozinho |
| `emocao` | `neutro`, `feliz`, `surpreso`, `desconfiado`, `pensando`, `bravo` | rosto e postura de quem fala |
| `destaque` | lista de palavras da fala | ficam amarelas na legenda |
| `selos` | até 3 textos curtos | adesivos que estouram ao lado do rosto na palavra que os cita |
| `painel` | `{rotulo, canto, titulo, tipo, itens}` | b-roll de informação. `tipo`: `lista`, `cartoes`, `fluxo`, `numero`, `barras` |
| `capitulo` | índice em `capitulos` | acende o capítulo na barra |

## O que o formato já faz sozinho (não desligue sem motivo)

- **Personagens vivos**: piscam, respiram, a boca abre na palavra dita, os olhos seguem a conversa, a emoção muda com mistura suave entre poses.
- **Ritmo**: um corte por fala, empurrão lento de câmera dentro do plano, soco de zoom na entrada. Nenhum plano fica parado.
- **Legenda**: frase por frase, com a etiqueta de quem fala, palavra-chave em amarelo, serifada para contrastar com os painéis.
- **Som**: `window.SONS` vira `eventos.json`; efeito real só com `--sfx` (regra do som na nex-direcao).

## Regras de roteiro para este formato

O assunto e a virada da conversa são os da `CENA.md` do projeto; a conversa do vídeo de exemplo não é para copiar.

1. Cada fala é uma frase completa, de conversa. Fala longa demais para um plano vira dois blocos de quem fala, sem picar a frase.
2. É conversa: nenhuma das duas faz monólogo.
3. Painel só quando a fala tem algo que se vê melhor do que se ouve. Com mais de 4 itens não se lê.
4. A pessoa abre com a dúvida real do público (hook) e fecha com a decisão (CTA). A IA explica, nunca vende.
5. Emoção muda quando a informação muda: `desconfiado` na pergunta, `surpreso` na virada, `feliz` no resultado.
6. Duas vozes diferentes, uma por personagem (`skills/nex-audio/references/caminhos.md`, "Duas vozes").

## Cores
Fundo #0d020d · neon rosa #ff2fa0 · neon verde-água #27f5c8 · amarelo #ffc94a · você #7b5cff · IA #ff7a3d.

## Notas da conferência
Conferido por fotos em 8 planos (enquadramento, legenda, selos, painéis lista e fluxo, barra de capítulos). Cabelo cacheado e close passaram por duas rodadas de ajuste.
