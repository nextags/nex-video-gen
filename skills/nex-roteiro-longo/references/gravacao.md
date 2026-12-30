# A partir da gravação pronta

A pessoa já falou. Você decide o que fica e em que ordem, **sem mudar o que ela disse**. Você não transcreve nem corta: isso é da `nex-pessoa`.

```
nex-pessoa ─► fala/bruto.json ─► você decide ─► fala/decisao.json ─► nex-pessoa corta e monta
```

`<projeto>/longo/fala/bruto.json` é a lista das palavras, `[{id: "p00001", texto, de, ate, arquivo}]`, em segundos do original. Se ele ainda não existe, rode a `nex-pessoa` antes; não transcreva por fora. Nunca edite o arquivo.

## Passos

1. **Leia a gravação em frases, com os ids:**

```bash
python3 "<pasta base desta skill>/scripts/conferir.py" --listar <projeto>/longo/fala/bruto.json
```

2. **Inventário e cena.** Marque cada trecho: resultado, problema, passo, exemplo, objeção, história, pedido, rodeio, repetição, erro. Ache o que ela disse de mais forte: costuma estar no meio e servir de abertura. Procure também o instante em que o olhar, o gesto ou a pausa muda o sentido da fala, e escreva o `CENA.md` a partir dele.
3. **Entregas.** O que fica pronto ou se resolve ao longo da fala, e que "mas" ou "por isso" leva de um trecho ao outro? É isso que dá a ordem e a duração.
4. **Reordene** movendo trechos inteiros. Trecho movido não pode depender do que ficou para trás: um "isso" ou "como eu falei" sem antecedente volta para o lugar ou sai. O detalhe puxado para a abertura volta no fim com a mesma palavra; se a fala dela não faz isso, peça uma frase curta.
5. **Corte** saudação longa, aquecimento, "é... tipo... né", começo errado, repetição (fica a última dita inteira) e desvio que não serve a nenhuma entrega. Corte frase ou oração inteira quando der; corte dentro da frase só onde a emenda soa natural.
6. **Aponte o que valeria gravar**, no máximo 5 frases curtas, no jeito de falar dela: a abertura, a ponte entre trechos que mudaram de lugar, o pedido final. Para cada uma, o motivo. O vídeo tem de funcionar sem elas.
7. **Verdade.** Se ela disse algo que parece errado, ou prometeu o que a gravação não entrega, avise; não conserte escondido.
8. **Escreva o roteiro** no formato de `metodo.md`. No lugar da fala, cada bloco diz quais palavras usa; `Motivo:` explica a escolha em poucas palavras:

```
### B02 · entrega E1, abre L1
Aparece: a geladeira com a gaveta de baixo aberta
Motivo: o problema dela, movido para o começo
Palavras: p00120-p00141, p00150-p00158
```

9. **Confira e grave a decisão:**

```bash
python3 "<pasta base desta skill>/scripts/conferir.py" <projeto>/roteiro-longo.md --bruto <projeto>/longo/fala/bruto.json
```

Sem erro, ele grava `fala/decisao.json` (`[{de_palavra, ate_palavra, motivo}]`, na ordem final), que a `nex-pessoa` executa. A fala sai do próprio `bruto.json`, então não há como reescrever sem querer. Frases a gravar vão para `fala/gravar.md`, fora do roteiro. Se a pessoa gravar, a `nex-pessoa` junta ao `bruto.json` e você refaz a decisão com os ids novos.

## Duração

A que a gravação render depois do corte. Nunca encha para chegar a 8 minutos: diga o tempo que sobrou e o que valeria gravar a mais.

## Paradas

- **Canal já aprovado** (`canais/<nome>/` com estilo aprovado): nenhuma parada. Decida, grave a decisão e siga; a pessoa vê tudo na prévia comentada. Deixe o resumo do corte e as frases que valeria gravar para entrarem nela.
- **Primeiro vídeo do canal:** três paradas, como em `fluxo.md`. Aberturas (frases dela movidas para o começo; as que pedem frase nova vêm marcadas), mapa (quanto tinha e quanto ficou, o caminho, o que saiu e por quê, o que gravar) e o roteiro.
