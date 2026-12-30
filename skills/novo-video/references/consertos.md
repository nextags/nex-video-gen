# Consertos (consulta): procure a mensagem ou o sintoma

## Instalação e projeto

| Sintoma | Conserto |
|---|---|
| "não achei o motor do nex-video-gen" | a skill foi instalada sem a pasta `motor`: instale o plugin inteiro ou defina `NEX_VIDEO_GEN_HOME` |
| `doutor` acusa Pillow ou ffmpeg | ele mostra o comando do sistema; `python3 -m pip install pillow` |
| "os motores de animação ainda não foram preparados" | `nex preparar` (Node 18+, internet); o texto e a voz podem seguir enquanto isso |
| `listen EPERM`, `MachPort`, "Operation not permitted" (no Codex) | são as travas do Codex, não o vídeo: peça liberação para rodar esse comando fora delas |
| `/novo-video` ou `$novo-video` não aparece depois de `nex pasta` | as skills carregam no começo: abra uma conversa nova, nessa mesma pasta |
| `preparar` não acha navegador | instale o Google Chrome ou defina `NEX_CHROME=/caminho/do/chrome` |
| tela 3D preta, erro de WebGL | `nex preparar --gl swiftshader` (sem placa de vídeo; mais lento) |
| `status` diz "falta o usuario aprovar" depois de aprovado | o texto mudou: mostre a mudança e aprove de novo |

## Referência

| Sintoma | Conserto |
|---|---|
| "não achei a referência" | peça para anexar de novo |
| sem transcrição | leia a legenda na folha, peça o texto ou instale `faster-whisper` |
| folha escura ou com poucos quadros | peça 2 ou 3 prints dos momentos-chave |
| paleta estranha | é só ponto de partida: corrija o `estilo.json` olhando a folha |
| "40 planos" num vídeo sem cortes | amostragem automática: marque as trocas reais olhando |

## Roteiro

| Sintoma | Conserto |
|---|---|
| "falta a parte cta", "a ordem tem que ser hook > body > cta" | as três partes, nessa ordem |
| "asterisco sem par" | destaque é `*palavra*` |
| duração estimada longe do alvo | corte uma ideia inteira do body, não palavras soltas |
| "campo ignorado pela cena" | campo de outro cartão: `../../nex-roteiro/references/cenas.md` |
| "texto longo demais" | a tela é resumo: encurte |
| emoji não aparece | tire; no estúdio, use SVG |

## Voz e sincronia

| Sintoma | Conserto |
|---|---|
| "falta a ELEVENLABS_API_KEY", erro 401, 402 ou 429, "não consegui falar com…" | a mensagem diz a causa; colar no site sempre funciona |
| leu número ou sigla errado | escreva por extenso ou como se fala, valide e regere só a parte (`--so body`) |
| leu a tag em voz alta | versão sem tags, ou `elevenlabs-v3` |
| "o texto do hook mudou depois do áudio" | regere ou reimporte só aquela parte |
| legenda fora do tempo | sincronia `estimado`: `faster-whisper`, API ou `--sem-legenda` |
| voz sem vida | baixe a estabilidade e reescreva a pontuação |
| "falta o tempos.json" | `nex sincronizar` (`--estimar` se ainda não há voz) |

## Imagem e render

| Sintoma | Conserto |
|---|---|
| "a página não carregou as cenas", "as fotos falharam" | erro no código das cenas; a mensagem traz a linha |
| "arquivo não encontrado" no estúdio | tudo fica dentro de `web/`, com caminho relativo |
| elemento pula ou some entre fotos | animação fora da linha do tempo: leve para `tl` ou para `quadro()` |
| algo entra na hora errada | confira a grafia da palavra no `PLANO.md`; `NEX.quando` ignora acento e pontuação |
| fonte trocada | `@font-face` apontando para `fonts/…` |
| legenda do exemplo, ou em inglês | cartoon-3d: cole `CAPTIONS.txt` em `src/shots.js` |
| imagem fora do tempo depois de trocar a voz | `nex estudio-sinc` e reajuste pelo `PLANO.md` |
| "o clipe tem 4,8 s e a fala 2,4 s" | `"ajuste": "esticar"`, ou alongue a fala do bloco |
| "o formato … é de estúdio" ao usar `render` | `estudio`, `estudio-fotos`, `estudio-render` |
| "parei antes do video inteiro" | falta a amostra aprovada para este formato: `nex amostra`, mostrar, `nex aprovar <projeto> amostra` |
| Remotion demora ou enche o disco | "Armadilhas" em `motores/desenho/GUIA.md` |

## Voz

| Sintoma | Conserto |
|---|---|
| "voz de estudio ... so com filtros" no `doutor` | no Mac: `xcode-select --install`; fora dele a IA de voz não existe, e a voz sai só com filtros |
| "ATENCAO: ha som alto por tras da voz" | a gravação tem música ou conversa junto: grave sem isso, ou ouça e aceite |
| a voz tratada soa abafada, fina ou "de lata" | `nex voz-estudio <arquivo> --original 0.3`, importe o resultado com `nex audio`; pessoa gravada: `nex pessoa voz <projeto> --forca 0.6` |
| "sem o numpy a voz entra como foi gravada" | `python3 -m pip install numpy` |

## Variações

| Sintoma | Conserto |
|---|---|
| variação de hook pedindo áudio do body | o body mudou sem querer: compare com o original |
| não sei qual é o original | `variacao.json` diz de quem veio e em qual eixo |
