---
name: nex-video
description: Produz o vídeo vertical 1080x1920 do nex-video-gen em qualquer das três famílias de formato (animação de estúdio em three.js/canvas/Remotion com personagens e cenas 3D, clipes rápidos de animação como low-poly, blocos, mapa 3D e vista explodida, ou texto animado), sempre a partir do roteiro, da voz e dos tempos do projeto; faz fotos de conferência, render, QA e entrega. Use na etapa de vídeo do /novo-video e quando o usuário disser "gera o vídeo", "renderiza", "anima", "faz em 3D", "desenho animado", "boneco-palito", "vídeo de diálogo com a IA", "estilo nanquim", "quero ver como ficou", "troca o formato", "prévia", "põe música" ou "tira a legenda".
---

# nex-video

```
 roteiro aprovado + voz + tempos.json
            │
            ▼   qual é o formato do brief?
   ┌────────┼─────────────────────┬──────────────────────────┐
   ▼                              ▼                          ▼
 A. ESTÚDIO DE ANIMAÇÃO      B. CLIPES RÁPIDOS          C. TEXTO ANIMADO
 palito · cartoon-3d ·       low-poly · minecraft ·     impacto · limpo · editorial ·
 desenho-2d · desenho-3d     kurzgesagt · dan-koe ·     neon · caderno · pop
 (filme inteiro, cena a      graph · map-route ·        (10 tipos de cena)
  cena, em código)           breakdown · degraus
   │                              │                          │
   │ estudio → PLANO.md →         │ spec JSON → rapido →     │ quadros →
   │ cenas em código →            │ clipe.mp4 → cena         │ render
   │ fotos → render               │ "clipe" no roteiro       │
   └────────┬─────────────────────┴──────────────────────────┘
            ▼
      saida/video.mp4  →  QA  →  entrega  →  nex-finalizar
```

As três famílias usam o mesmo roteiro, a mesma voz e os mesmos tempos por palavra. O que muda é quem desenha: nos formatos de estúdio **você escreve as cenas em código** no motor (o mesmo trabalho das skills de animação de origem); nos formatos prontos (`dialogo-3d`, `nanquim`) o filme sai dos campos do roteiro; nos clipes rápidos você escreve um JSON pequeno; no texto animado o motor monta sozinho.

## Primeiro uso

```bash
NEX="python3 <pasta base desta skill>/scripts/nex.py"
$NEX doutor                 # mostra se os motores de animação estão preparados
$NEX preparar               # uma vez: instala three.js, Playwright e GSAP e acha um navegador
$NEX formatos               # o catálogo, com o guia de cada formato
$NEX status <projeto>
```

`preparar` precisa de Node 18+ e internet para o npm. Se o Chromium do Playwright não baixar, ele usa o Google Chrome instalado. Em máquina sem placa de vídeo (servidor, nuvem): `$NEX preparar --gl swiftshader` (3D por software: funciona, mais lento). Sem Node, só a família C funciona: diga isso ao usuário em uma linha.

Leia o `formato` do brief/roteiro e siga a seção da família correspondente.

---

## A. Estúdio de animação (palito, cartoon-3d, desenho-2d, desenho-3d, dialogo-3d, nanquim, sob-medida)

Formato `sob-medida` (recriado de um vídeo de referência): o método é o da skill **nex-recriar**; os comandos são os mesmos abaixo, com o motor `sobmedida` (`--formato <nome>` abre um formato já salvo).

**Formatos prontos `dialogo-3d` e `nanquim`:** o filme sai do roteiro, sem escrever cena. `$NEX estudio <projeto> dialogo-3d` (ou `nanquim`), `estudio-sinc`, `estudio-fotos` com um segundo de cada plano, `estudio-render`. O som automático entra no render. Antes de renderizar, confira a folha de fotos contra **`references/qualidade.md`**; o que estiver fraco se conserta no roteiro (campos do `FORMATO.md`), e só em último caso no `web/cenas.js` do estúdio.

Antes de produzir, passe pela skill **nex-direcao** (tratamento, mapa de deixas, tabela de som e UM quadro de prova aprovado). Leia **`references/estudio.md`** inteiro antes de começar: é o método comum aos motores. Depois leia o **guia do motor** que o comando `estudio` imprime (é a skill original daquele motor, com a API de personagens, objetos, câmera e os consertos conhecidos).

