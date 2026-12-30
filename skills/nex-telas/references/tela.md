# tela.json

```json
{
  "formato": "16:9",                     // ou "9:16"
  "tema": { "cor": "#2e5bff" },          // cores do PRODUTO: cor, texto, suave, linha, papel, conteudo, barra, menu, menuTexto, menuAtual, ligado, fonte, mono
  "fala": "texto dito",                   // opcional: tempos estimados (ppm: 160)
  "fundo": ["#3a63d8", "#0d1c4f"],        // opcional; no motor o tema da cena manda
  "fio": { "de": {"logo": "a.svg", "nome": "Loja"}, "para": {"logo": "b.svg", "nome": "Plataforma"} },
  "telas": [ { ...tela } ],
  "passos": [ { "acao": "...", "em": "palavra#2", "mais": 0.2 } ]
}
```

`em`: segundo da cena ou palavra da fala (`#n` = enésima vez; aceita "duas palavras" no motor). `mais` desloca em segundos. A comparação ignora acento ("dê" acha "de"): ancore em palavra que não se confunda. Caminhos de imagem valem a partir da pasta do tela.json.

## Tela

| campo | para que |
|---|---|
| `id` | nome usado em `trocar` |
| `fonte`, `data`, `idioma`, `modo`, `confirmados` | obrigatórios (podem ficar no topo do arquivo se valem para todas) |
| `moldura` | `navegador` (padrão; `url`, `aba`), `janela` (`titulo`), `celular` (`contato`, `sub`, `avatar`, `mensagens`, `hora`, `inclinar`, `bloqueio`), `mesa` (`pastas`, `doca`), `nenhuma`, `vazio` (só o fundo, para o `fio`) |
| `favicon`, `logo` | logo na aba e no canto do menu |
| `pele` | `suave` (menu claro com item aceso em cartao) ou `polaris` (admin de loja: barra escura, menu em cartao, botão escuro) |
| `topo` | barra do aplicativo: `{logo, busca, conta}` |
| `tema` | cores só desta tela |
| `caixa` / `caixa916` | `{x,y,w,h}` para fixar; sem ela a janela se ajusta a altura do conteudo |
| `menu`, `pe`, `marca` | menu lateral e rodapé dele, só com itens vistos: `"texto"` ou `{texto, id, atual, icone, logo}`. Ícones: painel, conversa, fluxo, pessoas, brilho, ferramenta, enviar, quadro, engrenagem, sino, loja, cartao, caminhao, globo, pino, arquivo, cadeado, ponto, mais, link, lupa |
| `conteudo` | lista de peças |
| `modal` | `{id, titulo, itens}`; abre com `mostrar` |
| `escuro` | tema escuro |

## Peças (`conteudo`)

Toda peça aceita `id`, `largura`, `oculto` (aparece com `mostrar` ou `revelar`), `cresce`.

| tipo | campos |
|---|---|
| `titulo` (`icone`), `subtitulo`, `texto` (`mono`), `chip` (`ok`), `espaco` (`h`) | `texto` |
| `linha` (`alinha`: entre, direita, topo), `coluna`, `cartao` | `itens` (cartao: `titulo`, `texto`) |
| `formulario` | `titulo`, `itens` |
| `campo`, `area` (`linhas`) | `rotulo`, `valor`, `dica`, `ajuda` (`ajudaDepois`), `mono` |
| `lista` (suspensa) | `rotulo`, `itens`, `acima` |
| `botao` | `texto`, `claro`, `redondo`, `linha` (botão em fileira), `icone` |
| `toggle` | `ligado` |
| `tabela`, `planilha` | `colunas`, `linhas` (lista ou `{id, celulas}`; celula pode ser peça) |
| `grafico` | `valores: [["Jan", 3]]` |
| `terminal` | `linhas`; comandos entram pelo passo `comando` |
| `editor` | `codigo` |
| `conversa-ia` | `mensagens: [{de: "eu", texto, id, oculto, botoes}]`, `campo: {id}` |
| `email` | `para`, `assunto`, `corpo`, `idPara`, `idAssunto`, `idCorpo` |
| `arquivos` | `itens: [{id, nome, pasta}]` |
| `permissao` | `titulo`, `texto`, `botoes` |
| `loja` | `produtos: [{id, nome, preco, foto}]` |
| `linha-do-tempo` | `total`, `faixas: [[{nome, de, ate, cor}]]` |
| `fluxo` | `blocos: [{id, titulo, texto, x, y}]`, `ligacoes: [["a","b"]]` |
| `foto` | `arquivo`, `largura`, `altura` (px da imagem), `exibe`, `exibe916`, `partes` |

