---
name: nex-campanha
description: Monta muitos anúncios com poucas gravações, pelo método de muitas aberturas, poucos meios e poucos finais (o "50-3-5" do Alex Hormozi, 50 hooks x 3 a 5 bodies x 1 a 3 CTAs, 150 a 750 anúncios). Escolhe as aberturas por família, junta as peças sem renderizar cada combinação e lê o resultado para a rodada seguinte. Use quando o usuário disser "50-3-5", "vários criativos", "muitas variações", "variações em escala", "testar vários hooks", "matriz de criativos", "lote de anúncios", "campanha" ou mandar os números dos anúncios para saber qual venceu.
---

# nex-campanha

```
escala → a cena da campanha → hooks por família → bodies e CTAs que encaixam → um piloto aprovado
→ produzir as PEÇAS → plano (matriz) → amostra da montagem → lote → campanha.csv → ler → variar o vencedor
```

**50 hooks x 3 a 5 bodies x 1 a 3 CTAs = 150 a 750 anúncios.** Se o usuário chamar de "50-3-5", é isso. Quase todo o esforço vai nos hooks: o começo decide se a pessoa continua assistindo, e um body só é visto por quem o hook segurou.

**O usuário decide; ids, códigos e caminhos são com você.** Fale em "abertura 7", "meio 2" e "final 1", com a frase de cada um. Cores, letras e estilo partem da orientação dele (**nex-briefing**, item 6), uma só para a campanha. Ele dá dois oks que nunca se pulam: o do **gasto**, antes de produzir, e o da **amostra**, antes do lote.

```bash
nex() { python3 "<pasta base desta skill>/scripts/nex.py" "$@"; }   # repita esta linha em cada chamada do terminal
```

A campanha é uma pasta própria (ex.: `nex-videos/campanha-<nome>/`) com `campanha.json`, `hooks/`, `bodies/` e `ctas/`. Formato do arquivo: `references/montagem.md`.

## 1. Escala

**O usuário já disse os números, ou disse "50-3-5"? Não pergunte.** Diga em uma linha como entendeu ("50 aberturas, até 5 meios e até 3 finais: até 750 anúncios") e siga. Só quando ele não disse, ofereça três opções:

| Escala | Peças | Anúncios |
|---|---|---|
| teste | 10 hooks x 3 bodies x 1 CTA | 30 |
| média | 25 x 3 x 2 | 150 |
| cheia | 50 x 5 x 3 | 750 |

Diga quantas peças isso exige produzir (14, 30 ou 58 na tabela) e o custo de voz ou geração, e espere o ok do gasto.

## 2. A cena, uma vez para a campanha

Leia `../nex-direcao/references/cena.md` e escreva **uma** `CENA.md` na pasta da campanha: o mundo, o objeto e o que se transforma são os mesmos em todos os anúncios. O body carrega a transformação, o CTA mostra o que ficou diferente, e cada hook é **outra entrada nesse mundo**: outro momento, outro detalhe, outra pessoa que descobre. Hook que só troca a frase sobre a mesma imagem não é outro hook.

O último instante do hook e o primeiro do body se encontram em qualquer combinação: escolha um estado comum (o mesmo objeto no mesmo ponto da tela, o mesmo gesto) e termine todos os hooks nele. Vale igual do body para o CTA.

## 3. Hooks em famílias

- 50 hooks são cerca de **10 formas x 5 variações** (cena do dia a dia, crença contrariada, resultado primeiro, história curta, pergunta, comparação, número com explicação, demonstração, fala de outra pessoa, aviso). Número, resultado e história só com dado real.
- Leia `../nex-roteiro/references/escrita.md` antes de escrever. O `opcoes.md` de um projeto que já existe é a primeira fonte.
- **O usuário escolhe por família, em lotes que se leem no chat** (até 2 famílias, 10 hooks, por mensagem). Mostre o nome da família em palavras simples e os hooks numerados em citação.
- Família fraca sai; família boa ganha mais variações.

## 4. Textos que encaixam

- O body começa com uma frase que serve a qualquer hook da mesma ideia; o CTA, com uma que serve a qualquer body. Nada de "isso", "como eu disse" ou resposta a uma pergunta que só um hook fez.
- **Teste a emenda:** leia a última frase de um com a primeira do outro, par por par.
- O que não encaixar vai para `nao_encaixa` no `campanha.json`, com o motivo. Não é montado.

## 5. Produzir as peças

**Primeiro um piloto:** um vídeo normal, com hook, body e CTA, feito pelo caminho de todo vídeo (roteiro, voz, rascunho e amostra aprovada). Ele prova a cena antes de multiplicar. Depois cada peça sai dele:

- **Do motor:** `nex campanha <pasta> --cortar <projeto> --pecas H01,B01,C01` separa o piloto. Para outro hook, `nex variacao <projeto> hook`, e a voz paga só o hook. Os comandos, na ordem, e as recusas possíveis: `references/montagem.md`, "Peças do motor".
- **Gravadas pelo usuário:** um arquivo por peça, com o nome `H01.mp4`, `B01.mp4`, `C01.mp4`.
- **Geradas:** **nex-gerar**, com personagem e cenário feitos uma vez só.

## 6. Montar

```bash
nex campanha <pasta> --plano      # matriz, peças a produzir x vídeos, o que já está pronto
nex campanha <pasta> --montar     # sem nenhum anúncio vigente, monta só a AMOSTRA e para
nex campanha <pasta> --aprovar    # só com o sim da pessoa para essa amostra
nex campanha <pasta> --montar     # agora um lote (50; --lote 200); rode de novo e continua de onde parou
nex campanha <pasta> --atual      # lista só os anúncios vigentes: são estes que sobem
```

**Amostra antes do lote:** envie o anúncio, peça para assistir com som e olhar as emendas. O sim vale para aquele vídeo: se uma peça dele mudar, o motor pede outra amostra. Cada peça é padronizada uma vez (tamanho, fps, cor, volume, pontas) e juntada sem novo render. Peça com defeito é pulada; volume fora do alvo ou imagem parada geram `ATENCAO`: repasse.

**O final do nome é a versão** (`H07_B02_C01-1a2b3c4d.mp4`). Trocar uma peça gera outro arquivo; nada é sobrescrito. O anúncio sobe com o nome completo: é ele que liga os números à versão certa. Para mudar um anúncio, mude a peça.

## 7. Resultado e próxima rodada

`campanha.csv` ganha uma linha em branco para cada anúncio montado. Peça os números do jeito que o usuário tiver (exportação do gerenciador, planilha, print) e preencha você: `gasto`, `impressoes`, `retencao_3s` (em %), `cliques` e `vendas`. Como somar períodos: `references/montagem.md`, "Leitura do resultado".

```bash
nex campanha <pasta> --ler        # melhor hook, body e CTA com amostra suficiente
```

- Hook se julga por retenção em 3 s, body por clique, CTA por venda por clique.
- Com poucos dados ou em empate, o relatório diz que não dá para concluir. Não prometa resultado.
- Número de versão anterior fica de fora, e o relatório diz quantas linhas foram: repasse.
- Rodada seguinte: **variar o vencedor**, uma coisa por vez (outra cena, outra pessoa, outra primeira imagem), só com os parceiros que o relatório lista em "Encaixa com". A variação herda as proibições do original: repita os pares dele em `nao_encaixa` com o id novo.
