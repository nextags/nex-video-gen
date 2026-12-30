---
name: nex-gerar
description: Gera imagem e vídeo por IA para um vídeo do nex-video-gen quando código não resolve (pessoa falando, cena realista, produto em uso, imagem que não existe pronta). Pode ser por API (OpenRouter, fal, Higgsfield ou Google), com o preço aprovado item por item antes de gastar, ou com instruções passo a passo para o usuário gerar onde preferir, sem chave. Use quando o usuário pedir "gera por API", "usa o Higgsfield", "usa o OpenRouter", "me dá os prompts", "quero gerar as imagens com IA", "vídeo com IA", "UGC" ou "avatar falando", e quando a cena só puder ser feita com geração (nesse caso, pergunte antes).
---

# nex-gerar

```bash
nex() { python3 "<pasta base desta skill>/scripts/nex.py" "$@"; }   # repita esta linha em cada chamada do terminal
nex doutor          # só siga com "Pronto para gerar videos"
```

| Comando | O que faz | Gasta? |
|---|---|---|
| `nex gerar ver <projeto>` | preço, de onde ele vem e código de cada item; pedidos já feitos e total gasto | não |
| `nex gerar pagar <projeto> <código> ...` | envia exatamente o que aqueles códigos aprovaram | **sim, só este** |
| `nex gerar buscar <projeto>` | espera, baixa e confere o que já foi pago | não |
| `nex gerar encerrar <projeto> <número> "motivo"` | desiste de esperar um pedido | não |
| `nex gerar manual <projeto>` e `receber` | caminho sem chave: um guia pronto para seguir em qualquer site | não |

## Quando entra

Gere só o que a `CENA.md` pede e o que nem código, nem foto pública, nem material do usuário resolvem (**nex-direcao**, seção 1). Sem a cena, sai um clipe bonito que não conta nada.

- **O usuário pediu:** decida a cena e vá ao plano.
- **A cena exige:** pergunte uma vez, dizendo o que precisa ser gerado e por quê, com três saídas: **por API** (ele vê o preço antes; precisa de uma chave dele), **por instruções** (você dá os prompts e ele gera onde preferir) ou **sem geração** (diga o que muda no vídeo). Escolheu a última, não insista.

## 1. Plano

Sem projeto ainda? `nex novo "caneca azul"` cria a pasta. Leia em `references/formatos-gerados.md` só a parte do seu tipo de cena e escreva `<projeto>/plano-geracao.json`. Este já roda como está:

```json
{
  "provedor": "openrouter",
  "itens": [
    {"id": "caneca", "oque": "a caneca na mesa", "tipo": "imagem", "modelo": "bytedance-seed/seedream-4.5", "resolucao": "2K",
     "prompt": "caneca azul de cerâmica sobre mesa de madeira, vapor subindo, luz da manhã pela janela, lente 50 mm, fundo desfocado, sem texto"}
  ]
}
```

Os outros campos, como escrever o prompt e onde ver os modelos do dia: `references/plano.md` (consulta). Ordem que economiza:

1. Primeiro as imagens que se repetem: personagem, cenário, produto. Um vídeo só entra no plano depois que a imagem inicial dele foi aprovada, porque o anexo é o caminho de um arquivo que já existe.
2. Dúvida sobre o movimento: teste num modelo barato e só então troque o item para a versão final.
3. Duração mínima da cena, com 0,5 s de sobra para o corte.

**Pessoa real** só com a imagem que ela mesma mandou e autorizou (`pessoa_real` e `autorizacao` no item). Nunca pessoa pública dizendo o que não disse, nem pessoa gerada passando por cliente real. Se pedirem, ofereça um personagem inventado que apresenta o produto sem se dizer cliente.

## 2A. Por API

**A chave, com limite.** Ela fica só em variável de ambiente (`OPENROUTER_API_KEY`, `FAL_KEY`, `HF_API_KEY_ID` + `HF_API_KEY_SECRET`, `GEMINI_API_KEY`). Se faltar, o comando ensina a digitar sem deixar rastro; ela só vale naquele terminal, então o usuário abre o Claude Code por ele. Nunca peça a chave na conversa nem a grave em arquivo. O limite que vale de verdade é o do provedor:

- **OpenRouter:** crie uma chave só para isto e preencha o limite de crédito dela.
- **fal, Higgsfield, Google:** não achamos limite por chave na documentação. Deixe saldo pequeno, sem recarga automática.

**O usuário vê** o que é cada item, o preço e a soma, e responde sim ou não. Código e caminho são com você: nunca peça para ele guardar ou digitar um.

1. `nex gerar ver <projeto>`. Mostre em linguagem simples o que é cada item, o preço, a soma e **de onde vem o valor**: "tabela do provedor" é conta feita com o preço publicado; "estimativa do provedor" e "informado no plano" podem sair diferentes na cobrança. Item "sem codigo" diz o que falta; se for preço, abra a página oficial do provedor e preencha `preco_usd` e `fonte_preco`. fal e Higgsfield recebem o texto do prompt para calcular o preço: avise antes.
2. **Só com o sim do usuário para aqueles itens e valores**, `nex gerar pagar <projeto> <código> <código>`. O código vale uma vez. Mudou o prompt, um anexo ou o preço, nada mais é enviado: rode `ver` e peça outro sim. O que já foi pago fica registrado em `pagos/` e em `geracao/`: não apague essas pastas.
3. `nex gerar buscar <projeto>`. O resultado fica em `geracao/0007-cena/resultado.png` ou `.mp4`. Pode interromper e rodar de novo.
4. Olhe cada arquivo (rosto, mãos, produto, texto inventado) e mostre ao usuário. Aprovou a imagem, use o caminho dela como anexo do vídeo e volte ao passo 1. Não aprovou, mude uma coisa no prompt e volte ao passo 1. Para repetir sem mudar nada: `nex gerar ver <projeto> <item> --outra`, que pede outro sim.

Apareceu aviso de cobrança, arquivo perdido ou espera longa: `references/problemas.md` (consulta).

## 2B. Sem chave, ou sem gastar pela API

Preencha no plano `oque`, `conferir` e `se_errar` em linguagem de leigo e rode `nex gerar manual <projeto>`. Entregue o guia que o comando mostrar e a pasta `para-enviar/`, e avise que o site pode cobrar créditos por tentativa. Aqui o vídeo pode entrar junto: use `entrada/<id da imagem>.png` como anexo. Quando ele avisar que salvou em `entrada/`, rode `nex gerar receber <projeto>` e repasse o que o comando apontar.

## 3. No vídeo

- **Em animação sob medida**, o arquivo entra na cena com o kit (`motores/sob-medida/kit/LEIA.md`, na raiz do repositório) e segue as ligações do mapa.
- **Em formato de texto**, no `roteiro.json`: `{"cena": "clipe", "arquivo": "geracao/0007-cena/resultado.mp4"}` ou `{"cena": "imagem", "arquivo": "geracao/0003-foto/resultado.png"}`, com o caminho que o comando mostrou. O som do clipe entra baixo, por trás da narração; `"som": false` tira.
- **Pessoa falando:** o som do clipe é a voz daquela parte. `nex audio <projeto> <projeto>/geracao/0007-cena/resultado.mp4 --parte hook`, depois `nex sincronizar <projeto>`, e `"ajuste": "fala"` na cena. Um clipe por parte.
- Rascunho, amostra e revisão são os de todo vídeo: **nex-direcao**, seções 3 a 5. Muitas versões: **nex-campanha**.
