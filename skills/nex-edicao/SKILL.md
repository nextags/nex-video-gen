---
name: nex-edicao
description: Editor-chefe de qualquer vídeo (gravado, animado, gerado ou misto; 9:16, 1:1 ou 16:9; de 5 s a 30 min). Decupa a referência plano a plano, busca os materiais reais (logos, telas, fotos, vídeos, sons), dá a ficha do estilo e compara o resultado com a referência. Use quando o usuário disser "edita esse vídeo", "quero igual a essa referência", "o nosso ficou pior que a referência", "faz uma amostra", "mostra um trecho antes", "melhora a edição", "nível profissional", ou antes de produzir qualquer vídeo que tenha referência ou estilo definido.
---

# nex-edicao

Esta skill cuida do que vem de fora: o vídeo gravado, a referência e os materiais reais. Cena, mapa, rascunho, amostra e revisão são da **nex-direcao**, e valem igual para vídeo gravado.

```bash
nex() { python3 "<pasta base desta skill>/scripts/nex.py" "$@"; }   # repita esta linha em cada chamada do terminal
```

## 1. Vídeo gravado

Parta do arquivo já tratado pela **nex-pessoa**: cortar pausa depois muda todos os tempos. A fala da pessoa é o roteiro. Transcreva para o `roteiro.json`, depois `nex audio <projeto> video.mp4` e `nex sincronizar <projeto>` (sem transcritor os tempos saem estimados: passe `--palavras`). Não mude o que ela disse. No `brief.json`, `"perfil": {"estrutura": "livre"}`: um corte de fala não precisa de hook, body e CTA.

**Pediram só N segundos de uma fala longa?** Escolha o trecho que se entende sem o resto e tem uma virada dentro. Ele abre na afirmação, sem "esse" ou "isso" que dependa do que ficou de fora, e acaba numa frase inteira. Em `longo/fala/corte.txt`, deixe só essas linhas e rode `nex pessoa cortar`. Ouça ou meça cada emenda: o tempo de palavra erra até 0,3 s.

A cena parte do que existe no quadro: o que a pessoa faz com as mãos, para onde olha, o que há em volta. Tire um quadro (`ffmpeg -ss <t> -i video.mp4 -frames:v 1 q.jpg`) e marque rosto, mãos e áreas livres antes de escrever o mapa.

**Enquadramento.** Rosto inteiro, com respiro acima da cabeça e olhos perto do terço de cima; nada sobre ele: nem moldura, nem texto, nem etiqueta. Quem fala é o maior elemento, sem ficar espremido de um lado com vazio no outro.

**Fundo.** A sala é o padrão, e a regra está na **nex-pessoa**, "O lugar atrás dela": com edição, `nex pessoa cenario <projeto> --camadas`.

## 2. Decupar a referência

```bash
nex decupar <projeto> <referencia.mp4> [outra.mp4 ...] [--palavras palavras.json] [--idioma en] [--bloco 120] [--principal]
```

Gera em `referencia/decupagem/<nome>/`: `decupagem.json` (cortes, movimentos, eventos, duração dos planos, palavras, batidas, cores e volume por trecho), `DECUPAGEM.md` e `tira-NN.jpg` (faixa amarela = começo de plano). `--principal` marca a referência do projeto; `--palavras` recebe os tempos da fala dela. Acima de 3 min sai em blocos.

**Abra todas as tiras e escreva primeiro a lógica**, no alto do `DECUPAGEM.md`:

1. O que acontece, em uma frase.
2. O que carrega o filme de uma imagem para a outra.
3. Como cada imagem vira a seguinte, e o que cada virada revela.
4. O que a imagem conta que a voz não diz.

Isso vai para a `CENA.md`. Depois preencha a tabela plano a plano (camadas, entradas, transição, mídia, som), que serve para copiar o estilo: cor, letra, traço, câmera, ritmo. Copiar elementos sem a lógica perde o filme.

O que muda dentro de um plano você marca olhando, com mais quadros (`ffmpeg -ss`). Câmera que revela outra coisa no mesmo espaço não é corte. Batida de baixa clareza é hipótese: siga a fala. Por que funcionou também é hipótese: sem dado de retenção, não afirme a causa.

Sem referência, trabalhe pela cena e pela orientação.

