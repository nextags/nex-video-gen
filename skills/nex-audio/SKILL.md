---
name: nex-audio
description: Produz a voz de um vídeo do nex-video-gen. Mostra as opções disponíveis com o custo de cada uma e a voz adequada à persona, gera por API (ElevenLabs, OpenAI ou voz local) ou prepara o roteiro com entonação para o usuário colar no site da ElevenLabs, importa o áudio e sincroniza palavra por palavra. Use na etapa de áudio do /novo-video e quando o usuário disser "gera a voz", "gerar áudio", "narração", "locução", "quanto custa a voz", "vou gravar eu mesmo", "já tenho o áudio", "trocar a voz" ou mandar um arquivo de áudio para o vídeo.
---

# nex-audio

```
 roteiro aprovado
      │
      ▼
 CUSTO: tabela das opções (o que está pronto para usar, quanto custa, que sincronia dá)
      │
      ├─► A. POR API ─────────► escolhe a voz ─► gera hook │ body │ cta ─┐
      │                                                                   │
      ├─► B. COLAR NO SITE ───► roteiro com entonação ─► usuário gera ─►  ├─► voz.wav
      │                          e manda o MP3                            │
      └─► C. GRAVAR / JÁ TEM ─► usuário manda o arquivo ─────────────────┘
                                                                          ▼
                                              SINCRONIZAR (tempo de cada palavra) ─► tempos.json
```

A voz é gerada **por parte** (hook, body, CTA) e depois unida. É isso que faz uma variação de hook custar só o hook.

## Primeiro uso

```bash
NEX="python3 <pasta base desta skill>/scripts/nex.py"
$NEX status <projeto>     # o roteiro precisa estar APROVADO
$NEX custo <projeto>      # a tabela de opções com o custo deste roteiro
```

Não gere voz paga sem o roteiro aprovado e sem o usuário ter visto o custo e escolhido. Cada tomada nova custa de novo.

## Passo 1: mostrar as opções com custo

Rode `$NEX custo <projeto>` e apresente a tabela em linguagem simples: opção, custo deste vídeo, se está pronta para usar agora e a qualidade da sincronia. O comando calcula pelo número de caracteres do roteiro e pela tabela `motor/precos.json`.

- **Preço muda.** A tabela tem a data em que foi conferida. Se a sessão tiver busca na web, confira a página oficial de preços antes de citar valor e diga "preço de tabela, confirme na sua conta". Para mostrar em reais, pegue o câmbio do dia (ou pergunte) e preencha `usd_brl` no arquivo.
- **Outras APIs disponíveis na sessão.** Se houver um conector de geração de áudio conectado (uma ferramenta de "gerar áudio" com estimativa de custo), inclua como opção extra com o custo que a própria ferramenta estimar, e importe o arquivo resultante pelo caminho C. Não use um conector de terceiros sem o usuário escolher.
- **Recomende uma** em uma linha. Regra prática: tem chave da ElevenLabs → `elevenlabs-multilingual` (qualidade) ou `elevenlabs-flash` (teste barato). Não tem chave e tem conta no site → colar no site. Vídeo com cara de pessoa real (UGC) → gravar.

Pergunte: "Como você quer a voz?" com as opções (no máximo 4 por pergunta: junte as menos prováveis em "outras opções").

## Passo 2: a voz adequada

A voz segue a **persona** e o **tom do ângulo**, não o gosto de quem faz:

| Vídeo | Voz |
|---|---|
| oferta direta, urgência | adulta, firme, ritmo rápido |
| dica, tutorial, caderno | jovem, próxima, conversada |
| história, editorial | calma, grave ou média, com pausas |
| público feminino 25-45 em beleza, casa, maternidade | feminina, da idade da persona |
| tecnologia, finanças | neutra, segura, sem exagero |

Prefira voz **brasileira** (sotaque e ritmo). Com chave configurada: `$NEX vozes <projeto> --busca portuguese` (ou `brazil`, `female`, `male`) lista as vozes da conta com gênero, idade, sotaque e uso. Indique 2-3 e peça para o usuário escolher. Sem como ouvir daqui, diga: "escute as três no site e me diga o nome".

## Caminho A: por API

```bash
# a chave fica num arquivo .env na pasta do projeto (ou em ~/.nex-video-gen.env):
#   ELEVENLABS_API_KEY=...        ELEVEN_VOICE_ID=...   (opcional)
$NEX voz <projeto> --opcao elevenlabs-multilingual --voz <ID da voz>
```

- Peça a chave só se o usuário escolheu este caminho; oriente a colocá-la no `.env` ele mesmo. Nunca escreva a chave na conversa, em roteiro ou em arquivo que será compartilhado.
- O comando gera hook, body e CTA separados, monta `audio/voz.wav` e guarda o tempo de cada palavra que a ElevenLabs devolve (sincronia exata).
- Rodar de novo sem mudar o texto **não gasta**: ele reaproveita. Para forçar uma tomada nova de uma parte: `--so hook`.
- Ajuste fino por variável de ambiente: `ELEVEN_STABILITY` (0.3 mais expressiva … 0.7 mais estável; padrão 0.45), `ELEVEN_STYLE` (padrão 0.3), `NEX_MODELO_VOZ` (para usar um modelo mais novo: o nome exato vem da documentação da ElevenLabs).
- OpenAI: `--opcao openai --voz <nome da voz>` com `OPENAI_API_KEY`. Voz local gratuita: `--opcao kokoro-local` (instalação em `docs/voz-local.md`).

