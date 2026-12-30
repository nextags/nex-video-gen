# Medidas de acabamento (consulta)

Pontos de partida para quando faltar um número. **Com referência, vale a medida dela.** Aqui não há regra de imagem: isso é da `../../nex-direcao/references/cena.md`.

## Leitura

- Tempo para ler um texto no celular: letras ÷ 15 + 1,5 s. Não coube, encurte.
- Corpo mínimo em 1080x1920: rótulo 44 px, frase 50 px, título 90 px. Contraste 4,5:1.
- Duas ou três letras com papel fixo. O texto que segue a fala entra quando a palavra é dita (±0,08 s).

## Área segura e legenda

| Quadro | Nada importante fora de | Legenda |
|---|---|---|
| 9:16 | x 100-980, y 220-1500 | 2-4 palavras, 60-96 px, y 1150-1450 |
| 1:1 | 80 px de cada lado | 48-64 px |
| 16:9 | x 96-1824, y 60-940 | 2 linhas de 42 letras, 44-56 px |

A legenda sai antes da próxima frase. Número por extenso na fala, em algarismo na tela.

## Movimento

- A curva vem do peso e da causa: o pesado demora a sair e a parar; o que é jogado sai rápido e desacelera. Movimento linear só em deriva de câmera e em máquina.
- Mais de 40 px por quadro (a 30 fps) pede borrão.
- Um clique de botão afunda perto de 5% em 0,08 s.
- Efeito preso ao assunto (íris, foco, seguidor) continua nele quando a câmera se mexe.
- Sombra, grão e vinheta entram quando o meio pede ou quando o assunto não se separa do fundo.

## Personagem e objeto

- Vivo é respirar, piscar e reagir. Quem ouve olha para quem fala; a boca segue a voz.
- Poses interpoladas com curva; a troca seca de um quadro só serve a um estalo cômico.
- Objeto na mão fica entre as palmas; na entrega, passa de uma mão para a outra. Roda gira distância ÷ raio.
- Confira a expressão no tamanho final: em sobrancelha, "preocupado" e "bravo" são uma inversão.
- Uma função desenha cada personagem, para ele ser idêntico em todo o filme.
- Silhueta que se lê com a foto reduzida a 25%. Em 3D, nada a menos de 2 m da lente: vira mancha.

## Som e cor

- Alinhe o começo do som ao impacto, um de cada vez, com variação se repetir. Música perto de 18 dB abaixo da voz, baixando na fala. Mix em -14 LUFS, pico até -1 dB.
- Iguale exposição e branco das tomadas antes do tratamento comum. Preserve tom de pele e cor de produto e logo.

## Entrega

MP4, `.srt` quando há fala (`nex srt <projeto>`), `materiais.md` com arquivo, origem, licença e onde entrou. O vídeo faz sentido sem som, e o som faz sentido sem o vídeo. `nex qa <projeto>` confere duração, quadros pretos, áudio e área segura.
