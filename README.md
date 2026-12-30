# nex-video-gen

**[Resultados, instalação e tutoriais](https://help.nextags.com.br/skills/nex-video-gen/)** · [O fluxo, etapa por etapa](docs/fluxo.md) · [Referências de vídeo](docs/referencias.md) · [Créditos](CREDITOS.md) · [Como este repositório funciona](CONTRIBUTING.md)

![nex-video-gen: digite /novo-video e saia com o MP4](docs/img/capa.jpg)

Skills para o Claude e o Codex que fazem vídeo do pedido ao MP4 e carrossel do pedido às imagens prontas para postar. Você escreve uma frase, responde o que faltar, aprova o texto, vê uma amostra de poucos segundos e recebe o vídeo pronto, com voz, música e som.

```
/novo-video um vídeo de 30 segundos sobre por que o café esfria tão rápido
```

No Codex, o mesmo pedido começa com `$novo-video`.

## Feito com uma frase

**[Veja 13 formatos em clipes de 10 segundos](https://help.nextags.com.br/skills/nex-video-gen/#resultados)**

![Quatro vídeos curtos em movimento: pão francês, chaveiro, bicicleta e restaurante](docs/img/curtos.webp)

Os pedidos, da esquerda para a direita:

1. "Faz um reels de 20 segundos sobre por que o pão francês murcha no dia seguinte."
2. "Faz um anúncio de 15 segundos pra um chaveiro 24 horas. Quero em 3D, com cara de filme."
3. "Faz um vídeo de 15 segundos sobre a primeira vez que a gente anda de bicicleta sem rodinha."
4. "Pega essa música e faz um edit com essas 8 fotos do meu restaurante."

## O que dá para fazer

| Você diz | Sai |
|---|---|
| "faz um vídeo sobre..." | vídeo vertical curto, animado ou com texto, para Reels, TikTok e Shorts |
| "edita essa gravação", "tira o fundo" | a pessoa falando, com cortes, voz e cor corrigidas, numa sala neutra e desfocada (ou no lugar da gravação, se você pedir) |
| "um vídeo de 10 minutos para o YouTube" | vídeo longo 16:9 com legenda, capítulos, título, descrição e cortes |
| "no estilo desse canal" | cores, letras e ritmo guardados, para todo vídeo novo sair com a mesma cara |
| "mostra como faz, mas não gravei a tela" | a tela do aplicativo recriada, com cursor, digitação e zoom |
| "quero 50 aberturas para testar" | dezenas ou centenas de anúncios montados com poucas peças |
| "faz um edit com essa música" | os cortes e os impactos no tempo da faixa, com clipes ou só com fotos |
| "quero igual a esse vídeo" | o formato da referência recriado, com o seu conteúdo |
| "faz um carrossel sobre..." | capa, cartões e legenda prontos para postar, com a cara da sua marca |

### Vídeo longo para o YouTube

![Três quadros da abertura de um vídeo longo sobre consórcio](docs/img/video-longo.jpg)

*"Quero um vídeo de 6 minutos pro YouTube explicando como funciona o consórcio." Quadros da abertura: o contrato vira um bairro em miniatura, e o cofre no meio enche com as parcelas.*

### Edit com a sua música e as suas fotos

![Quatro quadros de um edit feito com fotos de um restaurante](docs/img/edit-musica.jpg)

*As fotos ganham profundidade e movimento, e os cortes caem no tempo da faixa.*

### Gravação de uma pessoa e telas de aplicativo

![A sala neutra que entra atrás de quem gravou e uma tela de aplicativo recriada](docs/img/sala-e-tela.jpg)

*À esquerda, a sala que entra atrás de quem gravou: neutra, desfocada, com luz quente e sombra azul-marinho. A voz sai com tratamento de estúdio. À direita, uma tela recriada, com cursor, digitação e zoom, para quando não há gravação.*

## Carrossel

```
/novo-carrossel faz um carrossel pra minha marcenaria sobre por que móvel planejado atrasa
```

![Cartões de carrosséis feitos pela skill, de marcas inventadas](docs/img/carrosseis.jpg)

*Em cima, o estilo tech. No meio, três temas da mesma marcenaria com o design system preso. Embaixo, ilustração. As marcas são inventadas.*

1. **A marca, uma vez.** Quem é você, para quem fala e o que precisa acontecer. Fica guardado: da segunda vez em diante, basta dizer o tema.
2. **O texto.** Cinco capas bem diferentes para escolher e, com a escolhida, duas versões completas, cartão por cartão. Você manda avançar, ajustar ou ver outras.
3. **O exemplo.** Na primeira vez, a mesma capa em três direções visuais. A que você escolher vira o design system da marca, preso para os próximos. Depois, a capa e um cartão do miolo já na versão real.

   ![A mesma capa em três direções visuais](docs/img/carrossel-direcoes.jpg)

4. **A versão final.** Os outros cartões, a conferência do texto escrito em cada imagem, a folha para olhar tudo junto e a legenda.

Do mesmo perfil saem carrosséis de formatos diferentes: história, passo a passo, documento comentado, comparação, número, conversa, só letra, tela de aplicativo no estilo tech. Há 18 formatos de texto e 18 direções visuais como ponto de partida, e a skill pode sair deles.

**As imagens saem pelo Codex/ChatGPT, na sua conta, sem chave e sem custo de API.** No Claude, o comando chama o Codex instalado no computador (o aplicativo do ChatGPT já traz um). Quem preferir API pode pedir, com o preço aprovado antes.

## Como o vídeo nasce

```
pedido e referência → ângulo → CENA → formato → roteiro escrito com a imagem → voz
→ rascunho em movimento → amostra aprovada → produção → revisão
```

O passo que mais conta é a **cena**: antes de escolher formato ou escrever o texto, o Claude decide o que acontece na tela, onde, e como uma imagem vira a outra. É o que separa um filme de uma sequência de slides. Os princípios estão em uma página: [`cena.md`](skills/nex-direcao/references/cena.md).

Você decide em três momentos: **o texto**, antes de qualquer voz; **o gasto**, se houver, com o valor na tela; e **a amostra** de 5 a 7 segundos, já com o acabamento final, antes do vídeo inteiro. O resto o Claude resolve e conta em uma linha.

O que cada etapa produz e o que refazer quando algo muda: [docs/fluxo.md](docs/fluxo.md).

## Instalação

Precisa de **Python 3.9 ou mais novo**, **Pillow** e **ffmpeg**. Para animação e vídeo longo, também **Node 18 ou mais novo**.

### Uma pasta só para os vídeos (o melhor jeito)

Serve para o Claude e para o Codex, no aplicativo ou no terminal. A marca, os arquivos e os vídeos ficam no mesmo lugar, e você não explica tudo de novo a cada pedido.

1. Crie uma pasta, como `Meus vídeos`, e abra nela o Claude (aba **Code**, modo **Local**) ou o ChatGPT (em **Codex**).
2. Cole este pedido. Confira e aprove as instalações que ele pedir:

   ```text
   Instala o nex-video-gen nesta pasta. Roda git clone --depth 1 https://github.com/nextags/nex-video-gen.git .nex-video-gen e depois python3 .nex-video-gen/motor/nex.py pasta (no Windows, py no lugar de python3). Siga o que o comando disser até o computador ficar pronto e me avisa para abrir uma conversa nova aqui.
   ```

3. Abra uma conversa nova na mesma pasta e conte como é a sua marca. É uma vez só:

   ```text
   Cria o arquivo da minha marca na pasta marcas, para usar nos próximos vídeos. Nome: [nome]. Site: [link]. Cores: [cores]. Letra: [letra ou estilo]. Nunca usar: [o que evitar].
   ```

4. Ponha fotos, logos, músicas e gravações em `material` e peça o vídeo.

```
Meus vídeos/
├── marcas/           cores, letras e jeito de falar de cada marca
├── material/         fotos, logos, músicas e gravações
├── nex-videos/       um vídeo por pasta, com o texto, a voz e o MP4
├── AGENTS.md         o que o Claude e o Codex leem antes de começar
└── .nex-video-gen/   a skill (não mexa: a atualização troca tudo aqui)
```

Para atualizar, peça "atualiza o nex-video-gen desta pasta", ou rode `python3 .nex-video-gen/motor/nex.py pasta --atualizar`. Quem já instalou pelo plugin não precisa baixar de novo: abra a pasta e peça "prepara esta pasta para os meus vídeos". Para usar a pasta no Claude e no Codex, instale o plugin nos dois.

O Codex costuma trabalhar com travas. Ele pede o seu sim para baixar arquivos e para abrir o navegador que desenha as animações. Confira o comando e o motivo antes de aceitar: os da skill passam pelo `nex.py`.

### Como plugin, para todas as pastas

**No aplicativo do Claude:**

1. No aplicativo para computador, abra **Personalizar → Plugins → Adicionar → Adicionar marketplace → Adicionar de um repositório** e informe `nextags/nex-video-gen`.
2. Abra o **nex-video-gen** que apareceu na lista e clique em **Adicionar**.
3. Vá para a aba **Code**, escolha **Local** e a pasta onde os vídeos vão ficar. O vídeo é montado no seu computador, por isso a versão web não serve.
4. Digite `/` e procure `novo-video`. Se não aparecer, clique no **+** ao lado da mensagem e abra **Plugins**; em último caso, instale pelo terminal, como abaixo.

Para atualizar, clique em **Atualizar** no marketplace, na mesma tela. Quem instalou enviando um arquivo `.plugin` ou ZIP precisa remover essa cópia uma vez e instalar pelo marketplace.

**No Codex, pelo terminal:**

```bash
codex plugin marketplace add nextags/nex-video-gen
codex plugin add nex-video-gen@nex-video-gen
```

Atualizar: `codex plugin marketplace upgrade nex-video-gen`.

**No Claude Code:**

```bash
git clone https://github.com/nextags/nex-video-gen.git ~/nex-video-gen
cd ~/nex-video-gen && ./install.sh
```

Também funciona como plugin: `/plugin marketplace add nextags/nex-video-gen`, `/plugin install nex-video-gen@nex-video-gen` e `/reload-plugins`. Atualizar: `/plugin marketplace update nex-video-gen`, ou `git pull && ./install.sh` no clone.

### Primeira vez

O `doutor` diz o que falta e como instalar; o `preparar` baixa as peças de animação:

```bash
python3 motor/nex.py doutor
python3 motor/nex.py preparar      # em máquina sem placa de vídeo: --gl swiftshader
```

Na pasta de vídeos, o caminho é `.nex-video-gen/motor/nex.py`. No Windows, use `py` no lugar de `python3`. Com o plugin, peça ao assistente: "confere se o meu computador está pronto para o nex-video-gen".

O que o `preparar` baixa e os formatos que você salva ficam em `~/.nex-video-gen`, fora da pasta das skills: uma atualização não apaga nada.

**Só se for usar:**

| Para | Instale |
|---|---|
| acertar o tempo de cada palavra de uma gravação e conferir se a voz disse o que está no texto | `python3 -m pip install faster-whisper` |
| editar no tempo da música | `python3 -m pip install numpy scipy librosa soundfile` |
| preparar a gravação de uma pessoa | `python3 -m pip install numpy faster-whisper opencv-python-headless`; para recortar o fundo no Mac, também `xcode-select --install`; em outro sistema, `python3 -m pip install onnxruntime` |
| voz com qualidade de estúdio (ruído, eco, volume, timbre) | `python3 -m pip install numpy faster-whisper`; no Mac, também `xcode-select --install`, que libera a IA de voz do sistema |
| voz grátis no próprio computador | [docs/voz-local.md](docs/voz-local.md) |

**Chaves (opcional).** Sem nenhuma, tudo funciona: a skill entrega o texto com entonação para você colar no site de voz, ou você grava no celular. Para a voz sair sozinha, crie um arquivo `.env` na pasta do vídeo, ou `~/.nex-video-gen.env`:

```
ELEVENLABS_API_KEY=...
ELEVEN_VOICE_ID=...
```

Para gerar imagem e vídeo por IA, a chave do provedor (OpenRouter, fal, Higgsfield ou Google) fica só na sessão do terminal. Sem ela, a skill escreve um guia com os prompts para você gerar onde preferir.

## Teste sem gastar nada

```bash
mkdir -p nex-videos && cp -r .nex-video-gen/exemplos/carrinho nex-videos/exemplo-carrinho
python3 .nex-video-gen/motor/nex.py sincronizar nex-videos/exemplo-carrinho --estimar
python3 .nex-video-gen/motor/nex.py render nex-videos/exemplo-carrinho --rascunho
```

Isso é numa pasta de vídeos que baixou a skill. Dentro de um clone do repositório, tire o `.nex-video-gen/` dos caminhos. Com o plugin, peça ao assistente: "roda o exemplo do carrinho em rascunho, sem voz".

![O exemplo, cena por cena](docs/exemplo-folha.jpg)

## Os formatos

| Família | Formatos | Como é feito |
|---|---|---|
| **Texto animado** | `impacto`, `limpo`, `editorial`, `neon`, `caderno`, `pop` | sai sozinho do roteiro; não precisa de navegador |
| **Animação pronta pelo roteiro** | `dialogo-3d`, `nanquim` | os campos do roteiro montam o filme inteiro |
| **Estúdio de animação** | `palito`, `cartoon-3d`, `desenho-2d`, `desenho-3d` | o Claude escreve o filme em código, passagem por passagem |
| **Clipes rápidos** | `low-poly`, `minecraft`, `kurzgesagt`, `dan-koe`, `minimalistic-graphics`, `graph`, `map-route`, `breakdown` | um clipe pequeno que entra no vídeo como cena |
| **Sob medida** | do zero ou a partir de uma referência; já vêm `mesa-de-papel`, `linha-acesa`, `painel-escuro`, `palavra-atras` e `edicao-ao-vivo` | uma folha em branco (HTML, GSAP, three.js) com peças prontas, em 9:16, 16:9 ou 1:1; o que ficar bom vira formato seu |
| **Cena 3D** | `cena3d`, no curto e no longo | lugar, luz, lente e física de verdade, com texturas livres; o render final é mais lento |
| **Vídeo longo, 16:9** | `pessoa` (com quem gravou) e `motion` (sem ninguém em cena) | cenas em código, com cache: mudar uma não refaz as outras |
| **Motores extras** | `opuscar`, `anidoodle`, `huashu`, `brag`, `vox`, `manim` | bibliotecas de terceiros, baixadas do repositório oficial quando você pede |

![Os estilos Mesa de Papel e Linha Acesa](docs/img/estilos.jpg)

*`mesa-de-papel` (papel recortado) e `linha-acesa` (giz no escuro): peças prontas, em pé, deitado ou quadrado.*

![Clipes rápidos e estúdios de animação](formatos/galeria-animacao.jpg)

*Estúdio de animação e clipes rápidos.*

![Formato dialogo-3d: a pessoa pergunta, a IA responde](formatos/sob-medida/dialogo-3d/amostra.jpg)

*`dialogo-3d`: conversa em 3D entre a pessoa e a IA. Sai inteiro do roteiro.*

![Formato nanquim: história em tinta](formatos/sob-medida/nanquim/amostra.jpg)

*`nanquim`: história narrada em papel e tinta. Sai inteiro do roteiro.*

![Os seis formatos de texto animado](formatos/galeria.jpg)

*Texto animado: seis estilos.*

## As skills

| Skill | O que faz |
|---|---|
| `/novo-video` | **A porta de entrada.** Entende o pedido, escolhe o caminho e conduz as etapas. |
| `nex-briefing` | Pergunta só o que o pedido não disse, com exemplos prontos. |
| `nex-referencia` | Desmonta um vídeo de referência e pergunta o que aproveitar. |
| `nex-angulo` | Encontra o jeito de contar que faz alguém parar para ver. |
| `nex-direcao` | Decide a cena, o mapa, o rascunho, a amostra e a revisão. |
| `nex-hook` | Escreve os dois primeiros segundos. |
| `nex-roteiro` | O texto do vídeo curto, escrito junto com a imagem. |
| `nex-audio` | A voz: custo antes, geração ou gravação, tempo de cada palavra, conferência do que foi dito e tratamento de estúdio. |
| `nex-video` | Produz o vídeo no formato escolhido. |
| `nex-edicao` | Vídeo gravado, referência medida plano a plano, materiais e sons reais. |
| `nex-recriar` | Constrói um formato novo a partir de um vídeo de referência. |
| `nex-gerar` | Imagem e vídeo por IA, com o preço aprovado item por item, ou com um guia para gerar sem chave. |
| `nex-campanha` | Muitos anúncios com poucas peças, e a leitura do resultado. |
| `nex-musica` | Edita no tempo da música: ouve a faixa, corta e monta. |
| `nex-longo` | Vídeo longo para YouTube, da gravação ou da ideia até a entrega. |
| `nex-roteiro-longo` | O texto do vídeo longo. |
| `nex-canal` | Guarda a cara de um canal para os próximos vídeos. |
| `nex-pessoa` | Corta, limpa a voz, corrige a cor e recorta quem gravou. |
| `nex-telas` | Recria telas de aplicativo e anima o passo a passo. |
| `nex-finalizar` | Entrega, ajusta ou cria variações refazendo só o que mudou. |
| `/novo-carrossel` | **A porta do carrossel.** Guarda marca, persona e objetivo, e conduz do tema às imagens. |
| `nex-carrossel-texto` | Cinco capas, duas versões cartão a cartão e a legenda. |
| `nex-carrossel-arte` | O design system da marca, o exemplo, as imagens e a revisão. |

## A pasta de um vídeo

```
nex-videos/2026-12-07-meu-video/
├── brief.json        o pedido e as escolhas
├── CENA.md           o que acontece na tela, em uma página
├── roteiro.json      a fala e a imagem de cada bloco
├── EDICAO.md         o mapa: o que muda, por quê, e como vira a próxima imagem
├── audio/            a voz, por parte
├── midia/            imagens, vídeos e sons usados
├── materiais.md      de onde veio cada arquivo e a licença
├── referencia/       a análise da referência
├── longo/            só em vídeo longo
└── saida/            video.mp4, amostras e conferências
```

## O que protege você

- Dá para parar e voltar em qualquer etapa: o andamento sai dos arquivos, não da memória da conversa.
- Mudou o texto depois de aprovado? A aprovação cai, e só a parte da voz que mudou é refeita.
- O que já foi pago não é cobrado de novo sozinho; outra tentativa pede outro sim.
- Um arquivo que você pôs ou editou não é trocado sem você pedir.
- Efeito sonoro é sempre gravação de verdade, com origem e licença anotadas.
- Toda mensagem de erro diz o que fazer em seguida.

## Limites

- Animação de estúdio, sob medida e vídeo longo são uma sessão de trabalho, não um botão. Quanto mais novo o cenário, mais demora.
- Animação 3D sem placa de vídeo funciona, mas é lenta.
- O Claude confere imagem e mede volume, mas **não ouve**: assista uma vez com som antes de publicar.
- Sem `faster-whisper`, o tempo das palavras de um áudio gravado é estimado e a conferência da fala não acontece.
- O fundo novo atrás da pessoa é uma sala simples e desfocada. Um fundo bom na gravação continua sendo melhor.
- Os preços de voz em `motor/precos.json` são de tabela, com a data em que foram conferidos.

## Créditos e licença

MIT. Os motores e métodos de outros autores estão em [CREDITOS.md](CREDITOS.md), com as licenças.
