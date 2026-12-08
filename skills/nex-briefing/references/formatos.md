# Escolha do formato visual

O formato decide como o vídeo é FEITO, não só a cara dele. São cinco famílias, e a pergunta ao usuário começa por elas.

## As famílias

| Família | O que é | Formatos | Esforço | Precisa de |
|---|---|---|---|---|
| **Animação pronta pelo roteiro** | filme de animação com personagens que sai inteiro do roteiro, sem programar cena: conversa em 3D entre a pessoa e a IA, ou história narrada em tinta com letras animadas | `dialogo-3d`, `nanquim` | o roteiro com os campos do formato, fotos de conferência e um render de minutos | Node, navegador, `nex.py preparar` |
| **Estúdio de animação** | um filme de animação inteiro, com personagens, cenário e câmera, escrito cena a cena em código (three.js, canvas, Remotion) | `palito`, `cartoon-3d`, `desenho-2d`, `desenho-3d` | uma sessão de trabalho: planos, fotos de conferência, ajustes, render de minutos | Node, navegador, `nex.py preparar` |
| **Clipes rápidos** | animações prontas de 4-8 s (3D e 2D) personalizadas por poucos campos; entram como cenas dentro de um vídeo de texto, ou vão sozinhas | `low-poly`, `minecraft`, `kurzgesagt`, `dan-koe`, `minimalistic-graphics`, `graph`, `map-route`, `breakdown` | minutos por clipe | Node, navegador, `nex.py preparar` |
| **Texto animado** | tipografia, números, gráficos, cartões e balões sincronizados com a voz | `impacto`, `limpo`, `editorial`, `neon`, `caderno`, `pop` | um comando; render em segundos | só Python e ffmpeg |
| **Sob medida** | um formato recriado a partir de um vídeo de referência, em HTML/CSS/GSAP/three.js, salvo para reutilizar | `sob-medida` (os salvos aparecem em `nex.py formatos`) | a primeira vez é uma sessão de trabalho (skill nex-recriar); depois, só trocar os dados | Node, navegador, `nex.py preparar` |

## Motores extras (mais de 160 estilos)

Além dos formatos incluídos, o nex-video-gen instala sob demanda seis bibliotecas de terceiros (`nex.py motor listar`): `opuscar` (99 estilos de filme em código: aquarela, gravura, recorte de papel, neon, HUD, mapa, desmontagem de produto…), `anidoodle` (32 estilos desenhados à mão em código), `huashu` (36 estilos artísticos), `brag` (vídeo de lançamento a partir do código de um site), `vox` (colagem de papel, com IA paga) e `manim` (matemática). Ofereça quando o usuário pedir um estilo artístico pelo nome ou nada do catálogo servir; mostre a galeria do motor e diga a licença em uma linha. No brief: `"formato": "extra:<id>"`.

## Como mostrar e perguntar

1. Rode `nex.py formatos` (lista as famílias e imprime o caminho das imagens) e `nex.py doutor` (diz se os motores de animação estão preparados).
2. Envie ao usuário **as duas imagens**: `formatos/galeria-animacao.jpg` (clipes rápidos e estúdios) e `formatos/galeria.jpg` (texto animado).
3. Pergunte primeiro a família, com quatro opções e a recomendação:
   - "Animação pronta: diálogo 3D com a IA ou história em nanquim (personagens, som e letras animadas, sem esperar uma sessão de estúdio)"
   - "Animação com personagens e cenas escritas uma a uma (leva mais tempo, é o que mais chama atenção)"
   - "Texto animado com clipes 3D nos momentos-chave (equilíbrio)"
   - "Texto animado (mais rápido, bom para testar muitas variações)"
4. Depois, o formato dentro da família (até 4 opções por pergunta; recomende um).
5. Grave no brief: `"formato": "<id>"`. Para a opção do meio, grave o formato de texto e, em `"clipes"`, os estilos rápidos pretendidos (ex.: `["map-route", "graph"]`).

Se os motores não estiverem preparados e o usuário quiser animação, diga em uma linha que a preparação é feita uma vez (a skill nex-video cuida) e siga.

## Recomendação

