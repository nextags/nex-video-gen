---
name: nex-canal
description: Aprende a cara de um canal do YouTube (pelo link do canal, por alguns vídeos ou do zero) e guarda cores, letras, tipos de cena, ritmo e jeito de roteiro, para todo vídeo novo sair com a mesma cara sem ficar repetido. Use quando o usuário disser "quero vídeos no estilo desse canal", "modela esse canal", "cria a identidade dos meus vídeos", "guarda esse estilo", antes de um vídeo longo de um canal já criado, para conferir se um vídeo pronto está no estilo, e quando corrigir algo que talvez valha para todos os próximos.
---

# nex-canal

```
 link do canal · links · arquivos · nada
        │
        ▼  estudar (mede e monta folhas com o tempo marcado)
   você OLHA as folhas ──► canal.md · regras.md · cenas/ · roteiro.md · estilo.json
        │
        ▼  uma pergunta: cores da referência ou da marca dele?
   folha-de-estilo.html ──► usuário aprova ──► modo automático liberado
        │
        ▼  em cada vídeo: ler o projeto antes, conferir depois, anotar em videos.md
```

```bash
nex() { python3 "<pasta base desta skill>/scripts/nex.py" "$@"; }   # repita esta linha em cada chamada do terminal
```

**O canal dá a cara; a cena vem do assunto.** Cor, letra, luz, ritmo e jeito de falar saem daqui. O que acontece em cada vídeo sai do `CENA.md` dele (`../nex-direcao/references/cena.md`); nunca copie a cena de um vídeo do canal para outro assunto.

Os canais ficam em `./canais/<nome>/`, junto dos projetos do usuário e fora do repositório: as referências são material de terceiros e ficam só na máquina dele.

## 1. Criar ou retomar

Rode `nex canal ver`. Canal já **aprovado**: leia `canal.json`, `canal.md`, `regras.md`, `estilo.json`, `cenas/catalogo.json`, `roteiro.md` e `videos.md` e siga direto. O que o canal define (cores, fontes, cenas, ritmo, abertura, CTA, voz, personagem) já está decidido.

Canal novo: uma pergunta. "Tem um canal ou vídeos que você quer como referência? Mande o link do canal (melhor), 3 a 5 links ou os arquivos. Se não tiver, eu crio um estilo com você."

| O que chegou | Comando |
|---|---|
| Link do canal | `nex canal estudar <nome> <link> --so-escolher`, mostre os escolhidos e o motivo; com o "ok", rode sem `--so-escolher` |
| Links ou arquivos | `nex canal estudar <nome> <a> <b> <c>` |
| Nada | pergunte o assunto, para quem e o estilo (uma por vez, com sugestão); `nex canal novo <nome> --base <estilo>` |

Estilos: `mesa-de-papel` (papel recortado: quantidade, dinheiro, hábito, passo a passo) e `linha-acesa` (giz no escuro: causa, como funciona) já trazem letras, peças e movimento, explicados no `formatos/sob-medida/<nome>/FORMATO.md`; `claro`, `escuro` e `vivo` são só cor e letra.

Vários vídeos em paralelo: rode um `estudar <nome> <link> --so-medir` por processo e depois um `estudar <nome> <links...>` para juntar (o que já foi medido é reaproveitado).

Sem `yt-dlp` o comando diz como instalar; a saída mais simples para leigo é mandar os arquivos. Um vídeo de 15 minutos leva cerca de 1 a 2 minutos.

## 2. Olhar e preencher

Abra **todas** as folhas e `abertura.jpg` de cada referência e leia `falas.txt`. Os números são medidos; o significado é seu. Siga `references/projeto.md`, que tem o formato de cada arquivo.

