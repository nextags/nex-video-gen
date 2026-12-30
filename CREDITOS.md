# Créditos

O nex-video-gen junta, dentro de um processo único, o trabalho de quatro repositórios. Os motores de animação e as skills de escrita de origem estão **incluídos**, com as licenças originais.

| Onde está aqui | Origem | Autor e licença | O que mudou |
|---|---|---|---|
| `motores/animacao/` (kit, 8 estilos rápidos, motores palito e cartum 3D) | **claude-animation-skills**, https://github.com/artemnovitckii/claude-animation-skills | Artem Novitckii, MIT (`motores/animacao/LICENSE`) | pasta `skills/` renomeada para `estilos/` e cada `SKILL.md` para `GUIA.md`; removidos o instalador e o manifesto de plugin; o código dos motores não foi alterado |
| `motores/desenho/` (templates Pisa, ponte e Santos Dumont, áudio em código, scripts, relatórios de estilo) | **Animated-23D-Xavier** (skill `desenho-animado`) | Mr omi e Davi Xavier, MIT (`motores/desenho/LICENSE`) | `SKILL.md` renomeado para `GUIA.md`; as pastas `references/frames` e `references/sheets` (quadros de vídeos de terceiros usados como estudo) não foram incluídas |
| `referencias/originais/content-skills/` | **content-skills** | Artem Novitckii, MIT | `SKILL.md` renomeados para `GUIA.md` |
| `referencias/originais/copywriting-skills/` | **claude-code-copywriting-skills**, https://github.com/robpalmer99/claude-code-copywriting-skills | Rob Palmer, CC BY 4.0 | `SKILL.md` renomeados para `GUIA.md` |
| `formatos/galeria-animacao.jpg` | imagens de divulgação do claude-animation-skills + fotos renderizadas aqui | Artem Novitckii, MIT | montagem |

## Motores extras (não incluídos; baixados sob demanda do repositório oficial)

| Motor | Origem | Licença | O que o nex-video-gen aprendeu com ele |
|---|---|---|---|
| Lemo-Opuscar | https://github.com/lemomo-ai/lemo-opuscar (Lemomo / LemoLab) | código MIT; guias CC BY-NC 4.0; filmes de demonstração CC BY 4.0 | o método de direção (obra de referência, tratamento, mapa de deixas, som como metade do filme, um quadro de prova, uma rodada de consertos) e a ideia de efeitos sonoros sintetizados no quadro exato. A skill nex-direcao é um texto próprio, em português, baseado nessas ideias; nenhum trecho dos guias foi copiado |
| anidoodle | https://github.com/alexgreensh/anidoodle (Alex Greenshpun) | Apache 2.0 | "prove o visual em um quadro", crítico novo que não viu a produção, nada de ar morto |
| huashu-art-motion | https://github.com/alchaincyf/huashu-art-motion (花叔) | MIT | desmontar e recriar uma animação; conferir enquadramento |
| brag | https://github.com/latent-spaces/brag (Shunit Haviv Hakimi) | MIT | tempo de leitura por texto; "entra rápido e segura"; mostre a coisa de verdade |
| vox-director | https://github.com/Alisa0808/vox-director (Alisa Qian) | MIT | cadência: um corte a cada 4-6 s, dois planos por fala longa |
| Manim | https://github.com/3b1b/manim (3Blue1Brown LLC) | MIT | animação matemática |

Escrito para este repositório: as skills em `skills/` (em português, resumindo e adaptando os métodos acima ao fluxo do /novo-video), o comando `motor/nex.py`, a ponte para os motores (`motor/nexmotor/anim.py`), o motor de texto animado, a cena `clipe`, o motor sob medida (`motores/sob-medida/`), os efeitos sonoros e a mixagem (`motor/nexmotor/som.py`), e os formatos `dialogo-3d` e `nanquim` (`formatos/sob-medida/`): código, personagens, ícones e ilustrações desenhados para este repositório. A estrutura e o ritmo dos dois foram estudados em vídeos de referência; nenhum personagem, mascote, logotipo, texto ou quadro desses vídeos foi copiado.

## Fontes (em `motor/fontes/`, todas sob SIL Open Font License 1.1)

Anton, Archivo Black, Poppins, Lora e Comic Relief. As licenças estão nos arquivos `OFL-*.txt` da mesma pasta.

Nos estilos sob medida, também sob OFL 1.1, com a licença ao lado de cada fonte: Young Serif e Hanken Grotesk (`formatos/sob-medida/mesa-de-papel/web/fonts/`) e Newsreader (`formatos/sob-medida/linha-acesa/web/fonts/`). As texturas de papel foram geradas por código para este repositório.

Nos estilos de vídeo longo, sob OFL 1.1, com a licença ao lado: Instrument Serif, Inter, Lora e Poppins (`formatos/longo/estudio-claro/fontes/`) e Inter Tight (`formatos/longo/palco-pessoa/web/fontes/`).