## 3. Estilo

Parte da `orientacao` do `brief.json`; vazia, **nex-briefing**, item 6. A ficha do estilo, com armadilhas e o que conferir, está em `references/especialistas.md` (consulta: leia só a do seu). Estilo sem formato: a **nex-recriar** constrói e escreve a ficha junto. Medidas de letra, legenda, som e cor: `references/oficio-edicao.md` (consulta).

## 4. Materiais reais

Marca, aplicativo, site, pessoa, lugar ou objeto real que o vídeo cita aparece como é. Busque só o nome público; nome de cliente, documento, conversa e produto não lançado ficam locais, com o arquivo do usuário.

```bash
nex material <projeto> logo|icone|foto|video|som|textura|hdri|modelo <busca> [--n 3] [--fonte commons] [--cena 4]
```

Fontes sem chave: svgl, Simple Icons, Wikimedia Commons, Iconify, Poly Haven, ambientCG. Com chave no ambiente: `PEXELS_API_KEY`, `PIXABAY_API_KEY`. `textura` traz cor, relevo e rugosidade numa pasta; `hdri` é a luz de um lugar real; `modelo` é um objeto 3D; os três são CC0. A busca lista os nomes achados: escolha pelo nome. Cada arquivo vai para `midia/` e vira uma linha em `materiais.md`; no estúdio sob medida, copie o usado para `web/img/`. **Abra cada um** e confira se é a coisa certa e a versão atual. Tela de site ou aplicativo: print do usuário ou captura com o navegador da sessão. O que não vier, diga o que faltou e o que entrou no lugar. O que pode e o que fica de fora: `../nex-referencia/references/materiais.md`.

O material entra porque faz parte da cena: a tela é o lugar onde algo acontece, o logo está onde ele estaria. Colar o logo ao lado da frase é slide.

## 5. Som

O motor não cria som: tudo é gravação real, pouca e com motivo (regra na **nex-direcao**, seção 2).

```bash
nex material <projeto> som "rain window"     # Openverse (Freesound em CC0) e Commons; baixa em midia/ e anota a licença em materiais.md
```

Busque em inglês, pelo objeto que faz o barulho. Não achou: Pixabay ou OpenGameArt, com página, autor e licença anotados em `materiais.md`. CC BY pede o nome do autor na descrição do post. Você não ouve: diga ao usuário o que baixou e onde entra.

- **Som de uma ação:** no `eventos.json`, `"arquivo": "midia/som-bicycle-bell-1.ogg"` no segundo em que ela acontece; entra com `--sfx` em `amostra`, `render` e `estudio-render`. Com biblioteca de sons (`nex sons`), peça pelo tipo, em `som_sugerido`.
- **Som do lugar** (chuva, rua, sala): no `brief.json`, `"ambiente": "midia/som-rain-window-1.ogg"` e `"ambiente_volume": 0.2` (0 a 1). Toca o vídeo inteiro, inclusive sob a fala. Gravação quase muda continua muda.
- **Música:** `--trilha musica.mp3`. Desce sozinha sob a fala. Quer silêncio? `Sem música` e o motivo no `EDICAO.md`, fora da tabela.

## 6. Comparar com a referência

```bash
nex amostra <projeto> [motor] --de 0 --ate 6 --ref ref.mp4 --ref-de 12     # amostra-N-tira.jpg: nosso em cima, referência embaixo
nex decupar <projeto> saida/video.mp4                                      # mede o nosso vídeo pronto
```

Compare trechos equivalentes: a mesma lógica está ali? As viradas são entendidas? Só depois, cor, letra e ritmo. Cada diferença vira uma linha: **segundo · o que a referência faz · o que o nosso faz · o prejuízo · a correção**.

## Proporção e duração

Decupagem, materiais e amostra (com `--arquivo`) valem para 9:16, 1:1 e 16:9. O sob medida, com `mesa-de-papel` e `linha-acesa`, desenha nos três; os demais formatos, só em 9:16. O que vier de Remotion ou motor extra volta por `--arquivo` e `nex importar-video`. Fora do 9:16 curto, grave `"perfil"` no `brief.json` (`proporcao`, `duracao`, `voz`, `legenda`, `estrutura`, `tipos_de_cena`). Vídeo longo: uma cena e um mapa por capítulo.
