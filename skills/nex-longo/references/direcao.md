# Direção do vídeo longo

`cena.md` (na **nex-direcao**) diz como pensar uma cena. Aqui está o que muda quando o vídeo tem capítulos e dura minutos, e o formato que o motor lê. Escreva `longo/direcao.json` **antes** de qualquer cena; o programa só confere e monta.

## Como dirigir

1. **Leia a fala inteira** e o `CENA.md`. Marque a promessa, onde ela é cumprida, os capítulos e o momento mais forte.
2. **Divida em passagens, não em frases.** Uma passagem é uma ação que começa numa fala e acaba em outra: pode ter uma frase ou oito. Todas as linhas dela levam o mesmo `cena`. O palco é um só; as coisas entram, agem, mudam e deixam sobra.
3. **O que carrega o vídeo volta sempre mudado.** O mesmo objeto do `CENA.md` reaparece em cada capítulo com as marcas do que já aconteceu. Dê a ele o mesmo id em `objetos`.
4. **Desenhe a emenda:** o último instante de uma cena e o primeiro da próxima. O que passa vai em `fica`. Capítulo novo nasce de algo que já estava na tela.
5. **Prenda a ação à palavra.** Em `acao`, cada mudança com a palavra que a dispara. Entre uma e outra, o mundo continua vivo: algo cai, acende, espera.
6. **Releia só a coluna `imagem`, sem a fala.** Quem lê entende a história? Onde não, volte ao `CENA.md`.

## O que segura quem assiste por dez minutos

- **A coisa de verdade antes do símbolo.** O resultado ruim é um vídeo ruim tocando na tela, não uma interrogação. Falou em regra, contrato, pasta: abra e deixe ler.
- **Causa e efeito no mesmo quadro.** A pasta ao lado do resultado, e cada item que sai dela muda o resultado.
- **Número com o que ele mede.** O preço ao lado do que se paga; o limite no lugar onde ele aperta. Proporção só se desenha com o dado.
- **Cada capítulo sobe e entrega uma pergunta ao próximo.** O momento mais forte é um, na segunda metade, e nele muda o que nunca tinha mudado: o lugar, a escala, a luz, a música. Guarde esse recurso para ali. Marque em `energia`: 1 respiro, 2 explicação, 3 alta, 4 o momento mais forte.
- **Depois do cheio, o quase vazio.** Rosto limpo (tipo `so-pessoa`), silêncio, uma frase só. O silêncio pesa porque antes houve velocidade.

## Quando a biblioteca não tem a cena

Não encaixe a errada. Marque `"sob_medida": true`, dê um `tipo` com o nome do que acontece e escreva `longo/cenas/<id>.js`:

```js
CENAS['c05'] = (raiz, c) => {
  // c.dur, c.dados, c.estilo, c.camadas.frente ...; c.quando('palavra') = o segundo em que ela é dita nesta cena
  c.objeto('porta', { tipo: 'porta', chaves: [{ t: 0, x: 960, y: 540 }, { t: c.quando('abriu'), giro: 80, curva: 'mola' }] });
};
```

Vale sobretudo para o momento mais forte e para o que só existe neste assunto. Se ela pede lugar, luz e matéria de verdade, use `c.cena3d` e leia só `../../../motores/cena3d/LEIA.md`. O objeto que aparece em várias cenas fica em `longo/objetos/<nome>.js`. Referência completa: `../../../motores/longo/LEIA.md`.

Os tipos prontos, com o que cada um faz e os dados que pede, estão em `../../../formatos/longo/<biblioteca>/FORMATO.md` (`estudio-claro` para `motion`, `palco-pessoa` para `pessoa`). Leia antes de escrever a direção; `--validar` acusa nome que não existe.

## O arquivo

Uma lista, na ordem da fala:

```json
{"palavras": ["b04-001", "b04-002"], "fala": "o trecho como foi dito",
 "cena": "c05", "capitulo": "Quem abre a porta", "intencao": "virada",
 "imagem": "o que se vê", "acao": "'empurra': a porta treme; 'puxa': abre com um dedo",
 "tipo": "porta-abre", "tema": "explica", "energia": 3,
 "objetos": ["porta"], "fica": ["porta"], "pessoa": "recorte:direita",
 "material": ["m03"], "dados": {}, "corte": "a-porta", "sob_medida": true}
```

| Campo | O que é |
|---|---|
| `palavras`, `fala`, `intencao`, `imagem` | em toda linha; os ids vêm de `longo/fala/palavras.json` |
| `tipo`, `tema` | na primeira linha de cada cena; o tema é um dos que estão em `estilo.json` |
| `objetos` | o que está em cena. O primeiro é o principal: na biblioteca `motion` ele é o cartão que muda de forma |
| `fica`, `transicao` | o que atravessa para a próxima cena, e como (`{"tipo": "transforma", "quadros": 12}` se não disser). Objeto citado nas duas cenas vizinhas atravessa sozinho. `"fica": []` diz que o corte seco é a ideia |
| `capitulo` | na primeira linha do capítulo; vira o capítulo do YouTube |
| `material` | ids de `midia.json` |
| `corte` | marca as linhas que viram um vídeo curto |

Pausa: `"intencao": "pausa"`, `"palavras": []`. Ela precisa existir na voz: no roteiro, `pausa 3s` no bloco; na gravação, o tempo que ficou no corte.

`intencao`: abertura, promessa, preco, limite, comparacao, passo, lista, prova, objecao, virada, emocao, explicacao, capitulo, resumo, cta, proximo, pausa.

O `--mapa` mostra cada emenda em que nada continua, com a última imagem de uma cena e a primeira da outra. Leia uma por uma: ou uma vira a outra, ou o corte tem motivo.
