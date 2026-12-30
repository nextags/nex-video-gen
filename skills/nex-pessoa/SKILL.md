---
name: nex-pessoa
description: Prepara a gravação de uma pessoa falando (celular, luz ruim, fundo qualquer, 5 a 30 minutos) para virar vídeo longo: corta silêncio, "é", "tipo" e frase repetida, limpa a voz, corrige a cor e recorta a pessoa do fundo. IA na voz ou no rosto, só com autorização de quem aparece. Use quando o usuário mandar um vídeo dele ou de outra pessoa e pedir "edita meu vídeo", "corta os erros", "tira as pausas", "melhora o áudio", "melhora a imagem", "tira o fundo", "recorta a pessoa", "clona minha voz", "sincroniza o lábio", "troca o cenário" ou "avatar".
---

# nex-pessoa

```
 gravação crua (só é lida)
   │  exame ─────► nota, o que tem conserto, 3 dicas
   │  cortar ────► fala/bruto → decisao → montagem → palavras  +  corte.txt editável
   │  base ──────► voz tratada + cor + estabilização → pessoa/base.mp4
   │  conferir ──► retranscreve: nenhum corte comeu palavra
   │  amostra ───► 7 s de antes e depois  ─► usuário aprova
   ▼
 recortar (só os trechos do mapa) ─► palco.js coloca a pessoa nas cenas
```

## Começo

```bash
nex() { python3 "<pasta base desta skill>/scripts/nex.py" "$@"; }   # repita esta linha em cada chamada do terminal
nex pessoa tudo <projeto> --video gravacao.mp4     # exame, corte, base, conferência e amostra
```

Vídeo de 20 min: vá por etapa.

## Conduza assim

1. **Pergunte pouco:** o arquivo e, se o vídeo vai ter edição, a orientação (**nex-briefing**, item 6). Com roteiro do vídeo em mãos (skill `nex-roteiro-longo`), ele decide o corte.
2. **Depois do `tudo`, mostre em poucas linhas:** nota do exame, o que conserta e o que não conserta (`pessoa/exame.md`), quanto saiu e por quê (`pessoa/cortes.md`), e a amostra (`pessoa/amostra.mp4`). Antes, assista a ela e olhe `pessoa/cor.jpg`.
3. **Leia o corte como editor** (`longo/fala/corte.txt`). A proposta pega o óbvio; você pega ideia repetida, conversa paralela e desvio. Confira cada ponto listado em `conferencia.json` e em "Conferir" no `cortes.md`.
4. Erro de fato dito por ela: avise antes de cortar.

## Ajustes

| Pedido | Como |
|---|---|
| "volta aquela frase" | tire as `{chaves}` em `longo/fala/corte.txt` e rode `nex pessoa cortar <projeto>` |
| "tira esse trecho" | apague a linha e rode `pessoa cortar` |
| corte apertado ou frouxo | `pessoa cortar --pausa 0.3` (ou `0.6`) |
| voz tratada demais, ou de menos | `pessoa voz --forca 0.6` ou `1.3`; o que cada aviso quer dizer: **nex-audio**, seção 4 |
| voltar à proposta automática | `pessoa cortar --refazer` |
| tirar cadeira ou objeto solto (nunca o que cruza o corpo) | `pessoa recortar --sem-objetos` |

Depois de qualquer ajuste, `pessoa base` refaz só os pedaços que mudaram.

## Gravação que dá o melhor resultado

Na horizontal, ombros inteiros e um palmo de sobra de cada lado, de frente para a luz, com o celular ou o microfone perto da boca.

## Pessoa e mundo

Leia "Com pessoa gravada" em `../nex-direcao/references/cena.md` antes de decidir onde ela entra.

Em vídeo curto:
- **O corpo sai pela borda de baixo do quadro.** Faixa, degradê ou corte à vista no pé reprova.
- **Só a pessoa, sem nada em volta, em pelo menos um terço do tempo.** É o descanso que dá peso ao resto.
- **Nenhum enquadramento passa de 4 segundos sem mudar por causa da fala:** aproxima na confissão, recua para mostrar, corta na virada. Vale até o último segundo.
- **A pele fica como na vida.** Rosto vermelho ou lábio rosa é cor demais: compare com a gravação lado a lado.
- Nada na frente do rosto. Primeiro quadro de olhos abertos.

