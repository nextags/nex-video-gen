# palco-pessoa: a pessoa dentro da edição

## Quando usar
Vídeo longo 16:9 com alguém falando para a câmera, gravado de forma simples. A pessoa é recortada,
fica numa sala só, desfocada (regra na skill `nex-pessoa`, "O lugar atrás dela"), e o que ela diz aparece
em objetos 3D, telas redesenhadas e capítulos. Sem ela em cena, o fundo é cor com significado.

## Critério
- A cena vem do `CENA.md`; os tipos abaixo são peças para ela, e não um por assunto. Elemento sem função na cena sai.
- Rosto inteiro, com respiro acima; nada na frente dele. Opinião e confissão: tipo `so-pessoa`, em corte seco. Pausa sem movimento é válida.
- Nenhum som automático. As cenas anotam os poucos momentos que pedem som real em `window.EVENTOS`
  (`{t, o_que_acontece, som_sugerido, forca}`); o editor escolhe os arquivos.

## Sistema
- `estilo.json`: temas `explica` (claro), `padrao` (azul fundo), `capitulo` (ciano), `atencao` (laranja). Trocar as cores troca o canal inteiro.
- Pessoa à direita, grande, da cintura para cima; ao centro quando os objetos a cercam; fora quando a tela precisa de tudo.
- O objeto da passagem fica à esquerda e age enquanto ela fala; pode atravessar várias frases. O próximo nasce dele: ele se transforma, é empurrado ou encolhe para o canto.
- A cor do fundo nunca troca em corte seco: onda, círculo, painel ou varrida. Quem quer a cor também atrás da pessoa usa `--cenario tema`.
- Sem legenda corrida. Texto dentro dos objetos, ou poucas palavras que resumem a fala, ficam e depois mudam.

## Cenas (`tipo` no mapa)
| Tipo | O que mostra | Variações | Dados principais |
|---|---|---|---|
| `so-pessoa` | opinião, confissão, reação: ela, sem nada por cima | única; `"modo": "cheia"` ou `centro` | (nenhum) |
| `icones` | apps ou ferramentas | a em volta da pessoa ao centro, b fileira, c par | `itens[{id,glifo,cores,palavra,rotulo}]` |
| `cliente` | os itens viram um cartão | a converge, b entra girando | `titulo, botao, numero, reune[ids]` |
| `relogio` | tempo, custo, demora, avisos | a relógio grande, b no alto | `avisos[{titulo,texto,glifo}]` |
| `capitulo-cartao` / `capitulo-tela` | abertura em dois tempos | a, b (cartão mais ao centro) | `sobre, titulo, glifo, satelite` |
| `tela` | passo a passo num painel (generico) | a frontal, b inclinada | `tela{endereco,menu,titulo,campos,botao,feito}` |
| `medidor` | antes e depois, progresso | a com palavra 3D por trás, b só o medidor | `palavra, meio, fim, rotulo` |
| `resposta` | a janela publicada vira a resposta que chega | única | `pergunta{titulo,texto}, resposta{titulo,texto}` |
| `proximo` | gancho do próximo capítulo | a, b | `sobre, titulo` |
| `numero` | número, preço ou palavra em 3D | a, b, c | `texto` |
| `livro` | guia que abre | a, b, c | `titulo, direita, esquerda, itens` |
| `balanca` | comparar dois lados | a, b, c | `itens[2]{nome,glifo}` |
| `colunas` | ranking com logo no topo | a, b, c | `itens[{nome,glifo,v,forte}]` |
| `camadas` | pilha de partes | a, b, c | `itens[nomes]` |
| `pastas` | arquivos | a, b, c | `arquivos[]` |
| `linha` | etapas no tempo | a, b, c | `itens[]` |
| `onda` | voz, som | a, b, c | `barras` |
| `tira` | frase em tira de papel | a, b, c | `texto` |
| `mapa` | de um lugar a outro (esquema, não é mapa real) | a, b, c | `lugares[{nome,x,y}]` |

Nas cenas de `numero` a `mapa`: a entra pela esquerda, b atravessa por trás da pessoa, c sobe de baixo. A pessoa fica `direita`.
Glifos (nomes exatos): `chat megafone calendario camera raio doc envelope usuario check mais cadeado interrogacao relogio loja grafico`.

## Como montar
1. Mapa: uma cena por ideia, com `de`/`ate` em quadros, `tema`, `pessoa {lugar}` (ou `null`) e `dados`. Exemplo completo em `exemplo/mapa.json` e `exemplo/palavras.json`.
2. Ancore na fala: `dados.em = {nome: "palavra"}`. Nomes: cliente `junta abre mais certo`; relógio `vira custo tarde`; capítulo `cartao extra`; tela `campo1 campo2 publica`; medidor `passa entra cheio`; resposta `pergunta chega`; próximo `cartao`; demais `entra age`. Palavra fora da fala da cena é erro.
3. Continuidade: `dados.herdados = {id: {para: {x,y,escala,giro}, dur, atraso}}` leva o que veio da cena anterior para o canto ou para fora.
4. Cena única para um vídeo: `CENAS['id'] = (raiz, c) => {...}` com os mesmos `OBJETOS`.

## Página
`importmap` de `three` para `vendor/three.module.min.js`; `window.PP_SCRIPTS = ['pp.js','objetos.js','objetos-tela.js','tipos.js', motor]`; depois `<script type="module" src="carrega.js">`.
O motor precisa: `TIPOS`/`CENAS`, `c.objeto`, `c.herda` (devolve `{tipo, props, estado}`), `c.quando`, camadas `fundo atras pessoa frente interface`,
chaves `{t, ...estado, curva}` (curvas em `PP.E`; texto como `camada` e `tema` vale a partir da chave) e chamar `OBJETOS[tipo].desenhar` com `estado.tVideo`.
Guarde cada instancia por `id` + `props`, para dois cartoes de capítulo não dividirem o mesmo desenho.
A pessoa é desenhada pelo motor com os valores de `estilo.pessoa`.

## Terceiros
three.js 0.169 (MIT, `vendor/LICENSE-three.txt`) com opentype.js (MIT, `vendor/LICENSE-opentype.txt`); Inter Tight (OFL, `fontes/OFL-InterTight.txt`).
