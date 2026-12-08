# Referências de vídeo

Onde ver, em movimento, o que cada motor faz. Use para escolher o formato e como régua de qualidade (a skill nex-direcao pede uma obra de referência antes de qualquer cena).

## Motores incluídos

| Motor | Formatos | Onde ver |
|---|---|---|
| Estilos rápidos e explicadores (claude-animation-skills) | low-poly, minecraft, kurzgesagt, dan-koe, graph, map-route, breakdown, minimalistic-graphics, palito, cartoon-3d | https://novitckii.com/resources/animation-skills/ e https://novitckii.com/resources/animation-styles/ |
| Desenho animado 2D/3D (Animated-23D-Xavier) | desenho-2d, desenho-3d | imagens em `motores/desenho/references/3d/`; os exemplos Pisa, ponte e Santos Dumont renderizam com `nex.py estudio <projeto> desenho` |
| Texto animado (nex) | impacto, limpo, editorial, neon, caderno, pop | `formatos/galeria.jpg` e `docs/img/demo-texto.mp4` |
| Diálogo 3D (nex) | `dialogo-3d`: a pessoa pergunta, a IA responde | `docs/img/dialogo-3d.jpg` e `docs/img/demo-dialogo.mp4` |
| Nanquim (nex) | `nanquim`: história em tinta com letras animadas | `docs/img/nanquim.jpg` e `docs/img/demo-nanquim.mp4` |
| Sob medida (nex) | painel-escuro e os que você recriar | `docs/img/sob-medida-amostra.jpg` e `docs/img/demo-sob-medida.mp4` |

## Motores extras (instalados sob demanda)

| Motor | Galeria |
|---|---|
| Lemo-Opuscar: 99 estilos de filme | https://lemomo-ai.github.io/lemo-opuscar/ |
| anidoodle: 32 estilos desenhados em código | https://github.com/alexgreensh/anidoodle |
| huashu-art-motion: 36 estilos artísticos | https://github.com/alchaincyf/huashu-art-motion |
| brag: vídeo de lançamento a partir de um site | https://github.com/latent-spaces/brag |
| vox-director: colagem de papel | https://github.com/Alisa0808/vox-director |
| Manim: animação matemática | https://3b1b.github.io/manim/ |

## Como usar um vídeo seu como referência

- **Para modelar a estrutura** (ângulo, hook, body, CTA): `/novo-video` → "com base em referência" e anexe o vídeo.
- **Para copiar só as cores e o clima** num formato de texto: anexe na pergunta do formato.
- **Para recriar o formato inteiro** (layout, componentes, ritmo): anexe na pergunta do formato; se nada do catálogo servir, a skill nex-recriar estuda, constrói, compara lado a lado e salva o formato.

Em todos os casos: aproveita-se estrutura, estilo e ritmo. Personagens, marcas, rostos, músicas e textos de outra pessoa não são copiados.
