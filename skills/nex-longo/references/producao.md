# Comandos e arquivos do vídeo longo

`nex` é a função do começo do `SKILL.md`. Tudo fica em `<projeto>/longo/`, menos o que a tabela diz.

## `nex longo produzir <projeto>`

| Opção | Faz |
|---|---|
| (nada) | etapas, a próxima, erros e avisos (`--json` para ler por programa) |
| `--validar` | confere todos os arquivos; sai com código 2 se houver erro |
| `--mapa` | monta `mapa.json` da direção e aponta as emendas sem continuidade (mapa mexido à mão pede `--forcar`) |
| `--pedidos` | lista única do que falta a pessoa mandar |
| `--roteiro-da-previa` | os comentários da prévia, com tempos e capítulos |
| `--aprovar roteiro\|amostra\|previa` | registra o sim da pessoa; se o que ela viu mudar, o sim cai. Canal aprovado pede a prévia inteira; os outros, a amostra |
| `--feito conferencia` | registra que o vídeo atual foi conferido |
| `--em 3:05 [--nota "..."] [--vale canal]` | acha a cena e anota a correção; `--resolver N` fecha |
| `--entregar [--sem-cortes]` | monta `<projeto>/entrega/`; arquivo de lá que a pessoa editou só sai com `--trocar` |

## Os outros

| Comando | Faz |
|---|---|
| `nex longo previa <projeto> [--de S --ate S]` | rascunho em 640 px. Sem trecho, sai `saida/previa.mp4`; com trecho, `saida/trecho.mp4` |
| `nex longo amostra <projeto>` | `saida/amostra.mp4`, com o acabamento do vídeo final |
| `nex longo render <projeto>` | `saida/video.mp4`. `--limite S` para depois de S segundos; rode de novo para continuar. `--sem-amostra` só se a pessoa pedir para pular |
| `nex longo folha <projeto> [--cada S]` | folha de quadros com o tempo marcado |
| `nex longo conferir <projeto>` | som, quadros, texto cortado ou pequeno, tela parada, com o tempo de cada problema |
| `nex custo`, `voz`, `audio`, `sincronizar <projeto>` | a voz, igual ao vídeo curto (**nex-audio**); `sincronizar` escreve `longo/fala/` |

## Quem escreve o quê

| Arquivo | Quem |
|---|---|
| `estilo.json` | já nasce pronto; com canal, a nex-canal |
| `fala/bruto.json`, `montagem.json`, `palavras.json` | nex-pessoa; sem gravação, `nex sincronizar` escreve `palavras.json` e `voz.wav` |
| `../CENA.md`, `direcao.json`, `midia.json` | você |
| `../roteiro-longo.md`, `../roteiro.json`, `fala/decisao.json` | nex-roteiro-longo (o conferidor dela grava os dois últimos) |
| `mapa.json` | o programa, pelo `--mapa` |
| `cenas/<id>.js`, `objetos/<nome>.js` | você, ou `nex telas cena ... --id <cena>` (na direção: `"tipo": "tela", "sob_medida": true`) |
| `audio.json` | você, se houver música: `{"trilha": [{"arquivo": "midia/musica.mp3"}]}` |

Erro traz no fim `[conserta: quem]`. Aviso se lê e se decide; "objeto que some", "fala sem imagem" e "isso vira slide" quase sempre pedem conserto.
