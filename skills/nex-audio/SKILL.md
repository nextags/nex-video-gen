---
name: nex-audio
description: Produz a voz de um vídeo do nex-video-gen. Mostra as opções com o custo de cada uma, gera por API (ElevenLabs, OpenAI ou voz local) ou prepara o texto para colar no site da ElevenLabs, importa o áudio, sincroniza palavra por palavra e deixa qualquer voz com qualidade de estúdio. Use na etapa de áudio do /novo-video e quando o usuário disser "melhora esse áudio", "tira o ruído", "tira o eco", "áudio de estúdio", "gera a voz", "gerar áudio", "narração", "locução", "quanto custa a voz", "vou gravar eu mesmo", "já tenho o áudio", "trocar a voz" ou mandar um arquivo de áudio para o vídeo.
---

# nex-audio

A voz só começa com o roteiro aprovado. Voz paga, só depois de o usuário ver o custo e escolher. Ela é feita por parte (hook, body, CTA): uma variação de hook paga só o hook. Fala já paga nunca é cobrada de novo sozinha; quem pede outra tomada é o usuário, depois de ouvir a atual. O código vale para aquele texto, voz, modelo e preço; parou no meio, repita o mesmo comando com ele e só sai o que falta. `audio/voz.wav` editado à mão não é refeito sem `--trocar`. Vídeo longo usa os mesmos comandos, com as partes `p01`, `p02`, e assim por diante.

```bash
nex() { python3 "<pasta base desta skill>/scripts/nex.py" "$@"; }   # repita esta linha em cada chamada do terminal
nex custo <projeto>                              # opções, custo deste roteiro e o que está pronto para usar
nex voz <projeto> --opcao <opção> --voz <ID>     # por API: se é paga, mostra o preço e um código, sem enviar
nex voz <projeto> --opcao <opção> --voz <ID> --pagar <código>    # só com o sim da pessoa para aquele valor
nex colar <projeto>                              # texto pronto para o site da ElevenLabs
nex audio <projeto> <arquivo> [--parte hook]     # importa gravação ou MP3
nex voz <projeto> --opcao <opção> --so hook --reenviar    # outra tomada de uma parte: outro preço, outro código
nex sincronizar <projeto>                        # tempo de cada palavra, e a conferência do que a voz disse
nex voz-estudio <arquivo de áudio ou vídeo>      # só a voz tratada, num arquivo novo ao lado; não precisa de projeto
```

## 1. Escolher

Mostre em linguagem simples: opção, custo deste vídeo, se está pronta, qualidade da sincronia. Recomende uma e pergunte "Como você quer a voz?". Preço de tabela muda: diga que o valor final é o da conta dele.

- **API:** qualidade ou teste barato, se ele já tem chave.
- **Colar no site:** ele gera e manda o MP3.
- **Gravar:** quando o vídeo pede uma pessoa de verdade.
- **Grátis:** voz local, para rascunho.

Passo a passo de cada caminho, e vídeo com duas vozes: `references/caminhos.md` (consulta; só a seção escolhida).

A voz segue a persona e o tom da cena: brasileira, com ritmo de conversa. Indique duas ou três e deixe o usuário escolher.

## 2. Preparar a fala

A voz lê pontuação, não intenção: ponto é pausa, vírgula é meia pausa. Antes da virada, a pausa cresce; se a `CENA.md` pede um silêncio, ele entra aqui. Mais recursos (ênfase, tags, ajustes do site): `references/entonacao.md` (consulta).

## 3. Sincronizar e conferir

O `sincronizar` transcreve a voz e compara com o roteiro. Ele avisa cada palavra que não foi entendida, com o segundo: ouça ali. Nome de marca, sigla e palavra estrangeira são os suspeitos de sempre. Soou errado? Escreva a palavra na fala do jeito que se lê e refaça só aquela parte (se a voz é paga, peça o ok). Sem transcritor não há conferência: peça ao usuário para ouvir o áudio inteiro.

`nex sincronizar` diz a qualidade. `alinhamento`, `whisper` e `palavras` são exatas. Sem transcritor e com legenda, ele para e diz o conserto: instale o `faster-whisper`. Só se o usuário aceitar tempo aproximado, `--aproximado`, sabendo que a legenda pode adiantar ou atrasar.

## 4. Qualidade de estúdio

**Toda voz passa pelo mesmo tratamento, sozinha, na mixagem:** gravada, importada, gerada, de clipe ou de vídeo longo. A IA de voz do Mac tira ruído, eco e fundo (no computador da pessoa, sem custo e sem enviar nada); depois vêm a cor de narrador, as frases no mesmo volume, o "s" contido, compressão leve e -14 LUFS. O original não muda, nem o tempo das palavras. `"voz_estudio": false` no `brief.json` desliga.

Leia o que o motor imprime e conte em uma linha:
- **`limpeza` abaixo de 30:** tinha eco ou fundo alto. O motor compara as palavras antes e depois.
- **`ATENCAO`:** havia som alto por trás da voz e o tratamento custou clareza. Diga isso e sugira gravar de novo sem esse som. Tentativa: `nex voz-estudio <arquivo> --original 0.5` deixa mais do som original.
- **Só com filtros:** computador sem a IA. O resultado é menor; o `nex doutor` diz o que falta.

Tratamento não faz milagre: o melhor ganho é o celular a um palmo da boca, num quarto com cama e cortina. Você não ouve: mande o antes e o depois e pergunte.

Diga ao usuário a duração real e siga para o rascunho em movimento (**nex-direcao**, seção 2). Comando falhou: `../novo-video/references/consertos.md`. Chave de API nunca aparece na conversa.
