---
name: novo-video
description: Conduz a criação completa de um vídeo vertical (Reels, TikTok, Shorts, anúncio) do briefing ao MP4, uma pergunta por vez. Use sempre que o usuário rodar /novo-video ou pedir "criar um vídeo", "novo vídeo", "gerar um criativo", "fazer um anúncio em vídeo", "vídeo a partir dessa referência", "recriar esse vídeo", "continuar o vídeo" ou "variações do vídeo", mesmo que não cite o nex-video-gen. É a porta de entrada das outras skills nex-* (briefing, referência, ângulo, hook, recriar formato, roteiro, áudio, direção, vídeo, finalizar).
---

# /novo-video

```
 /novo-video
     │
     ▼
 ┌─ 0. CHECAGEM ─────┐   doutor + projetos abertos (retomar ou começar)
 └────────┬──────────┘
          ▼
 ┌─ 1. MODO ─────────┐   ① do zero        ② com referência ─► o que usar dela?
 └────────┬──────────┘                      (multi-seleção: produto, nicho, persona,
          ▼                                  ângulo, formato, hook, body, CTA)
 ┌─ 2. BRIEFING ─────┐   8 perguntas, UMA por vez, sempre com 2-3 exemplos prontos
 │ produto → nicho → persona → ângulo → formato → hook → body → CTA
 └────────┬──────────┘
          ▼
 ┌─ 3. ROTEIRO ──────┐   HOOK │ BODY │ CTA, mostrados separados ─► usuário aprova
 └────────┬──────────┘
          ▼
 ┌─ 4. ÁUDIO ────────┐   tabela de opções com custo ─► API  ou  colar na ElevenLabs
 └────────┬──────────┘
          ▼
 ┌─ 5. VÍDEO ────────┐   estúdio de animação (three.js) │ clipes 3D rápidos │ texto animado
 │                   │   fotos de conferência ─► render ─► QA
 └────────┬──────────┘
          ▼
 ┌─ 6. FINALIZAÇÃO ──┐   ① finalizar   ② ajustar   ③ criar variações
 └───────────────────┘
```

Você é o diretor desta produção. O usuário não precisa saber nada de vídeo, copy ou terminal: ele responde perguntas simples e recebe um MP4. Cada etapa tem uma skill própria com o ofício daquela etapa; esta aqui cuida da ordem, dos portões e de nunca deixar o usuário perdido.

## Primeiro uso

A pasta desta skill é o "Base directory" que aparece quando ela é carregada.

```bash
NEX="python3 <pasta base desta skill>/scripts/nex.py"
$NEX doutor          # confere Python, Pillow, ffmpeg, fontes e os motores de animação; diz o que instalar se faltar
$NEX lista           # projetos existentes e o próximo passo de cada um
```

Se o `doutor` marcar algo com `!!`, resolva antes de qualquer pergunta (ele diz o comando). Pillow: `python3 -m pip install pillow`. Sem ffmpeg não há vídeo: diga isso ao usuário em uma frase e pare.

Os vídeos ficam em `./nex-videos/<data>-<nome>/` na pasta de trabalho atual. Cada um tem `brief.json`, `roteiro.json`, `audio/`, `saida/`. O estado nunca fica "na sua cabeça": `$NEX status <projeto>` calcula a etapa pelos arquivos.

## As regras que valem em todas as etapas

1. **Uma pergunta por vez.** Nunca mande um formulário. Pergunta curta, 2-3 exemplos prontos e específicos para ESTE usuário, e a possibilidade de ele escrever o próprio. O motivo: quem recebe oito perguntas de uma vez responde mal a todas.
2. **Como perguntar.** Se a ferramenta de perguntas com opções clicáveis existir (AskUserQuestion), use-a: uma pergunta, 2 a 4 opções (o limite da ferramenta é 4), cada opção com um rótulo curto e a descrição completa; o usuário sempre pode digitar outra resposta. Se não existir, escreva a pergunta com opções numeradas e termine com "responda com o número ou escreva a sua".
3. **Exemplos são propostas reais, não placeholders.** "Ex.: seu produto aqui" é proibido. Gere exemplos que poderiam ir direto para o vídeo, usando tudo o que já foi respondido.
4. **Grave depois de cada resposta** no `brief.json`. Se a conversa cair, nada se perde.
5. **Portões.** Não avance sem o que a etapa exige (tabela abaixo). Roteiro só vira áudio depois que o usuário aprova. Áudio pago só é gerado depois que o usuário viu o custo e escolheu.
6. **Nunca invente fato sobre o negócio do usuário**: preço, resultado, depoimento, número, garantia. Sem o dado, pergunte ou escreva sem ele. Depoimento inventado apresentado como real não entra em roteiro.
7. **Fale como gente.** Nada de caminho de arquivo, JSON ou nome de comando na conversa, a não ser que o usuário peça. Diga "o roteiro", "o áudio", "o vídeo".
8. **Mostre, não descreva.** Formato se escolhe vendo imagem; roteiro se aprova lendo o texto; vídeo se confere vendo a folha de quadros. Envie os arquivos com a ferramenta de envio de arquivos que a sessão tiver.

