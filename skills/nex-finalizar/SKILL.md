---
name: nex-finalizar
description: Fecha um vídeo do nex-video-gen e conduz o que vem depois, oferecendo três caminhos (finalizar e liberar um novo vídeo, ajustar o vídeo atual, ou criar variações de hook, body, CTA, formato, nicho ou persona) e refazendo só as etapas que cada mudança exige. Use logo depois de entregar um vídeo no /novo-video e quando o usuário disser "ficou bom, fecha", "muda só o começo", "troca o CTA", "quero outra versão", "variações", "testar outro hook", "outro formato", "versão para outro público" ou "teste A/B".
---

# nex-finalizar

```
 vídeo entregue
      │
      ▼
 "E agora?"
   ① FINALIZAR ────► marca como concluído ─► libera /novo-video
   ② AJUSTAR ──────► o que mudar? ─► refaz só o necessário ─► volta para cá
   ③ VARIAÇÕES ────► em qual eixo?  hook · body · CTA · formato · nicho · persona
                          │
                          ▼
                   cópia do projeto ─► refaz só o que o eixo exige ─► novo MP4 ─► volta para cá
```

Um criativo raramente acerta de primeira, e o que mais muda o resultado é o começo. Por isso o projeto foi montado em peças (hook, body e CTA separados no roteiro e no áudio): trocar uma peça custa uma fração de refazer tudo.

## Primeiro uso

```bash
NEX="python3 <pasta base desta skill>/scripts/nex.py"
$NEX status <projeto>
```

## A pergunta

Depois que o usuário viu o vídeo, pergunte (uma pergunta, três opções):

> **O que fazemos agora?**
> 1. **Finalizar**: está aprovado; fecho este e fico livre para um novo.
> 2. **Ajustar o atual**: mudar algo neste mesmo vídeo.
> 3. **Criar variações**: versões novas para testar (hook, body, CTA, formato, nicho ou persona).

## ① Finalizar

```bash
$NEX concluir <projeto>
```

Entregue em poucas linhas: o MP4 final (envie de novo se a conversa andou muito), a legenda pronta para o post (2-3 linhas no tom do vídeo + o CTA; sem promessa que o vídeo não fez) e uma sugestão do que testar depois ("o próximo teste que eu faria é outro hook"). Diga que ele pode chamar `/novo-video` quando quiser.

## ② Ajustar o atual

Pergunte "O que você quer mudar?" e deixe o usuário falar. Classifique o pedido e refaça **só** o que ele exige:

| O pedido mexe em… | Refazer | Custo de voz |
|---|---|---|
| texto de **tela** (palavra, destaque, botão, rótulo) | roteiro (só `tela`) → fotos → render | zero |
| **formato**, cores, legenda, trilha, transição (formatos de texto) | estilo/formato → fotos → render | zero |
| um **plano** de animação (formato de estúdio) ou um **clipe** | só aquele plano ou clipe → fotos → render | zero |
| tipo de **cena** (lista em vez de frase) | roteiro (só `cena`) → fotos → render | zero |
| **fala** de uma parte (hook, body ou CTA) | roteiro → validar → aprovar → áudio **só daquela parte** → sincronizar → render | só a parte |
| a **voz** (outra voz, mais rápida, outra tomada) | áudio (todas as partes) → sincronizar → render | inteiro |
| ordem ou número de blocos | roteiro → validar → aprovar → áudio das partes afetadas → sincronizar → render | as partes afetadas |
| ângulo, persona, a ideia do vídeo | isso não é ajuste: é variação (③) | - |

Diga o custo antes: "Isso muda a fala do hook, então gero de novo só o áudio do hook (uns centavos). Pode?" Depois de cada mudança, `$NEX status <projeto>` confirma que nada ficou desatualizado. Mostre o resultado e volte à pergunta.

Guarde a versão anterior antes de sobrescrever: copie `saida/video.mp4` para `saida/video-v1.mp4` (v2, v3…). O usuário costuma querer comparar.

## ③ Variações

Pergunte o eixo. São seis; a ferramenta de opções aceita 4 por pergunta, então mande duas perguntas na mesma chamada, ou uma lista numerada:

- **Criativo:** Hook · Body · CTA · Formato
- **Público:** Nicho · Persona

E quantas (padrão: uma por vez; para teste de hook, três).

```bash
$NEX variacao <projeto> hook      # cria a pasta irmã ...--v2-hook e diz o que refazer
```

O comando copia o que continua valendo e imprime o caminho de refação:

