---
name: nex-referencia
description: Analisa um vídeo, link, print ou texto de referência e separa o que dá para aproveitar em oito peças (produto, nicho, persona, ângulo, formato visual, hook, body, CTA), pergunta ao usuário com multi-seleção quais usar e pré-preenche o briefing. Use no modo "com base em referência" do /novo-video e sempre que o usuário mandar um vídeo dizendo "quero um igual a esse", "modela esse criativo", "recria esse anúncio", "pega só o estilo desse vídeo" ou "analisa esse vídeo".
---

# nex-referencia

```
 referência (vídeo · link · print · texto)
        │
        ▼
   quadros + ritmo + cores + transcrição
        │
        ▼
   ficha em 8 peças ──► "o que vamos usar?"  ☐ Produto ☐ Nicho ☐ Persona ☐ Ângulo
        │                 (multi-seleção)     ☐ Formato ☐ Hook ☐ Body ☐ CTA
        ▼
   brief.json pré-preenchido só com o que foi marcado
```

Modelar um vídeo que funcionou é o caminho mais curto para um vídeo que funciona. O que se aproveita é a **estrutura** e o **mecanismo**; as palavras, a marca e as imagens são do dono. Esta skill desmonta a referência para o usuário escolher as peças.

## Primeiro uso

```bash
NEX="python3 <pasta base desta skill>/scripts/nex.py"
```

## Passo 1: receber o material

Pergunte, em uma linha: "Me manda a referência: o arquivo do vídeo, um link, prints ou o texto."

| O que chegou | O que fazer |
|---|---|
| Arquivo de vídeo ou imagem | `$NEX referencia <projeto> <arquivo>` |
| Link | Tente ler a página com a ferramenta de busca/leitura da sessão (legenda, descrição, texto). Vídeo de rede social quase nunca baixa: peça o arquivo ("salva o vídeo e me manda aqui") ou a transcrição. Não insista em baixar por outros meios. |
| Só texto (roteiro, legenda, transcrição) | Guarde em `referencia/transcricao.txt` e analise o texto. Formato visual fica de fora da ficha. |
| Vários prints | Rode o comando em cada um ou analise direto olhando as imagens. |

O comando cria em `referencia/`: `folha.jpg` (os quadros lado a lado, com o segundo de cada um), `analise.json` (duração, número de cortes, cortes por segundo, paleta, estilo proposto) e, se houver transcritor instalado, `transcricao.txt`.

**Sempre abra e olhe a `folha.jpg`.** É nela que você vê o estilo, lê o texto de tela e a legenda queimada. Se não houver transcrição: a legenda queimada na folha costuma bastar; se não bastar, peça ao usuário para colar a fala ou a legenda. Não escreva uma ficha de hook/body/CTA sem ter lido ou ouvido o texto: diga o que falta.

## Passo 2: a ficha em 8 peças

Monte e mostre ao usuário, curto, uma linha ou duas por peça:

| Peça | O que extrair | Como reconhecer |
|---|---|---|
| **Produto** | o que é vendido, promessa, oferta | o que aparece no CTA e na demonstração |
| **Nicho** | mercado e recorte | vocabulário, exemplos, cenário |
| **Persona** | para quem fala e em que momento | quem o "você" do vídeo descreve; nível de consciência |
| **Ângulo** | a porta de entrada: crença, inimigo, mecanismo, história | a frase que resume "por que isso é diferente" |
| **Formato** | estilo visual, ritmo de corte, tipo de cena, legenda | a folha de quadros + cortes por segundo |
| **Hook** | os primeiros 2-3 s: fala, texto de tela, mecanismo | primeiro quadro e primeira frase |
| **Body** | a estrutura do meio, batida por batida | liste as batidas com o segundo em que cada uma começa |
| **CTA** | o pedido final e a promessa ligada a ele | último quadro e última frase |

Para hook, body e CTA, registre o **mecanismo** além do texto: "hook de número + contraste", "body em lista de 3 erros", "CTA de comentar palavra". É o mecanismo que será reaproveitado.

Diga também, em uma linha, **por que a referência provavelmente funciona** (o que prende nos 2 primeiros segundos, onde está a curiosidade, onde está a prova). Se algo nela for fraco, diga: modelar não é copiar defeito.

## Passo 3: o que vamos usar?

Pergunta de multi-seleção com as oito peças. A ferramenta de opções clicáveis aceita no máximo 4 opções por pergunta, então mande **duas perguntas na mesma chamada**, ambas de múltipla escolha:

- "O que aproveitar da **estratégia** da referência?" → Produto · Nicho · Persona · Ângulo
- "O que aproveitar do **criativo** da referência?" → Formato · Hook · Body · CTA

Na descrição de cada opção, ponha o que foi extraído (ex.: Hook → "número + contraste: 'Você perde X por dia e nem percebe'"). Sem a ferramenta: lista numerada de 1 a 8 e "responda com os números, ex.: 4, 5, 6".

Sugira uma marcação padrão em uma linha. O mais comum: o usuário tem produto próprio e quer **Ângulo + Formato + Hook + Body + CTA**.

## Passo 4: pré-preencher o briefing

Grave no `brief.json`:
- `usar_da_referencia`: a lista marcada.
- Para cada peça marcada, o campo correspondente já **adaptado** ao produto do usuário quando possível, com o mecanismo entre parênteses. Ex.: `"hook": "Você perde [valor] por dia e nem percebe (mecanismo: número + perda invisível)"`.
- **Formato** marcado: rode `$NEX estilo <projeto> <arquivo>`, olhe a folha, ajuste o `estilo.json` e grave `"formato"` com a `base` escolhida. Guarde o ritmo de cortes: referência com mais de 0,5 corte por segundo pede blocos curtos no roteiro (uma cena a cada 2-3 s).
- Peças não marcadas ficam vazias: a **nex-briefing** pergunta.

Guarde a ficha inteira em `referencia/ficha.md`. Depois volte para a **nex-briefing**.

## Limites

- **Texto é reescrito, não copiado.** Do hook da referência fica o mecanismo; a frase é nova e fala do produto do usuário.
- **Marca, logotipo, personagem, rosto, música e cenas de outra pessoa não entram** no vídeo novo. Do visual ficam paleta, clima e ritmo.
- **Promessa da referência não vira promessa do usuário.** "Perca 10 kg em 30 dias" não é copiado: pergunte o que o produto DELE pode provar.
- **Depoimento da referência não é depoimento do usuário.**
- Se pedirem para refazer o vídeo de uma marca ou pessoa real de modo que pareça ser dela, não faça: ofereça modelar a estrutura com a identidade do próprio usuário.

## Consertos

| Sintoma | O que fazer |
|---|---|
| "não achei a referência" | o arquivo não chegou à pasta de trabalho; peça para anexar de novo |
| "transcrição não disponível" | leia a legenda na folha; ou peça o texto; ou instale `faster-whisper` |
| Folha com poucos quadros ou escura | vídeo curto ou escuro: peça 2-3 prints dos momentos-chave |
| Paleta proposta estranha (texto cinza, destaque faltando) | a medição é só um ponto de partida; corrija o `estilo.json` olhando a folha |
| Link não abre | peça o arquivo; não tente contornar bloqueio de site |
