# O fluxo, etapa por etapa

```
pedido e referência → ângulo → CENA → formato e motor → roteiro escrito com a imagem → voz
→ rascunho em movimento → amostra aprovada → produção → revisão
```

| # | Etapa | Skill | Sai | Segue quando |
|---|---|---|---|---|
| 0 | Checagem | novo-video | projeto criado ou retomado | `doutor` sem `!!` |
| 1 | Pedido e referência | nex-briefing (+ nex-referencia) | `brief.json`; com referência, a lógica dela e as peças marcadas | o assunto e o público estão claros |
| 2 | Ângulo | nex-briefing (+ nex-angulo) | ângulo, ação final e orientação visual (cores, letras, estilo) | gravados no `brief.json`; a cara veio do usuário, da marca ou da referência |
| 3 | Cena | nex-direcao | `CENA.md`, até uma página | as oito decisões tomadas (trabalho interno) |
| 4 | Formato e motor | nex-briefing | `formato` no `brief.json` | ele serve à cena; se o usuário já tinha escolhido, a cena se adaptou |
| 5 | Roteiro | nex-roteiro | 5 hooks, 2 versões, `roteiro.json` | validação sem erro **e** aprovação do usuário |
| 6 | Voz | nex-audio | `audio/voz.wav`, `tempos.json` | custo visto antes, se for paga; tempos gravados. O tratamento de estúdio entra sozinho na mixagem |
| 7 | Rascunho em movimento | nex-direcao | `EDICAO.md` e o filme com formas simples | passou na lista de `cena.md` (trabalho interno) |
| 8 | Amostra de 5 a 7 s | nex-direcao | `saida/amostra-N.mp4` | aprovada pelo usuário |
| 9 | Produção | nex-video | `saida/video.mp4` | QA lido |
| 10 | Revisão | nex-direcao | correções, até 3 rodadas | tiras e crítico de fora sem reprovação |
| 11 | Finalização | nex-finalizar | concluído, ajuste ou variação | escolha do usuário |

Pessoa gravada, marca real ou referência em vídeo: a nex-edicao acompanha da etapa 1 à 10.

## Os outros caminhos

A `novo-video` decide pelo pedido. Todos passam pela mesma cena, pelo mesmo rascunho em movimento e pela amostra aprovada; muda o que vem em volta.

| Caminho | Skill | O que é próprio dele |
|---|---|---|
| vídeo longo, 16:9 | nex-longo, com nex-canal, nex-roteiro-longo, nex-pessoa e nex-telas | `longo produzir` diz a próxima etapa; a amostra traz um trecho de cada tipo de cena; a entrega leva capítulos, título, descrição, miniaturas e cortes |
| muitos anúncios | nex-campanha | um piloto aprovado, depois as peças (aberturas, meios e finais); a matriz é montada sem render novo, e os números voltam para a rodada seguinte |
| música na base | nex-musica | a faixa é medida, cortada e só então vem o mapa; saem uma versão com música e outra sem |
| imagem por IA | nex-gerar | entra só no que a cena pede; cada item tem o preço aprovado antes |

## O carrossel

```
marca, uma vez → 5 capas → 2 versões do texto → 3 direções visuais (só na primeira vez) → exemplo aprovado → os outros cartões → revisão → entrega
```

| # | Etapa | Skill | Sai | Segue quando |
|---|---|---|---|---|
| 1 | Perfil | novo-carrossel | `perfil.json`: quem publica, persona, objetivo, voz e contato | uma vez por marca; depois, só o tema |
| 2 | Texto | nex-carrossel-texto | 5 capas e 2 versões em `opcoes.md`; a escolhida em `carrossel.json` | o usuário disse "avançar" |
| 3 | Design system | nex-carrossel-arte | a capa em 3 direções; a escolhida vira `sistema.json` | uma vez por marca; fica preso |
| 4 | Exemplo | nex-carrossel-arte | a capa e o cartão com mais texto, em imagem final | aprovado pelo usuário; viram referência para os próximos |
| 5 | Os outros cartões | nex-carrossel-arte | as imagens, a conferência do texto escrito e a folha | revisados um a um e aprovados |
| 6 | Entrega | novo-carrossel | imagens numeradas, `legenda.txt`, `texto-alternativo.txt` e, no LinkedIn, o PDF | ajuste, outra versão ou próximo tema |

As imagens saem pelo Codex/ChatGPT, na conta de quem usa. No Claude, o comando chama o Codex do computador; dentro do Codex, ele gera com a própria ferramenta. Cada versão é um arquivo novo: dá para voltar a qualquer uma.

## O que cada mudança obriga a refazer

| Mudou | Cena | Roteiro | Aprovação | Áudio | Sincronia | Render |
|---|---|---|---|---|---|---|
| texto de tela, destaque, botão | não | sim | sim | não | não | sim |
| cores, legenda, trilha | não | não | não | não | não | sim |
| formato ou motor | adaptar | os campos do formato | sim | não | não | amostra e sim |
| a cena, com a mesma fala | sim | não: a mudança vai no `EDICAO.md` | não | não | não | rascunho, amostra e sim |
| fala do hook, do body ou do CTA | a passagem dela | sim | sim | só a parte | sim | sim |
| uma passagem da animação ou um clipe | não | não | não | não | não | ela, a ligação com as vizinhas e sim |
| voz (outra voz ou tomada) | não | não | não | tudo | sim | sim |
| nicho, persona ou ângulo | sim | sim | sim | tudo | sim | sim |

`nex.py status <projeto>` diz o que falta no roteiro, na voz e no vídeo; a cena e o rascunho são conferidos por quem dirige.
