---
name: nex-video
description: Produz o vídeo curto do nex-video-gen (vertical 1080x1920; no estúdio sob medida, também 16:9 e 1:1) em animação de estúdio (2D ou 3D), clipes rápidos ou texto animado, a partir do roteiro, da voz e dos tempos do projeto; faz fotos de conferência, render, QA e entrega. Use na etapa de vídeo do /novo-video e quando o usuário disser "gera o vídeo", "renderiza", "anima", "faz em 3D", "desenho animado", "boneco-palito", "vídeo de diálogo com a IA", "estilo nanquim", "quero ver como ficou", "troca o formato", "prévia", "põe música" ou "tira a legenda".
---

# nex-video

Desenha o que a `CENA.md` e o mapa decidiram. Roteiro, voz e tempos são os mesmos em todo motor; muda quem desenha.

```bash
nex() { python3 "<pasta base desta skill>/scripts/nex.py" "$@"; }   # repita esta linha em cada chamada do terminal
nex preparar                                      # uma vez por computador: three.js, GSAP e navegador (Node 18+)
nex estudio <projeto> <motor> [--formato <nome>]  # abre o estúdio com roteiro, voz e tempos; escreve PLANO.md
nex estudio-fotos <projeto> <motor> 1.5,6.8       # fotos com a área segura marcada; 3.0-4.0 = uma a cada 0,2 s
nex estudio-sinc <projeto> <motor>                # depois de mudar a voz
nex estudio-render <projeto> <motor>              # saida/video.mp4
```

## Leia só a linha do seu formato

| Formato | Motor | Antes da primeira cena |
|---|---|---|
| `sob-medida`, do zero ou recriado | `sobmedida`; `cena3d` se a cena pede lugar, luz e matéria | `../nex-recriar/references/motor-sob-medida.md` (do zero, basta ele, não a skill inteira). Com pessoa gravada ou interface, também `motores/sob-medida/kit/LEIA.md` |
| `palito`, `cartoon-3d`, `desenho-2d`, `desenho-3d` | `palito`, `cartoon3d`, `desenho` | `references/estudio.md`, que diz as seções do guia do motor |
| `mesa-de-papel`, `linha-acesa`, `dialogo-3d`, `nanquim`, `palavra-atras`, `edicao-ao-vivo`, `painel-escuro` | `sobmedida --formato <nome>` | o `FORMATO.md` em `formatos/sob-medida/<nome>/` |
| formato que o usuário salvou | `sobmedida --formato <nome>` | o `FORMATO.md` do estúdio aberto |
| texto animado | nenhum | `../nex-roteiro/references/cenas.md` (campos e comandos) |
| um clipe rápido | nenhum | `references/clipes-rapidos.md` |
| `extra:<id>` | de fora | `references/motores-extras.md` |

Os caminhos `motores/` e `formatos/` partem da raiz do repositório.

## O trabalho

1. **Rascunho em movimento**, pela passagem mais difícil, e depois **amostra**: **nex-direcao**, seções 3 e 4.
2. **Produção:** uma passagem de cada vez, já ligada à anterior. Confira em tiras, não só em fotos.
3. **Render e `nex qa <projeto>`.** Resolva cada `[!!]` ou explique ao usuário em uma linha.
4. **Revisão:** **nex-direcao**, seção 5. Envie o MP4 e siga para a **nex-finalizar**.

Medidas de letra, som e cor: `../nex-edicao/references/oficio-edicao.md` (consulta). Comando falhou: `../novo-video/references/consertos.md`.

## Som e legenda

Regra: **nex-direcao**, seção 2. Efeitos com `--sfx`, de som livre achado com `nex material <projeto> som "camera shutter"` (seção 5 da **nex-edicao**); música com `--trilha` (abaixa sozinha sob a fala; `trilha_volume` no `brief.json` muda o nível). `nex som <projeto> --trilha musica.mp3` monta só a mixagem (`saida/mix.wav`), para ouvir antes.

**Legenda:** os formatos de texto têm a deles. No estúdio sob medida ela entra em três casos: o usuário pediu, a fala não se entende sem ela, ou é uma pessoa falando em vídeo em pé. Neste último, 2 a 4 palavras sobre o peito, na mesma altura do começo ao fim e abaixo do queixo até no plano mais fechado. Segue o visual da cena e nunca cobre rosto nem objeto; mão que passa por ela pede contorno na letra, não mudança de lugar. `nex srt <projeto>` exporta o arquivo, e a plataforma põe a dela por cima.
