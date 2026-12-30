# Estilo tech (consulta)

Leia quando a pessoa pedir "tech", "estilo gringo", "igual esses perfis de IA/marketing/design", ou quando o assunto for software, IA, automação, método digital. É um repertório para combinar, não um modelo: dois carrosséis tech da mesma marca saem com capas diferentes.

## O que faz parecer tech de verdade

1. **Duas letras que contrastam.** Grotesca pesada, junta, entrelinha perto de 1, e **uma** expressão do título em serifada itálica (ou dentro de uma caixa cheia). É a palavra que vira a frase: "Você pediu 'comenta LINK'. E agora, *quem manda?*". Uma por cartão.
2. **Uma cor forte e os neutros da marca.** Claro, escuro e cor cheia se revezam entre os cartões. A mesma cor de fundo em sete seguidos cansa; três destaques no mesmo cartão se anulam.
3. **A interface é a imagem.** Em vez de ilustrar "automação", mostre a peça: a lista de comentários com a hora, o campo com a palavra, a mensagem saindo do celular, o prompt pronto para copiar. Conteúdo real e legível, uma ideia por peça. Tela com texto de enchimento denuncia na hora.
4. **Camada.** Um objeto passa na frente da letra, um painel sai da borda do celular, dois cartões se cruzam, um pedaço é cortado pela margem. Tudo alinhado em caixas separadas é slide.
5. **Escala.** Em cada cartão, uma coisa é enorme: a palavra, o número, o objeto. O resto é pequeno e organizado.
6. **Acabamento quieto.** Quadriculado quase invisível, grão fino, um brilho num canto só, sombra larga e macia. Um recurso de fundo por cartão.

## Capas que funcionam

| Capa | Peça | Cuidado |
|---|---|---|
| **Objeto que transborda** | objeto 3D acetinado saindo da tela ou da caixa, luz de estúdio de cima | o objeto encena o título; bolha solta não diz nada |
| **Pessoa recortada** | a foto real da pessoa da marca, título passando atrás da cabeça e na frente do peito | só com foto dela, em `anexos` ou `material/`; não gere rosto que passe por ela nem mude o que ela fez |
| **Objeto de luz** | ícone do assunto feito de pontos de luz, sobre quase preto | um só, grande; aqui a imagem é fundo (`{{fundo}}`), não recorte |
| **Preto e branco com uma cor** | mão ou objeto em foto P&B, e só o que importa na cor da marca | a cor aparece num lugar só |
| **Número gigante cortado** | número ocupando a largura, recorte na frente | o número tem fonte |
| **Cena impossível** | foto realista de algo que não acontece e explica a ideia | uma ideia absurda só, luz e sombra de foto de verdade |

## Miolo: mostre acontecendo

Tape o título. A peça sozinha ainda conta o que aconteceu? Se sobra um ícone, uma linha e um botão, ela só enfeita.

| Fraco | Forte |
|---|---|
| sino ao lado de "na véspera" | a notificação inteira na tela travada: quem manda, a hora, "Rafa, seu corte é amanhã às 15h. Confirma?" e os dois botões |
| botão preto com um cursor | a linha das 15h da agenda passando de "aguardando" para "confirmado", com o dedo saindo |
| relógio e fichas em branco | a agenda do dia com um nome riscado e outro, da lista de espera, entrando no lugar |
| frase "a IA lê o print" | o print de um lado, a tabela preenchida do outro, uma linha marcada nos dois |

- **A peça ocupa metade do cartão ou mais**, encosta na margem ou sai pela borda. Caixinha no meio do vazio é slide.
- **O título enche a largura**: de 110 a 160 px, em duas a quatro linhas. Abaixo de 100 px, corte palavras antes de diminuir a letra.
- **Cada momento com tela própria é um cartão.** "Avisa na véspera, confirma, e se cancelar chama outro" são três telas, não uma lista.

Peças que rendem: passo com etiqueta e uma peça de interface. Prompt inteiro num painel escuro, com a parte que muda na cor. Comparação de dois painéis cruzados. Lista de ferramentas com ícone, nome, para que serve (até três por cartão). Seleção de editor em volta da palavra. Lista com hora. Barra ou número em destaque. **Não repita a mesma peça em cartões seguidos.**

Etiqueta, ícone, @, progresso e seta entram com função: a etiqueta diz o passo, o ícone separa itens de uma lista, a seta liga duas partes. Se sair e ninguém sentir falta, tire. O fecho retoma a capa e pede uma coisa só.

## Como fazer aqui

Neste estilo, o melhor resultado vem de **letra exata com imagem gerada**: todos os cartões em `html` com o kit de peças (`references/html.md`), e na capa, no fecho e onde mais pedir, um objeto gerado com `"recorte": true`. A letra fica idêntica do primeiro ao último, a tela é legível e o objeto passa na frente do título. `gpt` inteiro continua ótimo para cena impossível e foto com título.

- A pessoa já deu cor e pediu tech? Pule as três direções e vá direto ao exemplo. Se for mostrar caminhos, `direcoes` faz a capa inteira pelo GPT, só para escolher; a escolhida se refaz em `html` com `recorte`, com mais uma geração.
- Escreva em `sistema.imagem` a matéria e a luz do objeto ("3D acetinado, luz de estúdio macia de cima") para capa e fecho parecerem da mesma coleção.
- Conceito claro antes do efeito: descreva a capa sem falar em estilo. "Celular transbordando de comentários" se sustenta; "fundo escuro com neon" não.
- Logo de ferramenta citada: o arquivo oficial, pequeno, sem mudar cor nem forma, e sem sugerir parceria.
- Exemplo dentro da tela (nome, mensagem, número) é fictício e parece fictício: número redondo, nome comum, "exemplo" escrito perto quando for tabela ou gráfico. Resultado de cliente, avaliação e depoimento, só de verdade.

## O que envelhece

Degradê roxo com azul; robô e cérebro brilhando; neon em tudo; vidro fosco por cima de tudo; cinco pílulas no mesmo cartão; todo título com caixa colorida; cópia da cara de um perfil famoso. Da referência se leva o princípio, e a marca entra com a cor, a letra e o assunto dela.