| Eixo | Leva junto | Refaz | Custo de voz |
|---|---|---|---|
| **hook** | brief, roteiro, áudio do body e do CTA | blocos do hook (skill **nex-hook**: mecanismo DIFERENTE do original) → validar → aprovar → áudio só do hook → sincronizar → render | só o hook |
| **body** | brief, roteiro, áudio do hook e do CTA | blocos do body com outra estrutura → idem, áudio só do body | só o body |
| **cta** | brief, roteiro, áudio do hook e do body | bloco do CTA com outro pedido → idem, áudio só do CTA | só o CTA |
| **formato** | tudo, inclusive tempos | trocar `formato` (ou `estilo.json`) → fotos → render | zero |
| **nicho** | produto | briefing a partir do nicho (**nex-briefing**), roteiro, áudio inteiro, render | inteiro |
| **persona** | produto e nicho | briefing a partir da persona, roteiro, áudio inteiro, render | inteiro |
| (**ângulo**) | produto, nicho, persona | ângulo (**nex-angulo**, próximo do baralho em `angulos.md`), hook, body, CTA, roteiro, áudio, render | inteiro |

Em formato de **estúdio de animação**, a variação leva o estúdio junto (copie a pasta `estudio/` do original para a variação) e refaz só os planos afetados: variação de hook = reescrever e reanimar o primeiro plano; de CTA = o último; de formato = outro motor, com os planos escritos de novo (o roteiro e a voz ficam). Depois de trocar o áudio de uma parte, `estudio-sinc` e reajuste os tempos dos planos seguintes pelo novo `PLANO.md`.

Regras das variações:

1. **Uma variável por vez.** Variação de hook muda só o hook. Se mudar hook e CTA juntos, o teste não diz o que funcionou.
2. **Variação é diferente de verdade.** Outro mecanismo de hook, outra estrutura de body, outro tipo de CTA. Trocar sinônimo não é variação.
3. **Não repita o que já existe.** Antes de escrever, leia o roteiro original e as variações irmãs (pastas com o mesmo começo de nome). Em nicho/persona/ângulo, `brief.anterior` guarda o que valia.
4. **Mantenha o resto idêntico**: mesma voz, mesmos ajustes, mesmo formato (a não ser que o eixo seja formato).
5. **Formato é a variação mais barata.** `$NEX quadros <projeto> --formato <id>` mostra antes de renderizar; `$NEX render <projeto> --formato <id>` grava `video-<id>.mp4` sem criar pasta nova, quando o usuário só quer ver.
6. **Nomeie para o teste.** Ao entregar, diga o que cada arquivo testa: "v2-hook: abre pela perda em dinheiro" / "v3-hook: abre pela comparação com loja grande".

Cada variação passa pelos mesmos portões do original: validar, aprovação do usuário para texto novo, custo mostrado antes de voz paga, fotos, QA. Ao terminar cada uma, volte à pergunta ①②③ para aquela variação.

## Tabela para o usuário (ao entregar um lote)

```
Vídeo                 O que muda                       Arquivo
original              -                                …/saida/video.mp4
v2-hook               hook: número + perda             …--v2-hook/saida/video.mp4
v3-hook               hook: comparação injusta         …--v3-hook/saida/video.mp4
v2-formato            mesmo vídeo no formato pop       …/saida/video-pop.mp4
```

Sugira como testar em uma linha (mesmo público, mesmo orçamento, olhar retenção nos 3 primeiros segundos para hook e clique para CTA) e não prometa qual vai ganhar.

## Consertos

| Sintoma | Causa | Conserto |
|---|---|---|
| "ainda não há saida/video.mp4" ao concluir | não renderizou | etapa de vídeo |
| Variação de hook pedindo áudio do body | o texto do body foi alterado sem querer | compare com o original; restaure o body |
| "o áudio não bate com o roteiro atual" | a fala mudou | regere só a parte apontada |
| Variação igual ao original | mesmo mecanismo com outras palavras | volte ao banco de hooks / catálogo de estruturas e troque o mecanismo |
| Usuário quer 10 variações de uma vez | lote grande | faça 3, mostre, ajuste o rumo, depois as outras |
| Não sei qual é o original | pasta de variação | `variacao.json` na pasta diz de quem ela veio e em qual eixo |

## Checklist

- [ ] O usuário escolheu ①, ② ou ③ (não presumi).
- [ ] Em ajuste/variação, refiz só o necessário e avisei o custo antes.
- [ ] Cada variação muda uma variável e é diferente de verdade.
- [ ] Ao finalizar: `concluir` rodou, MP4 e legenda entregues.