1. `canal.md`: quem fala, com quem, promessa, tom, o que torna reconhecível.
2. Separe: o que aparece em **todos** os vídeos é sistema (vai em "Sempre"); o que aparece em alguns vai em "Varia"; o que apareceu uma vez por causa do assunto fica de fora. A tabela do `canal.md` já classifica os números e os fundos.
3. `regras.md`: até 15 linhas em "Sempre", "Varia" e "Nunca". Regra concreta, que se confere olhando. Hábito medido entra com a frequência em "Varia" ("corte seco: raro, 0,5 por minuto"); "Nunca" fica para o que quebraria a identidade.
   Escreva também em `canal.md` a seção "## Muda de um vídeo para o outro" e, ao ampliar um estudo de um vídeo para vários, "## O que mudou ao ver o canal inteiro" (entrou em sempre, virou varia, saiu).
4. `cenas/catalogo.json`: um item por tipo de cena, com o segundo do exemplo. O comando tira a foto.
5. `estilo.json`: corrija temas e fontes olhando as folhas (a medição erra cor de vídeo ou tela dentro do quadro) e grave `"ajustado": true`.
6. `roteiro.md`: como abre, como um capítulo puxa o outro, onde e como pede.

Com um vídeo só, diga ao usuário que o estilo ainda é suposição e que mais 2 ou 3 vídeos firmam.

## 3. Marca do usuário por cima

A referência dá o método e a linguagem. Nome, logo, cores, rosto e voz são do usuário. Pergunte **uma vez**: "Uso as cores da referência ou as da sua marca? Sugiro as suas."

```bash
nex canal ver <nome> --cores marca --principal "#0E7C5A" --secundaria "#F2641A"
nex canal ver <nome> --cores referencia
```

Logo e outros arquivos dele vão em `marca/`; anote o caminho em `marca/marca.json`.

## 4. Aprovar a folha de estilo

`nex canal ver <nome>` gera `folha-de-estilo.html` (temas, fontes, cartões, tipos de cena, movimentos, ritmo, regras). Abra, confira você mesmo e mostre. Ajuste o que ele pedir. Com o "aprovado":

```bash
nex canal ver <nome> --aprovar
```

Daqui em diante a **nex-longo** para uma vez só, na prévia do vídeo inteiro. (Um vídeo do canal entregue com a amostra aprovada também aprova o canal, se não faltar nada nele.) Decisões novas que valem sempre vão em `canal.json`, em `decisoes` (ex.: `"voz": "a gravação dele"`, `"duracao": "10 a 12 min"`).

## 5. Em cada vídeo

Antes: leia o projeto e as 3 últimas linhas de `videos.md`; escolha uma abertura e uma cena que não repitam as recentes. O estilo e a marca vão sozinhos para o projeto com `nex longo produzir <projeto> --canal <nome>`.

Depois do render:

```bash
nex canal conferir <nome> <video.mp4> --projeto <pasta do video> --registrar --assunto "..."
```

`DESVIOS` se corrige e confere de novo. `PARA OLHAR` você abre no segundo indicado e julga (vídeo real e tela de produto têm cor própria). Pausa curta de propósito é permitida. Quando o usuário contar como o vídeo foi, escreva na coluna "resultado" de `videos.md`.

## 6. Quando ele corrigir algo

Pergunte: "Vale só para este vídeo ou para o canal todo?" Sugira pela natureza: texto, imagem ou tempo de uma cena é do vídeo; cor, fonte, movimento, ritmo, jeito de abrir ou de pedir é do canal.

- **Só este vídeo:** mude no projeto do vídeo.
- **Canal:** grave no lugar certo (`estilo.json`, `regras.md`, `catalogo.json`, `roteiro.md` ou `canal.json` em `decisoes`), rode `canal ver` e diga em uma linha o que passa a valer. Se `regras.md` passar de 15 linhas, junte duas regras.

Mudança grande de visual pede nova aprovação da folha.

## O que é de quem

A marca, a voz e o rosto são os do dono do canal. Logos, telas e materiais públicos do assunto são usados normalmente. Da referência vêm ritmo, estrutura, lógica de cor e gramática de movimento; as frases, o personagem, a música e as cenas dela ficam na pasta de referências.
