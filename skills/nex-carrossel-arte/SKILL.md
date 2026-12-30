---
name: nex-carrossel-arte
description: Dirige e gera as imagens de um carrossel. Cria o design system da marca e o prende na sessão, escolhe a direção visual de cada carrossel, mostra exemplos reais antes da versão final, gera os cartões pelo Codex/ChatGPT sem custo de API, confere o texto escrito na imagem e revisa como diretor de arte. Use na etapa visual do /novo-carrossel e quando o usuário pedir "o design do carrossel", "cria o design system da marca", "gera as imagens do carrossel", "muda o visual", "deixa menos com cara de IA" ou "mostra outras opções de capa".
---

# nex-carrossel-arte

Primeiro a ideia visual, depois a composição, por último a ferramenta. **A identidade é da marca; a capacidade é sua.**

```bash
nex() { python3 "<pasta base desta skill>/scripts/nex.py" "$@"; }   # repita esta linha em cada chamada do terminal
nex carrossel conferir <pasta>                          # erros e avisos antes de gerar
nex carrossel direcoes <pasta>                          # a mesma capa em cada direção proposta
nex carrossel escolher <pasta> <n>                      # a direção escolhida vira o design system, preso
nex carrossel gerar <pasta>                             # sem exemplo aprovado, só o exemplo; depois, o resto
nex carrossel gerar <pasta> --cartoes 4 --ajuste "..."  # muda uma coisa e mantém o resto
nex carrossel voltar <pasta> <cartao> <versao>          # nada é apagado: toda versão fica guardada
nex carrossel aprovar <pasta> exemplo|final             # só com o sim da pessoa
```

| Leia | Quando |
|---|---|
| `references/sistema.md` | o design system ainda não existe ou a pessoa quer mudar |
| `references/direcoes.md` | em todo carrossel, para escolher a direção visual |
| `references/html.md` | há número, tabela, tela ou letra da marca em arquivo; traz o kit de peças de interface |
| `references/tech.md` | pediram estilo tech, ou o assunto é software, IA, automação, método digital |
| `references/revisao.md` | depois de gerar o exemplo e depois de gerar tudo |

## 1. O design system, uma vez por marca

Vem de uma orientação, nunca do seu gosto em silêncio: a marca salva, o site, o logo, posts antigos, prints de que a pessoa gosta. Abra esse material e tire de lá cor, letra e jeito.

- **Há marca definida:** preencha o `sistema.json` a partir dela e gere o exemplo direto. Só cores já bastam: escolha a letra pela persona e mostre no exemplo.
- **Não há, ou a pessoa quer ver caminhos:** proponha **3 direções de verdade diferentes** para esta persona (outra letra, outra luz, outra matéria; não três cores do mesmo desenho). Escreva as três em `direcoes`, no `carrossel.json`, e rode `direcoes`. A pessoa vê a mesma capa em três caras e escolhe um número. "Mistura a letra da 1 com a foto da 3": escreva a mistura como direção nova e gere só ela. As cenas dos outros cartões ficam para depois da escolha, porque ela muda o mundo das imagens.

```json
"direcoes": [{"nome": "painel de ferramentas", "arranjo": "<só da capa>", "imagem": "<só da capa>",
              "sistema": {"cores": {}, "letras": {}, "composicao": "", "imagem": "", "elemento": "", "personalidade": [], "nunca": []}}]
```

Depois do ok, o sistema fica preso e vale para todos os próximos. Correção que valer sempre ("menos vermelho") muda o `sistema.json`; correção de um cartão muda só o cartão.

## 2. A direção deste carrossel

O sistema diz como a marca se veste. A direção diz como **esta ideia** aparece: foto com título, documento marcado, comparação, objeto na mesa, só letra. Escolha uma principal em `direcoes.md`, e no máximo uma de apoio, pelo que a ideia precisa mostrar, e escreva o nome em `direcao`. Não repita a do carrossel anterior sem motivo.

Cada cartão leva:

- **`imagem`**, o que se vê, como quem pede uma foto a um fotógrafo: o quê, em que estado, de que distância, de onde vem a luz. "Pessoa feliz trabalhando" não é imagem; "mão riscando a terceira linha de um orçamento a lápis, vista de cima, luz de janela pela esquerda" é.
- **`arranjo`**, onde entram texto e imagem **neste** cartão: "foto ocupa tudo, título pequeno na parede vazia à direita"; "só letra, título enorme em três linhas, objeto recortado no canto de baixo"; "faixa de foto estreita no meio, título em cima, texto embaixo".
- **`elemento`**, só nos cartões em que o elemento da marca tem função, dizendo como ele entra. Na capa ele já vai. Repetido em todos, vira enfeite sem sentido.
- **`recorte`**: `true` no `html` faz a `imagem` sair como objeto solto, em fundo transparente, para passar na frente ou atrás da letra (`{{recorte}}`).
- **`anexos`**, o material real: `[{"arquivo": "material/cadeira.jpg", "funcao": "o produto real: preserve forma, cor e rótulo"}]`.

