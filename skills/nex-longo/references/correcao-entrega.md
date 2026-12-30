# Correção e entrega

## "No minuto 3 está estranho" / "troca essa parte"

1. `nex longo produzir <projeto> --em 3:05 --nota "o pedido com as palavras dele"`: mostra cena, fala, imagem e ação.
2. Olhe os quadros desse trecho antes de opinar (`nex longo previa <projeto> --de 180 --ate 195`, que grava `longo/saida/trecho.mp4`). Se o pedido for vago, diga o que você vê de errado e a troca que fará, em uma linha.
3. Mude **só** essa cena (linhas do `direcao.json` ou o `.js` dela), `--mapa`, prévia do trecho. O motor refaz só ela e a emenda. Se o conserto for de cena, e não de detalhe, volte às perguntas do `cena.md`.
4. Se for gosto ("menos zoom", "não gosto desse amarelo"), pergunte: "vale só para este vídeo ou para o canal?". Canal: rode com `--vale canal` e grave em `canais/<nome>/regras.md` ou `estilo.json`. Mudar o estilo derruba a aprovação: mostre outra amostra (canal aprovado: outra prévia inteira).
5. `--resolver N` e render.

Trocar uma **fala** volta para a `nex-pessoa` ou para a voz (`nex voz <projeto> --opcao <id> --so p03`, só o trecho que mudou, com preço e código como na **nex-audio**, e `nex sincronizar`): os tempos mudam, então rode `--mapa` de novo.

## Entrega

`--entregar` cria `entrega/publicacao.md` na primeira vez. Preencha:

- **Título:** a promessa do vídeo, até 70 caracteres, sem prometer o que o vídeo não paga.
- **Descrição:** 2 ou 3 frases. Capítulos e créditos do material entram sozinhos.
- **3 miniaturas** diferentes de verdade (rosto e reação; antes e depois; objeto e número), com até 4 palavras que não repetem o título.

Rode de novo: saem `video.mp4`, `legenda.srt`, `capitulos.txt`, `descricao.txt`, `publicacao.md`, `cortes.json` e `cortes/*.mp4` (9:16 com o quadro inteiro e fundo desfocado). Marque na direção, com `"corte": "nome"`, os trechos de 20 a 60 s que se entendem sozinhos; para um curto bem acabado, refaça o trecho com `novo-video`.

Se o vídeo usou voz clonada, rosto ou cena realista gerada, avise de marcar "conteúdo alterado" no YouTube.

Entregue em poucas linhas: onde está, duração, o que foi assumido, o que falta o usuário conferir (ouvir o áudio uma vez) e o que valeria gravar no próximo.
