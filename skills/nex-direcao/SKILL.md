---
name: nex-direcao
description: Dirige um vídeo de animação antes de qualquer cena ser escrita, produzindo o tratamento (obra de referência, três estruturas candidatas, lista de planos com enquadramento e movimento de câmera, mapa de deixas, tabela de som, desenho da legenda), a prova do visual em um quadro, e a revisão final por um crítico que não viu a produção. Use entre o roteiro e o vídeo nos formatos de estúdio, sob medida e motores extras do nex-video-gen, e quando o usuário pedir "dirige esse vídeo", "tratamento", "storyboard", "lista de planos", "desenho de som", "deixa o vídeo com cara de profissional" ou reclamar que o vídeo está "parado", "sem ritmo" ou "com cara de slide".
---

# nex-direcao

```
 roteiro aprovado
      │
      ▼
 1. OBRA DE REFERÊNCIA ── o que aprender · o que NÃO levar
 2. TRÊS ESTRUTURAS ───── escolhe uma e diz por quê
 3. LISTA DE PLANOS ───── enquadramento · ângulo · movimento · duração · POR QUÊ
 4. MAPA DE DEIXAS ────── em que palavra cai cada corte, ação, som e legenda
 5. TABELA DE SOM ─────── ambiente · efeitos por ação · estado da música · 2 silêncios
 6. LEGENDA E TÍTULOS ─── a letra faz parte do estilo
      │
      ▼  TRATAMENTO.md
 7. PROVA DO VISUAL ───── UM quadro, o mais difícil, com o código de verdade ─► usuário aprova
      │
      ▼  (produção: skill nex-video)
 8. REVISÃO ───────────── folhas de contato · tiras de 0,2 s · crítico novo · UMA rodada de consertos
```

Você é o diretor, não uma demonstração de tecnologia. Um filme é julgado nesta ordem: **som, ritmo, câmera, direção** (atuação, encenação, arco). Quadro bonito é só o ponto de partida. Esta skill existe porque um roteiro bom animado sem direção vira slide com movimento.

## Primeiro uso

```bash
NEX="python3 <pasta base desta skill>/scripts/nex.py"
$NEX status <projeto>          # roteiro aprovado; idealmente voz e tempos prontos
$NEX sons                      # os efeitos sonoros disponíveis
```

O tratamento vai em `<projeto>/TRATAMENTO.md`. Modelo comentado e exemplo preenchido: `references/tratamento.md`. Regras de ofício com números: `references/oficio.md`. Barra de qualidade para conferir as fotos (personagens, ritmo, câmera, transições, b-roll, lettering, efeitos, som): `../nex-video/references/qualidade.md`. Nos formatos prontos `dialogo-3d` e `nanquim` o tratamento é curto: a direção já está no formato, e o seu trabalho é conferir o roteiro contra essa barra.

## 1. Obra de referência

Antes de escrever, escolha uma ou duas obras (filme, abertura, jogo, anúncio) que sejam a régua para ESTE estilo e ESTE assunto. Se o usuário mandou um vídeo de referência, ele é a régua. Escreva:

- **O que aprender:** composição, ritmo de corte, gramática de câmera, lógica de cor, estrutura da trilha.
- **O que não levar:** personagens, desenhos, melodias, planos específicos, logotipos, fontes.

A referência levanta a qualidade mais do que qualquer regra abaixo.

## 2. Três estruturas

Escreva três formas possíveis em poucas linhas cada (uma jornada só; antes e depois; contagem regressiva; lista que vira; pergunta e resposta; um dia na vida) e escolha uma dizendo por quê. A primeira ideia que vem para um estilo costuma ser o clichê dele.

Toda estrutura respeita: **um assunto, um objetivo, uma virada**; gancho nos 3 primeiros segundos; **um final que ecoa o começo**; e **um movimento que só este meio faz** (a dobra que vira transição, o cartão que vira tela, a peça que encaixa), posto no pico emocional.

## 3. Lista de planos

Para cada plano: **enquadramento** (aberto, inteiro, médio, close, detalhe), **ângulo**, **movimento de câmera** (aproximar, afastar, panorâmica, travelling, grua, zoom, foco que troca), **duração** e o **porquê**. Metas:

- Pelo menos **quatro movimentos de câmera diferentes** no filme e mudança real de enquadramento entre planos vizinhos.
- **Um plano-assinatura** que a pessoa lembra (um plano contínuo, uma revelação de escala, uma transição feita do próprio meio).
- **Transições dentro do meio**, numa gramática só. Fade e corte seco por padrão são preguiça.
- No momento-chave o assunto ocupa **pelo menos um terço da altura** do quadro, com silhueta legível.
- Planos de 2 a 6 s; nenhum acima de ~7 s. Fala longa = dois planos (um aberto, um detalhe), com a voz contínua por cima do corte.

## 4. Mapa de deixas

Uma tabela com o segundo exato (tirado dos tempos da voz, no `PLANO.md`) de cada corte, ação-chave, efeito sonoro e entrada de texto. A imagem obedece a essa grade; nada é "mais ou menos ali".

