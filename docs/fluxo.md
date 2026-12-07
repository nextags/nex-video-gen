# O fluxo, etapa por etapa

| # | Etapa | Skill | Entra | Sai | Portão para seguir |
|---|---|---|---|---|---|
| 0 | Checagem | novo-video | - | ambiente ok, projeto escolhido | `doutor` sem `!!` |
| 1 | Modo | novo-video (+ nex-referencia) | "do zero" ou referência | projeto criado; no modo referência, peças marcadas | o usuário escolheu o modo |
| 2 | Briefing | nex-briefing (+ nex-angulo, nex-hook) | respostas do usuário | `brief.json` com 8 campos | 8 campos preenchidos |
| 3 | Roteiro | nex-roteiro | brief | `roteiro.json`, `roteiro.md` | validação sem erro **e** aprovação |
| 4 | Áudio | nex-audio | roteiro aprovado | `audio/voz.wav`, `tempos.json` | voz corresponde ao texto; tempos gravados |
| 5 | Vídeo | nex-video | roteiro + tempos | `saida/video.mp4`, folha, QA (por estúdio de animação, clipes rápidos ou texto animado) | QA lido; usuário viu |
| 6 | Finalização | nex-finalizar | vídeo entregue | concluído, ajuste ou variação | escolha do usuário |

## O que cada mudança obriga a refazer

| Mudou | Roteiro | Aprovação | Áudio | Sincronia | Render |
|---|---|---|---|---|---|
| texto de tela, destaque, botão | sim | sim | não | não | sim |
| formato, cores, legenda, trilha | não | não | não | não | sim |
| fala do hook | sim | sim | só o hook | sim | sim |
| fala do body | sim | sim | só o body | sim | sim |
| fala do CTA | sim | sim | só o CTA | sim | sim |
| um plano de animação ou um clipe | não | não | não | não | só aquele plano/clipe + render |
| voz (outra voz ou tomada) | não | não | tudo | sim | sim |
| nicho, persona ou ângulo | sim | sim | tudo | sim | sim |

`nex.py status <projeto>` aplica essa tabela sozinho e diz o próximo passo.
