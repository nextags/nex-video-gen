# Estúdio de animação: palito, cartoon3d e desenho

| Motor | Tecnologia | Exemplo de fábrica | Leia antes, no guia |
|---|---|---|---|
| `palito` | canvas 2D | piratas, 37 s | `motores/animacao/estilos/stick-figure/GUIA.md`, "How it fits together" |
| `cartoon3d` | three.js | armaduras, 29,5 s | `motores/animacao/estilos/zach-d-films/GUIA.md`, "The engine" |
| `desenho` | three.js no Remotion | Torre de Pisa e ponte (2D), Santos Dumont (3D) | `motores/desenho/GUIA.md`, "Passo a passo"; em 3D, "Modo 3D" |

O resto de cada guia é consulta: valores do visual, consertos, armadilhas. Onde o guia mandar abrir um plano por ideia, copiar o plano mais parecido ou cortar a cada tantos segundos, vale a `CENA.md`.

O exemplo de fábrica ensina a API: como um boneco anda, como a câmera se move, como a luz é montada. **Cenário, objetos, enredo e ordem dos planos são os da sua `CENA.md`**, desenhados em funções novas. Filme que parece o exemplo com outro texto está errado.

## O que o comando `estudio` deixa pronto

`<projeto>/estudio/<motor>/` com o motor inteiro, `script.json` (as falas), `PLANO.md` (início, fim, fala, `plano` e o segundo de cada palavra) e a voz no lugar e no formato do motor:

- **palito:** `web/words.js`, `audio/words_new.json`, `audio/words_ref.json`; a legenda sai daí.
- **cartoon3d:** `audio/vo.words.json`, `audio/vo.wav`, `audio.m4a` e `CAPTIONS.txt`, que você cola sobre `CAPTIONS` e `DURATION` em `src/shots.js`.
- **desenho:** `public/words.json` e `public/voice.wav`; os instantes das viradas vão para o topo de `story.ts` (2D) ou para `T` em `scene.ts` (3D).

Voz e alinhamento dos guias originais já estão feitos: pule esses passos e não rode o `make.sh` do palito.

## Escrevendo

Os planos destes motores são trechos de tempo, e um plano pode atravessar várias frases. Para o mundo continuar de um plano ao outro, guarde o que mudou numa função comum, que os dois desenham.

- **palito** (`web/shots.js`): `SHOTS.push({start, end, tr, draw(ctx, lt, t)})`; `tr` é `'whip'` ou `'cut'`. Personagens em `chars.js` (`drawStick`, chapéus, rostos, braço com IK), cenário em `env.js`; objeto novo, função nova num `env2.js` listado no `index.html`.
- **cartoon3d** (`src/shots.js`): `build({makeStage})` devolve `{scene, camera, update(t)}`, listado em `SHOTS` com `start` e `end`. Pessoas: `makeHuman(outfit)`, `setPose`, `lerpPose`, `setMouth`. Efeitos em `props.js` (`sparks`, `streak`, `rippleOverlay`). Câmera: `cam`, `place`, `shake`. Objeto novo devolve um `THREE.Group`.
- **desenho** (`src/videos/<nome>/`): parta da pasta `pisa`, `bridge` ou `dumont3d`, registre a composição em `src/Root.tsx`. História em `story.ts` (`SHOTS`, `CAMS`, `KICKS`, `DOF`) ou `scene.ts` (`T`, `SHOTS`, `KEYS`, `ANCH`, `warpF`); mundo em `build.ts`, `world.ts`, `lights.ts`; bonecos em `toon.ts`, `cast.ts` ou `chars.ts`. Fotos e render pedem `--comp <Composição>`.

Tudo depende só do tempo: o render pode começar no meio de um plano. Texto dentro da cena em português; marca citada com logo e tela reais (`nex material`).

## Onde não pôr coisa importante

Legenda: palito y 1250 a 1420; cartoon3d y 1425 a 1545 (em 1920). Objeto a menos de 2 m da lente vira mancha na borda. No 9:16 o quadro é estreito: acompanhe um projétil por trás.

No `desenho`, `scripts/short_qa.py` acha quadro preto, branco, congelado e pulo.
