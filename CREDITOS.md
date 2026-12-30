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

## Imagens do README e da página (`docs/img/`)

`capa.jpg`, `curtos.webp`, `video-longo.jpg`, `edit-musica.jpg`, `estilos.jpg`, `sala-e-tela.jpg` e os vídeos `demo-pao.mp4`, `demo-chaveiro.mp4` e `demo-bicicleta.mp4` são quadros de vídeos feitos com o nex-video-gen. O que veio de fora, tudo CC0:

- **Texturas, luz e a caneta:** Poly Haven (https://polyhaven.com) e ambientCG (https://ambientcg.com).
- **Carro da miniatura:** ToyCar, de Guido Odendahl e Eric Chadwick (https://github.com/KhronosGroup/glTF-Sample-Assets).
- **Fotos do restaurante**, no Wikimedia Commons, vindas do Unsplash: `Adam Jaime 2016-08-04`, `Restaurant Workers`, `Preparing the dinner (qkcR-gjt3_g)`, `Gourmet Chef`, `Gourmet meal and white wine`, `Smoke over a grill`, `Chefs at Work` e `Vintage wine dinner for two`.
