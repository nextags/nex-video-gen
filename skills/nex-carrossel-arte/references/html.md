# Cartão em `html` (consulta)

Para o que precisa ser exato: gráfico, tabela, preço, tela, letra da marca em arquivo. Escreva `cartoes/NN.html` e rode `gerar`; mudou o arquivo, o css ou a foto que ele usa, rode `gerar` de novo (`--ajuste` só serve para a imagem de fundo). O motor lê o texto do html e aponta o que ficou diferente do aprovado; texto a mais, de dentro da tela, pode.

O comando deixa ao lado o `sistema.css`, com as cores (`--fundo`, `--texto`, `--destaque`, `--apoio`), as letras `Titulo` e `Texto` (dos arquivos em `letras.arquivo_*`) e o tamanho do cartão. Imagem e letra só de dentro da pasta de trabalho; nada da internet.

```html
<!doctype html><meta charset="utf-8"><link rel="stylesheet" href="sistema.css">
<style>
 body{background:var(--fundo);color:var(--texto);font-family:Texto;padding:110px 100px;box-sizing:border-box}
 h1{font:800 92px/1 Titulo;margin:0 0 60px;text-wrap:balance}
 .l{display:grid;grid-template-columns:270px 1fr 90px;align-items:center;gap:20px;font-size:38px;margin:22px 0}
 .b{height:46px;background:var(--texto)} .foco{background:var(--destaque)}
</style>
<h1>Título aprovado</h1>
<div class="l">Pneu<div><div class="b" style="width:85%"></div></div>183</div>
<div class="l">Radiador<div><div class="b foco" style="width:100%"></div></div>216</div>
```

## Imagem gerada dentro do html

Com `imagem` preenchida, ela é gerada antes, sem texto e na mesma luz da série, e entra onde você escrever `{{fundo}}`: `background:url({{fundo}}) center/cover`. Sem `imagem`, não use `{{fundo}}`.

Com `"recorte": true` no cartão, a `imagem` sai como objeto solto em fundo transparente, já sem a sobra em volta: `<img class="cortado" src="{{recorte}}">`. Descreva só o objeto, sem cenário. Se ele tampar o texto, o motor avisa; tampar um pedaço pequeno de uma letra grande dá profundidade, tampar uma palavra não. Recorte que vem com fundo ou meio transparente é pedido de novo sozinho, uma vez; se avisar mesmo assim, use `--ajuste`. Dentro do Codex, quem pede de novo é você: olhe se o objeto está inteiro e opaco antes de rodar `receber`; com defeito, gere mais uma vez e deixe no destino a melhor das duas. `{{logo}}` é o arquivo da assinatura. Arquivo seu entra pelo caminho: `../../../../material/foto.png`.

## O kit de peças

Acrescente `<link rel="stylesheet" href="kit.css">` depois do `sistema.css`. Ele traz letra, ícones e peças de interface, e distribui as cores da marca para se lerem: claro é claro mesmo que a marca seja preta, e destaque claro (lima, amarelo) vira fundo de letra escura, nunca letra no claro. Use `--papel`, `--tinta`, `--no-claro`, `--no-escuro` e `--sobre-destaque` no que você criar; mude o que quiser no `<style>` do cartão. Fonte da marca: `body{--letra:Titulo}`. Letra de código, só a da classe `mono` ou `sobre`: `font-family: monospace` cai na Courier.

| Para | Classes |
|---|---|
| fundo do cartão | `<body class="escuro">` ou `cor` (sem nada, claro) + uma de `grade`, `brilho-canto`, `brilho-base` + `grao` |
| título | `h1`, `h1 class="capa"`; dentro dele, `<em>` é a serifada itálica e `<mark>` é a caixa cheia |
| texto | `fraco`, `destaque`, `sobre` (linha pequena monoespaçada), `mono` |
| etiqueta e botão | `selo` (+ `cor`, `vazio`, `pilula`), `botao` |
| moldura | `topo`, `pe`, `passos` com `<b class="ja">` |
| painel | `painel` (+ `tinta` escuro, `claro` sobre cartão escuro ou de cor), `janela` (cabeçalho), `linha` (+ `foco`), `fim` empurra para a direita, `chave` (+ `nao`), `barra-dado` |
| conversa | `fone`, `balao` (+ `meu`), `rosto` |
| prompt | `painel tinta` com `texto-copiar`; a parte que a pessoa troca vai em `<u>` |
| ícone | `<i class="i busca"></i>`, solto ou dentro de `icone` (+ `cor`, `leve`); logo de aplicativo em `app` |
| camada | `frente`, `atras` (posição sua), `flutua` (sombra), `selecao` (alças de editor), `cortado` |

Ícones: busca comentario enviar link certo errado sino agenda relogio coracao salvar compartilhar pessoa pessoas raio brilho imagem tocar arquivo pasta grafico subindo sacola cartao lugar telefone email cadeado estrela seta seta-cima curva copiar mais ajustes camadas repetir alerta cursor robo codigo terminal baixar olho curtir etiqueta lista.

```html
<!doctype html><meta charset="utf-8"><link rel="stylesheet" href="sistema.css"><link rel="stylesheet" href="kit.css">
<style> h1{font-size:134px;margin:34px 0 26px} .painel{margin-top:auto} </style>
<body class="escuro brilho-canto grao">
<span class="selo cor">Passo 2</span>
<h1>Depois, <em>qual palavra.</em></h1>
<p class="fraco">“quero o link” também vale.</p>
<div class="painel"><div class="janela"><i class="i comentario destaque"></i><span>Comentários</span></div>
 <div class="linha foco"><span class="rosto">M</span><b>LINK</b><span class="mono fraco">02:47</span></div>
 <div class="linha"><span class="rosto">R</span><span>quero o link</span><span class="mono fraco">03:12</span></div></div>
```

O tamanho do título é por cartão: ajuste até ele encher a largura sem quebrar mal. Peça igual em cartões seguidos, com o mesmo título em cima e painel embaixo, volta a ser modelo pronto: mude o que é enorme em cada um.

## Para não virar slide

- **A capa e o fecho têm imagem de verdade** (`gpt`, ou `html` sobre fundo gerado). Caminhão desenhado com retângulo não para o dedo de ninguém. O `html` puro fica com os cartões de dado.
- **Um gráfico, uma conclusão.** O título diz o que os números mostram; a cor de destaque marca só a barra de que o título fala; o resto fica quieto.
- **A conta sai do arquivo da pessoa**, e a barra é proporcional a partir do zero. Diga de onde veio e de quando, uma vez, pequeno.
- **Mude o tamanho entre os cartões de dado:** um com o gráfico inteiro, outro com um número ocupando metade, outro com duas barras só. Cabeçalho, linha e rodapé iguais em todos é o retrato do modelo pronto.
- Texto menor a partir de 34 px em 1080 de largura. Só rótulo de peça (hora, cabeçalho da janela) desce a 28.

Dentro do Codex, o navegador pode não abrir na área restrita: peça permissão para rodar o mesmo comando fora dela.