| Situação | Vá de |
|---|---|
| curiosidade, "e se…", explicar um mecanismo com humor | `palito` |
| "X aguenta Y?", demonstração física, comparar opções, produto em ação | `cartoon-3d` |
| história verdadeira e visual (origem da marca, caso histórico, ciência) | `desenho-2d` |
| história com um personagem fixo (mascote, apresentador do canal) | `desenho-3d` |
| anúncio direto, oferta, muitas variações para testar | texto: `impacto` ou `pop` |
| marca premium, serviço, B2B | texto: `limpo` ou `editorial` |
| tecnologia, apps, IA | texto: `neon`, com clipes `breakdown` ou `graph` |
| entrega, trajeto, logística | texto + clipe `map-route` |
| crescimento, resultado em número | texto + clipe `graph` |
| "o que tem dentro", como é feito | texto + clipe `breakdown` |
| constância, construir aos poucos | texto + clipe `minecraft` ou `minimalistic-graphics` |

Desempates:
- **Persona menos consciente** → formatos que parecem conteúdo (estúdio, editorial, caderno). **Persona pronta** → formatos que parecem oferta (impacto, pop).
- **Prazo curto ou lote de variações** → texto (com clipes). **Um vídeo para marcar** → estúdio.
- **O ângulo é uma história ou um mecanismo físico?** → estúdio. **É um argumento ou uma oferta?** → texto.
- Avise antes de o usuário escolher estúdio: é uma sessão de trabalho, com idas e vindas por fotos, e cenário totalmente novo custa mais do que reaproveitar o que o motor já tem.

## Os formatos de estúdio em uma linha

| id | Cara | Vem pronto com |
|---|---|---|
| `palito` | cartum 2D colorido, contorno grosso, bonecos-palito de cabeça grande, câmera sempre andando, transição em chicote, legenda de 1-2 palavras, trilha e efeitos em código | um reel de 37 s (piratas): céu, mar, navio, convés, barris, canhão |
| `cartoon-3d` | 3D de estúdio com céu azul, pessoas de cartum posáveis, objetos, câmera lenta nos impactos, onda vermelha de força, legenda de 1-3 palavras | um curta de 29,5 s (armaduras): pessoas com roupas trocáveis, pistola, espada, escudo, arco, faíscas |
| `desenho-2d` | mundo 3D pintado com contorno preto, bonecos 2D chapados, céu saturado, fundo desfocado, câmera deslizando | Torre de Pisa (12,6 s) e a ponte (67 s): cidade, casas, rio, multidão |
| `desenho-3d` | o mesmo mundo, com bonecos 3D de verdade e câmera girando em volta | Santos Dumont (20 s): aeroporto, Paris 1906, avião antigo |

## Os formatos de texto em uma linha

| id | Cara |
|---|---|
| `impacto` | fundo escuro, letras gigantes, uma palavra em amarelo, corte seco, sem legenda (o texto é a legenda) |
| `limpo` | fundo claro, muito respiro, uma cor de destaque |
| `editorial` | papel creme, serifa, marca-texto |
| `neon` | degradê azul-roxo, grade, brilho ciano |
| `caderno` | folha pautada, letra de mão, caneta vermelha |
| `pop` | cor chapada que troca a cada cena, etiqueta preta |

Depois que o roteiro existir, dá para ver o vídeo do usuário em qualquer formato de texto sem renderizar: `nex.py quadros <projeto> --formato <id>`.

## O usuário anexou um vídeo na pergunta do formato

Olhe o vídeo (`nex.py estudar <projeto> <arquivo>` gera as folhas de quadros) e decida:

| A referência é… | Caminho |
|---|---|
| texto, números e cartões simples | formato de texto + `nex.py estilo <projeto> <arquivo>` (copia paleta e clima para o `estilo.json`) |
| boneco-palito, cartum 3D ou desenho animado como os dos motores | o formato de estúdio correspondente |
| um formato já salvo em `formatos/sob-medida/` | `"formato": "sob-medida"`, `"formato_salvo": "<nome>"` |
| **nenhum dos anteriores** (layout próprio, painéis de interface, HUD, estética que o catálogo não tem) | **skill nex-recriar**: estuda, constrói sob medida, compara lado a lado e salva como formato novo |

Diga ao usuário qual caminho tomou. Recriar é uma sessão de trabalho; o segundo vídeo no mesmo formato é rápido.

Copia-se estrutura, paleta, letras, componentes e ritmo. Não se copia logotipo, personagem, rosto, marca, cena, música ou texto de outra pessoa: entra o equivalente do usuário.
