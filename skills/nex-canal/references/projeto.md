# O projeto do canal

```
canais/<nome>/
  canal.json          nome, fontes, data da aprovacao, decisoes ja tomadas
  canal.md            identidade (voce preenche) + bloco medido (o comando reescreve)
  estilo.json         o sistema visual, lido por todo video
  estudo.json         medidas juntas: sistema, varia, de um video so
  regras.md           ate 15 linhas: Sempre, Varia, Nunca
  cenas/catalogo.json tipos de cena; cenas/<tipo>.jpg sao as fotos
  roteiro.md          abertura, ligacao entre capitulos, CTA + bloco medido
  videos.md           o que cada video usou e o resultado
  marca/marca.json    nome, logo, rosto, voz, usar_cores, principal, secundaria
  referencias/<video>/ folha-N.jpg, abertura.jpg, falas.txt, medidas.json, ficha.json
  folha-de-estilo.html
```

## cenas/catalogo.json

```json
[{"tipo": "comparacao", "funcao": "antes e depois com divisoria", "quando": "para provar uma melhora",
  "movimento": "divisoria anda",
  "exemplo": {"video": "nome-da-pasta-em-referencias", "t": "1:28"}}]
```

`tipo` é o mesmo nome usado no `mapa.json` do vídeo. `vezes_max` é opcional, para o que o canal nunca repete muito: a conferência avisa quando passar (vale para 12 minutos e cresce em proporção).

## estilo.json

| Campo | O que guarda |
|---|---|
| `temas` | um por fundo que o canal usa: `funcao` (explica, capitulo, clima, atencao, falha), `fundo`, `texto`, `destaque`, `cartao`, `sombra`. Cada cena escolhe um |
| `tipografia` | `titulo`, `enfase`, `texto`, `codigo` (família e peso), tamanho mínimo |
| `grade`, `profundidade`, `texturas`, `camera` | margens, raio, camadas, desfoque do contexto, grão, vinheta, zoom |
| `movimento` | curva, duração, transições permitidas, borrão |
| `ritmo` | faixa entre trocas, pausa máxima, `por_tipo` (duração de cada tipo de cena em segundos) |
| `legendas`, `som`, `pessoa`, `estados` | legenda sim ou não, efeitos permitidos e volume, lugares da pessoa, aparência de feito/pendente |

`"proposto": true` num tema quer dizer que a referência não o mostrou: confirme, ajuste ou apague. Tema que o canal usa e a medição perdeu (fundo que aparece por poucos segundos, com degradê) você acrescenta.

Fonte: use uma que o motor tenha (`motor/fontes/`, `formatos/longo/*/fontes/`) ou uma de licença livre que o usuário forneça. A folha avisa quando não acha o arquivo.

## O que cada medida quer dizer

- **corte:** mais da metade da tela troca em até 0,2 s. Detecções a menos de 0,3 s contam como uma. Uma varredura muito rápida também entra aqui.
- **troca sem corte:** mais de um quarto da tela muda em meio segundo (deslizar, transformar, aproximar).
- **movimento dentro da composição:** algo se mexe sem a tela trocar.
- **pausa:** 1 s ou mais sem nada se mexer. Pode ser intencional; o limite do canal é `ritmo.parado_max_s`.

Vídeo com a pessoa gesticulando conta como movimento. Cor de fundo é medida pela moldura do quadro: tela gravada ou filmagem cheia pode virar um tema falso, apague.
