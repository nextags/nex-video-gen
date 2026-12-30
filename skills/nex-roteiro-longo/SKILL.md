---
name: nex-roteiro-longo
description: Escreve ou reorganiza o roteiro de um vídeo longo de YouTube (8 a 20 minutos). Confere se o tema aguenta a duração, mostra o resultado no começo, entrega algo completo a cada minuto ou pouco mais, com uma dúvida puxando a próxima, um pedido no meio sem cara de anúncio e o que aparece em cada trecho. Use quando o usuário pedir "roteiro de vídeo longo", "vídeo pro YouTube", "vídeo de 10 minutos", "melhora a retenção", "open loop", "CTA no meio", ou mandar uma gravação ou transcrição pronta para organizar.
---

# nex-roteiro-longo

```
 ideia ────► ENTREGAS (o tema aguenta?) ─► CENA.md ─► 5 ABERTURAS e MAPA ─► ROTEIRO ─► espectador impaciente ─► fechado
 gravação ─► fala/bruto.json (nex-pessoa) ─► CENA.md ─► o que fica e em que ordem ─► fala/decisao.json
 saída: roteiro-longo.md (fala + o que aparece)  →  loops.md, fala.txt, capitulos.txt, medir.md e roteiro.json (para a voz)
```

## Leia antes de escrever

| Quando | Arquivo |
|---|---|
| sempre, antes de qualquer frase | `../nex-roteiro/references/escrita.md` (frases que se ligam e texto que se entende sozinho) |
| sempre | `references/metodo.md` (entregas, caso, abertura, fala, pedido, fim, revisão e formato do arquivo) |
| ao mostrar qualquer opção | `references/fluxo.md` (paradas, saídas e como mostrar no chat) |
| a pessoa já gravou | `references/gravacao.md` |
| dúvida de como um vídeo bom faz | `references/anatomia.md` (três vídeos medidos) |
| `CENA.md` ainda não existe | `../nex-direcao/references/cena.md`: escreva a cena com ele antes das aberturas |

**Imagem e texto nascem juntos.** O que se transforma no `CENA.md` é o que faz a fala andar: cada entrega é uma mudança naquele mundo, e a linha `Aparece:` diz qual. Se a frase só explica e nada muda na tela, falta cena ou sobra frase.

## Passo a passo

1. **Leia o que já existe** em `canais/<nome>/` (`canal.md`, `roteiro.md`, `videos.md`) e no briefing. O que está lá não se pergunta.
2. **Pergunte só o que falta**, uma por vez e com resposta sugerida: assunto e para quem; o ganho; duração; para onde vai o pedido.
3. **Fatos** em `fatos.md`, cada um com a fonte. Ferramenta se confere na documentação. O que não foi conferido vira pergunta ao usuário, nunca frase.
4. **Entregas** em `entregas.md`: o que fica pronto, e o "mas" ou "por isso" que leva à próxima. Se não chega ao tempo pedido, diga e proponha o vídeo menor ou o tema maior. Com elas na mão, escreva ou complete o `CENA.md`.
5. **Cinco aberturas**, com o mapa em uma tela embaixo. Pare.
6. **Roteiro inteiro.** Rode o conferidor, preencha a tabela do espectador impaciente e reescreva até ninguém sair. Só então mostre. Pare.

Só "avançar" leva à etapa seguinte. Com a gravação pronta, siga `references/gravacao.md`.

## Conferir

```bash
python3 "<pasta base desta skill>/scripts/conferir.py" <projeto>/roteiro-longo.md [--parcial] [--impaciente]
# gravação pronta: monta a fala pelos ids, confere e grava fala/decisao.json
python3 "<pasta base desta skill>/scripts/conferir.py" <projeto>/roteiro-longo.md --bruto <projeto>/longo/fala/bruto.json
```

`ERRO` se conserta; `AVISO` se lê e se decide. Passar no conferidor não quer dizer que o texto prende: quem diz isso é a leitura.

A linha `Aparece:` diz o que acontece; o desenho de cada movimento é da direção (`direcao.json`), e os tempos finais vêm da voz. Sem erro nem medida pendente, o conferidor grava também o `roteiro.json`: com ele, a **nex-audio** faz a voz deste projeto com os comandos de sempre, um trecho por capítulo.

**Pare e pergunte** quando o usuário pedir um número, depoimento ou resultado que ninguém tem: diga que falta o dado e ofereça a versão sem ele.
