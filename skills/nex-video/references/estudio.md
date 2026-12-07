# Estúdio de animação: o método

Vale para os três motores de estúdio. Cada um tem o guia próprio (a skill original, em `motores/`), com a API e os consertos; este arquivo é o que os três têm em comum e como eles se encaixam no projeto.

| Motor | Formatos | Tecnologia | Exemplo que vem pronto | Guia |
|---|---|---|---|---|
| `palito` | palito | canvas 2D, Playwright | reel de 37 s dos piratas (10 planos) | `motores/animacao/estilos/stick-figure/GUIA.md` |
| `cartoon3d` | cartoon-3d | three.js, Playwright | curta de 29,5 s das armaduras (9 planos) | `motores/animacao/estilos/zach-d-films/GUIA.md` |
| `desenho` | desenho-2d, desenho-3d | three.js dentro do Remotion | Torre de Pisa (2D, 12,6 s), ponte (2D, 67 s), Santos Dumont (3D, 20 s) | `motores/desenho/GUIA.md` + `references/` (STYLE_BIBLE e relatórios medidos) |

## 1. O que o comando `estudio` deixa pronto

`<projeto>/estudio/<motor>/` com o exemplo completo do motor, mais:

- `script.json`: as falas do roteiro, uma por item.
- `PLANO.md`: a tabela bloco a bloco (início, fim, fala, plano) e o segundo de cada palavra. **É a sua régua de tempo.**
- a voz do projeto no lugar e no formato que o motor lê, e o tempo de cada palavra:
  - palito: `web/words.js`, `audio/words_new.json` e `audio/words_ref.json` (a referência de tempo é a voz do projeto; não há distorção de tempo a fazer); as legendas saem daí sozinhas.
  - cartoon3d: `audio/vo.words.json`, `audio/vo.wav`, `audio.m4a` (prévia no navegador) e `CAPTIONS.txt`, que você cola sobre `CAPTIONS` e `DURATION` em `src/shots.js`.
  - desenho: `public/words.json` e `public/voice.wav`; os instantes das palavras-chave vão para o topo do `story.ts` (2D) ou para `T` em `scene.ts` (3D).

Os passos "Voice" e "align/words" dos guias originais estão feitos: pule-os. Não rode `make.sh` do palito (ele refaz voz e alinhamento em inglês); use `estudio-fotos` e `estudio-render`.

## 2. Da fala ao plano

O roteiro de formato de estúdio traz, em cada bloco, o campo `plano`: o que se vê enquanto a voz fala (skill nex-roteiro, referência "roteiro de animação"). Transforme em lista de planos:

- **Um plano a cada 2-4 s.** 8 a 10 planos para 30 s. O plano que mostra o mecanismo é o mais longo.
- **Ideia nova, enquadramento novo.**
- **Corte na palavra.** Início e fim de cada plano vêm dos tempos das palavras no `PLANO.md`, não de conta de cabeça.
- **A imagem chega 0 a 3 quadros antes da palavra dela**, nunca depois.
- **O gancho começa em ação no quadro 1.** Nada de logotipo, título ou fade de abertura.
- **Nunca mostre o que a voz acabou de descrever do mesmo jeito**: a imagem acrescenta (o exagero, a consequência, a reação).
- **Nada fica parado.** Toda espera tem um avanço lento de câmera (zoom de lente, não andar com a câmera em direção aos bonecos).

Escreva essa lista primeiro em texto (no próprio `PLANO.md`), com início e fim, e só então o código.

## 3. Escrevendo as cenas

Sempre **copie o plano mais parecido do exemplo** e troque personagens, objetos, poses e câmera. Não comece de arquivo em branco: o visual do motor mora nos valores do exemplo.

