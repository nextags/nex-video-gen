# Motores extras (consulta)

Bibliotecas de estilos externas que o nex-video-gen **não inclui** (são grandes e têm licenças próprias), mas sabe instalar e alimentar. Use quando o formato pedido não está nos motores incluídos e não vale recriar do zero.

`nex`: ver `../SKILL.md`.

```bash
nex motor listar                # o catálogo, com licença e tamanho
nex motor instalar <id>         # baixa do repositório oficial para ~/.nex-video-gen/motores/<id>
nex motor onde <id>             # pasta e guias para ler
```

| id | O que faz | Escolha quando | Atenção |
|---|---|---|---|
| `opuscar` | Lemo-Opuscar: 99 estilos de filme em código, em 15 categorias (pintura, gravura, papel, 3D, HUD, dados, mapa, documentário de arquivo…), com método de direção, trilha por amostras, efeitos e voz | o usuário quer um estilo artístico específico, ou um filme com direção completa | os guias são CC BY-NC (uso não comercial dos textos); os filmes feitos são do usuário; mascotes e marcas que aparecem nas demonstrações não são licenciados |
| `anidoodle` | 32 estilos desenhados em código: ilustração, filme, gráfico 3D, explicador, animação para web, com trilha composta e narração; tudo determinístico | desenho que se faz na tela, cara de feito à mão, filme de lançamento | Apache 2.0; pacote de sons opcional com atribuição |
| `huashu` | 36 estilos artísticos + 16 receitas, 9 gramáticas de animação explicativa, desmontar e recriar uma animação | explicador narrado em estilo artístico | MIT; guias em chinês (README em inglês) |
| `brag` | vídeo de lançamento de 15-25 s a partir do código de um site ou app, em HyperFrames, com 7 tons | o produto é um site/app e o código está na pasta | MIT |
| `vox` | explicador em colagem de papel com imagens e movimento gerados por IA | estética de colagem jornalística | MIT; usa uma API paga: mostre o custo e peça o ok antes |
| `manim` | animação matemática precisa em Python | matemática, física, dados, algoritmos | MIT; precisa de OpenGL e LaTeX |

## Como um motor extra entra no processo

O briefing, o ângulo, o hook, o roteiro e a voz continuam os do nex-video-gen. O motor extra faz só a imagem.

1. **Briefing:** grave `"formato": "extra:<id>"` e, se houver, o estilo dentro dele (`"estilo_extra": "watercolor"`). Mostre ao usuário a galeria do motor (o endereço está em `motor listar`) para ele escolher o estilo vendo.
2. **Cena, roteiro e mapa:** `CENA.md`, roteiro com `fala` e `plano`, e `EDICAO.md`, como em todo vídeo.
3. **Voz:** a do projeto. `nex exportar <projeto>` cria `saida/externo/` com `script.json` (as falas), `SCRIPT.md` (falas com o segundo de cada uma), `audio/vo.wav` e `audio/vo.words.json` (`[{w, s, e}]`). Entregue ao motor como "a gravação e os tempos do usuário": todos aceitam.
4. **Produção:** leia os guias do motor (`motor onde <id>`) e siga-os dentro da pasta dele, com saída em 1080x1920. Se divergirem, a referência escolhida manda no visual; o guia do motor, na técnica; a `CENA.md`, no que acontece.
5. **Volta:** `nex importar-video <projeto> <mp4>` copia para `saida/video.mp4`; depois `nex qa <projeto>`.

## Regras

- **Leia a licença antes** e avise o usuário em uma linha o que ela implica para o uso dele (comercial ou não).
- **Demonstração não é o filme:** é o ponto de partida do código. O conteúdo é o do roteiro, com os materiais de `../../nex-referencia/references/materiais.md`.
- **Amostra antes:** produza de 5 a 7 s no motor e registre com `nex.py amostra <projeto> --arquivo <mp4>`; o filme inteiro só depois do ok.
- **Serviço pago** (geração de imagem, vídeo ou voz por API): custo estimado e ok do usuário antes de gastar.
- **Idioma:** texto na tela e voz em português; se o estilo do motor traz duas línguas empilhadas, use uma.
- Se o motor não instalar (sem git, sem internet), diga e ofereça o formato incluído mais próximo ou a skill nex-recriar.