`foto.partes`, em px da imagem: `{tipo, id, x, y, w, h, fonte}` com `tipo` = `botao` (`texto`, `cor`), `campo` (`valor`), `toggle` (`ligado`), `texto`, `tapar` (`cor`, `redondo`: cobre marcação ou dado pessoal) ou `area` (só alvo). Posições saem do `captura.json` ou da imagem aberta. Zoom máximo útil: cerca de 1,3x a resolução da imagem.

## Passos

| acao | campos | efeito |
|---|---|---|
| `focar` | `alvo` (id ou lista), `zoom`, `d`, `dx`, `dy`, `max`, `contorno` (id ou false), `desfocar: true` | câmera chega; nada escurece; `contorno` acende um item |
| `contornar` | `alvo` | contorno luminoso no elemento inteiro (também vem sozinho em cliques e digitação) |
| `etiqueta` | `numero`, `texto`, `lado` (centro, direita, baixo), `dur` | rótulo do passo; some antes do próximo |
| `fio` | `estado`: `ligar`, `copiar`, `colar`, `pedido`; `texto`, `detalhe`, `dur` | os dois logos de `def.fio` e a linha entre eles |
| `tocar` | `alvo` (notificação do `bloqueio`) | o dedo toca e a conversa abre |
| `voltar` | `d` | volta ao todo |
| `apontar`, `clicar` | `alvo` | cursor em curva; o botão afunda |
| `digitar`, `colar` | `alvo`, `texto`, `dur`, `cps` | ritmo humano, com teclas |
| `abrir`, `escolher` | `alvo`, `item` | lista abre e escolhe |
| `ligar`, `desligar` | `alvo` | chave |
| `arrastar` | `alvo`, `para`, `dur` | arquivo vai junto com o cursor |
| `rolar` | `alvo`, `margem`, `d` | rolagem com inércia |
| `mostrar`, `esconder`, `revelar` | `alvo` | entra inteiro com mola, ou sai; `revelar` com `mascara: true` abre da esquerda |
| `carregar` | `alvo`, `dur` | rodinha |
| `dica`, `aviso` | `alvo`, `texto`, `dur` | etiqueta sobre o alvo (só texto visto na fonte); aviso no canto da tela |
| `comando` | `alvo` (terminal), `texto`, `saida` | digita e responde |
| `trocar` | `tela`, `transicao` (`fundir`, `deslizar`, `nascer` com `de`, `virar`, `livro`, `encolher`), `manter: true` (a anterior fica atrás, apagada), `d` | muda de tela |

## Para ficar legível

Letra base de 22 a 25 px na tela desenhada. Para chegar a 34 px o foco precisa de 1,4x a 1,9x: foque um campo ou um grupo de até uns 900 px de largura (`largura` nas peças), nunca a página inteira.

## Celular com tela de bloqueio

```json
{"id": "cel", "moldura": "celular", "inclinar": -10, "contato": "Loja Aurora",
 "bloqueio": {"hora": "10:24", "data": "terça-feira, 29 de dezembro", "papel": "parede.jpg",
   "notificacao": {"id": "n", "oculto": true, "app": "WhatsApp", "logo": "logos/whatsapp.svg", "titulo": "Loja Aurora", "texto": "Olá! Recebemos o seu pedido."}},
 "mensagens": [{"texto": "Olá! Recebemos o seu pedido.", "botoes": ["Acompanhar pedido"]}]}
```

Passos: `mostrar` a notificação, depois `tocar` nela.