## Ferramentas

Pillow e ffmpeg (texto animado); three.js, Rapier (física, Apache-2.0), GSAP, HyperFrames (HeyGen), Playwright e Remotion (animação), instalados pelo `preparar` e não incluídos aqui. A exceção é o estilo `palco-pessoa`, que traz three.js 0.169 e opentype.js 1.3.4 (os dois MIT) em `web/vendor/`, com as licenças. As salas de fundo em `motores/longo/pessoa/cenarios/` são renders próprios; as texturas delas são CC0, do Poly Haven. Opcionais: API da ElevenLabs ou da OpenAI para a voz, Kokoro para voz local, faster-whisper para sincronia exata de áudio importado, Depth Anything V2 Small (Apache-2.0) para a profundidade das fotos e OpenCV para o acabamento da pessoa gravada. Nenhuma delas vem neste repositório.

## Imagens do README (`docs/img/`)

`capa.jpg`, `curtos.webp`, `video-longo.jpg`, `edit-musica.jpg`, `estilos.jpg` e `sala-e-tela.jpg` são quadros de vídeos feitos com o nex-video-gen. O que veio de fora, tudo CC0:

- **Texturas, luz e a caneta:** Poly Haven (https://polyhaven.com) e ambientCG (https://ambientcg.com).
- **Carro da miniatura:** ToyCar, de Guido Odendahl e Eric Chadwick (https://github.com/KhronosGroup/glTF-Sample-Assets).
- **Fotos do restaurante**, no Wikimedia Commons, vindas do Unsplash: `Adam Jaime 2016-08-04`, `Restaurant Workers`, `Preparing the dinner (qkcR-gjt3_g)`, `Gourmet Chef`, `Gourmet meal and white wine`, `Smoke over a grill`, `Chefs at Work` e `Vintage wine dinner for two`.

## Clipes da página (`docs/clipes/`)

Feitos com o nex-video-gen. Em cada um, o que veio de fora. O material continua com a licença do autor: quem quiser usar uma imagem, um modelo ou uma letra deve pegar no endereço de origem. Os clipes da página não levam som; o som está só na comparação de antes e depois.

**Pão francês** (`pao.mp4`)

- textura de papel Paper005 · ambientCG · CC0 · https://ambientcg.com/a/Paper005
- textura de madeira wood_table_worn · Dimitrios Savva, Rico Cilliers (Poly Haven) · CC0 · https://polyhaven.com/a/wood_table_worn
- fonte Alfa Slab One · JM Sole · SIL OFL 1.1 · https://github.com/google/fonts/tree/main/ofl/alfaslabone
- fonte Oleo Script · soytutype · SIL OFL 1.1 · https://github.com/google/fonts/tree/main/ofl/oleoscript

**Chaveiro** (`chaveiro.mp4`)

- texturas de madeira, metal e parede · Poly Haven e ambientCG · CC0 · https://polyhaven.com e https://ambientcg.com
- fontes Poppins e Anton · Indian Type Foundry; Vernon Adams · SIL OFL 1.1 · https://fonts.google.com

**Muitos anúncios** (`campanha.mp4`)

- luz de estúdio studio_small_08 · Poly Haven · CC0 · https://polyhaven.com/a/studio_small_08
- fontes Anton e Poppins · Vernon Adams; Indian Type Foundry · SIL OFL 1.1 · https://fonts.google.com
- three.js r169 · mrdoob e colaboradores · MIT · https://github.com/mrdoob/three.js

**Bicicleta** (`bicicleta.mp4`)

- fonte Poppins · Indian Type Foundry · SIL OFL 1.1 · https://fonts.google.com/specimen/Poppins

**Restaurante** (`restaurante.mp4`)

- fotos de cozinha, grelha, pratos e mesas · Adam Jaime e outros autores do Unsplash, no Wikimedia Commons · CC0 1.0 · https://commons.wikimedia.org/wiki/File:Adam_Jaime_2016-08-04_(Unsplash).jpg, https://commons.wikimedia.org/wiki/File:Smoke_over_a_grill_(Unsplash).jpg, https://commons.wikimedia.org/wiki/File:Restaurant_Workers_(Unsplash).jpg, https://commons.wikimedia.org/wiki/File:Gourmet_Chef_(Unsplash).jpg, https://commons.wikimedia.org/wiki/File:Preparing_the_dinner_(Unsplash_qkcR-gjt3_g).jpg, https://commons.wikimedia.org/wiki/File:Vintage_wine_dinner_for_two_(Unsplash).jpg, https://commons.wikimedia.org/wiki/File:Gourmet_meal_and_white_wine_(Unsplash).jpg, https://commons.wikimedia.org/wiki/File:Chefs_at_Work_(Unsplash).jpg

**Linha Acesa** (`linha.mp4`)

- Newsreader (fonte) · Production Type · OFL 1.1 · https://fonts.google.com/specimen/Newsreader

**Cheiro de chuva** (`chuva.mp4`)

- texturas de terra e céu · Poly Haven · CC0 · https://polyhaven.com/a/mud_cracked_dry_03, https://polyhaven.com/a/brown_mud_dry, https://polyhaven.com/a/kloppenheim_07_puresky
- fontes Lora e Poppins · Cyreal; Indian Type Foundry · SIL OFL 1.1 · https://fonts.google.com

**Nanquim** (`nanquim.mp4`)

- Anton (fonte) · Vernon Adams · OFL 1.1 · https://fonts.google.com/specimen/Anton
- Lora (fonte) · Cyreal · OFL 1.1 · https://fonts.google.com/specimen/Lora

**Texto animado** (`texto.mp4`)

- textura de papel Paper001 · ambientCG · CC0 1.0 · https://ambientcg.com/a/Paper001
- fontes Anton, Poppins, Lora, Archivo Black e Comic Relief (as mesmas do motor) · Vernon Adams; Indian Type Foundry; Cyreal; Omnibus-Type; Jeff Davis · SIL OFL 1.1 · https://fonts.google.com

**Consórcio** (`consorcio.mp4`)

- carro ToyCar (modelo 3D) · Guido Odendahl e Eric Chadwick · CC0 1.0 · https://github.com/KhronosGroup/glTF-Sample-Assets/tree/main/Models/ToyCar
- caneta, luz de estúdio e madeira da mesa · Poly Haven · CC0 1.0 · https://polyhaven.com/a/stationery_supplies, https://polyhaven.com/a/brown_photostudio_02, https://polyhaven.com/a/wood_table_worn
- relevo do papel Paper001 · ambientCG · CC0 1.0 · https://ambientcg.com/a/Paper001
- fontes Caveat, Lora e Poppins · Impallari Type; Cyreal; Indian Type Foundry · SIL OFL 1.1 · https://fonts.google.com
- three.js r169 · mrdoob e colaboradores · MIT · https://github.com/mrdoob/three.js

**Gravação de uma pessoa** (`pessoa.mp4`)

- objetos em 3D (vintage_video_camera, television_02, potted_plant_04, wicker_basket_01, croissant) e texturas · Poly Haven · CC0 · https://polyhaven.com
- fotos na tela do celular e no mural: Artisan Loaves of Bread (Unsplash).jpg; Athena Lam 2016 (Unsplash).jpg; David Grier playing a session at Stargel Studios, April 2 2024.jpg; A close-up view of an Elna sewing machine needle.jpg; Biarritz, France (Unsplash 8qYThFAxsCs).jpg; Chet ellik kulol master klass o'tmoqda, (I Kulolchilik forumi Rishton-2023).jpg; Dan carlson 2016 (Unsplash).jpg; 'Giant Exhibition Magma' coleus IMG 0887.jpg; Anete Lūsiņa 2016-10-07 (Unsplash).jpg; Ball of orange yarn (Unsplash).jpg; Baguette-246424.jpg; Handmade surfboard (Unsplash).jpg; Close-up of a guitar.jpg; 2010 Bowl Skateboarding Corner Indy (8420189509).jpg; Bûche de Noël, étape 2-4, cut it and reassemble it so that it looks like a log with branches.jpg; Birdseye 05.jpg; Close-up of Hand Holding Coffee Machine - Credit to http homedust.com (42368420594).jpg; Adrenaline (Unsplash).jpg · vários autores, no Wikimedia Commons · CC0 · https://commons.wikimedia.org (procure pelo nome do arquivo)
- letra Instrument Serif · Instrument · SIL OFL 1.1 · https://fonts.google.com/specimen/Instrument+Serif

**Tela de aplicativo** (`telas.mp4`)

- Inter (fonte) · Rasmus Andersson · OFL 1.1 · https://rsms.me/inter/

**Mesa de Papel** (`papel.mp4`)

- Paper005 (textura do papel) · ambientCG · CC0 · https://ambientcg.com/view?id=Paper005
- Young Serif e Hanken Grotesk (fontes) · seus autores, via Google Fonts · OFL 1.1 · https://fonts.google.com

**Som da comparação** (`comparar-antes.mp3` e `comparar-depois.mp3`)

- voz da própria gravação
- música lo-fi (item 135) · Mixkit · Mixkit Stock Music Free License · https://mixkit.co/free-stock-music/
- televisão e celular · efeitos gerados no ElevenLabs, usados dentro da obra · https://elevenlabs.io

A página usa a letra Inter (SIL OFL 1.1, licença em `docs/pagina/fontes/`) e ícones do Lucide (ISC). O símbolo do Claude é marca da Anthropic e aparece só para indicar o aplicativo.
