---
name: nex-telas
description: Recria telas de aplicativo e de site e anima o "como fazer" sem precisar de gravação de tela, a partir da fala, da documentação oficial e de páginas públicas (janelas, menus, campos, cursor, digitação, zoom, WhatsApp, terminal, loja). Use quando o vídeo explica um passo a passo, uma integração ou um aplicativo, ou quando o usuário disser "mostra como faz", "faz o motion da tela", "não gravei a tela", "recria esse sistema". Serve para vídeo longo (16:9) e curto (9:16).
---

# nex-telas

```
CENA → telas e ações → fontes → tela.json → conferir → folha e prévia → cena no vídeo
```

A tela é o lugar onde alguém tenta fazer uma coisa. Antes de desenhar, escreva a passagem com `../nex-direcao/references/cena.md`: o que a pessoa quer, o que está em risco, o que muda por causa do que ela fez e o que fica pronto. Uma sequência de cliques sem isso é manual. Cada nome de menu, botão e campo vem de algo que você viu.

```bash
nex() { python3 "<pasta base desta skill>/scripts/nex.py" "$@"; }   # repita esta linha em cada chamada do terminal
```

## 1. Telas e ações

Leia a fala e monte uma tabela: trecho dito, tela, ação, palavra em que a ação cai, fonte. Só entra tela quando a fala trata dela, e várias ações seguidas podem viver na mesma tela.

## 2. Fontes, nesta ordem

1. Material do usuário (prints, gravação, acesso que ele mesmo mostra).
2. O produto público atual (página aberta).
3. Documentação oficial e central de ajuda (nomes exatos, ordem dos passos, imagens).
4. Outras imagens públicas, só para conferir.

```bash
nex telas captura https://ajuda.exemplo.com/passo <projeto>/telas/cap/passo   # foto, textos, cores, posições e imagens
nex telas captura https://exemplo.com <projeto>/telas/cap/site --celular
nex telas logos shopify whatsapp --pasta <projeto>/telas/logos                # logos oficiais (svgl e Simple Icons)
```

- A captura acrescenta a página em `telas/cap/fontes.md`. Complete com o que você viu e abra as imagens antes de escrever.
- Tela atrás de senha vem do usuário. Site que recusa o acesso automático fica como "não visto", sem insistir.
- **Sistema famoso atrás de login:** procure tutoriais e centrais de ajuda públicas de empresas que ensinam a integrar com ele; trazem prints com os nomes exatos. Confira em duas fontes e recrie em `reconstrucao`.
- **Logo é sempre o real.** Se não estiver no comando acima, pegue no site da marca. Ele fica no projeto do usuário.

Faltou uma tela? Pergunte uma vez, com sugestão: "Não vi a tela X. Manda um print? Se não, faço um esquema simplificado."

## 3. tela.json

Consulta: `references/tela.md` tem o formato e todas as peças; `references/exemplo.json` roda como está.

Cada tela declara `fonte`, `data`, `idioma`, `modo` e `confirmados`. O cursor só mexe no que está em `confirmados`.

| Modo | Quando | Como |
|---|---|---|
| `captura` | há foto boa da tela | peça `foto`: a imagem real, com campo, botão e chave recriados por cima |
| `reconstrucao` | precisa digitar, rolar, abrir lista ou aproximar muito | HTML nosso com os textos, a disposição e as cores do produto |
| `esquema` | a aparência não foi vista | só o elemento confirmado, de perto e bem acabado; `conferir` avisa e você repete o aviso ao usuário |

O que não foi visto não é desenhado. Dado de exemplo tem cara de exemplo (Loja Aurora, Cliente A, #1001). Número, resultado e depoimento, só os que existem na fonte.

## 4. Atuação e câmera

- **O resultado pode vir antes:** o celular bloqueado, a notificação chega, o toque abre a conversa (`bloqueio` + `tocar`). No fim, a mesma cena se completa.
- **O que liga dois sistemas fica à vista** (`fio`) e é retomado enquanto a ligação está sendo feita: copiar aqui, colar ali.
- **A luz acompanha o olhar:** a câmera chega e o item ganha um contorno fino; `contornar` aponta sem clicar.
- Abra no todo, aproxime o grupo inteiro (`focar`) e siga a ação. Cada ação se prende a uma palavra (`"em": "salve"`). Câmera parada entre um assunto e outro.
- **Troca de tela:** `fundir` ou `deslizar`; `nascer` quando a janela sai do botão; `virar` só quando mudou de sistema.

A tela não toca som. O comando escreve `eventos.json` com os momentos de clique e digitação; som de verdade entra depois, da biblioteca, e a maioria das ações fica sem.

## 5. Conferir e olhar

```bash
nex telas conferir <projeto>/telas/tela.json [--palavras <projeto>/longo/fala/palavras.json]
nex telas folha    <projeto>/telas/tela.json <projeto>/telas/folha.jpg
nex telas video    <projeto>/telas/tela.json <projeto>/telas/amostra.mp4 [--voz fala.wav]
```

`conferir` para se faltar fonte, se o cursor tocar em algo não confirmado ou se a letra em foco ficar abaixo de 34 px. Depois olhe a folha ao lado da fonte: nada cortado, contorno em cima do alvo, lista inteira visível. Mostre de 5 a 7 segundos ao usuário antes do vídeo inteiro.

Sem a voz pronta, ponha `"fala"` no `tela.json` (tempos estimados). Com a voz, use `--palavras`.

## 6. No vídeo

- **Longo:** `nex telas cena <projeto>/telas/tela.json <projeto> --id passo-webhook` grava `longo/cenas/passo-webhook.js`. Na direção, a cena leva o mesmo id, `"tipo": "tela"` e `"sob_medida": true`. Uma tela também pode atravessar cenas como objeto (`references/tela.md`).
- **Curto:** `"formato": "9:16"` no `tela.json`, `nex telas video` e o MP4 entra no roteiro como `{"cena": "clipe", "arquivo": "midia/tela.mp4"}`.

Você não ouve o resultado: diga ao usuário o que falta ele ouvir.