```bash
$NEX estudio <projeto> palito|cartoon3d|desenho    # copia o exemplo pronto + roteiro, voz e tempos do projeto
$NEX estudio-fotos <projeto> <motor> 1.5,6.8,14    # fotos nesses segundos → saida/folha-estudio-<motor>.jpg
$NEX estudio-fotos <projeto> <motor> 3.0-4.0       # tira de ação: uma foto a cada 0,2 s
$NEX estudio-sinc <projeto> <motor>                # depois de mudar a voz: atualiza os tempos no estúdio
$NEX estudio-render <projeto> <motor>              # filme + voz → saida/video.mp4   (desenho: --comp <Composição>)
```

Resumo do trabalho (detalhes na referência):

1. `estudio` cria `<projeto>/estudio/<motor>/` com o **exemplo completo do motor** e escreve `PLANO.md`: cada bloco do roteiro com início, fim, fala, o `plano` descrito no roteiro e o segundo de cada palavra.
2. A partir do `PLANO.md`, escreva a **lista de planos** (um a cada 2-4 s, cortando em palavra), copiando o plano mais parecido do exemplo e trocando personagens, objetos, poses e câmera.
3. **Fotos antes de render.** Olhe a folha: rosto e objeto principal fora da faixa da legenda, nada cortado na borda, câmera fora de parede e de cabeça, cor certa. Conserte e repita até cada plano estar certo.
4. `estudio-render`. Depois `$NEX qa <projeto>`.

Não use a voz nem o alinhador embutidos dos motores (são em inglês): a voz e os tempos vêm do projeto, em português, e o comando já os coloca no formato que cada motor lê.

## B. Clipes rápidos (low-poly, minecraft, kurzgesagt, dan-koe, minimalistic-graphics, graph, map-route, breakdown)

Cada estilo é uma animação pronta de 4 a 8 s que você personaliza por um JSON. Leia **`references/clipes-rapidos.md`** (o que cada um mostra e os campos) e, para o estilo escolhido, a seção "Spec" e "Taste" do guia dele.

```bash
# 1. escreva <projeto>/anim/<estilo>.json
$NEX rapido <projeto> <estilo> --fotos 1.5,3     # fotos rápidas para conferir
$NEX rapido <projeto> <estilo>                   # <projeto>/anim/<estilo>.mp4 + folha com a área segura
```

Duas formas de usar o clipe:

- **Dentro do vídeo com voz:** no `roteiro.json`, o bloco correspondente vira `{"cena": "clipe", "arquivo": "anim/<estilo>.mp4"}`. O clipe ocupa a tela inteira durante aquela fala; `"ajuste"` decide o que fazer quando a duração não bate: `esticar` (acelera ou desacelera para caber), `parar` (congela no último quadro) ou `repetir`. Os outros blocos seguem como cenas de texto do formato escolhido. Depois: família C (`quadros`, `render`).
- **Sozinho**, como um vídeo curto de uma ideia: o MP4 do clipe já é o vídeo (sem voz).

Quando o clipe entra num vídeo com voz e legenda, deixe **vazio o texto interno do clipe** (os campos de frase/legenda do JSON): duas legendas brigam.

## C. Texto animado (impacto, limpo, editorial, neon, caderno, pop)

```bash
$NEX quadros <projeto>                      # uma foto por cena → saida/folha-previa.jpg
$NEX quadros <projeto> --formato pop        # o mesmo vídeo em outro formato
$NEX render <projeto>                       # saida/video.mp4
$NEX render <projeto> --trilha musica.mp3 | --sfx | --sem-legenda | --com-legenda | --rascunho | --formato neon
```

Olhe a folha antes de renderizar: o texto cabe e se lê no tamanho de celular? A palavra em destaque é a que importa? Tudo dentro do retângulo vermelho? `AVISO: texto longo demais` aponta o bloco: encurte a `tela`.

**Prévia sem voz:** `$NEX sincronizar <projeto> --estimar` e `$NEX render <projeto> --rascunho`. Diga que é prévia muda.

