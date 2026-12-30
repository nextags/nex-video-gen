# IA na pessoa: só quando pedirem

## Três travas, nesta ordem

1. **Autorização de quem aparece**, registrada no projeto:
   `nex pessoa autorizar <projeto> --quem "Nome" --usos voz,labial --como "é o próprio usuário"`
   Para outra pessoa, `--como` diz onde está o consentimento dela. Sem isso, ofereça o caminho sem IA.
2. **Custo dito antes**, em dinheiro, com o "sim" do usuário. Preço abaixo é de 29/12/2026: confira na página do serviço na hora.
3. **Aviso do YouTube** ao entregar, quando couber (ver o fim).

Amostra curta primeiro (um trecho de poucos segundos). Conserte frases, não o vídeo todo. Nunca pessoa pública, nunca alguém dizendo o que não disse sem pedir, nunca depoimento inventado. Chave fica em variável de ambiente, fora da conversa e dos arquivos.

## Imagem e vídeo gerados

São com a **nex-gerar**: ela mostra o preço de cada item, envia só o que a pessoa aprovou e também dá o passo a passo para quem não tem chave. No plano dela, item com a imagem de alguém leva `pessoa_real` e `autorizacao`:

```json
{"id": "fundo-escritorio", "oque": "cenário para o bloco 3", "tipo": "imagem", "modelo": "<do catálogo>",
 "prompt": "escritório claro desfocado, sem pessoas, sem texto"}
```

**Voz clonada, lábio e avatar** não passam pelo motor: siga os passos abaixo no site do serviço e traga o arquivo de volta. Nada disso foi testado aqui com o serviço de verdade; diga isso à pessoa e comece por uma amostra curta.

## Clone de voz

- **Vale:** narrar um trecho novo na própria voz, ou refazer uma frase curta com ruído sem conserto.
- **Serviço:** ElevenLabs, clone instantâneo (cerca de US$ 0,07 por minuto falado; verificação de voz no site). Local e grátis: Qwen3-TTS via `mlx-audio` no Mac (qualidade em português não conferida).
- **Anexar:** 1 a 2 min limpos da própria gravação (um trecho de `pessoa/base.wav`) e o texto exato.
- **Passos:** criar a voz; gerar só as frases; salvar em `midia/`; comparar de olhos fechados com o original.
- **Conferir:** sotaque, ritmo, respiração, nomes próprios.
- **Sem IA:** a pessoa grava a frase no celular, no mesmo lugar e à mesma distância do microfone.

## Sincronia labial

- **Vale:** a frase mudou e a boca está em quadro, em plano médio. Close longo denuncia.
- **Serviço:** ElevenLabs Lipsync (cerca de US$ 3,30 por minuto) ou sync via fal (cerca de US$ 3).
- **Anexar:** o trecho de `pessoa/base.mp4` (com 0,5 s de sobra em cada ponta) e o áudio novo.
- **Passos:** cortar o trecho (`ffmpeg -ss A -to B -i pessoa/base.mp4 trecho.mp4`); enviar; baixar; substituir só esse trecho.
- **Conferir:** dentes, língua, barba, mão na frente da boca, emenda.
- **Sem IA:** cobrir a boca com a cena do assunto e usar só o áudio. É o melhor caminho na maioria das vezes.

## Corrigir uma frase errada sem regravar

Primeiro tente sem IA: a versão certa pode estar em outra tomada (`fala/bruto.json`); ponha o intervalo de palavras certo em `fala/decisao.json`. Se não houver, um letreiro corrige o dado na tela ("preço atual: ..."). Só então clone + lábio (ou clone por baixo de uma cena).

## Trocar cenário e reiluminar

- **Vale:** fundo que atrapalha e não se resolve com o recorte; a pessoa pede um lugar.
- **Sem IA (comece aqui):** `nex pessoa cenario`, com o lugar padrão, uma foto pública ou uma foto do próprio lugar. Luz e branco: `nex pessoa imagem` já corrige.
- **Com IA, só o fundo:** gerar a imagem do cenário (sem pessoas) pela **nex-gerar** e passar a imagem em `--cenario`. Barato e não mexe no rosto. O pedido da imagem segue "O lugar atrás dela", no `SKILL.md`.
- **Com IA, no vídeo:** Runway Aleph (cerca de US$ 0,28 por segundo, até 30 s) ou Beeble SwitchX para reiluminar (preço de fonte secundária, cerca de US$ 18 por minuto em 1080p). Só em planos curtos; confira cabelo, mãos e se o rosto continua sendo o dela.

## B-roll gerado

- **Vale:** cena impossível de filmar ou de achar pronta.
- **Sem IA:** tela recriada (skill `nex-telas`), foto e vídeo públicos, material do usuário.
- **Com IA:** item `tipo: "video"` no plano da **nex-gerar**; imagem aprovada antes de animar. Nada de cena inventada que pareça registro de um fato.

## Avatar da própria pessoa

- **Vale:** vídeos recorrentes em que ela não pode gravar. Não substitui o vídeo principal.
- **Serviço:** HeyGen (cerca de US$ 4,83 por minuto, fonte secundária; o consentimento é gravado ao vivo no site) ou Synthesia.
- **Anexar:** 2 a 5 min dela falando bem iluminada; o serviço pede a frase de consentimento.
- **Conferir:** olhar, mãos, pronúncia; diga ao público que é avatar.
- **Sem IA:** gravar em lote num dia só.

## Aviso do YouTube

Marque "conteúdo alterado ou sintético" no envio quando o resultado parecer real e a pessoa passar a dizer ou fazer o que não fez, ou o lugar real for alterado: lábio, avatar, cenário realista trocado, b-roll realista inventado, voz clonada de outra pessoa. Não precisa para cor, luz, recorte com fundo evidente de motion, limpeza de áudio, legendas ou clonar a própria voz para narrar. Regra: https://support.google.com/youtube/answer/14328491 (releia antes de publicar).
