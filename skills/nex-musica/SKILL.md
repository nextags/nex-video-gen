---
name: nex-musica
description: Edita vídeo que tem música na base (o "edit"). Recebe a faixa e o material (clipes, fotos, produto, fala), ouve a música, decide que história ela conta, corta a faixa para a duração, monta com o impacto no golpe e entrega com música, sem música e a faixa editada. Use quando o usuário mandar uma música, pedir "um edit", "no beat", "sincronizar com a música", "edit de carro", "edit de produto", "edit com fotos", "clipes no tempo da música", "letra na tela", "áudio de tendência", "música embaixo da fala" ou "cortar essa música para 15 s".
---

# nex-musica

A música dá o tempo; a história decide o que acontece nele; cor, letra e estilo vêm da orientação do usuário (**nex-briefing**, item 6). Sincronia sem história é demonstração.

**Leia primeiro `../nex-direcao/references/cena.md`.** Ela vale inteira; aqui está só o que a música acrescenta.

```
faixa e material → ouvir → CENA.md → trecho e mapa → rascunho em tiras → amostra aprovada → final
```

```bash
nex() { python3 "<pasta base desta skill>/scripts/nex.py" "$@"; }   # repita esta linha em cada chamada do terminal
nex novo "<nome curto>"                                             # o material vai para midia/
python3 -m pip install numpy scipy librosa soundfile                # uma vez
nex preparar --foto                                                 # só com fotos: profundidade
```

## 1. Ouvir

```bash
nex musica <projeto> analisar faixa.mp3        # --bpm N se ele ficar em dúvida
```

Leia `musica/ANALISE.md` e mande o `musica/confere.mp3` (um clique por batida) ao usuário: você mede, não ouve. Voz separada, letra e licenças: `references/ouvido.md` (consulta). A faixa do usuário se usa sem sermão; a que você escolher, só com licença comercial e crédito em `materiais.md`.

## 2. Procurar o verbo, não o assunto

Com clipes, procure a ação: algo que cai, abre, rasga, encosta. Com fotos, procure o detalhe que uma divide com a outra (a mesma taça, duas mãos, fumaça e vapor): a câmera vai até ele e sai dele na seguinte. O contato é o que se acende ou se revela na chegada. Um acontecimento visto por várias câmeras vale mais que dez bonitos. Assista a tudo: o detalhe que ninguém pediu costuma ser a história. Se um fato sustenta a edição, confirme na fonte.

## 3. Que história esta música conta

Escreva `CENA.md`, até uma página, com as oito decisões de `cena.md`. A música obriga a responder:

**O que a virada responde?** Ela é um fato que muda o sentido do que veio antes. Cubra o começo: se a virada não perder força, era só a imagem mais barulhenta.

**Que gesto o primeiro segundo deixa aberto?** Entre com ele em andamento e saia antes que termine: o dedo a um palmo da campainha, a cabine ainda no ar. A virada é o melhor lugar para fechar.

**Que gesto cada corte continua?** O corte sai no meio de um movimento e entra no meio do seguinte, para o mesmo lado ou no mesmo ponto da tela, em geral um pouco antes da batida.

**O que a batida toca?** O que encosta, quebra ou abre *dentro* do plano. Se todo tempo forte tem corte, nenhum tem impacto. Um só contato é o grande, e o efeito, se houver, é dele.

**O que se descobre quando tudo para?** O silêncio é onde alguém percebe. Ponha nele a imagem que mais revela, ou um som sozinho, e chegue correndo.

**O que fica diferente depois?** Mostre a consequência em quem a sofreu, e deixe a última imagem conversar com a primeira.

**Com fala:** a voz pergunta e a virada responde com uma ação que a voz não descreveu. A imagem pode chegar antes da voz, sair do rosto no meio da frase e voltar. A passagem nasce de algo que já está com a pessoa: o olhar, a mão, a luminária. A música desce sozinha sob a voz e volta na virada.

## 4. Trecho e mapa

```bash
nex musica <projeto> cortar --duracao 15                      # 3 opções, com motivo
nex musica <projeto> cortar --duracao 15 --virada-apos 5.1    # fala: vira depois da palavra
nex musica <projeto> cortar --compassos 18-22,final:2 --virada 22    # você escolhe
nex foto <projeto> olhar midia/*.jpg                          # coordenadas e zoom máximo
```

Escolha onde a história precisa da virada. Depois escreva `<projeto>/montagem.json`, um plano por ideia; o formato abre `motor/nexmotor/montagem.py`, na raiz do repositório.

| A edição pede | No mapa |
|---|---|
| corte no meio do gesto, contato na batida | `ate` onde o gesto manda (`"virada-0.2"`); `gesto` (segundo do clipe) cai em `golpe` |
| seguir, aproximar até virar outra coisa, recuar e mostrar o todo | `camera`: chaves de `zoom` e `foco`, cada uma com seu `passo` |
| correr, bater e assentar, congelar | `velocidade` em chaves em volta do golpe; `0` congela |
| a pessoa da fala em qualquer ponto | `"clipe": "fala"` (a boca fica na voz); `fala.em` atrasa a voz |
| foto viva | `camera` (a profundidade sai sozinha), `luz` que acende na batida, `vapor` onde já há fumaça, `nitido` que troca o foco, `atravessa` uma parede; marque `rostos`. Formato: `motor/nexmotor/foto.py` |
| ouvido tampado, silêncio, música que se aproxima | `recursos`, com motivo |
| o som verdadeiro da coisa | `som_real`, pouco e com motivo |

Passagem que o mapa não faz (várias imagens numa só, alguém atrás de uma porta) vira um clipe composto à parte. Se ele põe na foto algo que não estava lá, avise a pessoa. Ache o contato quadro a quadro: o gesto automático erra.

## 5. Rascunho, e reprove

```bash
nex montar <projeto> --rascunho
```

Sai o filme pequeno e a `saida/tira.jpg`, em 8 quadros por segundo: vermelho é corte, amarelo é golpe. O comando também diz onde o olho sai e entra em cada corte, o que ficou parado e o nível do som: abertura muda ou impacto fraco só aparecem ali.

Aplique "Reprove você mesmo" de `cena.md`, e mais:

1. Pare em 1,0 s. O que você quer saber? Sem resposta, a abertura é outra.
2. Tire o som. A virada ainda acontece na imagem?
3. Troque dois planos de lugar: se nada quebra, era lista.
4. Quem nunca viu o material entende o que mudou?

Falhou, refaça a ideia. Não conserte com efeito.

## 6. Amostra, final e entrega

```bash
nex montar <projeto> --amostra       # 6 s em volta da virada, com acabamento final
nex aprovar <projeto> amostra        # só depois do "avançar"
nex montar <projeto>                 # com música, sem música, a faixa editada e os relatórios, em saida/
```

Pergunte: **avançar, ajustar ou ver outra**. Sem o sim, o vídeo inteiro não sai.

Abra `golpes.jpg` (no quadro GOLPE já encostou ou já se revelou, e no anterior não?) e a tira final. Em `entrega.json`: golpe a até 1 quadro, -14 LUFS. Conta comercial pode ter faixa silenciada: a `sem-musica.mp4` resolve. Depois, `nex concluir <projeto>`.

Com fotos, letra, produto ou tendência, ou em dúvida: `references/exemplos.md` (consulta).
