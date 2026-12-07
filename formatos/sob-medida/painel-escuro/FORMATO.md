# Formato sob medida: painel-escuro

Recriado a partir de um vídeo de referência (explicador de 113 s, 720x1280, cenas de ~3 s sem corte seco). Serve de exemplo de como um formato recriado fica guardado.

## Estrutura da tela (1080x1920)
- **Cabeçalho fixo** (y 122-240): marca em duas linhas, 31 px, caixa alta, a segunda linha na cor de destaque; à direita, cronômetro regressivo em fonte monoespaçada, 54 px; embaixo, barra de 8 fases (33 px de altura, 10 px de vão), a fase concluída fica na cor de destaque.
- **Legenda no alto** (centro em y 357): 60 px, peso 700, duas palavras por vez; palavra ainda não dita a 45% de opacidade.
- **Grade de cartões** (a partir de y 512): duas colunas, vão de 33 px, cartões de 338 px de altura, raio 30, fundo #0c0c0e, borda #26262a de 3 px; ícone de 68 px, título 50 px caixa alta, subtítulo 27 px cinza, selo verde de 42 px no canto.
- **Apresentador** (y 1420 para baixo): personagem próprio e simples, com balanço lento. O boneco 3D da referência não foi copiado.

## Cores
Fundo #050505 · texto #f4f4f4 · apagado #7c7c80 · destaque #f2a13a · confirmação #2fd15a.

## Movimento
Cartão entra subindo 60 px com fade em 0,4 s (power3.out), na palavra que o cita; o selo estoura 0,45 s depois (back.out). Fase atual acende no fim da cena. Sem corte seco entre cenas.

## Como reaproveitar
Em `web/cenas.js`, troque `MARCA`, os ícones e `CENAS_DADOS` (início, fim, fase e cartões de cada cena; a palavra que dispara cada cartão). O estilo todo está em `web/estilo.css`.

## Notas da última comparação lado a lado
Estrutura 9 · cores 9 · letras 8 (a referência usa uma grotesca mais larga) · componentes 8 (ícones simplificados) · movimento não comparado quadro a quadro · apresentador: substituído de propósito.
