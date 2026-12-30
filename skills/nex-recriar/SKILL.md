---
name: nex-recriar
description: Recria o formato visual de um vídeo de referência quando ele não existe no catálogo do nex-video-gen. Mede a referência (planos, quadros, paleta, ritmo), escreve a ficha do estilo, constrói o formato em código num estúdio sob medida (HTML, CSS, GSAP e three.js), compara lado a lado com a referência até bater, e salva como formato reutilizável. Use na pergunta de formato do /novo-video quando o usuário anexar um vídeo e nenhum formato existente servir, e quando ele disser "recria esse vídeo", "quero exatamente esse estilo", "faz igual a esse", "cria um formato novo a partir desse vídeo" ou "nenhum desses formatos, quero como esse".
---

# nex-recriar

Recria o **jeito** da referência: primeiro a lógica (o que acontece, o que carrega, como uma imagem vira a outra), depois a aparência (cores, letras, traço, câmera, ritmo). O conteúdo é o do usuário. Copiar a aparência sem a lógica dá um vídeo parecido e parado.

Chamada na escolha do formato, pare no passo 2 e diga o que será construído; o passo 3 espera o roteiro aprovado e a voz.

```bash
nex() { python3 "<pasta base desta skill>/scripts/nex.py" "$@"; }   # repita esta linha em cada chamada do terminal
nex doutor       # os motores de animação precisam estar preparados; se não: nex preparar
nex formatos     # já existe um que sirva?
```

Precisa mesmo de formato novo? Texto e cartões simples: formato de texto com `nex estilo`. Estilo de um motor incluído: aquele motor. Formato salvo: `nex estudio <projeto> sobmedida --formato <nome>`. O resto é desta skill. Diga em uma linha qual caminho tomou.

## 1. Estudar

```bash
nex estudar <projeto> <vídeo>
nex decupar <projeto> <vídeo> --principal
```

O `estudar` gera em `referencia/estudo/`: `folha-N.jpg` (dois quadros por plano, com o segundo de cada um), `planos/` (os mesmos em tamanho grande), `estudo.json` (duração, planos, paleta) e a ficha `ESTUDO.md`, já com a parte medida. O `decupar` dá as tiras com o movimento.

Abra todas as folhas e tiras. Num vídeo sem corte seco o motor amostra a cada 3 s: as trocas reais você marca olhando.

## 2. A ficha (`ESTUDO.md`)

**Comece pela lógica**, como na **nex-edicao**, seção 2. É ela que vai para a `CENA.md`.

**Depois as medidas**, com número e nome. "Moderno e limpo" não se constrói; "cartão #0c0c0e, borda #26262a de 3 px, raio 30, título 50 px peso 700" se constrói.

- **Posição e tamanho:** meça nos quadros de 720 px de largura e multiplique por 1,5.
- **Cores:** a paleta dá as dominantes; as pequenas você lê no quadro grande. Fundo quase preto raramente é #000.
- **Letras:** o arquivo da fonte, se achado, ou a mais parecida (Poppins, Anton, Archivo Black, Lora, Comic Relief); peso, caixa, tamanho, espaçamento e a diferença que sobra.
- **O que é fixo e o que muda:** moldura, personagem e legenda de um lado; o que se transforma do outro.
- **Movimento:** o que causa, direção, distância, duração. Sem conseguir medir, marque como estimado.
- **Materiais:** cada logo, tela, foto, personagem, música e efeito, com a origem (`../nex-referencia/references/materiais.md`).

Mostre um resumo de 6 a 8 linhas e os materiais. Com o ok, siga a ordem normal: cena, roteiro, voz.

## 3. Construir

```bash
nex estudio <projeto> sobmedida        # estúdio em branco com voz e tempos
```

Leia `references/motor-sob-medida.md` antes. A ordem do trabalho:

1. **A passagem mais difícil, em rascunho**, com formas simples: se a transformação que faz a referência funcionar não sair, o resto não adianta.
2. **O filme inteiro em rascunho** (**nex-direcao**, seção 3).
3. **O acabamento:** cores, letras, texturas e materiais reais em `web/img/`, com a ficha virando variável e classe no `estilo.css`.
4. **Dados separados do desenho**, numa lista no topo do `cenas.js`: é o que torna o formato reutilizável.

O `cenas.js` de `formatos/sob-medida/dialogo-3d/` ou `nanquim/` serve para ver como um formato lê o roteiro.

## 4. Lado a lado

```bash
nex estudio-fotos <projeto> sobmedida 1.5,7,16
nex comparar <projeto> sobmedida --ref 11.6,60 --nosso 16,7     # os tempos não precisam ser iguais, os momentos sim
```

O par de imagens sai em `saida/lado-a-lado-NN.jpg`. Primeiro as tiras: a virada acontece do mesmo jeito? Depois, nas fotos: posição, cores, letras, peças. Anote cada diferença na seção 8 da ficha, no método da **nex-edicao**, seção 6. Movimento se julga no MP4 em velocidade normal.

Então a amostra (`nex amostra <projeto> sobmedida --de 0 --ate 6`), a aprovação, `nex estudio-render <projeto> sobmedida` e a revisão da **nex-direcao**. Continua diferente depois de três rodadas: a lógica foi entendida errado, volte à ficha. Envie o último lado a lado e diga o que ficou diferente; nunca "ficou idêntico".

## 5. Salvar

```bash
nex salvar-formato <projeto> <nome-curto> [--trocar]     # --trocar só se o usuário quiser substituir um existente
```

Antes, escreva em `estudio/sobmedida/`:

- **`FORMATO.md`:** a lógica do formato, estrutura, cores, movimento, os campos que mudam a cada vídeo e o que ficou diferente da referência. Avise que a cena de exemplo não é para copiar.
- **`ESPECIALISTA.md`:** a ficha do estilo, no molde de `../nex-edicao/references/especialistas.md`.

O comando guarda tudo em `~/.nex-video-gen/formatos/<nome>/`, que sobrevive às atualizações, e o formato passa a aparecer em `nex formatos`. No brief: `"formato": "sob-medida"` e `"formato_salvo": "<nome>"`. Exemplo que já vem pronto: `formatos/sob-medida/painel-escuro/`, na raiz do repositório.

## Diga antes de começar

- O movimento chega perto; idêntico quadro a quadro, não.
- Personagem 3D, ilustração e filmagem feitos em código podem sair mais simples que os da referência.
- É uma sessão de trabalho. O segundo vídeo no mesmo formato é rápido.

Comando falhou: `../novo-video/references/consertos.md`.