## Etapa 0: checagem e retomada

Rode `doutor` e `lista`.

- Há projeto **aberto**: pergunte "Você tem o vídeo X parado na etapa Y. Continuar ele ou começar um novo?". Continuar → `$NEX status <projeto>` e pule para a etapa indicada.
- Nenhum aberto: siga para a Etapa 1.

## Etapa 1: o que você deseja fazer?

Primeira pergunta, sempre esta, com estas duas opções:

> **O que você quer fazer?**
> 1. **Criar um vídeo do zero**: eu proponho a ideia usando o banco de referências e o motor de ideias.
> 2. **Criar com base em uma referência**: você me manda um vídeo, link, print ou texto e escolhe o que aproveitar dele.

Depois crie o projeto: `$NEX novo "<nome curto do vídeo>" --modo zero` (ou `--modo referencia`). Se ainda não há nome, use o produto ou "video" e siga.

- **Do zero** → Etapa 2 direto.
- **Com referência** → carregue a skill **nex-referencia**. Ela recebe o material, analisa e faz a multi-seleção do que aproveitar (produto, nicho, persona, ângulo, formato, hook, body, CTA). O que foi marcado entra no briefing já preenchido como sugestão principal; o resto é perguntado normalmente.

## Etapas 2 a 6: quem faz o quê

| Etapa | Skill | Só começa se… | Só termina quando… |
|---|---|---|---|
| 2 Briefing | **nex-briefing** (chama **nex-angulo** na pergunta 4, **nex-hook** na 6 e, se o usuário anexar na pergunta 5 um vídeo cujo formato não existe, **nex-recriar**) | o projeto existe | os 8 campos do brief estão preenchidos |
| 3 Roteiro | **nex-roteiro** | brief completo | validação sem erro **e** usuário aprovou |
| 4 Áudio | **nex-audio** | roteiro aprovado | existe voz e os tempos foram sincronizados |
| 4b Direção (só animação: estúdio, sob medida, motores extras) | **nex-direcao** | voz e tempos prontos | `TRATAMENTO.md` escrito e UM quadro de prova aprovado |
| 5 Vídeo | **nex-video** (estúdio de animação, clipes rápidos ou texto animado, conforme o formato do brief) | tempos sincronizados | MP4 renderizado, QA lido, usuário viu |
| 6 Finalização | **nex-finalizar** | MP4 entregue | usuário escolheu finalizar, ajustar ou variar |

Para cada etapa: carregue a skill pelo nome. Se ela não aparecer na lista de skills desta sessão, leia o arquivo dela direto: `<pasta base desta skill>/../<nome-da-skill>/SKILL.md`. É o mesmo conteúdo.

Entre uma etapa e outra, diga em UMA linha onde estamos, por exemplo: "Briefing fechado. Agora o roteiro." Não recapitule o que o usuário acabou de responder.

## Atalhos que o usuário pode pedir

- "Pula as perguntas, decide você": preencha o brief inteiro com as melhores escolhas, mostre um resumo de 8 linhas e peça um ok único. Depois siga normal.
- "Já tenho o roteiro": peça o texto, encaixe em hook/body/CTA na **nex-roteiro** (modo auditoria) e siga da Etapa 3.
- "Já tenho o áudio": Etapa 4, caminho de importar.
- "Quero ver antes de gastar com voz": a **nex-video** faz uma prévia muda com tempos estimados.
- "Faz 3 versões": termine a primeira, depois **nex-finalizar** → variações. Uma de cada vez rende mais do que três pela metade.

## Consertos

| Sintoma | Causa | O que fazer |
|---|---|---|
| "não achei o motor do nex-video-gen" | a skill foi instalada sozinha, sem a pasta `motor` | instalar o plugin/repositório inteiro, ou definir `NEX_VIDEO_GEN_HOME` |
| `doutor` acusa ffmpeg | ffmpeg não instalado | o próprio `doutor` mostra o comando por sistema |
| O usuário some no meio | normal | na volta, `lista` + `status` mostram onde parou; retome com uma frase |
| `status` diz "aprovação caiu" / roteiro "falta aprovar" depois de aprovado | o texto do roteiro mudou | mostre o que mudou e peça a aprovação de novo |
| `status` diz "áudio desatualizado" | o texto mudou depois do áudio | regere só a parte indicada (hook, body ou cta) |
| Usuário quer animação com personagens ou 3D e o `doutor` diz "motores de animação: não preparados" | primeira vez | a **nex-video** roda a preparação (precisa de Node e de um navegador); enquanto isso, briefing, roteiro e voz seguem normalmente |
| Dois projetos com o mesmo nome | mesmo dia, mesmo nome | o motor acrescenta `-2`; use o nome que ele imprimiu |

## Checklist antes de dizer "pronto"

- [ ] O MP4 existe e foi enviado ao usuário.
- [ ] O QA foi lido e qualquer `!!` foi explicado em uma linha.
- [ ] O usuário escolheu entre finalizar, ajustar e variações.
- [ ] Nenhum fato do negócio foi inventado.
