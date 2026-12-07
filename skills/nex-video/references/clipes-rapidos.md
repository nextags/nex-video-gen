# Clipes rápidos: os oito estilos

Cada estilo é uma animação pronta que você personaliza com um JSON em `<projeto>/anim/<estilo>.json`. O guia de cada um (`motores/animacao/estilos/<estilo>/GUIA.md`) tem a especificação completa e as regras de gosto: leia a seção "Spec" e "Taste" do estilo escolhido antes de escrever o JSON. Um JSON vazio (`{}`) renderiza a cena padrão do estilo, o que serve para ver como ele é.

| Estilo | O que mostra | Especificação (exemplo) | Render |
|---|---|---|---|
| `low-poly` | 3D de videogame antigo: um cachorro espera na plataforma, o trem passa, ele continua lá na neve | `{"lines": ["ele esperou todo dia", "por quase 10 anos"], "sign": "SHIBUYA", "prev": "EBISU", "next": "HARAJUKU", "snow": true}` | ~1,5 min |
| `minecraft` | uma casinha se constrói bloco a bloco num morro, a chaminé encaixa, as janelas acendem | `{"lines": ["bloco a bloco", "casa."]}` (linha 1 até ~17 letras, linha 2 até ~9) | ~1,5 min |
| `kurzgesagt` | espaço em vetor chapado: os planetas empilhados entre a Terra e a Lua, com etiquetas | `{"lines": ["Todos os planetas cabem", "entre a Terra e a Lua?", "No ponto mais distante, sim."], "tag": "Cabem todos"}` | ~10 s |
| `dan-koe` | linha fina: um ponto vira uma árvore que se divide em dois a cada passo, as pontas acendem | `{"lines": ["uma escolha.", "depois a próxima."], "depth": 9, "seed": 5, "light": false}` | ~10 s |
| `minimalistic-graphics` | degraus de linha fina sobem, um ponto branco pula até o topo | `{"lines": ["cada passo parece pequeno.", "até você olhar para trás."], "steps": 5, "light": false}` | ~10 s |
| `graph` | uma linha se desenha e um número grande conta junto | `{"label": "Seguidores", "values": [1.2, 2.1, 5, 24, 100], "labels": ["Jan", "Mar", "Mai", "Jul", "Set"], "final": 100000, "prefix": "", "suffix": "", "dark": false}` | ~15 s |
| `map-route` | cidade branca em 3D, a rota se desenha, a câmera segue, o pino cai, o tempo conta | `{"destination": "Academia", "minutes": 9, "distance": 2.8, "unit": "km", "places": ["Cais", "Jardim", "Mercado", "Parque", "Canal"], "accent": "#2f7cf6", "seed": 7}` | ~1,5 min |
| `breakdown` | um celular se desmonta em camadas e cada peça ganha etiqueta | `{"title": "Celular", "subtitle": "Por dentro", "labels": [["Vidro", "0,6 mm"], ...6 no total, de cima para baixo], "time": "9:41", "date": "Sábado, 1 de novembro", "accent": "#F08A5D"}` | ~1,5 min |

Todos aceitam `"hold"` (segundos extras no fim) e `"template"` (um `template.html` copiado e editado por você, para mudar a cena: outro objeto na vista explodida, outra construção em blocos, outro trajeto no mapa; o guia do estilo explica o que editar). As cenas de `kurzgesagt` e `low-poly` são histórias específicas: para outro assunto, o caminho é o template próprio, seguindo as regras de estilo do guia.

## Regras

- **Dados reais.** No `graph`, só os números do usuário, do mais antigo ao mais novo; sem os pontos do meio, peça ou diga que a curva é ilustrativa.
- **Texto do clipe em português**, e curto. O `low-poly` usa uma fonte de pixel própria: só letras sem acento, dígitos, espaço, ponto e hífen na placa.
- **Dentro de vídeo com voz**, deixe os textos internos do clipe vazios quando a legenda do vídeo estiver ligada.
- **Confira a folha** (`<estilo>.sheet.jpg`): tudo dentro do retângulo vermelho; o último quadro mostra o estado final.
- **Um clipe por ideia.** Dois ou três clipes num vídeo de 30 s é o teto; o resto são cenas de texto.
- **Template próprio:** depois de cada mudança, confira com `--fotos` antes do render. Cada posição e escala depende só do tempo, para o vídeo poder ser renderizado a partir de qualquer quadro.

## Onde os clipes rendem mais

| Posição no vídeo | Estilo | Por quê |
|---|---|---|
| hook | `low-poly`, `map-route`, `breakdown` | imagem 3D inesperada para o dedo parar |
| prova com número | `graph` | o número contando prende mais que o número parado |
| "como funciona por dentro" | `breakdown` | mostra as partes |
| "passo a passo, aos poucos" | `minecraft`, `minimalistic-graphics` | construção visível |
| escala e comparação | `kurzgesagt` | tamanho relativo |
| escolha, efeito composto | `dan-koe` | a árvore que se divide |

No roteiro: `{"parte": "body", "fala": "...", "cena": "clipe", "arquivo": "anim/graph.mp4", "ajuste": "esticar"}`.