## O lugar atrás dela

**A sala é o padrão**, uma só, no vídeo inteiro; diga isso em uma linha e ofereça o fundo original. Parede branca, escritório, quarto e quadro saem, mesmo quando a ideia da cena veio deles. O fundo da gravação só fica (`--cenario original`) se a pessoa pedir ou se for um lugar de verdade, com profundidade e luz boa, que conta quem ela é: a oficina, a cozinha, a loja.

- Parede neutra e escura atrás da cabeça e um abajur de um lado. O motor escolhe a sala: em pé ou deitada, o abajur do lado que já ilumina o rosto, mais aberta quando a pessoa aparece menor.
- A luz laranja manda. A sombra é azul-marinho fundo e fica só no canto oposto, com escuro neutro entre as duas. Nunca ciano nem azul claro. Luz que a cena acrescenta não apaga esse canto: a parede não vira uma cor só.
- O motor também acerta a luz na borda, a cor da mão, o preto e o grão. Rosto e corpo não mudam.
- A orientação pede outra cor? `--cores`. Artificial? Mais desfoque. Objeto da edição entra quando a fala pede e sai.

```bash
nex pessoa cenario <projeto>                       # prova em pessoa/cenario.jpg: olhe a borda do cabelo e a pele antes de mostrar
nex pessoa cenario <projeto> --cenario foto.jpg --desfoque 1.4 [--cores "#111d32,#e8a35c"]    # sombra, luz
nex pessoa cenario <projeto> --filme [--formato 9:16]    # a gravação inteira no lugar novo, em pessoa/cenario.mp4
nex pessoa cenario <projeto> --camadas [--formato 9:16]  # a pessoa e a sala separadas
```

**Vídeo curto editado usa `--camadas`**, antes de `nex estudio <projeto> sobmedida`: ele abre com a pessoa já na sala, em sincronia, e dá para pôr palavra na parede e objeto atrás ou na frente dela (`motores/sob-medida/kit/LEIA.md`, "A pessoa na sala"). O `--filme` serve quando a gravação segue inteira, sem nada em volta. Os dois avisam o que conferir: olhe cada segundo citado. `--cenario tema` usa a cor do tema no lugar da sala.

## Recorte e palco

Com o `mapa.json` pronto, `nex pessoa recortar <projeto>` recorta os trechos das cenas que têm `pessoa`. Antes do mapa, `--trecho abertura:0:8`. `pessoa folha` gera a prova da borda sobre fundo claro, escuro e laranja: olhe o cabelo, as mãos e o microfone antes de seguir.

No mapa: `"pessoa": {"midia": "ap", "modo": "recorte", "lugar": "auto", "entra": "direita", "sai": false}`. `lugar`: `direita`, `esquerda`, `centro` ou `auto` (escolhe pelo olhar e pela mão). `modo`: `recorte`, `cheia`, `cartao`. Detalhes, pontos de rosto e mãos e valores de `estilo.pessoa`: `references/palco.md`.

**Corpo encostando na lateral da filmagem** (o exame avisa): o palco encosta a pessoa na borda daquele lado; se encosta dos dois, ela ocupa a tela cheia, como foi filmada, ou um cartão com moldura quando a gravação é vertical. Recorte solto só com os dois ombros inteiros. Braço de microfone que cruza o corpo fica no recorte e sai pela borda: nunca o apague.

O lugar segue o conteúdo: objeto no lado para onde ela olha ou aponta; emendas se escondem com a aproximação automática ou com uma cena por cima.

## IA na pessoa

Só quando pedirem. Leia `references/ia-avancada.md` antes: exige autorização de quem aparece (`pessoa autorizar`), custo dito antes e o aviso do YouTube. Cor, luz, recorte, fundo liso e enquadramento são livres.

## Entregue

- [ ] O original continua intacto.
- [ ] Conferência rodada e os pontos de dúvida ouvidos.
- [ ] Amostra assistida e aprovada antes do render pesado.
- [ ] O que não tem conserto foi dito com clareza.
