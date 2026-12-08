---
name: nex-roteiro
description: Escreve o roteiro de um vídeo curto em três partes separadas (hook, body e CTA), com a fala da voz e o texto de tela de cada cena, valida, revisa como um chefe de copy e só segue com a aprovação do usuário. Use na etapa de roteiro do /novo-video, quando o usuário pedir "escreve o roteiro", "roteiro do vídeo", "script do reels/anúncio", "reescreve o hook/body/CTA", colar um roteiro pronto para adaptar, ou pedir revisão de um roteiro de vídeo.
---

# nex-roteiro

```
 brief ─► ESBOÇO ─► HOOK ─────► BODY ─────► CTA ─────► REVISÃO ─► VALIDAR ─► APROVAÇÃO
          (lente,   (nex-hook)  (mas / por   (1 pedido)  (4 passes)  (motor)    (usuário)
           1ª e                  isso)
           última
           linha)
 saída: roteiro.json (o motor lê)  +  roteiro.md (o usuário lê: HOOK │ BODY │ CTA separados)
```

O hook ganha os 2 primeiros segundos. O roteiro ganha todos os outros. Um roteiro aqui é uma lista de **blocos**; cada bloco é uma cena do vídeo e tem duas camadas: a **fala** (o que a voz diz) e a **tela** (o que aparece). As três partes ficam separadas de propósito: é o que permite trocar só o hook numa variação e pagar só o áudio do hook.

## Primeiro uso

```bash
NEX="python3 <pasta base desta skill>/scripts/nex.py"
$NEX validar <projeto>      # confere o roteiro.json e escreve o roteiro.md
$NEX aprovar <projeto>      # registra a aprovação do usuário (cai sozinha se o texto mudar)
```

Leia antes de escrever, conforme o formato do brief:

| Formato do brief | Leia | O bloco tem |
|---|---|---|
| texto animado (impacto, limpo, editorial, neon, caderno, pop) | `references/cenas.md` | `fala` + `cena` + `tela` |
| estúdio de animação (palito, cartoon-3d, desenho-2d, desenho-3d) | `references/roteiro-animacao.md` | `fala` + `plano` (o que se vê), mais `fatos` com fonte |
| qualquer um, quando o vídeo vende | `references/copy-avancada.md` | consciência, curiosidade, mecanismo, prova, CTA |

Clipes rápidos de animação (low-poly, gráfico, mapa 3D, vista explodida…) entram em roteiro de texto como cena `clipe`. Há um roteiro completo de modelo em `exemplos/carrinho/roteiro.json`, e os textos originais das skills de escrita em `referencias/originais/` (raiz do repositório), para quando precisar de profundidade.

## Quanto texto cabe

Voz em português: cerca de **2,5 palavras por segundo**.

| Duração | Palavras | Blocos |
|---|---|---|
| 15 s | 35-40 | 4-5 |
| 30 s | 70-80 | 7-9 |
| 45 s | 105-115 | 10-12 |
| 60 s | 140-155 | 12-15 |

Hook: até ~18 palavras. CTA: 8-15 palavras. O resto é body. Uma cena dura em média 3-4 s (8-10 palavras de fala); cena com mais de ~30 palavras fica parada demais e o validador avisa. Se a referência do usuário tinha corte rápido, use blocos de 2-3 s.

## Passo a passo

### 1. Esboço (antes de qualquer frase)

- **Lente.** O ângulo do brief dito como um recorte que só este vídeo tem. Liste a lente óbvia e passe dela: inverta o vilão (o culpado óbvio raramente é o real), ache o ativo dentro do fracasso, pule para o efeito de segunda ordem, troque o ponto de vista.
- **Primeira e última linha primeiro.** Escreva um rascunho da primeira linha e a **última linha** (aquela que, se a pessoa ouvisse só ela, compartilharia). Vídeo curto roda em loop: a última linha é a deixa para a primeira.
- **Batidas do body**, conforme a estrutura escolhida no brief, uma linha cada.

### Formato de estúdio: o roteiro é de animação

