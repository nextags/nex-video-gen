# Roteiro com imagem: modelo e formas de história (consulta)

Abra quando quiser ver um roteiro inteiro com `plano`, ou quando a história não anda. A cena vem da `CENA.md`; aqui está só o jeito de escrever para ela.

## O campo `plano`

O que se vê, em uma ou duas frases: quem age, o que fica diferente, de onde vem o que entra, a reação e, se importar, o enquadramento.

- Se a passagem segue no bloco seguinte, comece com "Continua:". Não abra outro lugar só porque a frase mudou.
- A fala não descreve o que se vê. Ela diz "ele ficou sem enxergar nada"; a imagem mostra o tombo.
- Prenda à palavra só o que precisa cair nela: "na palavra *afunda*, a torre cede".
- Se o texto mora na cena (placa, etiqueta, tela), diga o que está escrito.
- Cenário totalmente novo custa tempo: avise o usuário.

## Três jeitos de uma história andar

Servem para destravar, não para preencher.

- **Pergunta física** ("e se…", "aguenta?"): a crença comum, a virada no "mas", o porquê visto por dentro, e um desfecho que responde ao começo.
- **História verdadeira:** o fato absurdo, o lugar e o orgulho, a coisa crescendo até dar errado, a explicação por uma comparação do dia a dia, a consequência. As piadas são fatos pesquisados. Precisa de causa e efeito que dê para desenhar.
- **História que vende:** a dor vira personagem e situação; a causa aparece agindo; o produto muda a cena, com logo e tela reais; o resultado fica visível; o pedido sai da ação.

## Fatos

Antes das falas, no topo do `roteiro.json`: `"fatos": [{"fato": "...", "fonte": "..."}]`. Teoria é dita como teoria. Fato sobre o produto vem do usuário.

## Exemplo (cerca de 25 s)

Uma sala de espera de consultório. A coisa que carrega é a cadeira vazia; o olho fica nela.

```json
{"titulo": "A cadeira que ninguém ocupou", "formato": "cartoon-3d",
 "fatos": [{"fato": "o consultório confirma a consulta por mensagem na véspera", "fonte": "dono do consultório"}],
 "blocos": [
  {"parte": "hook", "fala": "Tem uma cadeira na sala de espera que custa dinheiro toda vez que fica vazia.",
   "plano": "Sala cheia, uma cadeira vazia no meio. Quem espera de pé olha para ela e ninguém senta: há um casaco reservando o lugar."},
  {"parte": "body", "fala": "Quem marcou aquele horário não desistiu, só esqueceu,",
   "plano": "Continua: o relógio da parede anda; o casaco escorrega e cai. Pela janela, o dono dele passa de bicicleta, distraído."},
  {"parte": "body", "fala": "e a pessoa que precisava da vaga ouviu que não tinha mais nenhuma.",
   "plano": "Continua: atrás do vidro da porta, alguém lê a placa LOTADO, com a cadeira vazia aparecendo ao fundo."},
  {"parte": "body", "fala": "Por isso o consultório passou a mandar uma mensagem na véspera, e quem não vem avisa a tempo.",
   "plano": "O celular do ciclista vibra; ele freia. A placa da porta vira para HÁ VAGA na palavra 'avisa'."},
  {"parte": "cta", "fala": "Se a sua sala também tem uma cadeira dessas, comenta vaga que eu te mostro a mensagem que eles usam.",
   "plano": "Quem estava do lado de fora senta. Sobra o casaco no chão, e alguém o pendura."}]}
```