E cinco regras:

- **A cena serve à persona inteira.** Quem atende dez ramos e mostra só um fala com um. Use o objeto que todos têm, ou um ramo diferente em cada cartão.
- **Quem é do ofício vai olhar.** Descreva como a coisa é de verdade: por onde prende, onde abre, em que camada. Objeto montado errado derruba a autoridade de quem publica.
- **A imagem conta algo que o texto não diz.** Se ela só ilustra a palavra, troque a cena ou tire a imagem.
- **Monte a sequência de `arranjo` antes de gerar**, como planos de um filme: um perto, um longe, um em que a letra ocupa quase tudo, um quase vazio. Nunca dois seguidos iguais, salvo quando o formato é comparar. Faixa de texto em cima e foto embaixo em todos é o sinal mais claro de modelo pronto.
- **Coisa real é real.** Produto, pessoa, tela, conversa, documento, resultado: use o arquivo da marca, em `anexos`. Nunca gere depoimento, print, resultado ou pessoa que passe por cliente.

## 3. Quem faz cada cartão

| `modo` | Quando |
|---|---|
| `gpt` | o caso comum: cartão inteiro, com o texto dentro da imagem |
| `html` | tabela, preço, gráfico, tela, muito texto, letra que tem de ser a fonte exata da marca, e o estilo tech inteiro. Você escreve `cartoes/NN.html`, como em `references/html.md` |
| `pronto` | a foto ou arte já existe: é o primeiro anexo |

A capa e o fecho levam imagem de verdade, mesmo num carrossel de números: gráfico atrás de gráfico vira slide. Cartões dos dois modos convivem quando a letra e a cor são as mesmas; confira na folha se dá para notar a troca.

## 4. O exemplo, antes da versão final

`gerar` faz só a capa e o cartão com mais texto, que é onde o design quebra primeiro. Escolha outros em `exemplo` (`[1, 4]`) se a ideia pedir. Olhe as imagens você mesmo, passe a revisão, conserte e **só então mostre**. A série copia o exemplo mais do que obedece às palavras: o que estiver errado nele (desgaste demais, sombra estranha, letra magra) volta em todos. Mostre com uma pergunta: "É essa a cara? Sigo com os outros?" Junto, diga em uma linha o que os próximos cartões vão trazer de diferente.

Aprovou, `aprovar exemplo` e `gerar` de novo: faz o resto em paralelo, usando os aprovados como referência. Cada cartão leva perto de um minuto. Um `gerar` por vez: dois carrosséis juntos estouram o limite de pedidos.

**Dentro do Codex**, o comando não chama outro Codex: ele escreve os pedidos e diz onde salvar. Gere cada um com a sua ferramenta de imagem, usando o texto do pedido inteiro e os anexos indicados, copie o original para o lugar pedido, olhe a imagem e escreva no `.txt` ao lado o que está escrito **nela**, letra por letra, sem consultar o texto aprovado (fundo e recorte de cartão `html` não levam `.txt`). Aí rode `nex carrossel receber <pasta>`, que compara os dois. A capa sai primeiro, porque é a referência das outras; as demais podem ir juntas.

## 5. Revisar e consertar

Abra **cada imagem** em tamanho cheio assim que ela sai, e a folha quando houver mais de uma. Passe `revisao.md`. O motor compara o texto da imagem com o aprovado e aponta diferenças; confira você também acento, número e nome. A leitura dele às vezes troca uma letra que está certa: amplie e olhe a palavra antes de refazer. Está certa? `aprovar <pasta> exemplo|final --conferi "olhei: ..."`. No cartão `html`, corrija o arquivo.

- **Uma coisa errada:** `--ajuste`, com uma mudança por vez. Em `html`, mude o arquivo e rode `gerar`.
- **A cena não funciona:** reescreva `imagem` e gere de novo. Ajustar cena ruim só gasta tempo.
- **Dois ajustes sem resolver:** o problema está no pedido ou no modo. Troque a cena ou passe o texto para `html`.

Escreva em `alt` o que cada imagem mostra, em uma frase para quem não enxerga (o texto do cartão o comando junta sozinho). Mostre a folha final só quando você aprovaria sem ressalva. Se sobrou alguma, diga qual.