**Vídeo com duas vozes (formato dialogo-3d):** uma voz por personagem. Escolha duas vozes que não se confundam (timbre e idade diferentes; a da IA mais limpa e estável) e passe as duas:

```bash
$NEX voz <projeto> --opcao elevenlabs-multilingual --vozes voce=<ID da pessoa>,ia=<ID da IA>
```

O comando gera cada fala com a voz de quem fala (campo `quem` do bloco), cola na ordem e mantém a sincronia palavra por palavra. No caminho B (colar no site), gere fala por fala, na ordem do roteiro, trocando a voz a cada personagem, e junte tudo num arquivo só antes de importar.

Em ambiente de nuvem a rede pode bloquear o acesso à API. Se o comando disser que não conseguiu falar com o serviço, não insista: vá para o caminho B.

## Caminho B: colar no site da ElevenLabs

1. `$NEX colar <projeto>` escreve `audio/roteiro-para-elevenlabs.txt`, com versão com tags e versão sem tags, por parte e inteiro.
2. **Lapide a entonação** antes de entregar, seguindo `references/entonacao.md`: pontuação como respiração, ênfase, pausas e, nos modelos que aceitam, tags.
3. Mande ao usuário **o texto para copiar** (direto na conversa, em bloco de código, a parte de cada vez) e a configuração sugerida: modelo, estabilidade, velocidade, a voz indicada.
4. Explique em três linhas: colar → gerar → ouvir → baixar o MP3 → mandar aqui. Recomende gerar **três áudios (hook, body, CTA)**; um áudio só também serve.
5. Quando os arquivos chegarem:
   ```bash
   $NEX audio <projeto> hook.mp3 --parte hook     # idem body e cta
   $NEX audio <projeto> tudo.mp3                  # ou um arquivo só, inteiro
   ```

## Caminho C: o usuário grava ou já tem o áudio

Dê o roteiro limpo para leitura (só as falas, uma por linha) e três dicas: celular a um palmo da boca, lugar com tecido (quarto, carro parado), ler mais rápido do que parece natural. Importe com `$NEX audio` como no caminho B. O motor avisa se a duração fugir muito do previsto (áudio errado ou trecho faltando).

## Passo final: sincronizar

```bash
$NEX sincronizar <projeto>
```

Escreve `tempos.json` e diz a qualidade da sincronia:

| Qualidade | De onde vem | Efeito |
|---|---|---|
| `alinhamento` | API da ElevenLabs | exata |
| `whisper` | transcritor local `faster-whisper` instalado | exata |
| `palavras` | arquivo de tempos de outra ferramenta (`--palavras arquivo.json`) | exata |
| `estimado` | silêncios do áudio + tamanho das palavras | as cenas trocam na hora certa; a legenda palavra a palavra pode adiantar ou atrasar um pouco |

Com `estimado`, avise o usuário em uma linha e ofereça: seguir assim (a maioria dos vídeos fica boa), desligar a legenda palavra a palavra, ou instalar `faster-whisper` (`pip install faster-whisper`, baixa um modelo na primeira vez) e sincronizar de novo.

Depois, confirme a duração real com o usuário ("ficou com 31 segundos") e passe para a skill **nex-video**.

## Consertos

| Sintoma | Causa | Conserto |
|---|---|---|
| "falta a ELEVENLABS_API_KEY" | sem `.env` | criar o `.env` no projeto, ou caminho B |
| erro 401 / 402 / 429 da API | chave errada / sem crédito / limite | a mensagem diz qual; caminho B sempre funciona |
| "não consegui falar com…" | rede bloqueada | caminho B |
| A voz leu um número ou sigla errado | algarismo ou sigla na fala | escreva por extenso / como se fala na `fala`, valide, regere só a parte (`--so body`) |
| A voz leu a tag em voz alta | modelo não aceita tags | use a versão SEM tags, ou a opção `elevenlabs-v3` |
| "o texto do hook mudou depois do áudio" | roteiro editado depois da voz | regere ou reimporte só aquela parte |
| "falta o áudio da parte body" | importou só uma parte | importe as que faltam |
| Duração muito diferente do previsto | arquivo errado, fala cortada ou muito lenta | ouça/peça outro; para ritmo, regere mais rápido |
| Legenda fora de sincronia | sincronia `estimado` | `faster-whisper`, ou API, ou render com `--sem-legenda` |
| Voz boa, mas "sem vida" | estabilidade alta, pontuação chapada | baixe a estabilidade, reescreva a pontuação (veja a referência) |

## Checklist

- [ ] O usuário viu o custo antes de qualquer geração paga.
- [ ] A voz combina com a persona e fala português do Brasil.
- [ ] Existe `voz.wav` e ele corresponde ao roteiro atual (o `status` confirma).
- [ ] `sincronizar` rodou e a qualidade foi informada.
- [ ] Nenhuma chave de API apareceu na conversa.