- **palito** (`web/shots.js`): `SHOTS.push({start, end, tr, draw(ctx, lt, t)})`; `tr` é `'whip'` ou `'cut'`. Personagens em `chars.js` (`drawStick`, chapéus, rostos, braço com IK), cenário em `env.js`. Objetos novos: funções novas em `env.js` ou num `env2.js` listado no `index.html`. Trilha e efeitos: edite as deixas de `audio.py` pelos tempos das palavras.
- **cartoon3d** (`src/shots.js`): uma função por plano, `build({makeStage})` devolve `{scene, camera, update(t)}`; liste em `SHOTS` com `start`/`end`. Pessoas: `makeHuman(outfit)` + `setPose`/`lerpPose`/`setMouth`. Objetos e efeitos em `props.js` (`sparks`, `streak`, `rippleOverlay`). Câmera: `cam`, `place`, `shake`. **`update(t)` depende só de `t`** (o render pode começar no meio do plano). Objeto novo: função pequena em `props.js` que devolve um `THREE.Group`.
- **desenho** (`src/videos/<nome>/`): copie `pisa` (2D), `bridge` (2D) ou `dumont3d` (3D) para uma pasta nova, registre a composição em `src/Root.tsx`. A história mora em `story.ts` (`SHOTS`, `CAMS`, `KICKS`, `DOF`) ou `scene.ts` (3D: `T`, `SHOTS`, `KEYS`, `ANCH`/`warpF`); o mundo em `build.ts`/`world.ts`/`lights.ts`; os bonecos em `toon.ts`/`cast.ts` (2D) ou `chars.ts` (3D). Os valores de luz, contorno, lente e cor estão no guia: não invente outros.

Texto dentro da cena (placas, etiquetas) em português. Sem logotipo, marca ou personagem de terceiros.

## 4. Onde não pôr coisa importante

- Área segura das redes: x de 100 a 980, y de 220 a 1500 (em 1080x1920). A folha de fotos marca em vermelho.
- Faixa da legenda: palito y ≈ 1250-1420; cartoon3d y ≈ 950-1030 de 1280 (≈ 1425-1545 em 1920). Rosto e objeto principal ficam fora.
- No 9:16 o quadro é estreito: para manter um projétil em quadro, acompanhe por trás.
- Objeto a menos de ~2 m da lente vira mancha cortada na borda.

## 5. Fotos antes de render (obrigatório)

`estudio-fotos <projeto> <motor> t1,t2,...`: pelo menos uma foto por plano, nos momentos mais cheios. Para cada foto:

- [ ] Dá para entender o que acontece sem som?
- [ ] Personagem inteiro em quadro (pé não cortado, cabeça não cortada)?
- [ ] Câmera fora de parede, de objeto e de cabeça de personagem?
- [ ] Rosto e objeto principal fora da faixa da legenda e dentro da área segura?
- [ ] Cores do motor (nada de rosto lilás, amarelo-limão, preto esmagado)?
- [ ] A legenda certa (em português) no tempo certo?

Erro de código aparece como mensagem no próprio comando. Só renderize o filme inteiro quando todos os planos passarem: o render leva minutos, a foto leva segundos.

## 6. Render, som e QA

`estudio-render` renderiza o filme, junta a voz do projeto (palito: com a trilha e os efeitos de `audio.py` quando numpy, scipy e soundfile estão instalados; desenho: o som feito em código segue o passo "Som" do guia, com `audio_tools/`), escala para 1080x1920 e grava `saida/video.mp4`. Trave os tempos da imagem antes de fazer o som; mudou a voz, `estudio-sinc` e refaça o som.

Depois: `qa`. No desenho animado há ainda o QA do próprio motor (`scripts/short_qa.py`: quadro preto, branco, congelado, pulo).

## 7. Quando o usuário pede mudança

| Mudou | O que refazer no estúdio |
|---|---|
| a voz ou o texto de uma parte | `estudio-sinc`; reajuste `start`/`end` dos planos daquela parte pelo novo `PLANO.md`; fotos; render |
| um plano | só a função daquele plano; fotos daquele trecho; render |
| o estilo (palito → cartoon-3d) | outro estúdio: `estudio <projeto> <outro motor>`; o roteiro e a voz são os mesmos, os planos são escritos de novo |
