# estudio-claro (estilo "motion")

Quando usar: vídeo longo explicativo sem pessoa em cena. Objetos, cartões e gráficos contam o que a voz diz.

## Regras de dose
Uma passagem atravessa várias frases: o que entrou muda, em vez de dar lugar a outro. A palavra da fala dispara a ação; não vira legenda dela. Um efeito principal por vez. Nada de som sintetizado: os momentos que pedem som real vão em eventos.json.

## Cenas (TIPOS)
abertura, documento, campo, titulo, capitulo, grafico, alerta, antes-depois, logos, pilha, pasta, onda, grade, passos, fluxo, citacao, numero, climax, resumo, proximo.
O cabeçalho de cada arquivo em cenas/ lista variações e `dados`. Campos de tempo (`quando`, `le`, `foco`...) são PALAVRAS da fala; palavra ausente dá erro.
`passos` aceita forma: cartoes, lista, pilha, digita, marcas.

## Como montar
1. Carregar nucleo.js, miniaturas.js e cenas/*.js; chamar NEXL.preparar(estilo, pasta) e esperar as fontes.
2. mapa.json escolhe tipo, tema e dados por cena; palavras.json dá os tempos.
3. Protagonista: `dados.objeto` (padrão "protagonista"), tipo cartao-vivo, listado em `fica` para atravessar cenas. Chave: {t, dur, ease, arco, ...estado} = "a partir de t, vai até este estado em dur segundos". Faces: midia, nota, campo, capitulo, etiqueta.
4. O motor só desenha o objeto nas cenas que o declaram ou o listam em `fica`.
5. Aguardar window.NL_IMAGENS antes de fotografar.

## Canal (estilo.json)
Lê temas e tipografia do contrato 8, em forma curta (fundo "#cor", cartao "#cor", sombra CSS) ou completa. Tema ausente cai no de mesma `funcao`. Fonte sem `arquivo` usa a da biblioteca de mesmo nome, ou a do sistema. Exemplos: estilo.json, estilo-escuro.json, estilo-marca.json.

## Mascote (opcional)
estados.mascote {ativo, lado, altura, imagens}; a cena pede com dados.emocao (false esconde). Os desenhos não vêm na biblioteca.
