---
name: nex-referencia
description: Analisa um vídeo, link, print ou texto de referência e separa o que dá para aproveitar em oito peças (produto, nicho, persona, ângulo, formato visual, hook, body, CTA), pergunta ao usuário com multi-seleção quais usar e pré-preenche o briefing. Use no modo "com base em referência" do /novo-video e sempre que o usuário mandar um vídeo dizendo "quero um igual a esse", "modela esse criativo", "recria esse anúncio", "pega só o estilo desse vídeo" ou "analisa esse vídeo".
---

# nex-referencia

Entende por que a referência funciona, separa em peças e pergunta o que usar. O que se leva é a lógica e o estilo; o conteúdo é o do usuário.

```bash
nex() { python3 "<pasta base desta skill>/scripts/nex.py" "$@"; }   # repita esta linha em cada chamada do terminal
nex referencia <projeto> <arquivo>                   # folha.jpg, analise.json e, com transcritor, transcricao.txt
nex decupar <projeto> <arquivo.mp4> --principal      # tiras com o movimento
```

## 1. Receber

| Chegou | Faça |
|---|---|
| vídeo ou imagem | os comandos acima |
| link | leia a página com a ferramenta da sessão (legenda, descrição, texto). Vídeo de rede social quase nunca baixa: peça o arquivo ou a transcrição e não contorne bloqueio |
| só texto | guarde em `referencia/transcricao.txt`; o formato visual fica de fora |
| vários prints | olhe um a um |

**Abra a folha e as tiras.** Sem transcrição, leia a legenda queimada ou peça a fala. Não escreva hook, body e CTA sem ter lido ou ouvido o texto: diga o que falta.

## 2. A lógica

Antes das peças, responda no alto de `referencia/ficha.md`, como na **nex-edicao**, seção 2: o que acontece, o que carrega o filme, como uma imagem vira a outra, o que a imagem conta que a voz não diz. É o que vai para a `CENA.md`. A lista de elementos ("tem uma lupa, um gráfico, um mapa") não explica nada.

## 3. As oito peças

Mostre ao usuário a lógica em uma ou duas linhas e a ficha, curta:

| Peça | O que extrair |
|---|---|
| **Produto** | o que é vendido ou contado, promessa, oferta |
| **Nicho** | mercado e recorte |
| **Persona** | quem é o "você" do vídeo, em que momento, o que já sabe |
| **Ângulo** | a crença, o inimigo, o mecanismo ou a história que abre a porta |
| **Formato** | estilo visual, ritmo, legenda, e a lógica das passagens |
| **Hook** | a primeira imagem e a primeira frase, e o que prende |
| **Body** | a ordem das ideias, com o segundo em que cada uma começa |
| **CTA** | o pedido final e a promessa ligada a ele |

## 4. O que vamos usar?

Duas perguntas de múltipla escolha na mesma chamada (a ferramenta aceita 4 opções em cada):

- "O que aproveitar da **estratégia**?" Produto · Nicho · Persona · Ângulo
- "O que aproveitar do **criativo**?" Formato · Hook · Body · CTA

Na descrição de cada opção, ponha o que foi extraído. Sem a ferramenta: lista de 1 a 8 e "responda com os números". Sugira uma marcação; o mais comum é Ângulo, Formato, Hook, Body e CTA. Se o pedido já disse ("quero só o estilo"), não pergunte.

## 5. Gravar

No `brief.json`: `usar_da_referencia` com a lista marcada e, em cada campo marcado, o conteúdo já adaptado ao assunto do usuário, com o mecanismo entre parênteses. **Formato** marcado: `nex estilo <projeto> <arquivo>`, ajuste o `estilo.json` olhando a folha e escolha o caminho em `../nex-briefing/references/formatos.md`. O que não foi marcado fica vazio: a **nex-briefing** pergunta.

## O que deve permanecer

A referência manda, e as fórmulas das outras skills só preenchem o que ela não resolve. Mantenha a construção do hook, a ordem das ideias, onde ela explica e onde vira, a prova, a surpresa, o fechamento, o jeito de pedir a ação e o tom. Troque o necessário para o novo assunto. Depois ponha as duas aberturas lado a lado: que pergunta cada uma deixa? Se a sua perdeu força ou sentido para este público, recrie a surpresa com o que a história nova sustenta.

Mudança criativa vai como proposta à parte, com o que se ganha e o que se perde. Por que funcionou é hipótese: sem dado de retenção, não afirme a causa.

Promessa, número, depoimento e fato da referência não passam para o vídeo do usuário: pergunte o que o dele pode provar. Logos, imagens e sons: `references/materiais.md`.
