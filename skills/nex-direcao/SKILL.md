---
name: nex-direcao
description: Dirige um vídeo antes de qualquer cena ser escrita, decidindo o que acontece, onde e como uma imagem vira a outra; depois da voz, conduz o mapa, o rascunho em movimento, a amostra de 5 a 7 s para aprovar e a revisão por um crítico que não viu a produção. Use antes do formato e do roteiro e entre a voz e o vídeo do nex-video-gen, e quando o usuário pedir "dirige esse vídeo", "tratamento", "storyboard", "lista de planos", "desenho de som", "deixa o vídeo com cara de profissional" ou reclamar que o vídeo está "parado", "sem ritmo" ou "com cara de slide".
---

# nex-direcao

```
pedido e referência → ângulo → CENA → formato e motor → roteiro escrito com a imagem → voz
→ rascunho em movimento → amostra aprovada → produção → revisão
```

A seção 1 vem antes do formato e do roteiro; as outras, depois da voz. `nex` é `python3 "<pasta base desta skill>/scripts/nex.py"`.

## 1. A cena (trabalho seu, sem pergunta ao usuário)

Leia inteira **`references/cena.md`**, a única página de princípios de imagem, e grave as oito decisões em `<projeto>/CENA.md`, em até uma página.

- **Assunto de fato:** confira numa fonte antes de inventar a imagem.
- **Com referência:** parta da lógica dela (o que acontece, o que carrega, como uma imagem vira a outra) e mantenha o estilo pedido.
- **Orientação:** cores, letras e estilo são os de `orientacao`, no `brief.json`; está vazia, volte à **nex-briefing**, item 6. Conflito com a sua ideia? Muda a ideia.
- **Formato pronto já escolhido:** leia o `FORMATO.md` dele, adapte a cena e diga em uma linha o que se perde.
- **Exemplo de motor ou formato ensina técnica.** O enredo, os objetos e a cena dele ficam lá.

Depois escolha o formato que serve à cena (**nex-briefing**, item 7). O rascunho confirma: se não couber, troque o formato, não a cena.

O usuário vê a cena em três linhas simples, junto dos hooks: o que acontece, onde, como termina. Uma quarta diz a cara: cores, letra, estilo e de onde vieram.

**A cena pede lugar, luz e matéria de verdade?** Use o kit de cena 3D (`nex estudio <projeto> cena3d`) e leia só `motores/cena3d/LEIA.md`, na raiz do repositório. Abra os exemplos dele antes de escrever o primeiro plano.

## 2. O mapa (`<projeto>/EDICAO.md`)

Uma linha por **passagem**, que pode atravessar várias frases: tempo · **o que muda, por causa de quê, e o que fica** · onde está o olho no fim · como vira a próxima · arquivos e som. Prenda à palavra falada só a virada; o resto da ação começa antes e termina depois. Exemplo preenchido: `../nex-edicao/references/mapa-exemplo.md` (consulta).

**Som:** só arquivo real, pouco, com motivo; a maioria das ações fica muda. Momentos em `<projeto>/eventos.json`: `[{"t": 3.1, "o_que_acontece": "a porta bate", "som_sugerido": "madeira seca", "forca": "media"}]`. O lugar também soa: chuva, rua, sala. Onde achar gravação livre e como ela entra: `../nex-edicao/SKILL.md`, "Som".

## 3. Rascunho em movimento (interno)

O filme inteiro com a voz e formas simples, nos lugares e tempos de verdade, para acertar cortes e revelações antes do acabamento.

```bash
nex estudio-render <projeto> <motor> --rascunho    # estúdio e sob medida, o filme inteiro
nex render <projeto> --rascunho                    # texto animado
node <raiz do repositório>/motores/cena3d/cena3d.mjs conferir <projeto>/estudio/sobmedida/web    # cena 3D, antes do rascunho: peça cortada, estourada ou no escuro
ffmpeg -i <mp4> -vf "fps=8,scale=216:-1,tile=8x5" <projeto>/saida/tira-%02d.jpg    # tiras, 5 s por folha
```

Passe nas tiras a lista "Reprove você mesmo" de `cena.md` e refaça até passar. O rascunho não vai para o usuário.

## 4. Amostra de 5 a 7 segundos (o usuário aprova)

O trecho que mais prova o resultado, com acabamento final: voz e, havendo arquivo real, música e sons. Tiras e lista de novo antes de mostrar.

```bash
nex amostra <projeto> [motor] --de 0 --ate 6 [--trilha musica.mp3] [--sfx]    # filme de fora do motor, já com o som: --arquivo filme.mp4
nex aprovar <projeto> amostra                       # só depois do "avançar"
nex aprovar <projeto> amostra --nao "o que pediu"
```

Envie o MP4 e pergunte: **avançar, ajustar ou ver outro caminho visual**. Sem amostra aprovada o motor não renderiza o vídeo inteiro. Vídeo longo: liste `tipos_de_cena` no `perfil` do `brief.json` e aprove uma de cada (`--tipo`).

## 5. Produção e revisão, até 3 rodadas

Produza com a **nex-video**, uma passagem de cada vez, sem cair abaixo da amostra. No vídeo pronto: `nex qa <projeto>`, tiras do filme inteiro e a mesma lista. Ponha três quadros ao lado da `orientacao`: cor, letra ou estilo que não está nela sai.

Quem produziu não julga. Com subagente (se o usuário aceitar), entregue as tiras a quem não viu a produção; com referência, a `saida/amostra-N-cego.jpg`, sem dizer qual é a nossa. Sem subagente, avalie como filme de outra pessoa. Cada problema: **segundo · o que se vê · o prejuízo · a correção**.

Na entrega, diga o que não pôde conferir. Você não ouve: peça ao usuário para assistir uma vez com som. Pessoa real aparece como ela é, sem fala ou ato alterado.
