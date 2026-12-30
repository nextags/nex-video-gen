---
name: nex-longo
description: Faz vídeo longo para YouTube (16:9), a partir de uma gravação da pessoa, de uma gravação de tela, de uma ideia ou do estilo de um canal, e entrega o MP4 com legenda, capítulos, título, descrição, miniaturas e cortes. Use quando o usuário pedir "vídeo longo", "vídeo pro YouTube", "edita essa gravação", "vídeo de 10 minutos", "faz um vídeo sobre X no estilo desse canal", "no minuto 3 está estranho" ou "troca essa parte" de um vídeo longo. Vídeo vertical curto é com a novo-video.
---

# nex-longo

```
pedido e material → canal (a cara) → CENA → roteiro → fala → direção escrita com a imagem
→ mapa → cenas → amostra aprovada → vídeo inteiro → conferência → entrega
```

A pessoa manda o material e poucas palavras. Você decide e mostra; ela aprova ou corrige.

```bash
nex() { python3 "<pasta base desta skill>/scripts/nex.py" "$@"; }   # repita esta linha em cada chamada do terminal
nex longo produzir <projeto> --gravacao v.mp4 [--tela t.mp4]        # ou  --ideia "..."  [--referencia link] [--canal nome]
nex longo produzir <projeto>                                        # a cada volta: o que está feito, a próxima etapa e o que falta
```

**Faça a etapa que ele apontar e rode de novo.** Ele guarda onde parou e confere os arquivos.

## Perguntas: no máximo 4 no vídeo todo

Olhe o material antes: duração, assunto, se há rosto, se há tela e qual o canal saem dele. O que o canal já definiu não se pergunta. Uma por vez, com resposta sugerida, só o que faltar:

1. O que quem assiste leva no fim?
2. Tem um canal ou vídeo cujo estilo você quer? (sem isso, mostre duas direções para ele escolher)
3. Cores e letras: as da sua marca ou as da referência?
4. Para onde a pessoa vai depois: link, comentário, outro vídeo?

Depois da quarta, decida, anote em uma linha na entrega e siga.

## As etapas

| Etapa | Como | Fica pronto |
|---|---|---|
| Estilo | **nex-canal**, se há canal ou referência; sem isso, a direção que ele escolheu | `longo/estilo.json` |
| Gravação (se houver) | **nex-pessoa**: exame e transcrição | `longo/fala/bruto.json` |
| **Cena** | esboce o vídeo inteiro com `../nex-direcao/references/cena.md`; feche a cena de cada capítulo depois dos fatos e das entregas | `CENA.md` |
| Roteiro | **nex-roteiro-longo**; com gravação ele escolhe o que fica e a ordem, sem mudar o que foi dito | `roteiro-longo.md` |
| Fala | com gravação, **nex-pessoa** corta; sem ela, **nex-audio**, com os mesmos comandos do vídeo curto nesta pasta | `longo/fala/palavras.json` |
| **Direção** | `references/direcao.md`: a cena vira ação presa a cada palavra | `longo/direcao.json` |
| Material | `references/material.md`: foto, página, documento, logo de verdade | `longo/midia.json` |
| Mapa | `nex longo produzir <projeto> --mapa`; leia o que ele diz sobre a continuidade | `longo/mapa.json` |
| Cenas | as que a biblioteca não tem, você escreve; telas de sistema, **nex-telas** | `longo/cenas/` |
| Amostra, vídeo e conferência | seção abaixo | `longo/saida/` |
| Correção e entrega | `references/correcao-entrega.md` | `entrega/` |

Carregue cada skill na hora dela (fora da lista da sessão: `<pasta base desta skill>/../<nome>/SKILL.md`). Consulta: `references/producao.md` tem todas as opções do comando e os arquivos.

**A cena vem antes do roteiro.** Dez minutos sem um mundo que muda viram apresentação de slides, por mais bonita que cada tela seja. Escreva no `CENA.md`: o que se transforma do começo ao fim, o objeto ou lugar que carrega isso, e, em cada capítulo, com o que ele começa, o que muda e o que passa para o seguinte. Mostre em poucas linhas junto com o roteiro.

**Estilo e biblioteca:** com gravação da pessoa, `pessoa`; sem ninguém em cena, `motion`. Os tipos prontos servem a dado e tela; a cena que conta a história é própria (`references/direcao.md`).

## Amostra e vídeo inteiro

```bash
nex longo previa <projeto> [--de 65 --ate 80]     # rascunho em movimento, rápido: ajuste nele
nex longo amostra <projeto>                       # 5 a 7 s de cada tipo de cena, com o acabamento final
nex longo produzir <projeto> --aprovar amostra    # só com o sim da pessoa
nex longo render <projeto>                        # o vídeo inteiro; para, se a amostra não foi aprovada
nex longo folha <projeto> && nex longo conferir <projeto>
```

Antes de mostrar, assista à prévia em tiras (`nex longo folha`) e use a lista "Reprove você mesmo" do `cena.md`.

O programa escolhe o ritmo das aprovações:

- **Canal ainda não aprovado:** a pessoa aprova o roteiro (`--aprovar roteiro`) e a amostra. Entre uma coisa e outra, trabalhe sem parar.
- **Canal aprovado:** uma parada só, na prévia do vídeo inteiro com os comentários (`--roteiro-da-previa`), e depois `--aprovar previa`.

Mudar estilo, música ou acabamento derruba a aprovação; corrigir uma cena, não. O render guarda cada cena pronta: se parar no meio, rode de novo e ele continua.

## Duração honesta

O vídeo tem o tamanho que a fala sustenta. Se a gravação rende 6 minutos, diga isso cedo e liste o que valeria gravar a mais, em frases curtas no jeito da pessoa, com a opção de seguir como está.

## Limites que valem sempre

- Depoimento, número, tela e documento só entram quando existem e foram conferidos. O resto vira esquema que se assume esquema, ou pedido à pessoa.
- Rosto e voz de pessoa real só mudam com autorização registrada (**nex-pessoa**).
- Nada pago sem a pessoa ver o custo e dizer sim.
