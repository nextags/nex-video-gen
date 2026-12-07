# Roteiro para animação (formatos de estúdio e clipes)

Em formato de estúdio (palito, cartoon-3d, desenho-2d, desenho-3d) o vídeo é uma história ou explicação **mostrada**, não um texto lido com letras na tela. O roteiro muda em três coisas: a fórmula das batidas, o campo `plano` no lugar de `cena`, e a checagem de fatos.

## Índice
1. O bloco de animação · 2. Fórmulas · 3. Regras do plano · 4. Fatos · 5. Onde entram hook, body e CTA · 6. Exemplo

## 1. O bloco de animação

```json
{"parte": "body", "fala": "Mas o chão de Pisa é feito de argila mole.",
 "plano": "Corte para baixo da terra: camadas de argila cedendo sob a base da torre, que afunda de um lado. Pedreiros se assustam."}
```

- `fala`: como nos outros formatos (números por extenso, uma ideia por frase).
- `plano`: **o que se vê**, em uma ou duas frases: quem está em quadro, o que acontece, o enquadramento se importar (close, aberto, de cima), a reação. É a encomenda para quem escreve a cena em código.
- Não há `cena` nem `tela`: a legenda vem da voz, e texto dentro da cena (placa, etiqueta) vai descrito no `plano`.
- Um bloco = um plano de 2 a 4 s (5 a 10 palavras). O plano do mecanismo pode ter 5-7 s. O validador avisa se faltar `plano` ou se a fala for longa demais para um plano.

## 2. Fórmulas (escolha pela pergunta do vídeo)

**A. "E se…?" / "X aguenta Y?" (explicador de cartum; palito e cartoon-3d).** ~2,5 palavras por segundo: 70-90 palavras para 30 s, 110-120 para 40 s.
1. **Gancho em forma de pergunta ou "e se"**, já em ação no primeiro quadro.
2. **A crença comum** ("muita gente acha que…").
3. **A virada no "mas".** No cartoon-3d cabe um mergulho ao preto aqui.
4. **Exemplos que crescem**: dois ou três, cada um maior que o anterior.
5. **O plano do mecanismo**: um plano mais longo que mostra POR QUE acontece.
6. **O desfecho responde o gancho**, de preferência com uma inversão.

**B. História verdadeira e surpreendente (desenho animado).** ~3,7 palavras por segundo, voz firme e rápida. Curto funciona: cinco frases e 12 s bastam.
1. **Gancho:** o fato absurdo em uma frase.
2. **Cenário:** ano, lugar, orgulho.
3. **Ação:** a coisa sobe em três ou quatro batidas, cada uma maior.
4. **O estalo:** o momento em que dá errado.
5. **Linha dupla seca:** "Por sorte… / Por azar…".
6. **Explicação:** UMA ideia física por meio de uma comparação do dia a dia, começando com "Sabe por quê?".
7. **Consequência** e **virada final**.
Precisa de causa e efeito **físicos**: se não dá para desenhar, não é história para este formato. As piadas são fatos reais pesquisados.

**C. Animação que vende (produto dentro da história).** As fórmulas A e B servem a conteúdo; para anúncio, encaixe a venda sem quebrar a história:
1. Gancho pela dor ou pelo fato estranho, em ação.
2. O problema vira **personagem e situação** (a dona da loja vendo o cliente ir embora), não slide.
3. A causa escondida mostrada como mecanismo (o "plano do mecanismo").
4. O produto entra como **objeto que muda a cena** (o personagem aperta um botão e o cliente volta), não como logotipo.
5. Resultado visível na cena.
6. CTA em uma fala, com o personagem fazendo o gesto (apontar, mostrar o celular).

## 3. Regras do plano

