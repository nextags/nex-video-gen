# Barra de qualidade da animação

Vale para todo vídeo de animação do nex-video-gen (formatos prontos, sob medida e estúdio). Confira na folha de fotos e numa tira de ação **antes** do render. Cada item tem um jeito de medir; "ficou bonito" não é medida.

## 1. Personagens

- Nunca parados: respiração, piscada a cada 2 a 4 s, e um gesto por fala. Uma personagem imóvel por mais de 1 s parece erro de render.
- O rosto muda quando a informação muda. Liste as emoções do roteiro: se há menos de 3 diferentes num vídeo de 30 s, falta atuação.
- Boca e olhar acompanham a voz: a boca abre na palavra, quem ouve olha para quem fala.
- Silhueta legível a 25% do tamanho: cabeça, tronco e braços se distinguem do fundo. Teste reduzindo a foto.
- Desenho próprio, sempre. Mascote de marca, avatar de criador e rosto de pessoa real não entram, nem "parecido".

## 2. Ritmo e cadência

- Um plano a cada 2,5 a 5 s; mediana perto de 3,5 s. Meça com `nex.py estudar` no vídeo pronto, como se fosse referência.
- O corte cai numa palavra, nunca no silêncio.
- Alterne curto e longo: dois planos rápidos, um que respira. Tudo no mesmo tamanho vira metrônomo.
- O hook tem movimento no primeiro quadro; o primeiro corte vem antes de 3 s.
- Depois de uma revelação (número, virada), segure 0,4 s antes da próxima fala.

## 3. Câmera e motion

- Todo plano tem movimento contínuo (empurrão lento de 4 a 6%, deriva lateral ou paralaxe). Plano travado só de propósito.
- Entradas com curva que desacelera (power3.out, back.out); saídas rápidas com curva que acelera. Nada em linear, exceto deriva de câmera.
- Entrada de elemento: 0,2 a 0,45 s. Mais que 0,6 s atrasa a leitura.
- Um movimento principal por vez. Se a câmera se move forte, os elementos esperam.
- Elementos em série entram escalonados (0,08 a 0,15 s entre eles), cada um na palavra que o cita.

## 4. Transições

- Varie: pelo menos 3 tipos diferentes num vídeo (corte seco, chicote com desfoque, soco de zoom, máscara de tinta ou de cor).
- A transição dura de 0,1 a 0,35 s e carrega o movimento do plano anterior (sai para a esquerda, entra da direita).
- Corte seco é o padrão dentro de um assunto; transição marcada só quando o assunto muda.

## 5. B-roll e informação

- Toda fala que lista, compara ou dá número ganha imagem própria (painel, objetos, gráfico, cartão). Rosto falando número é desperdício.
- No máximo 4 itens por painel, 5 palavras por item, e cada item entra na palavra que o diz.
- Um b-roll a cada 2 ou 3 planos de personagem.

## 6. Lettering e legenda

- Duas ou três vozes tipográficas com papéis fixos (título pesado, frase serifada, rótulo espaçado). Mais que isso é bagunça.
- Uma cor de destaque, em uma ou duas palavras por plano.
- Corpo mínimo: 44 px para rótulo, 50 px para frase, 90 px para título (em 1080x1920).
- Tudo que se lê fica dentro da área segura (x 140 a 940, y 250 a 1500) e nunca sobre o rosto.
- A palavra aparece no instante em que é dita (tolerância de 0,08 s). Confira com uma tira de ação: `estudio-fotos <projeto> <motor> 3.0-4.0`.

## 7. Efeitos visuais

- Textura por cima de tudo (grão, vinheta, brilho de neon, traço tremido): é o que tira a cara de "feito em código".
- Profundidade: pelo menos 3 camadas (fundo desfocado ou esmaecido, meio, frente).
- Ênfase com efeito, com economia: clarão ou tremor de câmera em no máximo 2 momentos do vídeo.
- Paleta fechada: fundo, tinta e uma ou duas cores de destaque. Cor nova no meio do vídeo precisa de motivo.

## 8. Som

- Todo corte marcado, toda entrada de elemento e toda revelação têm um som. Os formatos prontos declaram isso sozinhos (`window.SONS`); confira o `sons.json` gerado: menos de 1 efeito a cada 2 s é pouco.
- Efeito abaixo da voz (o mix já entrega a −14 LUFS com a voz na frente). Se um efeito cobre uma palavra, baixe o ganho no `sons.json`.
- Varie o som do mesmo gesto (o mesmo "pop" 12 vezes cansa): alterne pop, clique e bolha.
- Trilha, se houver, entra baixa e sobe só no CTA.

## 9. Edição final

- Assista ao vídeo inteiro sem som e depois só o som. Cada um tem de fazer sentido sozinho.
- `nex.py qa <projeto>`: duração, quadros pretos, áudio, área segura.
- O último plano segura a chamada por pelo menos 1,5 s depois da última palavra.

## Como consertar, na ordem

1. No roteiro: dividir fala longa, acrescentar `emocao`, `painel`, `selos`, `destaque`, trocar `tipo` ou `camera`.
2. Nos dados do formato: cores, nomes, capítulos, pose e posição da personagem.
3. No código do estúdio (`estudio/sobmedida/web/cenas.js` e `estilo.css`): só quando 1 e 2 não resolvem. Se a melhoria serve para todo vídeo, salve de volta com `nex.py salvar-formato`.
