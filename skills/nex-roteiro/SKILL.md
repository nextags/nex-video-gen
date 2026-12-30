---
name: nex-roteiro
description: Escreve o roteiro de um vídeo curto em três partes separadas (hook, body e CTA), com a fala da voz e o que se vê, valida, revisa e só segue com a aprovação do usuário. Use na etapa de roteiro do /novo-video, quando o usuário pedir "escreve o roteiro", "roteiro do vídeo", "script do reels/anúncio", "reescreve o hook/body/CTA", colar um roteiro pronto para adaptar, ou pedir revisão de um roteiro de vídeo.
---

# nex-roteiro

O texto nasce junto com a imagem: escreva a fala para o mundo da `CENA.md` (sem ela, **nex-direcao**, seção 1). A imagem conta uma parte, a voz conta outra.

Leia antes de escrever: **`references/escrita.md`** (o padrão do texto) e **`references/escolha.md`** (como a pessoa escolhe).

| Consulta | Quando abrir |
|---|---|
| `references/roteiro-animacao.md` | quer ver um roteiro inteiro com `plano`, ou a história não anda |
| `references/formatos-prontos.md` | formato `dialogo-3d` ou `nanquim` |
| `references/cenas.md` | formato de texto animado: os campos de cada cartão |
| `references/copy-avancada.md` | o vídeo vende |
| `references/revisao.md` | o usuário trouxe o texto (auditoria); ou saúde, dinheiro, crédito |

## Passo a passo

1. **Ideia.** A ficha da `escrita.md`, seção 1.
2. **5 hooks**, depois **2 versões** de body e CTA, cada um com a fala e o que se vê. A cena vai em três linhas acima dos hooks. Em cada parada: avançar, ajustar ou ver outras.
3. **`roteiro.json`**, com a fala escolhida sem mudar palavra.
4. **`nex validar <projeto>`**: erro impede seguir; aviso, resolva ou tenha motivo.
5. **`nex aprovar <projeto>`** depois do "avançar". Se a validação mudou a fala, mostre só a mudança e peça um ok. A aprovação cai se o `roteiro.json` mudar; ajuste só de imagem vai na `CENA.md` e no `EDICAO.md`.

(`nex` é `python3 "<pasta base desta skill>/scripts/nex.py"`.)

## O hook

Em 2 segundos a pessoa reconhece o assunto e se vê nele; em um fôlego, quer saber o resto. A explicação que não couber vai para o body, que entrega o que o hook promete. Nunca comece por aquecimento ("oi gente", "nesse vídeo eu vou"). Hook fraco ou pedido de auditoria: **nex-hook**.

## Os blocos

```json
{"titulo": "Por que a panela apita", "formato": "sob-medida",
 "fatos": [{"fato": "sob pressão a água ferve acima de 100 graus", "fonte": "<onde você conferiu>"}],
 "blocos": [
  {"parte": "hook", "fala": "A panela não apita porque o feijão está pronto.",
   "plano": "O pino treme; a cozinha inteira reage ao vapor preso."},
  {"parte": "body", "fala": "Ela apita porque já não cabe mais vapor ali dentro,",
   "plano": "Continua: entramos pelo pino; o vapor aperta os grãos contra a parede."}]}
```

- `parte`: `hook`, `body` ou `cta`, nessa ordem e as três presentes. Separadas, uma variação paga só um pedaço da voz.
- **O bloco é uma fatia de fala para a voz e os tempos, não uma tela.** Uma passagem pode atravessar vários blocos: no `plano`, escreva "continua" e o que mudou.
- `plano` diz quem age, o que fica diferente e de onde vem o que entra. Formato de texto usa `cena` e `tela` no lugar dele.
- Cerca de 2,5 a 3 palavras por segundo: 15 s, 35 a 45 palavras; 30 s, 70 a 85; 60 s, 140 a 170.
- **Para a voz:** número por extenso na `fala`; sigla duvidosa como se fala; sem travessão. `"entonacao": "whispers"` é opcional.