**Estilo próprio ou copiado de um vídeo** (`estilo.json`): `$NEX estilo <projeto> <arquivo>` mede a paleta de uma referência e propõe `base`, `fundo`, `texto`, `destaque`; abra `referencia/folha.jpg`, corrija à mão e confira com `quadros`. Outros campos: `realce` (cor, caixa, marca, sublinha, brilho), `anim` (pop, sobe, fade, esq, cai), `transicao` (corte, fade, desliza), `maiusculas`, `legenda`, `rodizio`. Copia-se paleta e clima; não logotipo, personagem nem marca.

---

## D. Motores extras (opuscar, anidoodle, huashu, brag, vox, manim)

Mais de 160 estilos de bibliotecas de terceiros, instalados sob demanda. Leia `references/motores-extras.md`: o que cada um faz, a licença, e como o roteiro, a voz e os tempos do projeto entram neles (`$NEX motor instalar <id>`, `$NEX exportar`, `$NEX importar-video`).

## Som (todas as famílias de animação)

```bash
$NEX sons                                   # os 14 efeitos disponíveis (clique, pop, whoosh, baque, ding, tecla, papel...)
$NEX som <projeto> [--trilha musica.mp3]    # sons.json + voz + trilha → saida/mix.wav em −14 LUFS
```

`<projeto>/sons.json` é a tabela de som do tratamento: `[{"t": 3.72, "som": "pop", "ganho": 0.5, "pan": -0.3}]`, um efeito para cada ação visível, no segundo exato (skill **nex-direcao**). `--auto` cria um ponto de partida. O `estudio-render` usa esse mix quando ele existe. Você não ouve o resultado: peça ao usuário para ouvir uma vez.

## QA e entrega (todas as famílias)

```bash
$NEX qa <projeto>
```

`[ok]` passa. Cada `[!!]` você explica ao usuário em uma linha e resolve: duração fora de 8-90 s; tela preta; tela parada por mais de 2,5 s (plano ou bloco longo demais: divida); sem voz (é prévia?); texto estourado; sincronia estimada (aceitar, tirar a legenda ou sincronizar com precisão na nex-audio).

Envie **o MP4** ao usuário com a duração e o formato em uma linha. Não descreva o vídeo cena a cena. Depois carregue a skill **nex-finalizar**.

Trilha: só arquivo que o usuário mandar e tiver direito de usar.

## Consertos

| Sintoma | Causa | Conserto |
|---|---|---|
| "os motores de animação ainda não foram preparados" | primeira vez | `$NEX preparar` |
| `preparar` não acha navegador | Chromium não baixou e não há Chrome | instalar o Google Chrome, ou `NEX_CHROME=/caminho/do/chrome` |
| Tela 3D preta ou erro de WebGL | máquina sem placa de vídeo | `$NEX preparar --gl swiftshader` |
| "as fotos falharam; o erro do código das cenas…" | erro de JavaScript no arquivo de planos | a mensagem traz a linha; conserte e repita as fotos |
| Legenda do estúdio em inglês / do exemplo | CAPTIONS do exemplo ainda no arquivo de planos | cole o conteúdo de `CAPTIONS.txt` (cartoon-3d); no palito as legendas já vêm dos tempos |
| Planos fora do tempo depois de trocar a voz | tempos novos | `estudio-sinc`; reajuste início e fim dos planos pelo `PLANO.md` |
| "o clipe tem 4,8 s e a fala 2,4 s" | clipe mais longo que o bloco | `"ajuste": "esticar"` ou alongue a fala |
| "falta o tempos.json" | não sincronizou | `sincronizar` (com `--estimar` se ainda não há voz) |
| "o formato … é de estúdio" ao rodar `render` | formato de animação | use `estudio`, `estudio-fotos`, `estudio-render` |
| Desenho animado: render demora ou enche o disco | Remotion copia `public/` a cada render | veja "Armadilhas" no guia do motor (TMPDIR, apagar pacotes antigos) |
| Render de estúdio lento | 3D quadro a quadro | normal: minutos por vídeo; confira tudo por fotos antes |

## Checklist

- [ ] Li o guia do motor/estilo antes de escrever cena ou JSON.
- [ ] Olhei as fotos de cada plano/cena antes do render, e a folha final depois.
- [ ] Nada importante fora da área segura nem atrás da legenda.
- [ ] QA sem `!!`, ou cada `!!` explicado.
- [ ] O MP4 foi enviado ao usuário.