Se o formato é palito, cartoon-3d, desenho-2d ou desenho-3d, os passos 2 a 4 seguem `references/roteiro-animacao.md`: escolha a fórmula (explicador "e se", história verdadeira ou animação que vende), escreva os fatos com fonte, e dê a cada bloco um `plano` que mostra em vez de repetir a fala. Os passos 5 a 7 (revisão, voz, validar e aprovar) são os mesmos.

### Formatos prontos: dialogo-3d e nanquim

Se o formato é `dialogo-3d` (conversa entre a pessoa e a IA) ou `nanquim` (história narrada em tinta), o filme sai inteiro do `roteiro.json`, sem programar cena. Leia `references/formatos-prontos.md` antes de escrever: ele traz a estrutura, os campos de cada bloco (`quem`, `emocao`, `painel`, `selos` no diálogo; `tipo`, `personagem`, `itens`, `destaque` no nanquim) e as regras de ritmo. Comece copiando `exemplos/<formato>/roteiro.json`.

### 2. Hook

Use a skill **nex-hook** com o hook escolhido no brief. Resultado: 1 ou 2 blocos com `"parte": "hook"`, normalmente uma cena `titulo` (e às vezes uma `frase` de contraste em seguida).

### 3. Body

A regra que segura a atenção: entre uma batida e a próxima, o conector é **MAS** ou **POR ISSO**. Nunca "e aí", "e então", "além disso". "E aí" empilha detalhe sem tensão e a pessoa vai embora; "mas" abre uma pergunta, "por isso" a fecha e abre a próxima.

> Fraco: "O aluguel dobrou e aí as matrículas caíram e aí eu quase fechei e aí testei uma aula grátis."
> Forte: "O aluguel dobrou. **Por isso** eu estava a três meses de fechar. **Mas** as noites estavam vazias. **Por isso** testei uma aula de casal, **mas** sem saber se alguém viria."

O conector não precisa aparecer escrito; a LÓGICA entre as batidas precisa ser de "mas" ou "por isso". Se "e aí" encaixa, a batida está sobrando: corte ou reescreva.

Para cada batida, escolha a cena que **mostra** em vez de repetir a fala:

| A batida fala de… | Cena | Por quê |
|---|---|---|
| uma ideia forte, uma virada | `frase` | uma ideia, tela limpa |
| um número | `numero` | o número conta até o valor |
| crescimento ou queda ao longo do tempo | `grafico` | a linha se desenha |
| antes e depois, certo e errado, com e sem | `comparacao` | dois cartões |
| passos, erros, sinais, motivos | `lista` | os itens entram um a um |
| uma conversa, uma objeção, um atendimento | `chat` | balões |
| um depoimento REAL | `prova` | cartão com aspas e estrelas |
| o produto, um print, uma foto | `imagem` | o arquivo do usuário, com zoom lento |
| algo que merece uma animação 3D curta (o trajeto, o produto por dentro, a construção, o número crescendo) | `clipe` | um clipe rápido de animação em tela cheia (a skill nex-video gera) |

Varie: duas cenas iguais seguidas cansam. A tela nunca é a fala copiada: é o resumo em poucas palavras, com uma em destaque.

### 4. CTA

Um pedido só, verbo no imperativo, com o que a pessoa ganha. Cena `cta`: `tela` curta, `botao` (até 4 palavras) e, se quiser, `sub` (uma linha pequena). Em anúncio, o botão combina com o botão do anúncio.

### 5. Revisão em quatro passes

Escreva o rascunho normalmente primeiro; revise depois. `references/revisao.md` detalha cada passe.

1. **Simplificar.** Palavra de conversa, uma ideia por frase, voz ativa, exemplo no lugar de definição. Uma pessoa de 13 anos esperta precisa acompanhar de primeira.
2. **Tirar a cara de IA.** Especificidade no lugar de categoria ("clicou seis vezes em exportar", não "usuários frustrados"); corte o "não é X, é Y" quando o Y é vago; corte palavra de enfeite e frase que só anuncia a próxima.
3. **Chefe de copy.** Cada frase merece o lugar? O mecanismo aparece? Tem prova de verdade? O ritmo acelera até o CTA? Dê nota de 1 a 10 e as três mudanças de maior impacto; aplique.
4. **Conformidade.** Nada de resultado garantido, cura, ganho certo, antes e depois de corpo, apontar característica pessoal, prova inventada. Detalhes por tipo de produto no arquivo de revisão.

