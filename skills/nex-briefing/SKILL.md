---
name: nex-briefing
description: Faz o briefing de um vídeo do nex-video-gen, uma pergunta por vez, sempre oferecendo 2-3 exemplos já escritos (produto, nicho, persona, ângulo, orientação de cores, letras e estilo, formato visual, ação final) e gravando cada resposta. Use na etapa de briefing do /novo-video, quando o usuário disser "vamos briefar", "me faz as perguntas do vídeo", "preencher o briefing", ou quando faltar campo no brief de um projeto.
---

# nex-briefing

Sete respostas no `brief.json` do projeto. **Deduza do pedido o que der, conte em uma linha e pergunte só o que mudaria o vídeo.** Campo já preenchido (referência, variação, sessão anterior) não se pergunta de novo.

Campos: `produto`, `nicho`, `persona`, `angulo`, `orientacao`, `formato`, `cta`, `plataforma` (reels, tiktok, shorts, anúncio) e `duracao_alvo` em segundos. `hook` e `body` ficam vazios até a escolha do texto. `nex status <projeto>` mostra o que falta (`nex` é `python3 "<pasta base desta skill>/scripts/nex.py"`).

## Como perguntar

Uma pergunta por vez, em frase simples, com 2 ou 3 exemplos que poderiam ir direto para o vídeo, diferentes de verdade entre si, e a saída "ou escreva a sua". Resposta vaga ("todo mundo") vira três recortes para escolher. "Decide você" é resposta: escolha, diga por quê em uma linha e siga. Exemplos: `references/perguntas.md` (consulta).

## As respostas

1. **Produto ou assunto.** O que é e o que faz pela pessoa. Num vídeo sem venda, grave o assunto aqui e, se for assunto de fato, confira numa fonte. Preço, garantia e resultado só o usuário informa.
2. **Nicho.** O recorte de mercado ou de interesse.
3. **Persona.** Uma pessoa num momento específico: o que ela já sabe, o que já tentou, por que pararia para ver isto.
4. **Ângulo.** Por onde o vídeo entra na cabeça dela. Quando vende, ou quando o usuário quer opções, carregue a **nex-angulo**, que entrega três. Num vídeo que explica ou conta, ache sozinho: passe da explicação que todo mundo daria e procure a causa escondida, o contrário do que se acredita ou um fato verdadeiro de outro assunto.
5. **Ação final.** O que a pessoa faz ou pensa quando acaba. Um pedido só; sem venda, pode ser só a frase que fecha a ideia.
6. **Orientação.** Cores, letras e estilo são do usuário: a capacidade é sua, a cara é dele. Não se deduz do assunto. Procure nesta ordem e pare no primeiro que achar:
   - o que o pedido já diz;
   - a marca ou o canal salvos (`./marcas/<nome>.md`, `./canais/<nome>/`);
   - o material que ele deu: abra o site, o logo, o perfil ou o post antigo e tire de lá cores, letra e jeito.

   Nada disso? Uma pergunta: "Que cara esse vídeo tem?", com três saídas: **a marca dele** (link, logo ou print), **um vídeo de referência** ou **uma de duas direções** que você propõe para este assunto, cada uma com cores, letra e estilo em uma linha. "Decide você" também é orientação: escolha uma e diga qual.

   Grave o que vale e de onde veio: `"orientacao": "cores #0B1F3A e #E8A35C; letra pesada sem serifa; papel recortado; evitar neon (site dele)"`. Faltou só uma parte, proponha no mesmo espírito, junto da cena, e deixe trocar. Marca nova vai para `./marcas/<nome>.md`, para não perguntar de novo.

**Pare aqui e decida a cena** com a **nex-direcao**, seção 1. O formato vem depois dela:

7. **Formato.** O que preserva o detalhe decisivo da cena, e não o que combina com o assunto. `sob-medida` comporta qualquer uma; gente de cartum agindo, `palito`, `cartoon-3d`, `desenho-2d` ou `desenho-3d`; conversa, `dialogo-3d`; tinta, `nanquim`; coisas concretas para contar ou comparar, `mesa-de-papel`; mecanismo que se entende em desenho, `linha-acesa`; só rapidez, texto animado, que não tem mundo. Recomende com o motivo e o esforço e mostre a imagem do catálogo (`nex formatos` imprime os caminhos e o que cada um faz bem). Se o usuário já pediu um, use o dele. Comparar, ou ele mandou um vídeo: `references/formatos.md` (consulta).

Depois, siga para a **nex-roteiro**.

## Com referência e em variação

- `usar_da_referencia` diz o que o usuário marcou. Confirme cada campo extraído em uma linha. Hook e body marcados não viram pergunta: guiam os textos.
- Se há `variacao.json`, só os campos apagados precisam de resposta. `brief.anterior` é o que não repetir.
