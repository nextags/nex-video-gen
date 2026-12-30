# Estilo Mesa de Papel

Uma folha grossa sobe por cima da pessoa e vira o lugar da explicação. O que é dito vira objeto de papel recortado, que muda de estado ali mesmo. Quando o assunto volta a ser gente, corte seco.

**Serve para** quantidade, acúmulo, comparação, antes e depois, hábito, dinheiro, passo a passo concreto. Tom próximo, de quem mostra na mesa.

**Curto:** `nex.py estudio <projeto> sobmedida --formato mesa-de-papel`. **Longo:** canal criado com `--base mesa-de-papel`; as peças chegam em `longo/web/`, e a cena usa `c.camadas.frente` como raiz e `NEX.aoTempo(raiz, t => ...)` a cada quadro. O que atravessa cenas é um objeto: `OBJETOS['mesa'] = {criar(raiz) {...}, desenhar(o, s) {...}}`, desenhado por `s.tVideo`, o segundo do vídeo. Vale deitado e em pé: as medidas são frações do lado menor do quadro. Números em `tokens.json`.

**O `cenas.js` ensina a técnica e se apaga.** A cena é a da sua `CENA.md`.

## Sistema
- **Fundo:** papel de algodão com fibra e borda rasgada. Sem pontos, pauta ou grade. Cantos 15% mais escuros; a luz multiplica, nunca clareia por cima da tinta.
- **Frase:** Young Serif, até 10%, alinhada à esquerda, com leve falha de tinta. Uma frase por folha, de 3 a 10 palavras, que resume a fala e depois é completada.
- **Etiqueta:** Hanken Grotesk em caixa alta espaçada, só para o que o objeto não diz sozinho.
- **Objetos:** formas simples de papel colorido, com espessura, sombra curta para baixo e giro de até 1,5 grau. Sete cores no máximo, todas opacas.
- **Destaque:** tira de papel tijolo colada sobre a resposta. Uma por folha, e só na conclusão.

## Movimento
1. **Entra:** a folha sobe em 1,8 s. Em 0,35 s já passou da metade. A primeira palavra e o primeiro objeto chegam com ela andando.
2. **Trabalha:** cada palavra surge em 0,17 s, um fio antes da voz. Papel chega rápido e pousa devagar (0,5 s); um não espera o outro terminar.
3. **Transforma:** o objeto seguinte nasce do anterior.
4. **Revela:** a câmera recua uma vez, 1,15 s, para mostrar que aquilo era parte de algo maior.
5. **Descansa:** 0,5 s parado antes da virada; depois da resposta, 1,4 s ou mais.
6. **Sai:** corte seco. A folha não desce.

## Peças (`pecas.js`)

| Chamada | O que faz |
|---|---|
| `MESA.folha(raiz)` | a folha; `sobe(t, ini)` e `camera(escala, cx, cy)`; tudo mora em `mundo` |
| `MESA.frase(mundo, x, y, linhas)` | palavras com o segundo de cada uma; `'tira'` cola o destaque |
| `MESA.peca(mundo, w, h, cor, svg)` | um recorte de papel; `MESA.por(e, x, y, giro)` posiciona |
| `MESA.pr`, `mix`, `acaso`, `E` | progresso, mistura, acaso com semente e as curvas do estilo |

## Quando não usar
Confissão, opinião, dor: deixe a pessoa. Sistema invisível, causa e efeito técnico: use o Linha Acesa. Luxo, urgência ou notícia dura: o papel recortado infantiliza. Tela de aplicativo: mostre a tela.

## Armadilhas
- Folha vazia esperando a frase. Ponha palavra e objeto na subida.
- Uma folha por frase: volta a ser slide. A mesma folha aguenta de 5 a 25 s.
- Trocar o conjunto em vez de alterar o que está ali.
- Objeto genérico (lâmpada, engrenagem, alvo). Use a coisa de que a fala trata.
- Tudo com a mesma sombra e o mesmo tempo. Livro pesa mais que página.
- Conta errada: se a imagem mostra doze, conte doze e confira a premissa.

Texturas feitas em código para este repositório. Fontes Young Serif e Hanken Grotesk, SIL OFL 1.1 (licenças em `web/fonts/`).