Depois leia **em voz alta mentalmente**: tropeçou, reescreva. Frases de tamanhos variados (curta, média, curta); três do mesmo tamanho em fila viram ladainha.

### 6. Fala para voz sintética

- Número por extenso na `fala` ("trezentos reais", "setenta por cento"); algarismo só na `tela`. O validador avisa.
- Sigla como se fala, quando a leitura for duvidosa ("pê-dê-efe").
- Pontuação é respiração: ponto = pausa, vírgula = meia pausa, reticências = suspense. Não use travessão na fala.
- Nome estrangeiro difícil: escreva como soa, ou evite.
- `"entonacao"` (opcional, por bloco): uma ou duas palavras de direção, em inglês, que é como os modelos de voz entendem ("excited", "whispers", "serious"). Só é usada pelos modelos de voz que aceitam tags e no roteiro para colar na ElevenLabs.

### 7. Gravar, validar, mostrar

1. Escreva `roteiro.json` no projeto (campos em `references/cenas.md`). `"formato"` vem do brief.
2. `$NEX validar <projeto>`. **Erro** impede seguir: corrija todos. **Aviso** é recomendação: resolva ou tenha um motivo.
3. A validação escreve `roteiro.md`. Mostre o roteiro ao usuário **separado em HOOK, BODY e CTA**, cada bloco com a fala e, embaixo, a tela. Diga a duração estimada.
4. Pergunte: "Aprovo assim, ou quer mexer em alguma parte?" com opções: aprovar · mexer no hook · mexer no body · mexer no CTA.
5. Mudou algo → corrija só aquela parte, valide de novo, mostre só o que mudou.
6. Aprovado → `$NEX aprovar <projeto>`. Só então a etapa de áudio começa.

## Modo auditoria (o usuário trouxe um roteiro pronto)

Não reescreva de cara. Encaixe o texto em hook/body/CTA e blocos, rode os quatro passes como diagnóstico e devolva: nota, três mudanças de maior impacto (cada uma com a frase original citada e a reescrita) e o que já funciona. Pergunte se aplica. O roteiro é do usuário: preserve a voz dele.

## Consertos

| Sintoma | Causa | Conserto |
|---|---|---|
| "falta a parte cta" | nenhum bloco com `"parte": "cta"` | todo roteiro tem as três partes, nessa ordem |
| "a ordem tem que ser hook > body > cta" | bloco fora de ordem | reordene; não existe hook no meio |
| "asterisco sem par" | `*palavra` sem fechar | destaque é `*palavra*` |
| "duração estimada 48s para um alvo de 30s" | texto demais | corte batidas inteiras do body, não palavras soltas; mantenha a lente e a última linha |
| "texto longo demais em…" (na etapa de vídeo) | tela com frase inteira | a tela é resumo: até 9 palavras em título, 16 em frase |
| "campo ignorado pela cena" | campo de outra cena | veja a tabela de campos em `references/cenas.md` |
| "emoji não aparece" | as fontes não têm emoji | tire; use destaque |
| Roteiro aprovado "desaprovou" | o arquivo mudou depois | mostre a mudança e aprove de novo |

## Checklist

- [ ] Hook passou no checklist da nex-hook e o body entrega o que ele promete.
- [ ] Entre as batidas a lógica é "mas" ou "por isso".
- [ ] Cada tela é resumo com uma palavra em destaque, não a fala copiada.
- [ ] Nenhuma cena repetida três vezes seguidas.
- [ ] Um CTA só.
- [ ] Nenhum fato, número ou depoimento inventado.
- [ ] Validação sem erro; duração dentro de ±20% do alvo.
- [ ] O usuário leu as três partes e aprovou.
