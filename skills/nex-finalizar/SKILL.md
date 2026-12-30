---
name: nex-finalizar
description: Fecha um vídeo do nex-video-gen e conduz o que vem depois, oferecendo três caminhos (finalizar e liberar um novo vídeo, ajustar o vídeo atual, ou criar variações de hook, body, CTA, formato, nicho ou persona) e refazendo só as etapas que cada mudança exige. Use logo depois de entregar um vídeo no /novo-video e quando o usuário disser "ficou bom, fecha", "muda só o começo", "troca o CTA", "quero outra versão", "variações", "testar outro hook", "outro formato", "versão para outro público" ou "teste A/B".
---

# nex-finalizar

O projeto é montado em peças (hook, body e CTA separados no roteiro e na voz): trocar uma custa uma fração de refazer tudo.

```bash
nex() { python3 "<pasta base desta skill>/scripts/nex.py" "$@"; }   # repita esta linha em cada chamada do terminal
nex status <projeto>
```

Depois que o usuário viu o vídeo, pergunte:

> **O que fazemos agora?**
> 1. **Finalizar**: está aprovado; fecho este.
> 2. **Ajustar**: mudar algo neste mesmo vídeo.
> 3. **Criar variações**: versões novas para testar (hook, body, CTA, formato, nicho ou persona).

## 1. Finalizar

`nex concluir <projeto>`. Entregue o MP4 (de novo, se a conversa andou muito), a legenda do post (2 ou 3 linhas no tom do vídeo, sem promessa que ele não fez) e uma sugestão do que testar depois.

## 2. Ajustar

Pergunte "O que você quer mudar?" e refaça **só** o que o pedido exige:

| Mexe em… | Refazer | Voz |
|---|---|---|
| texto de tela, tipo de cartão, destaque | roteiro (só a tela) → aprovar → fotos → render | zero |
| cores, legenda, trilha, formato de texto | estilo ou formato → fotos → render | zero |
| uma passagem da animação, ou um clipe | ela e a ligação com as vizinhas → tiras → render | zero |
| a cena inteira ("está parado", "cara de slide") | `CENA.md` → mapa → rascunho → amostra → produção | zero, se a fala fica |
| fala de uma parte | roteiro → validar → aprovar → voz só daquela parte → sincronizar → render | só a parte |
| a voz (outra pessoa, outro ritmo) | voz inteira → sincronizar → tempos → render | inteira |
| ângulo, persona, a ideia do vídeo | é variação (3) | - |

Diga o custo antes: "Isso muda a fala do começo, então gero de novo só esse áudio. Pode?" Guarde a versão anterior (`saida/video.mp4` → `saida/video-v1.mp4`). Depois, `nex status <projeto>` confirma que nada ficou desatualizado. Mudar formato ou `estilo.json` derruba a amostra aprovada. Mostre e volte à pergunta. Vídeo longo se corrige cena por cena, pela **nex-longo**; vídeo no tempo da música, pela **nex-musica**.

## 3. Variações

Pergunte o eixo (**criativo:** hook, body, CTA, formato; **público:** nicho, persona) e quantas. Para texto, ofereça primeiro o que ficou guardado em `opcoes.md`, no formato de `../nex-roteiro/references/escolha.md`.

```bash
nex variacao <projeto> hook      # cria a pasta irmã ...--v2-hook e diz o que refazer
```

| Eixo | Leva junto | Refaz | Voz |
|---|---|---|---|
| **hook**, **body** ou **cta** | brief, roteiro e o áudio das outras partes | os blocos dessa parte, com ideia diferente → validar → aprovar → voz dela → sincronizar → imagem dela | só a parte |
| **formato** | tudo, com os tempos | a cena adaptada ao novo formato → amostra → render | zero |
| **nicho** | produto | briefing a partir do nicho e o resto do fluxo, com cena nova | inteira |
| **persona** | produto e nicho | idem, a partir da persona | inteira |
| **angulo** | produto, nicho e persona | o próximo de `angulos.md` (**nex-angulo**) e o resto do fluxo, com cena nova | inteira |

- **O mundo é o mesmo:** em hook, body e CTA o comando já leva `CENA.md`, `EDICAO.md` e as cenas do estúdio. Muda a entrada, o meio ou o fim, e a ligação com o que ficou. Com voz nova numa parte, rode `nex estudio-sinc` e acerte os tempos seguintes pelo novo `PLANO.md`.
- **Uma variável por vez**, ou o teste não diz o que funcionou. O resto fica idêntico.
- **Diferente de verdade:** outra ideia de entrada, outro caminho de body, outro tipo de pedido. Sinônimo não é variação. Leia antes o original e as variações irmãs; `brief.anterior` guarda o que valia.
- **Formato de texto:** `nex quadros <projeto> --formato <id>` mostra antes; `nex render <projeto> --formato <id>` grava `video-<id>.mp4` sem criar pasta.
- **Pediram dez:** faça três, mostre, ajuste o rumo, depois as outras. Dezenas de anúncios combinando aberturas, meios e finais: **nex-campanha**.

Cada variação passa pelos mesmos portões do original. Ao entregar um lote, mostre uma tabela com vídeo, o que muda e arquivo, dizendo o que cada um testa ("v2-hook: abre pela perda; v3-hook: abre pela comparação"). Sugira como testar em uma linha (mesmo público e orçamento; retenção nos 3 primeiros segundos para hook, clique para CTA) e não prometa qual ganha.

Comando falhou: `../novo-video/references/consertos.md`.
