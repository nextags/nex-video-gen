# nex-video-gen

**[Página de instruções](https://nextags.github.io/nex-video-gen/)** · [Referências de vídeo](docs/referencias.md) · [Créditos](CREDITOS.md) · [Como este repositório funciona](CONTRIBUTING.md)

Skills para o Claude que geram um vídeo vertical completo (Reels, TikTok, Shorts, anúncio), do briefing ao MP4. Você digita `/novo-video`, responde uma pergunta por vez, aprova o roteiro, escolhe como gerar a voz vendo o custo, e recebe o vídeo. Depois, cria variações de hook, body, CTA ou formato pagando só pela parte que mudou.

![Clipes rápidos e estúdios de animação](formatos/galeria-animacao.jpg)

*Estúdio de animação e clipes rápidos em three.js, canvas e Remotion.*

![Formato dialogo-3d: a pessoa pergunta, a IA responde](formatos/sob-medida/dialogo-3d/amostra.jpg)

*`dialogo-3d`: conversa em 3D entre a pessoa e a IA, com emoção no rosto, painéis, selos e som. Sai inteiro do roteiro.*

![Formato nanquim: história em tinta](formatos/sob-medida/nanquim/amostra.jpg)

*`nanquim`: história narrada em papel e tinta, com personagem, objetos e letras que entram na palavra dita. Sai inteiro do roteiro.*

![Um formato recriado sob medida a partir de um vídeo de referência](docs/img/sob-medida-amostra.jpg)

*Formato sob medida, recriado a partir de um vídeo de referência.*

![Os seis formatos de texto animado](formatos/galeria.jpg)

*Texto animado: seis estilos de tipografia e gráficos.*

## O fluxo

```
 /novo-video
     │
 0. CHECAGEM ──── o ambiente está pronto? há vídeo parado para retomar?
     │
 1. MODO ──────── ① do zero            ② com referência ─► o que usar dela?
     │                                    ☐ produto ☐ nicho ☐ persona ☐ ângulo
     │                                    ☐ formato ☐ hook  ☐ body    ☐ CTA
 2. BRIEFING ──── produto → nicho → persona → ângulo → formato → hook → body → CTA
     │            (uma pergunta por vez, sempre com 2-3 exemplos prontos)
 3. ROTEIRO ───── HOOK │ BODY │ CTA separados ─► revisão em 4 passes ─► você aprova
     │
 4. ÁUDIO ─────── tabela de opções com custo ─► API  │  colar na ElevenLabs  │  gravar
     │            voz gerada por parte ─► sincronia palavra por palavra
 5. VÍDEO ─────── estúdio de animação │ clipes 3D rápidos │ texto animado
     │            fotos de conferência ─► render 1080x1920 ─► QA
     │
 6. FINALIZAÇÃO ─ ① finalizar   ② ajustar   ③ variações (hook · body · CTA · formato · nicho · persona)
```

```mermaid
flowchart TD
    A["/novo-video"] --> B{O que deseja fazer?}
    B -->|Criar do zero| D[Briefing]
    B -->|Com referência| C[Analisa a referência] --> C2[/Multi-seleção: produto, nicho, persona, ângulo, formato, hook, body, CTA/] --> D
    D -->|8 perguntas, uma por vez, com exemplos| E[Roteiro: hook, body, CTA]
    E --> F{Aprovado?}
    F -->|mexer| E
    F -->|sim| G[Áudio: opções com custo]
    G -->|API| H[Voz por parte + tempos exatos]
    G -->|Colar na ElevenLabs / gravar| I[Importa o áudio + sincroniza]
    H --> J[Fotos de conferência]
    I --> J
    J --> K[Render + QA]
    K --> L{E agora?}
    L -->|Finalizar| M[Concluído: libera novo vídeo]
    L -->|Ajustar| N[Refaz só o necessário] --> J
    L -->|Variações| O[Cópia do projeto no eixo escolhido] --> E
```

## As skills

| Skill | O que faz |
|---|---|
| `/novo-video` | **A porta de entrada.** Conduz as etapas, guarda os portões e retoma de onde parou. |
| `nex-briefing` | As oito perguntas, uma por vez, cada uma com 2-3 exemplos escritos para o seu caso. |
| `nex-referencia` | Desmonta um vídeo de referência em oito peças e pergunta quais aproveitar. |
| `nex-angulo` | Gera ângulos pelo caminho direto e pelo translocado, dá nota e entrega os três melhores. |
| `nex-hook` | Escreve e audita os dois primeiros segundos: fala e texto de tela. Inclui um banco de 12 padrões. |
| `nex-recriar` | Quando o formato pedido não existe: estuda o vídeo anexado, constrói o formato sob medida em código, compara lado a lado com a referência até bater e salva como formato novo. |
| `nex-roteiro` | Roteiro em blocos: fala + tela (texto) ou fala + plano (animação); fórmulas de explicador e de história, copy de resposta direta, revisão em quatro passes, validação e aprovação. |
| `nex-audio` | Custo de cada opção de voz, geração por API ou roteiro com entonação para colar na ElevenLabs, sincronia. |
| `nex-direcao` | Dirige a animação antes de produzir: tratamento, lista de planos com câmera, mapa de deixas, tabela de som, um quadro de prova e a revisão final. |
| `nex-video` | Estúdio de animação (three.js, canvas, Remotion), clipes 3D rápidos ou texto animado; fotos de conferência, render, QA. |
| `nex-finalizar` | Finalizar, ajustar ou criar variações refazendo só o que cada mudança exige. |

## Os motores

Seis famílias de formato, todas alimentadas pelo mesmo roteiro, pela mesma voz e pelos mesmos tempos por palavra:

| Família | Formatos | Como é feito | Onde está |
|---|---|---|---|
| **Animação pronta pelo roteiro** | `dialogo-3d` (conversa em 3D low-poly neon entre a pessoa e a IA, three.js) e `nanquim` (história em tinta com letras animadas, SVG + GSAP) | o filme sai dos campos do roteiro (`quem`, `emocao`, `painel`, `selos`; `tipo`, `personagem`, `itens`), sem programar cena; personagens, câmera, transições, lettering e efeitos sonoros já vêm dirigidos | `formatos/sob-medida/dialogo-3d`, `formatos/sob-medida/nanquim`, modelos em `exemplos/` |
| **Estúdio de animação** | `palito` (cartum 2D em canvas), `cartoon-3d` (three.js), `desenho-2d` e `desenho-3d` (three.js dentro do Remotion) | o Claude escreve o filme plano a plano em código, a partir do campo `plano` de cada bloco do roteiro, confere por fotos e renderiza | `motores/animacao/estilos/stick-figure`, `…/zach-d-films`, `motores/desenho` |
| **Clipes rápidos** | `low-poly`, `minecraft`, `kurzgesagt`, `dan-koe`, `minimalistic-graphics`, `graph`, `map-route`, `breakdown` | um JSON pequeno por clipe; o clipe entra no vídeo como cena `clipe`, em tela cheia, no tempo da fala | `motores/animacao/estilos/*` (HyperFrames, GSAP, three.js) |
| **Sob medida** | `sob-medida` (exemplo salvo: `painel-escuro`) | um estúdio em branco (HTML, CSS, GSAP, three.js) onde o Claude recria o formato de um vídeo de referência e o guarda para reutilizar | `motores/sob-medida`, `formatos/sob-medida/` |
| **Motores extras** | `opuscar` (99 estilos), `anidoodle` (32), `huashu` (36), `brag`, `vox`, `manim` | bibliotecas de terceiros baixadas sob demanda do repositório oficial; recebem roteiro, voz e tempos do projeto | `nex.py motor listar` / `motor instalar <id>` |
| **Texto animado** | `impacto`, `limpo`, `editorial`, `neon`, `caderno`, `pop` | onze tipos de cena montados sozinhos (título, frase, lista, número, comparação, gráfico, depoimento, imagem, chat, CTA, clipe) | `motor/nexmotor` (Pillow + ffmpeg, sem navegador) |

Os motores de animação são os das skills de origem, incluídos inteiros com as licenças e os guias originais (`GUIA.md` em cada pasta); veja [CREDITOS.md](CREDITOS.md). O que o nex-video-gen acrescenta é a ponte: a voz em português e o tempo de cada palavra do projeto entram em cada motor no formato que ele lê, e o resultado volta para `saida/video.mp4` com o mesmo QA.

`motor/nex.py` é o comando único que as skills usam:

```
python3 motor/nex.py doutor                         confere o ambiente e os motores
python3 motor/nex.py preparar                       uma vez: three.js, Playwright, GSAP e navegador
python3 motor/nex.py novo "nome"                    cria o projeto em ./nex-videos
python3 motor/nex.py status <projeto>               etapa atual e próximo passo
python3 motor/nex.py validar <projeto>              confere o roteiro e escreve o roteiro.md
python3 motor/nex.py custo <projeto>                custo da voz em cada opção
python3 motor/nex.py voz | colar | audio            gera, prepara para colar ou importa a voz
python3 motor/nex.py sincronizar <projeto>          tempo de cada bloco e palavra
python3 motor/nex.py estudio <projeto> <motor>      abre o estúdio (palito, cartoon3d, desenho, dialogo-3d, nanquim)
python3 motor/nex.py estudio-fotos | estudio-render fotos de conferência e filme do estúdio
python3 motor/nex.py rapido <projeto> <estilo>      constrói um clipe rápido
python3 motor/nex.py estudar | comparar | salvar-formato   recria o formato de um vídeo de referência
python3 motor/nex.py sons | som | srt                 efeitos sonoros em código, mixagem em −14 LUFS, legenda .srt
python3 motor/nex.py motor listar | instalar <id>     motores extras
python3 motor/nex.py quadros | render <projeto>     fotos e MP4 dos formatos de texto (com clipes)
python3 motor/nex.py qa <projeto>                   confere o MP4
python3 motor/nex.py variacao <projeto> hook        cria uma variação
```

## A roteirização

- **Ângulo**: caminho direto (voz do cliente) e translocado (fato de outro assunto), ficha fixa, nota e corte.
- **Hook**: quatro assassinos, 12 padrões, fala e tela separadas, auditoria citando as palavras.
- **Roteiro de texto**: "mas / por isso", primeira e última linha primeiro, cena que mostra em vez de repetir.
- **Roteiro de animação**: três fórmulas (explicador "e se", história verdadeira, animação que vende), um `plano` por bloco, fatos com fonte, regras de plano (a imagem chega antes da palavra, nunca descreva o que já se vê, o gancho começa em ação).
- **Copy que vende**: níveis de consciência, caixa de curiosidade, mecanismo, prova comprimida, corrente do "e daí?", formatos UGC, hierarquia de testes.
- **Direção**: tratamento com obra de referência, três estruturas, lista de planos (enquadramento, câmera, porquê), mapa de deixas, tabela de som com silêncios, quadro de prova e revisão por crítico novo.
- **Revisão em quatro passes**: simplificar, tirar a cara de IA, chefe de copy com nota, conformidade.
- Os textos originais das skills de escrita vão juntos em `referencias/originais/`, para consulta.

## Instalação

Precisa de **Python 3.9+**, **Pillow** e **ffmpeg**. Para as famílias de animação, também **Node 18+** e um navegador (o `preparar` baixa o Chromium do Playwright ou usa o Google Chrome instalado); em máquina sem placa de vídeo, `nex.py preparar --gl swiftshader`.

**No Claude (app):** baixe o `nex-video-gen.plugin` em [Releases](https://github.com/nextags/nex-video-gen/releases) (ou o ZIP do repositório) e adicione como plugin. As onze skills e os motores vão juntos.

**No Claude (aplicativo), com atualização por um clique:**

1. Abra **Personalizar → Plugins → Adicionar → Adicionar marketplace** e informe `nextags/nex-video-gen`.
2. Instale o plugin **nex-video-gen** que aparece na lista.
3. Digite `/novo-video`.

**Para atualizar:** na mesma tela, clique em **Atualizar** no marketplace `nex-video-gen`. O Claude busca a versão mais nova deste repositório; não é preciso baixar nem enviar arquivo. Cada mudança publicada aqui conta como versão nova (o que mudou: [CHANGELOG.md](CHANGELOG.md)). Quem instalou enviando um arquivo `.plugin` ou ZIP precisa remover essa cópia uma vez e instalar pelo marketplace; a cópia enviada não recebe atualização.

**No Claude Code:**

```bash
git clone https://github.com/nextags/nex-video-gen.git ~/nex-video-gen
cd ~/nex-video-gen && ./install.sh
```

O `install.sh` liga cada skill em `~/.claude/skills/` e roda o `doutor`. Também funciona como plugin: `/plugin marketplace add nextags/nex-video-gen` e `/plugin install nex-video-gen@nex-video-gen`. Para atualizar: `/plugin marketplace update nex-video-gen` (plugin) ou `cd ~/nex-video-gen && git pull && ./install.sh` (clone).

As skills precisam ficar junto da pasta `motor/` (é assim no plugin e no clone). Se instalar uma skill solta, aponte `NEX_VIDEO_GEN_HOME` para a pasta do repositório.

**Voz por API (opcional):** crie um arquivo `.env` na pasta do projeto do vídeo, ou `~/.nex-video-gen.env`:

```
ELEVENLABS_API_KEY=...
ELEVEN_VOICE_ID=...
```

Sem chave nenhuma o fluxo funciona igual: a skill escreve o roteiro com entonação, você cola no site da ElevenLabs e manda o MP3 de volta, ou grava no celular.

## Experimente sem gastar nada

```bash
mkdir -p nex-videos && cp -r exemplos/carrinho nex-videos/exemplo-carrinho
python3 motor/nex.py sincronizar nex-videos/exemplo-carrinho --estimar
python3 motor/nex.py render nex-videos/exemplo-carrinho
```

![O exemplo, cena por cena](docs/exemplo-folha.jpg)

## A pasta de um vídeo

```
nex-videos/2026-12-07-meu-video/
├── brief.json        as oito respostas do briefing
├── roteiro.json      os blocos: fala + tela + tipo de cena (o motor lê)
├── roteiro.md        hook, body e CTA separados (você lê)
├── estilo.json       cores e opções do formato (opcional)
├── tempos.json       o tempo de cada bloco e palavra
├── audio/            hook.wav, body.wav, cta.wav, voz.wav
├── midia/            imagens suas usadas no vídeo
├── referencia/       quadros e análise da referência
└── saida/            video.mp4, folhas de conferência, QA
```

## O que foi pensado para não dar erro

- O estado do projeto é calculado pelos arquivos, não pela memória da conversa: dá para parar e voltar em qualquer etapa.
- O validador recusa roteiro fora de ordem, campo faltando e asterisco sem par, e avisa de número em algarismo na fala, tela longa demais e abertura fraca.
- A aprovação do roteiro cai sozinha se o texto mudar.
- O motor sabe quando o áudio não corresponde mais ao texto e diz qual parte regerar.
- Rodar a geração de voz duas vezes com o mesmo texto não cobra duas vezes.
- Toda mensagem de erro diz o que fazer em seguida.
- Sem API, sem transcritor e sem internet ainda sai vídeo: a sincronia cai para um modo estimado e o motor avisa.

## Limites conhecidos

- Formato de estúdio é uma sessão de trabalho: o Claude escreve os planos em código e confere por fotos. Reaproveitar o que o exemplo do motor já tem (pessoas, objetos, cenários) é rápido; cenário e objeto totalmente novos custam mais.
- Render 3D sem placa de vídeo funciona, mas é lento.
- A voz e o alinhador embutidos nos motores de origem são em inglês e não são usados: a voz e os tempos vêm do projeto.
- As fontes dos formatos de texto não têm emoji.
- Preços de voz em `motor/precos.json` são de tabela, com a data em que foram conferidos.
- Áudio importado sem `faster-whisper` usa sincronia estimada.

## Créditos e licença

MIT. As ideias vieram de quatro repositórios de skills: veja [CREDITOS.md](CREDITOS.md).