- **Nunca descreva na fala o que a pessoa já está vendo.** Fala e imagem se completam: a fala diz "ele ficou sem enxergar nada", a imagem mostra o tombo.
- **A reação visual cai junto ou até 3 quadros antes da palavra dela.** No `plano`, diga em que palavra acontece: "na palavra *afunda*, a torre desce".
- **Ideia nova, plano novo.** Dois blocos seguidos no mesmo enquadramento só se o segundo for a continuação da ação.
- **O gancho começa em ação.** O primeiro `plano` descreve movimento, não cenário parado.
- **Exagere como desenho.** Inclinação, tamanho, susto: o real some na tela.
- **Poucos personagens, papéis claros.** Um protagonista reconhecível do começo ao fim; figurantes ao fundo.
- **Um plano de respiro** depois do estalo, antes da explicação.
- **O último plano conversa com o primeiro** (o vídeo roda em loop).
- **Sem legenda nem etiqueta dentro do desenho por padrão** (desenho animado); nos explicadores, legenda de 1 a 3 palavras gerada da voz.

Para o cartoon-3d, pense no que o motor já tem: pessoas posáveis com roupas trocáveis, objetos simples, projéteis, faíscas, rastro, a onda vermelha de força. Para o palito: bonecos com chapéus e rostos, céu, mar, navio, convés, barris, canhão; cenário novo é desenhado em código. Para o desenho: cidade, casas, rio, torre, multidão, e no 3D aeroporto, avião antigo, malas. **Descreva planos que caibam no que dá para construir**; cenário totalmente novo é possível, mas custa tempo: avise o usuário.

## 4. Fatos

- Escreva os fatos **com a fonte** no topo do roteiro (campo `"fatos"` no `roteiro.json`: lista de `{"fato": ..., "fonte": ...}`), antes de escrever as falas. Confira cada data e número; com busca disponível, pesquise.
- Teoria é dita como teoria ("os cientistas acham que").
- Sobre o produto do usuário, o fato vem do usuário. Não invente resultado, número ou depoimento.

## 5. Hook, body e CTA

A separação continua valendo (é ela que barateia as variações):

| Parte | Na fórmula A | Na fórmula B | Na fórmula C |
|---|---|---|---|
| hook | o gancho (1 bloco, às vezes 2) | o fato absurdo | a dor ou o fato estranho |
| body | crença, virada, exemplos, mecanismo | cenário, ação, estalo, linha dupla, explicação | problema-personagem, causa, produto, resultado |
| cta | o desfecho que responde o gancho + o pedido (pode ser só legenda/fala final) | a virada final + o pedido | o pedido com gesto |

Em conteúdo sem venda, o CTA pode ser uma fala curta depois do desfecho ("segue para a parte dois"). Em variação de hook, o primeiro plano é reescrito e reanimado; o resto do filme e do áudio fica.

## 6. Exemplo (fórmula C, cartoon-3d, ~25 s)

```json
{"titulo": "O cliente que foi embora", "formato": "cartoon-3d",
 "fatos": [{"fato": "Cerca de 70% dos carrinhos de compra online são abandonados", "fonte": "confirmar com busca antes de usar; média citada em pesquisas de e-commerce"}],
 "blocos": [
  {"parte": "hook", "fala": "Sete em cada dez clientes vão embora na porta do caixa.",
   "plano": "Dez bonecos em fila num caixa de loja; sete viram as costas e saem ao mesmo tempo, na palavra 'embora'. A lojista, atrás do balcão, fica de boca aberta."},
  {"parte": "body", "fala": "Muita gente acha que falta anúncio.",
   "plano": "A lojista empurra um megafone gigante para a rua; mais bonecos entram, e saem do mesmo jeito."},
  {"parte": "body", "fala": "Mas o buraco está no carrinho.",
   "plano": "Corte seco. Close num carrinho de compras com um furo no fundo; os produtos caem em câmera lenta."},
  {"parte": "body", "fala": "Quem recebe um lembrete em dez minutos, volta.",
   "plano": "Um boneco que saiu olha o celular (brilho na tela), dá meia-volta e corre para o caixa. Onda vermelha no chão quando ele freia."},
  {"parte": "body", "fala": "Sem lembrete, ele compra do vizinho.",
   "plano": "Outro boneco, sem celular, entra na loja ao lado. A lojista leva a mão à testa."},
  {"parte": "cta", "fala": "Comenta lembrete que eu te mando o passo a passo.",
   "plano": "A lojista vira para a câmera e mostra o celular com a palavra LEMBRETE; os bonecos voltam em fila atrás dela."}]}
```
