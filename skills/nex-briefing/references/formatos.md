# Formatos: qual serve à cena (consulta)

Abra depois de escrever a `CENA.md`. O assunto não escolhe o formato: "tecnologia" não pede neon, "número" não pede gráfico. Pergunte o que a cena precisa fazer.

| A cena precisa de… | Vá de | O que se perde |
|---|---|---|
| um lugar próprio, coisas que se transformam, câmera que atravessa, texto que mora na cena | `sob-medida`: você desenha em HTML, canvas ou three.js | tempo: é uma sessão de trabalho |
| quantidade, comparação, dinheiro, hábito: coisas concretas na mesa | `mesa-de-papel` | rosto e emoção |
| causa e efeito, como funciona, por que falha | `linha-acesa` | cor, produto, personagem |
| gente de cartum agindo, humor, exagero | `palito` (2D) ou `cartoon-3d` | o cenário de fábrica é o do exemplo; o seu é desenhado do zero |
| história num mundo pintado, com cidade, rua, multidão | `desenho-2d`, ou `desenho-3d` se a câmera gira em volta do personagem | render e preparação mais lentos |
| pessoa gravada dividindo a cena com objetos ou palavras | `sob-medida` com o kit; prontos: `palavra-atras`, `edicao-ao-vivo` | os prontos têm efeitos e posições fixos |
| duas pessoas conversando | `dialogo-3d` | troca de plano a cada fala; o mundo não se transforma |
| fábula ou lembrança em tinta | `nanquim` | cada bloco é um desenho novo; a ligação entre eles fica por conta da personagem |
| um momento só, dentro de outro vídeo | clipe rápido: `low-poly`, `minecraft`, `kurzgesagt`, `dan-koe`, `minimalistic-graphics`, `graph`, `map-route`, `breakdown` | cada um tem a cena dele; outra cena pede template próprio |
| um estilo artístico pedido pelo nome | motor extra (`nex motor listar`): grave `extra:<id>` | instalação, licença própria, às vezes custo |
| rapidez, muitas variações para testar | texto animado: `impacto`, `limpo`, `editorial`, `neon`, `caderno`, `pop` | não há mundo: são cartões com a fala. Diga isso ao usuário |

O sob medida é o caminho quando nada pronto comporta a cena. Texto animado é para quando o usuário quer rapidez, não para poupar trabalho seu.

## O que cada um é

| id | Cara | Esforço |
|---|---|---|
| `palito` | 2D colorido, contorno grosso, bonecos de cabeça grande | sessão de trabalho |
| `cartoon-3d` | 3D de estúdio, pessoas posáveis, impacto em câmera lenta | sessão de trabalho |
| `desenho-2d` / `desenho-3d` | mundo pintado com contorno preto; bonecos chapados ou com volume | sessão de trabalho |
| `mesa-de-papel` / `linha-acesa` | folha que sobe com papel recortado / desenho de giz no escuro, com um só traço aceso; em pé, deitado ou quadrado | sessão de trabalho, com peças prontas |
| `dialogo-3d`, `nanquim` | personagens prontos; o filme sai do roteiro | roteiro, fotos e um render de minutos |
| `palavra-atras`, `edicao-ao-vivo` | pessoa gravada com palavra gigante atrás, ou com cursores editando a tela | dados, recorte e um render |
| `impacto` | fundo escuro, letras gigantes, uma palavra amarela, sem legenda | um comando |
| `limpo` / `editorial` | fundo claro com respiro / papel creme com serifa | um comando |
| `neon` / `caderno` / `pop` | degradê com brilho / folha pautada à mão / cor chapada que troca | um comando |

Tudo menos o texto animado precisa de Node, navegador e `nex preparar`, uma vez (a **nex-video** cuida).

## Mostrar e perguntar

`nex formatos` lista tudo e imprime o caminho das duas imagens do catálogo: `formatos/galeria-animacao.jpg` e `formatos/galeria.jpg`. Envie a que tiver a sua recomendação, ofereça até 4 opções com a recomendada primeiro e grave `"formato": "<id>"`. Formato salvo: `"formato": "sob-medida"` e `"formato_salvo": "<nome>"`. Texto com clipes: o formato de texto, mais `"clipes": ["map-route"]`.

## O usuário mandou um vídeo: "quero como esse"

| A referência é… | Caminho |
|---|---|
| texto, números e cartões simples | formato de texto mais `nex estilo <projeto> <arquivo>` (copia cores e clima) |
| parecida com um motor ou com um formato salvo | esse motor ou formato |
| outra coisa | **nex-recriar**: estuda agora, constrói depois do roteiro e da voz |

Diga em uma linha qual caminho tomou.
