---
name: nex-briefing
description: Faz o briefing de um vídeo do nex-video-gen, uma pergunta por vez, sempre oferecendo 2-3 exemplos já escritos (produto, nicho, persona, ângulo, formato visual, hook, body, CTA) e gravando cada resposta. Use na etapa de briefing do /novo-video, quando o usuário disser "vamos briefar", "me faz as perguntas do vídeo", "preencher o briefing", ou quando faltar qualquer um dos 8 campos do brief de um projeto.
---

# nex-briefing

```
 produto ─► nicho ─► persona ─► ângulo ─► formato ─► hook ─► body ─► CTA
   1          2         3          4         5         6       7       8
                                   │         │         │
                              nex-angulo  galerias  nex-hook
                                       (estúdio · clipes · texto)
 cada pergunta:  1 frase  +  2-3 exemplos prontos  +  "ou escreva a sua"
 cada resposta:  grava no brief.json  ─►  próxima pergunta
```

O briefing decide o vídeo. Um roteiro bom em cima de um ângulo errado não vende. Por isso são oito decisões pequenas em vez de um formulário: cada resposta melhora os exemplos da pergunta seguinte.

## Primeiro uso

```bash
NEX="python3 <pasta base desta skill>/scripts/nex.py"
$NEX status <projeto>        # mostra quais campos do brief faltam
```

O brief é o arquivo `brief.json` do projeto. Leia-o antes de perguntar: campos já preenchidos (por uma referência, por uma variação ou por uma sessão anterior) não se perguntam de novo, só se confirmam em uma linha ("Mantemos o produto X?"). Edite o arquivo depois de cada resposta.

Campos: `produto`, `nicho`, `persona`, `angulo`, `formato`, `hook`, `body`, `cta`, mais `plataforma` (reels, tiktok, shorts, anúncio) e `duracao_alvo` em segundos (padrão 30). Cada um dos oito é um texto curto, de uma a três frases.

## Como fazer cada pergunta

1. **Uma só.** Espere a resposta antes da próxima.
2. **Frase simples**, sem jargão. "Para quem é esse vídeo?" e não "Qual o ICP?".
3. **2 ou 3 exemplos prontos**, diferentes entre si de verdade (não a mesma ideia reescrita), específicos para o que já foi respondido. Com a ferramenta de opções clicáveis: rótulo de até 5 palavras + descrição com o exemplo inteiro. Sem ela: lista numerada.
4. **Sempre existe a saída "escreva a sua"** (a ferramenta de opções já oferece o campo livre; não crie uma opção "outro").
5. Se a resposta vier vaga ("emagrecimento", "todo mundo"), não aceite nem dê bronca: ofereça 3 jeitos de afiar. "Todo mundo" vira três recortes concretos para escolher.
6. Se o usuário disser "tanto faz" ou "decide você": escolha a opção que você julga melhor, diga qual e por quê em uma linha, grave e siga.

`references/perguntas.md` tem, para cada um dos oito campos: a pergunta padrão, o que torna uma resposta boa, como gerar os exemplos e o erro mais comum. Leia antes da primeira pergunta.

## As oito perguntas

**1. Produto.** O que estamos vendendo ou divulgando, o que ele faz, quanto custa (se puder dizer) e o que o comprador recebe. No modo "do zero" sem nenhuma pista, esta é a única pergunta sem exemplos gerados: pergunte aberto, em uma linha, e ofereça colar um link ou mandar um print da página. Se houver link e ferramenta de busca, leia a página e proponha o resumo para o usuário confirmar. Nunca complete preço, garantia ou resultado por conta própria.

**2. Nicho.** O mercado e o recorte. Ofereça 3 recortes do mais amplo ao mais específico. Quanto mais específico, mais fácil o hook.

**3. Persona.** UMA pessoa, num momento específico: quem é, o que já tentou, o que a faz comprar agora. Ofereça 3 personas com gatilho de compra diferente (ex.: "já tentou de tudo e quer prova", "nunca ouviu falar e está curiosa", "conhece e está comparando preço"). Grave também, em uma palavra, o nível de consciência: `inconsciente`, `problema`, `solucao`, `produto` ou `pronta`.

**4. Ângulo.** A porta de entrada da venda: a crença, o inimigo, o mecanismo ou a história que o vídeo usa. Carregue a skill **nex-angulo**: ela gera os candidatos, dá nota e entrega os 3 melhores, que são as suas 3 opções. Mostre cada um em duas linhas (a ideia + uma frase de exemplo).

