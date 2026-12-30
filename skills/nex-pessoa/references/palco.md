# A pessoa nas cenas

Quem a desenha é só `motores/longo/pessoa/palco.js`. O motor o chama em toda cena com `pessoa` no mapa; a cena escolhe lugar e põe os objetos.

## No mapa (`cena.pessoa`)

| Campo | Valores |
|---|---|
| `midia` | id do recorte; cenas seguidas com o mesmo id dividem os quadros |
| `modo` | `recorte` (padrão), `cheia` (enquadramento inteiro), `cartao` (cartão no canto de baixo) |
| `lugar` | `direita`, `esquerda`, `centro`, `auto` |
| `escala` | 1 = rosto com cerca de 250 px de altura |
| `entra`, `sai` | `false`, `true` (pelo próprio lado), `direita`, `esquerda`, `baixo`; com borrão e som |
| `vem_de` | lugar da cena anterior: ela desliza até o novo |
| `aproxima` | `false` desliga a aproximação alternada que esconde a emenda dos cortes |

## Corpo nas laterais (o palco decide sozinho)

`pessoa.json` traz `encosta: {esquerda, direita}` (vale a partir de 5% dos quadros). Um lado: encostada na borda da tela daquele lado, mesmo que o mapa peça outro. Dois lados: tela cheia com o enquadramento da gravação; se ela é vertical ou o fundo é a cor do tema, cartão grande com moldura (ajuste em `estilo.pessoa.moldura`). Nenhum: recorte solto no lugar pedido.

## O fundo de cada modo

A regra do lugar está no `SKILL.md`. Com uma sala, `recorte` e `cheia` a mostram na tela toda, e `cartao` e `moldura`, dentro do quadro; o texto da cena fica claro sozinho. Com `original`, `recorte` vira `cheia`. Com `tema`, vale a cor da cena, e aí `sombra` e `contorno` abaixo separam a pessoa do fundo (na sala, a borda só ganha um fio da luz do lugar).

## No `estilo.json` (`pessoa`)

```json
"pessoa": {"lado": "direita", "escala": 1,
  "sombra": {"x": -16, "y": 14, "desfoque": 36, "cor": "rgba(0,0,0,.34)"},
  "contorno": {"cor": "#7fd4ff", "largura": 7, "forca": 0.45},
  "cartao": {"w": 430, "h": 500, "raio": 30}}
```

Aceita também `cenario`, `desfoque` e `cores` da sala. Sem cor no `contorno`, usa o `contorno` do tema. `false` desliga sombra ou contorno. A sombra cai para o lado oposto ao conteúdo.

## Na cena

```js
CENAS['abertura'] = (raiz, c) => {
  const p = PALCO.montar(c);                    // um por cena
  const q = p.lugarObjeto(620, 420, 1.0);       // {x, y, lado, cabe, larguraMax}: se não couber, use larguraMax
  const cartao = NEX.cartao(c.camadas.frente, {x: q.x, y: q.y, w: 620, h: 420});
  const rosto = p.ponto('rosto', 1.0);          // também 'ombro' e 'mao' (null se a mão não aparece)
  const ocupa = p.area();                       // {x0, y0, x1, y1}
};
```

Objeto atrás dela: `c.camadas.atras`. Na frente: `c.camadas.frente`. Texto grande atrás da cabeça lê bem; texto pequeno fica no lado livre.

## `midia/<id>/pessoa.json`

`rosto` e `caixa` (medianas, fração do quadro), `aponta` (lado para onde olha ou aponta), `amostras` a cada 0,2 s (`q`, `rosto`, `olhar`, `maos` com direção) e `areas` (área ocupada no tempo). `cenas`, `emendas` e `pedacos` servem ao palco.
