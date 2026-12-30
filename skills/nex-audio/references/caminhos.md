# Os caminhos da voz (consulta)

Leia só a seção do caminho escolhido.

## Custo

`nex custo` calcula pelos caracteres do roteiro e pela tabela `motor/precos.json`, que traz a data da conferência. Com busca na web, confira a página oficial antes de citar valor. Para mostrar em reais, preencha `usd_brl` no arquivo com o câmbio do dia. Se a sessão tiver outro conector de áudio, ofereça como opção extra com o custo que ele estimar e importe o arquivo pela seção "Gravar"; nunca use um serviço de terceiros sem o usuário escolher.

## Por API

```bash
# a chave fica num arquivo .env na pasta do projeto (ou em ~/.nex-video-gen.env); quem coloca é o usuário:
#   ELEVENLABS_API_KEY=...        ELEVEN_VOICE_ID=...   (opcional)
nex vozes <projeto> --busca portuguese       # vozes da conta: gênero, idade, sotaque e uso
nex voz <projeto> --opcao elevenlabs-multilingual --voz <ID da voz>                      # mostra o preço e o código
nex voz <projeto> --opcao elevenlabs-multilingual --voz <ID da voz> --pagar <código>     # envia; exige o roteiro aprovado
```

- `elevenlabs-multilingual` para qualidade, `elevenlabs-flash` para teste barato, `elevenlabs-v3` aceita tags de entonação.
- Gera hook, body e CTA, monta `audio/voz.wav` e guarda o tempo de cada palavra. Rodar de novo sem mudar o texto não gasta. Outra tomada de uma parte que já está pronta: `--so hook --reenviar`, com preço e código novos; a anterior fica guardada em `audio/`.
- Ajuste por variável de ambiente: `ELEVEN_STABILITY` (0.3 mais expressiva, 0.7 mais estável; padrão 0.45), `ELEVEN_STYLE` (padrão 0.3), `NEX_MODELO_VOZ` (outro modelo do mesmo provedor; o preço dele precisa estar em `motor/precos.json`).
- OpenAI: `--opcao openai --voz <nome>` com `OPENAI_API_KEY`.
- Voz local gratuita: `nex preparar --voz-local` uma vez, depois `--opcao kokoro-local --voz pf_dora`. Detalhes em `docs/voz-local.md`, na raiz do repositório.
- Na nuvem a rede pode bloquear a API. Não insista: use o site.

## Duas vozes (dialogo-3d)

Escolha timbres que não se confundam; a da IA mais limpa e estável.

```bash
nex voz <projeto> --opcao elevenlabs-multilingual --vozes voce=<ID da pessoa>,ia=<ID da IA>
```

Cada fala sai na voz de quem fala (campo `quem`). No site, gere fala por fala, na ordem, e junte tudo num arquivo antes de importar.

## Colar no site da ElevenLabs

1. `nex colar <projeto>` escreve `audio/roteiro-para-elevenlabs.txt`, com e sem tags, por parte e inteiro.
2. Ajuste a pontuação (`entonacao.md`) e mande o texto na conversa, em bloco de código, uma parte por vez, com modelo, estabilidade, velocidade e voz.
3. Explique: colar, gerar, ouvir, baixar o MP3, mandar aqui. Três áudios (hook, body, CTA) é melhor; um só também serve.
4. `nex audio <projeto> hook.mp3 --parte hook` (idem `body` e `cta`), ou `nex audio <projeto> tudo.mp3`.

## Gravar, ou já tem o áudio

Mande só as falas, uma por linha, e três dicas: celular a um palmo da boca, lugar com tecido (quarto, carro parado), ler mais rápido do que parece natural. Importe com `nex audio`. O motor avisa se a duração fugir muito do previsto.

## De onde vem a sincronia

| Qualidade | Origem |
|---|---|
| `alinhamento` | API da ElevenLabs |
| `whisper` | `faster-whisper` instalado (`pip install faster-whisper`; baixa um modelo na primeira vez) |
| `palavras` | tempos de outra ferramenta: `nex sincronizar <projeto> --palavras arquivo.json` |
| `estimado` | silêncios do áudio e tamanho das palavras |
| `estimado-sem-voz` | prévia muda: `nex sincronizar <projeto> --estimar` |
