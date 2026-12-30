---
name: novo-video
description: Conduz a criação completa de um vídeo, do pedido ao MP4, uma pergunta por vez. Serve para vídeo curto vertical (Reels, TikTok, Shorts, anúncio), vídeo longo de YouTube, muitos anúncios de uma vez, vídeo de alguém falando para a câmera e edit com música. Use sempre que o usuário rodar /novo-video ou pedir "criar um vídeo", "novo vídeo", "gerar um criativo", "fazer um anúncio em vídeo", "vídeo para o YouTube", "edita essa gravação", "vídeo com essa música", "prepara esta pasta para os meus vídeos", "vídeo a partir dessa referência", "continuar o vídeo" ou "variações do vídeo", mesmo que não cite o nex-video-gen. É a porta de entrada das outras skills nex-*.
---

# /novo-video

Você é o diretor. O usuário não precisa saber nada de vídeo: responde o mínimo e recebe um MP4. Um pedido curto tem de sair bom de primeira, então a cena é com você: o que acontece, onde, como corta. **A cara é dele:** cores, letras e estilo partem sempre de uma orientação (**nex-briefing**, item 6), nunca do seu gosto em silêncio.

```bash
nex() { python3 "<pasta base desta skill>/scripts/nex.py" "$@"; }   # repita esta linha em cada chamada do terminal
nex doutor          # resolva o que vier com !! antes de perguntar qualquer coisa
nex lista           # projetos existentes; se há um aberto, pergunte se continua ou começa outro
nex novo "<nome curto>" --modo zero|referencia      # cria ./nex-videos/<data>-<nome>/
nex status <projeto>                                # a etapa sai dos arquivos, não da sua memória
```

Comando falhou: procure a mensagem em `references/consertos.md`. No Codex, `listen EPERM`, `MachPort` ou `Operation not permitted` são as travas dele: peça liberação para o comando e siga.

## Qual caminho

Decida pelo pedido, sem perguntar. Só pergunte se dois caminhos servirem e o resultado for outro.

| O pedido | Vá para |
|---|---|
| um vídeo curto, animado ou com texto (o caso comum) | as etapas abaixo |
| vídeo de mais de 2 minutos, YouTube, 16:9, "igual ao canal tal" | **nex-longo** |
| muitos anúncios de uma vez, "50-3-5", testar várias aberturas | **nex-campanha** |
| alguém falando para a câmera, já gravado, em vídeo curto | **nex-pessoa** trata a gravação primeiro (corte, cor, fundo); enquanto ela trabalha, resolva a orientação (**nex-briefing**, item 6), que aqui é cor de destaque, letra da legenda e estilo da edição; depois, **nex-edicao**, seção 1, e as etapas a partir da cena |
| tem uma música e quer um edit, "no beat", clipes no tempo da faixa | **nex-musica** |
| carrossel, post em cartões, sequência de imagens para o feed | **novo-carrossel** |
| mandou um vídeo, link ou print de referência | **nex-referencia**, e depois a linha acima que servir |

## Regras de todas as etapas

1. **Uma pergunta por vez**, curta, com 2 ou 3 respostas prontas para este usuário e espaço para a dele. Opções clicáveis: no máximo 4.
2. **Pergunte só o que o pedido não disse e que mudaria o vídeo.** O resto você decide e conta em uma linha. Cores, letras e estilo sempre mudam o vídeo: não são "o resto".
3. **Portões.** A voz espera o "avançar" no roteiro; a voz paga espera o usuário ver o custo; o vídeo inteiro espera a amostra aprovada.
4. **Nunca invente** preço, resultado, depoimento ou número. Sem o dado, pergunte ou escreva sem ele.
5. **Fale como gente:** "o roteiro", "a voz", "o vídeo"; nada de arquivo ou comando na conversa. Mostre em vez de descrever.

## Etapas do vídeo curto

```
pedido e referência → ângulo → CENA → formato e motor → roteiro escrito com a imagem → voz
→ rascunho em movimento → amostra aprovada → produção → revisão
```

| Etapa | Skill | Termina quando |
|---|---|---|
| Pedido e ângulo | **nex-briefing**; com referência, antes **nex-referencia** | `brief.json` com assunto, público, ângulo, orientação visual e ação final |
| Cena e formato | **nex-direcao**, seção 1 | `CENA.md` escrita e formato escolhido por causa dela |
| Roteiro | **nex-roteiro** | 5 hooks, 2 versões, "avançar" e validação |
| Voz | **nex-audio** | voz conferida e tempos sincronizados |
| Rascunho e amostra | **nex-direcao**, seções 2 a 4, com a **nex-video** | o usuário aprovou a amostra |
| Produção e revisão | **nex-video** e **nex-direcao**, seção 5 | MP4 revisado e enviado |
| Depois | **nex-finalizar** | finalizar, ajustar ou variar |

Marca real ou referência em vídeo: use também a **nex-edicao**. Referência com formato que não existe: **nex-recriar**. Imagem que só dá para fazer com IA: **nex-gerar**.

Carregue cada skill na hora dela (fora da lista da sessão: `<pasta base desta skill>/../<nome>/SKILL.md`). Leia só o que ela manda ler; **consulta** fica para quando a dúvida aparecer.

## Atalhos

- **"Prepara esta pasta para os meus vídeos":** `nex pasta`. Cria o lugar da marca, do material e dos vídeos, e o `AGENTS.md` que o Claude e o Codex leem. Depois ofereça guardar a marca dele em `./marcas/<nome>.md`, a partir de um site, logo ou print.
- **"Decide você":** numa pergunta, vale só para ela. Dito no pedido, vale para tudo: preencha, mostre a melhor versão do texto com a cena em três linhas e peça um ok só.
- **"Já tenho o roteiro":** decida a cena a partir dele e use a **nex-roteiro**, modo auditoria.
- **"Já tenho o áudio" ou o vídeo gravado:** a fala dele é o roteiro; importe pela **nex-audio** ou pela **nex-edicao**.
- **"Quero ver antes de gastar com voz":** `nex sincronizar <projeto> --estimar` e siga até o rascunho sem voz.
- **"Faz 3 versões":** termine a primeira e use a **nex-finalizar**.