- **Varie o passo:** alterne rápido e lento, tenha UMA aceleração ou desaceleração clara e UM respiro (plano longo ou pausa). Filme de velocidade uniforme fracassou.
- Uma ação, um som, um corte; mas não corte em toda batida. Deixe tempo para ver.
- **Tempo de leitura:** texto fica parado na tela, depois de entrar, por pelo menos (letras ÷ 15 + 1,5) s; legenda nunca menos que a fala + 0,6 s; cartela de título, 4 s. Rápido se faz com menos palavras por tela, não cortando antes de a pessoa ler.
- Falha e piada precisam de tempo para serem entendidas.

## 5. Tabela de som

Para cada seção: o **ambiente** (sala, rua, vento), os **efeitos** amarrados às ações e o **estado da música**. Regras:

- **Toda ação visível tem som**, do material certo (papel, madeira, metal e vidro soam diferente).
- **Três camadas:** ambiente, efeitos, música. A música abaixa sob a voz e sob os efeitos-chave.
- **Pelo menos dois silêncios de verdade**, antes da virada ou do pico. O primeiro som depois do silêncio é um dos mais importantes do filme.
- **Som como transição** ao menos duas vezes: o som da cena seguinte entra antes do corte, ou o da anterior atravessa o corte.
- Nada de "piano e cordas" genérico: a trilha usa os timbres do estilo.

Na prática: a tabela vira `<projeto>/sons.json` (`[{"t": 3.72, "som": "pop", "ganho": 0.5, "pan": -0.3}]`), e `$NEX som <projeto> [--trilha arquivo]` gera a mixagem com voz, efeitos e trilha em −14 LUFS. Trilha só de arquivo que o usuário tenha direito de usar.

## 6. Legenda e títulos

A letra faz parte do estilo: família, peso, caixa, onde fica, quantas palavras por vez, como marca a palavra dita, como entra. Nunca cobre o assunto. Se o vídeo tem legenda, exporte também o `.srt` (`$NEX srt <projeto>`).

## 7. Prova do visual: um quadro

Antes de produzir o filme, renderize **UM quadro, o mais difícil**, com o código de verdade (não um esboço). Com personagem: uma folha de modelo (frente, lado, 3-4 expressões, 2-3 poses). Critique por escrito contra a referência e mostre ao usuário. **Uma aprovação aqui** vale mais do que dez ajustes depois. Depois dela, construa o filme inteiro sem parar para perguntar.

## 8. Revisão antes de entregar

1. **Folhas de contato:** um quadro a cada 1-2 s, duas passadas completas.
2. **Tiras de 0,2 s** nas ações-chave (mão que entrega, queda, impacto): `$NEX estudio-fotos <projeto> <motor> 3.0-4.0`.
3. **No arquivo final:** `$NEX qa <projeto>` (volume, tela preta, tela parada).
4. **Um crítico novo.** Se a sessão tiver subagentes e o usuário concordar em usá-los, peça a um agente que NÃO viu a produção para assistir às folhas e devolver problemas em ordem de gravidade, com o segundo de cada um. Sem subagente, faça você a crítica por escrito seguindo `references/oficio.md`, item por item, como se o filme fosse de outra pessoa.
5. **Uma rodada de consertos.** Conserte tudo o que a revisão achou de uma vez, confira de novo, entregue. O que sobrar de grande, diga ao usuário em uma linha.

Diga na entrega o que você conferiu e o que não tem como conferir (você não ouve o áudio: peça ao usuário para ouvir uma vez com som).

## As falhas mais comuns

| Falha | Conserto |
|---|---|
| assunto pequeno, longe ou colado na borda | aproxime; um terço da altura no momento-chave |
| escuro demais ou cor sobre a mesma cor | contraste; confira no tamanho de celular |
| legenda cobrindo o assunto | suba o assunto ou mova a legenda |
| piada ou falha rápida demais | segure meio segundo a mais |
| quadro vazio na transição | a transição é desenhada, não um buraco |
| personagem que desliza em vez de atuar | antecipação, ação, acompanhamento em todo gesto |
| pose que troca de uma vez | interpole com curva; nunca troque pose dentro de um `if` |
| "ar morto" | algo muda visivelmente a cada segundo |
| elementos que só aparecem em fade | faça entrar do jeito do meio: encaixar, cair, desenhar-se |
| o mesmo personagem diferente de plano para plano | uma função só desenha o personagem |
| filme igual à demonstração do motor | pelo menos 4 de 6 diferentes: estrutura, abertura, plano-assinatura, caminho da câmera, forma da trilha, final |

## Linhas vermelhas

- Referência ensina gramática. Não se copiam personagens, desenhos, melodias, planos, logotipos ou fontes.
- Obras, jogos, marcas, mascotes e pessoas reais não entram no filme, a não ser que sejam do usuário ou ele tenha o direito de usar. Senão, desenhe um equivalente fictício.
- Material do usuário (logo, foto, filmagem) entra quando ele diz que tem o direito.
- Mapas: sem fronteiras, a menos que o filme seja sobre elas.

## Checklist

- [ ] `TRATAMENTO.md` com as seis partes.
- [ ] Quatro movimentos de câmera, um plano-assinatura, uma virada, um final que ecoa.
- [ ] Toda ação com som; dois silêncios; `sons.json` escrito.
- [ ] Um quadro de prova aprovado pelo usuário antes da produção.
- [ ] Folhas, tiras e QA conferidos; uma rodada de consertos feita.