**5. Formato.** O estilo visual, que também decide como o vídeo é feito. Aqui o usuário escolhe VENDO. Siga `references/formatos.md`:
   - Envie as imagens `formatos/galeria-animacao.jpg` e `formatos/galeria.jpg` do repositório (os caminhos aparecem em `$NEX formatos`).
   - Pergunte primeiro a **família**: animação pronta pelo roteiro (`dialogo-3d`, conversa em 3D entre a pessoa e a IA; `nanquim`, história narrada em tinta), animação de estúdio (personagens e cenas em 2D ou 3D, escrita cena a cena: boneco-palito, cartum 3D, desenho animado 2D ou 3D), texto animado com clipes 3D rápidos nos momentos-chave, ou só texto animado. Depois o formato dentro dela. Recomende, com o motivo ligado ao ângulo e à persona.
   - Seja honesto sobre o esforço: estúdio é uma sessão de trabalho com conferência por fotos; texto é um comando.
   - **Se o usuário anexar um vídeo nesta pergunta** ("quero como esse"): veja se algum formato do catálogo já faz aquilo. Faz → use esse formato (para os de texto, `$NEX estilo <projeto> <arquivo>` copia cores e clima). **Não faz → carregue a skill nex-recriar**: ela estuda o vídeo, constrói o formato sob medida, compara lado a lado até bater e salva para os próximos vídeos. Grave `"formato": "sob-medida"`.
   - Formatos já recriados antes aparecem em `$NEX formatos`, na seção "sob medida": ofereça-os junto.

**6. Hook.** Os primeiros 2 segundos. Carregue a skill **nex-hook**: ela escreve as variantes e audita. Ofereça 3 hooks com mecanismos diferentes, cada um com o texto falado e o texto de tela.

**7. Body.** O caminho do meio: a ESTRUTURA, não o texto final. Ofereça 2-3 estruturas que servem a este ângulo (problema → causa → solução; lista de 3; antes e depois; história curta; demonstração; prova + mecanismo), cada uma com um esqueleto de 3-4 batidas já com o conteúdo deste produto. Catálogo: `references/perguntas.md`, seção Body.

**8. CTA.** O que a pessoa faz no fim. Ofereça 3 conforme o objetivo: comentar uma palavra (alcance e lista), clicar no link (venda direta), seguir ou salvar (audiência). Um vídeo, um CTA.

Depois da 8ª resposta, mostre o brief em oito linhas (uma por campo), pergunte "Posso escrever o roteiro?" e, com o ok, passe para a skill **nex-roteiro**.

## Modo "com referência"

O `brief.json` chega com `usar_da_referencia` (a lista do que o usuário marcou) e os campos correspondentes pré-preenchidos pela **nex-referencia**. Para cada campo marcado: mostre o que foi extraído e confirme em uma linha, oferecendo "manter como está" como primeira opção e duas adaptações. Para os não marcados: pergunta normal. Regra de ouro da referência: aproveita-se a ESTRUTURA e o mecanismo; o texto é reescrito para o produto do usuário, nunca copiado.

## Modo "variação"

Se o projeto tem `variacao.json`, o brief veio copiado de outro vídeo e só os campos apagados precisam de pergunta. `brief.anterior` guarda o que valia antes: use como "o que NÃO repetir". Ofereça opções claramente diferentes da anterior.

## Erros comuns

| Erro | Por que estraga | Conserto |
|---|---|---|
| Fazer duas perguntas na mesma mensagem | o usuário responde só uma | uma por vez, sempre |
| Exemplos genéricos ("Opção A: público jovem") | não ajudam a decidir | exemplos que poderiam ir direto ao ar |
| Três exemplos que são a mesma ideia | falsa escolha | varie o mecanismo, não as palavras |
| Aceitar persona "todo mundo" | hook para todos não para ninguém | devolva 3 recortes |
| Inventar preço, bônus ou resultado | quebra a confiança e pode dar problema de anúncio | pergunte ou deixe fora |
| Escolher o formato sem mostrar imagem | o usuário não sabe o que é "editorial" | sempre a galeria |
| Não gravar entre as perguntas | sessão cai, perde tudo | grave o brief a cada resposta |
