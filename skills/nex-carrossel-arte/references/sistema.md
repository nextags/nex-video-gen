# O design system da marca (`sistema.json`)

O que faz dez carrosséis de assuntos diferentes parecerem da mesma casa. Teste: tire a assinatura das capas e ponha lado a lado. Dá para ver que são da mesma marca e distinguir os assuntos?

**Preso:** letra, cor com função, luz e tratamento da imagem, margem e alinhamento, um elemento próprio, assinatura. **Solto:** cena, distância, lugar do título, proporção entre texto e imagem, fundo claro ou escuro dentro da paleta, formato, ritmo.

## Os campos

| Campo | Escreva assim |
|---|---|
| `personalidade` | três palavras que excluem outras: "direta, artesanal, bem-humorada" e não "moderna, inovadora" |
| `nunca` | o que descaracteriza: "degradê, ícone de linha, foto de banco com gente sorrindo" |
| `cores` | hexadecimal **com função**: `fundo`, `texto`, `destaque`, `apoio`. O destaque marca uma coisa só: o que importa no cartão |
| `letras.titulo` / `.texto` | descreva o desenho para a imagem sair igual: "sem serifa condensada, ultrapesada, caixa baixa, entrelinha justa, sem contorno". O nome da fonte sozinho não basta |
| `letras.arquivo_*` | o arquivo da fonte da marca, para os cartões em `html` |
| `composicao` | só o que vale em **todo** cartão: "texto alinhado à esquerda, margem de 9%, nada centralizado". Margem menor que 9% não: a grade do perfil corta as laterais. O lugar do título e da foto fica no `arranjo` de cada cartão; escrito aqui, todos saem iguais |
| `imagem` | tipo, luz, distância, fundo, cor: "foto real de bancada, luz de janela pela esquerda, sombra comprida, madeira clara, cores quentes pouco saturadas" |
| `elemento` | **um** recurso que volta quando tem função, e não em todo cartão: sublinhado a lápis, etiqueta de preço, carimbo de data, faixa da cor de destaque |
| `assinatura` | o logo **em arquivo**, a largura e `onde`: "capa", "último cartão", "capa e último cartão", "todos" ou os números. O motor cola por cima, embaixo à esquerda ou no `canto` pedido ("em cima à direita"); no `html`, `{{logo}}` põe onde você quiser. A imagem gerada nunca inventa logo. Sem logo, o nome da marca entra escrito no `texto` do último cartão |

## De onde tirar

Do que a marca já tem: o balcão, a embalagem, o uniforme, a nota de pedido, o caderno. A cor da matéria com que ela trabalha costuma ser melhor que a cor da moda no setor. Pergunte-se o que todo concorrente usa e saia disso, a não ser que a pessoa queira ficar ali.

E confira **o que essa cara promete a quem compra**. Material gasto dá verdade a um ofício e tira valor de quem vende coisa nova e cara: aí o gasto fica na mão e na ferramenta, e o que se vende aparece impecável.

## Quatro exemplos completos

Marcas inventadas, para mostrar o grau de detalhe. Não copie: a sua sai da marca de verdade.

**Oficina de bicicleta de bairro**
```json
{"personalidade": ["prática", "sem frescura", "de bom humor"], "nunca": ["degradê", "bicicleta de catálogo em fundo branco", "caixa com canto arredondado"],
 "cores": {"fundo": "#E9E4D8", "texto": "#1C1C1A", "destaque": "#E2461F", "apoio": "#2F5D50"},
 "letras": {"titulo": "grotesca larga e pesada, caixa baixa, entrelinha justa, tinta levemente falhada como impressão em papelão", "texto": "sem serifa simples, peso regular, tamanho generoso"},
 "composicao": "texto alinhado à esquerda, margem de 9%, objetos grandes cortados pela borda",
 "imagem": "foto de cima de peças e mãos sobre papelão usado, flash direto suave, graxa e marcas reais, cores quentes pouco saturadas",
 "elemento": "etiqueta de papel amarrada com barbante, com uma palavra, no objeto que importa"}
```
**Advogada de família**
```json
{"personalidade": ["calma", "clara", "próxima"], "nunca": ["balança", "martelo", "coluna grega", "preto com dourado", "foto de aperto de mão"],
 "cores": {"fundo": "#F4F1EA", "texto": "#22302B", "destaque": "#B4532A", "apoio": "#CBD5C8"},
 "letras": {"titulo": "serifada de livro, peso médio, caixa baixa, espaçamento normal, sem itálico", "texto": "a mesma serifada, peso regular, entrelinha aberta"},
 "composicao": "bastante espaço vazio, texto alinhado à esquerda, margem de 11%",
 "imagem": "natureza-morta doméstica com luz de fim de tarde: mesa, chave, caneca, mochila de criança; ninguém de rosto visível",
 "elemento": "sublinhado feito a lápis na palavra que decide"}
```
**Clínica veterinária**
```json
{"personalidade": ["atenta", "carinhosa", "séria quando precisa"], "nunca": ["patinha de ícone", "azul hospitalar", "filhote em fundo branco"],
 "cores": {"fundo": "#FFD9A0", "texto": "#2B1D14", "destaque": "#D6336C", "apoio": "#FFF6E8"},
 "letras": {"titulo": "arredondada pesada de cartaz antigo, caixa baixa, letras quase encostando", "texto": "sem serifa humanista, peso médio"},
 "composicao": "figura enorme saindo da borda, texto encaixado no espaço que sobra, margem de 9%",
 "imagem": "retrato de estúdio de animal, na altura dos olhos, fundo liso da cor da marca, luz macia, pelo com textura real",
 "elemento": "seta desenhada com pincel apontando a parte do corpo de que se fala"}
```
**Aplicativo de agenda para estúdios (tech)**
```json
{"personalidade": ["rápido", "claro", "esperto"], "nunca": ["degradê roxo", "robô", "tela com texto falso", "gente de fone sorrindo"],
 "cores": {"fundo": "#F3F5F0", "texto": "#10150F", "destaque": "#FF4B1F", "apoio": "#C9F24B"},
 "letras": {"titulo": "grotesca neutra extrapesada, caixa baixa, letras juntas, entrelinha perto de 1; uma expressão em serifada itálica condensada na cor de destaque", "texto": "a mesma grotesca, peso médio"},
 "composicao": "alinhado à esquerda, margem de 9%, uma camada passando na frente da outra",
 "imagem": "objeto 3D acetinado, luz de estúdio macia vinda de cima, sombra curta, laranja da marca dominante",
 "elemento": "bloco de horário da agenda, encaixando ou caindo"}
```
