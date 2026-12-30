# Formato sob medida: palavra-atras

**Do modelo, aproveite a técnica, não a sequência:** cada efeito (fita, preto e branco, clarão, raios) só fica se algo na sua cena o causa. As palavras e as viradas são as da sua `CENA.md`.

**Quando usar:** gancho de 4 a 6 s, pessoa falando do peito para cima. Não serve se ela anda, sai do quadro ou ocupa a largura toda.

**Falta** `amostra.jpg`, com material livre. Mapa preenchido, com pessoa gravada: `skills/nex-edicao/references/mapa-exemplo.md`.

## Direção de arte
O modelo passa por quatro estados, que você pode reduzir ou trocar: (1) imagem natural com palavra gigante metálica atrás; (2) fundo escurecido, pessoa acesa, ícones em profundidade e linha de luz; (3) fundo claro, pessoa em preto e branco, fita azul solta que entra e sai do quadro, frase em serifa itálica; (4) azul profundo, palavra com volume, contorno brilhante e notificação.

## Ritmo
Cada virada cai numa palavra (`gatilhos` em `dados.js`), com impacto de câmera. No fecho, um elemento vivo; o resto segura.

## Tipografia
Anton (palavras gigantes), Lora itálica (frases e virada), Poppins 700 (fechamento e notificação).

## Som
Os momentos das cenas viram `eventos.json`. Efeito real só com `--sfx` (regra do som na nex-direcao).

## Como trocar o conteúdo
1. Antes: `roteiro.json` com a fala do vídeo, `nex.py audio <projeto> video.mp4` e `sincronizar`; depois `nex.py estudio <projeto> sobmedida --formato palavra-atras`
2. `nex.py recorte <projeto> video.mp4 apresentador` (com `--manter` se houver microfone ou mesa na frente)
3. Em `web/dados.js`: palavras, gatilhos, ícones (`logo: 'img/arquivo.svg'`), as duas mensagens da notificação e `descer`.
4. Ajuste `descer` olhando as fotos: a cabeça deve cobrir só a parte de baixo das letras.

As posições dos ícones e o caminho da fita foram medidos para a pessoa no centro; confira se nada cai no rosto.

## Erros comuns
- Sem `--manter`, o microfone vira um buraco quando o fundo é trocado.
- Palavra gigante com mais de 8 letras fica baixa e some atrás da cabeça.
- Frase longa nas linhas pequenas estoura a largura (elas não se ajustam sozinhas).
- `salvar-formato` copia `web/img/`: tire os logos antes de publicar.
