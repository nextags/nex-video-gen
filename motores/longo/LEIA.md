# Motor do vídeo longo (16:9, 1920x1080, 30 q/s)

Exemplo pequeno que roda: `motores/longo/exemplo/` (copie a pasta para fora do repositório antes de renderizar). Com cena 3D: `motores/longo/exemplo-3d/`. Eles ensinam a técnica; a cena do seu vídeo sai do `CENA.md`. Testes: `motor/testes/test_longo.py`.

## Comandos

    nex.py longo produzir <projeto>                  # cria a pasta longo/, diz a próxima etapa, monta o mapa e a entrega
    nex.py longo previa <projeto> [--de S --ate S]   # 640 px, 10 q/s
    nex.py longo amostra <projeto>                   # 5 a 7 s de cada tipo de cena, qualidade final
    nex.py longo folha <projeto> [--cada S]          # folha de quadros com o tempo
    nex.py longo render <projeto> [--limite S] [--forcar a,b] [--paginas N]
    nex.py longo conferir <projeto> [--arquivo v.mp4]    # problemas com o tempo de cada um (sai 2 se houver erro)

Saídas em `longo/saida/`: `previa.mp4`, `trecho.mp4` (prévia com `--de` e `--ate`), `amostra.mp4`, `video.mp4`. O `render` pede a amostra ou a prévia inteira aprovada (`longo produzir <projeto> --aprovar amostra`); mudar o que ela mostrou derruba a aprovação. Com `--limite`, o render para de começar blocos depois de S segundos e sai com 3: rode de novo.

## mapa.json

    {"fps": 30, "formato": "palco-pessoa", "trilha": "midia/musica.mp3", "voz": "midia/voz.wav", "cenas": [
      {"id": "a", "tipo": "titulo", "de": 0, "ate": 120, "tema": "explica", "capitulo": "Abertura",
       "dados": {}, "pessoa": {"midia": "eu", "modo": "recorte"}, "fica": ["medidor"],
       "transicao": {"tipo": "dissolve", "quadros": 12}, "sons": [{"t": 1.2, "arquivo": "midia/estalo.wav", "ganho": 0.6}]}]}

- `de`/`ate` em quadros, `[de, ate)`, sem buraco. Dentro da cena, tempo em segundos.
- `formato`, `voz`, `trilha` e `ambiente` são opcionais. `transicao.tipo`: dissolve, transforma (igual a dissolve), zoom, cortina, empurra (`dir`).
- `fica` é o que atravessa para a cena seguinte. `longo produzir <projeto> --mapa` sugere pelos objetos em comum e marca `"fica_auto": true`; o que você escrever vale mais.
- `tema` vale pelo nome ou pela `funcao` do tema no `estilo.json`; nome que não existe é erro.

## Cena

`CENAS['id'] = (raiz, c)` em `cenas/<id>.js` (só deste vídeo) vale antes de `TIPOS['nome']` (biblioteca: `formatos/longo/<formato>/*.js`, `cenas/*.js`, `web/carrega.js`, e `longo/web/*.js`).

`c`: `id, tipo, dur, inicio, dados, estilo, tema (nome), temaDados, palavras, W, H, tl, camadas {fundo, atras, pessoa, frente, interface}, capitulo, ultima, muda.deTema, pessoa`.

- `c.quando('palavra', vez)`: segundo (na cena) em que é dita. Palavra ausente é erro, com a lista da fala.
- `c.video(id, {som, entra, de, velocidade, camada, x, y, w, h, sai})`: vídeo de `midia.json`; com `som: true` entra na mixagem e a música abaixa.
- `c.cena3d(async (p, k) => {...})`: a cena em 3D, com o kit de `motores/cena3d/LEIA.md`. `p` é o plano, com a duração da cena; `k`, o que lá se importa. Texturas: `node cena3d.mjs baixar <projeto>/longo`. Vídeo entra pelo id do `midia.json`.
- `c.objeto(id, {tipo, props, chaves: [{t, x, y, escala, giro, camada, curva, ...}]})` e `c.herda(id)`.
- `NEX.som(...)` e `window.EVENTOS.push({t, o_que_acontece, som_sugerido, forca})` só registram um momento em `saida/eventos.json` (t da cena = `raiz.dataset.inicio` + segundo). Não geram som.

`c.herda` devolve o estado com `tipo, props, estado, velocidade`; `desenhar` recebe também `estado.tVideo`. Chave de texto (camada, tema) vale a partir da própria chave; declarar o mesmo id de novo vale a última.

Objetos: `OBJETOS['tipo'] = {criar(raiz, props), desenhar(el, estado)}`. O motor interpola as chaves e troca a camada; **`desenhar` posiciona e pinta** (o hospedeiro fica em 0,0). Curvas: linear, entra, sai, vai, mola, volta.

Continuidade: com o id em `fica`, a cena seguinte recebe posição, velocidade e estado interno. Sem chave em `t: 0`, o objeto sai de onde estava, no mesmo embalo; chave escrita pelo autor vence. Se a cena seguinte não o declarar, ele assenta sozinho.

Pessoa: quem desenha é `window.PALCO_PESSOA(c.camadas.pessoa, c)` (`motores/longo/pessoa/palco.js`). O lugar atrás dela vem de `nex.py pessoa cenario`.

## Som

Faixas em `longo/audio.json`: `voz`, `trilha`, `ambiente`, `insercoes` `{arquivo, entra, sai, no_video, ganho}` e `efeitos` `{arquivo, t, ganho}`. O motor nivela cada efeito pelo pico do arquivo: `ganho` é relativo a esse nível, e um som fraco na gravação sai tão alto quanto um forte se você não baixar. **Só arquivos reais**: nada gerado por código entra. Transições e ações marcadas pelas bibliotecas viram sugestões em `saida/eventos.json`. A trilha abaixa sob voz e inserção, com a regra única de `motor/nexmotor/som.py`; o `ambiente` (chuva, rua, sala) tem volume próprio, repete até o fim e não abaixa. O total sai em -14 LUFS. Mudar só o som não refaz imagem.

## Cache

Um bloco por cena e um por emenda, em `cache/`. O código do bloco cobre cena, dados do mapa, estilo, bibliotecas, mídias usadas, tempos da fala (se a cena os usa) e o estado herdado. Arquivo truncado é detectado e refeito. Mídia temporária é apagada depois de cada bloco.

## Desempenho

Medido em um Mac de 10 núcleos ocupado com outros trabalhos; os números variam muito com a máquina.

| navegadores (450 quadros, 1080p) | 1 | 2 | 3 (padrão) |
|---|---|---|---|
| quadros/s | 14,0 | 19,7 | 29,8 |

| amostras de borrão (tela inteira em movimento) | 0 | 2 | 3 | 6 (padrão) |
|---|---|---|---|---|
| quadros/s | 15,9 | 5,9 | 4,6 | 2,6 |

Com 2 e 3 amostras um objeto rápido aparece em cópias; 6 fica quase liso. Só os trechos marcados com `NEX.borrar` pagam isso (`estilo.movimento.borrao`).
