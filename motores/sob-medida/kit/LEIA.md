# Kit de edição do motor sob medida

Vídeo em camadas, pessoa recortada, tipografia, câmera, interface, acabamento e efeitos. Mesma API do motor (`NEX.cena`, `NEX.quando`); os tempos são em segundos da cena e tudo é função do tempo.

## Preparar a mídia (antes do render)

```sh
python3 motor/nex.py midia   <projeto> video.mp4 apresentador     # só os quadros
python3 motor/nex.py recorte <projeto> video.mp4 apresentador     # quadros + pessoa recortada
python3 motor/nex.py recorte <projeto> video.mp4 apresentador --manter objetos.json   # microfone, mesa...
```

- `<projeto>` é o projeto (com o estúdio sob medida aberto) ou uma pasta que tenha `web/`.
- O recorte automático usa o Vision e só existe no Mac (precisa de `swiftc`). Em outro sistema: `--mascara mascara.mp4` ou `NEX_RECORTADOR="comando {entrada} {saida}"` (a máscara tem a mesma duração do vídeo; o `NEX_RECORTADOR` e o uso fora do Mac não foram testados).
- O Vision separa só a pessoa. O que está parado na frente dela vai em `--manter`: JSON com polígonos em px do vídeo, `[[[x,y],...], ...]`.

## A pessoa na sala

```sh
nex.py pessoa cenario <projeto> --camadas --formato 9:16     # a pessoa tratada e a sala, separadas, em pessoa/camadas/
nex.py estudio <projeto> sobmedida                           # abre com ela na sala, no enquadramento certo e em sincronia com a voz
```

Sem `--formato`, vale a proporção do `brief.json`. A voz do projeto precisa ser a da gravação (`nex.py audio <projeto> pessoa/base.wav`). Mudou o corte da fala? Rode `--camadas` de novo: o estúdio e o render param enquanto a imagem for do corte antigo. Num estúdio que já estava aberto, o comando diz as linhas que faltam no `index.html`. Em `cenas.js`, acrescente só a ideia:

```js
const sala = NEX.naSala(raiz, { camera: [{ t: 0, plano: 'aberto' }, { t: 5.2, plano: 'medio' }] });
sala.palavra('rápido', { t: 1.5, sai: 4.6 });                      // na parede, sob a luz da sala, com a cabeça na frente
NEX.el('img', '', null, sala.atras).src = 'img/caixa.png';         // no ar, atrás dela
NEX.el('img', '', null, sala.frente).src = 'img/ficha.png';        // na frente do corpo
```

- `camera`: planos `aberto`, `medio` e `perto`; `d` é a duração do movimento (0 = corte seco) e `lado` (-1 a 1) leva a pessoa para um lado e abre espaço no outro. O motor resolve a altura dos olhos, o pé do quadro e o limite de nitidez, respira devagar e acompanha a cabeça.
- `sala.parede` aceita qualquer elemento. As coordenadas são as do quadro no primeiro enquadramento; a câmera leva tudo junto, cada camada na sua profundidade.
- `sala.palavra(texto, {t, sai, x, y, tam, largura, desfoque, css})`: o tamanho e o tempo já vêm certos; use no plano `aberto`, porque nos outros a cabeça a esconde. Até 5 palavras diferentes no vídeo. Se a cena puser luz atrás dela e a letra sumir, o rascunho avisa o segundo: tire a luz dali, ou mude `x`, `y` ou a cor (`css`).
- A legenda do motor fica no peito, numa altura só, abaixo do ponto mais baixo a que o queixo chega na cena.
- `sala.onde(t, true)` dá `{rosto, maos}` no segundo `t` da cena, em `[x, y, largura, altura]`, para pôr algo perto da mão.
- O rascunho avisa com `[nex]` o segundo em que algo cobre o rosto, em que sobra vazio no pé ou em que a palavra não dá para ler.

## Funções

| Função | O que faz | Exemplo |
|---|---|---|
| `NEX.video` | toca um vídeo na cena, quadro exato (`corte`, `velocidade`, `zoom`, `foco`, `estende`); o áudio do arquivo entra junto no filme (`som:false` descarta) | `NEX.video(raiz,'a',{corte:1,velocidade:.5})` |
| `NEX.pessoa` | a mesma imagem só com a pessoa | `NEX.pessoa(raiz,'a')` |
| `NEX.texto` | entrada por letra, palavra ou linha, com máscara; `*palavra*` troca a fonte | `NEX.texto(raiz,'um *novo* cliente',{t:1,por:'palavra',mascara:true})` |
| `NEX.gigante` | palavra ajustada à largura | `NEX.gigante(raiz,'PENSE',{largura:980,y:220,classe:'nx-metal'})` |
| `NEX.ajustar` | ajusta o corpo de um texto à largura | `NEX.ajustar(el,900,160)` |
| `.nx-metal` `.nx-volume` `.nx-contorno` | metal, extrusão e contorno | `classe:'nx-volume'` |
| `NEX.numero` | número que rola dígito por dígito | `NEX.numero(raiz,'1.250',{t:.5})` |
| `NEX.camera` | aproximação com curva, impactos e profundidade por camada | `NEX.camera(raiz,[[fundo,1],[frente,1.4]],{chaves:[{t:0,s:1},{t:2,s:1.1}],impactos:[{t:1}]})` |
| `NEX.empurrao` | a camada que entra empurra a que sai | `NEX.empurrao(raiz,a,b,2,{dir:'cima'})` |
| `NEX.janela` / `NEX.cartao` | janela com barra (`.corpo`) e cartão | `NEX.janela(raiz,{x:80,y:200,w:900,h:600,titulo:'Chat'})` |
| `NEX.campo` | campo que digita | `NEX.campo(raiz,'olá',{x:80,y:900,t:1})` |
| `NEX.botao` | botão que afunda no clique | `NEX.botao(raiz,'Enviar',{x:80,y:1000,w:240,h:90,cliques:[2]})` |
| `NEX.cursor` | cursor com nome, caminho em curva e anel no clique (`lado:'esquerda'`) | `NEX.cursor(raiz,'CORTE','#ffd23f',[{t:0,x:0,y:0},{t:1,x:500,y:900,clique:true}])` |
| `NEX.linhaDoTempo` | trilhas, blocos e agulha | `NEX.linhaDoTempo(raiz,{x:46,y:1406,w:908,h:150,dur:5,trilhas:[{nome:'A',cor:'#fc0'}],blocos:[{trilha:0,de:1,ate:3}]})` |
| `NEX.icone` | ícone de app com SVG sem deformar | `NEX.icone(raiz,'img/logo.svg',{x:90,y:600,tam:180,t:1})` |
| `NEX.notificacao` | notificação com ricochete | `NEX.notificacao(raiz,{x:70,y:1380,w:875,titulo:'Nova mensagem',texto:'Oi!',logo:'img/logo.svg',t:2})` |
| `NEX.cor` | filtro por trecho (preto e branco etc.) | `NEX.cor(el,[{de:2,ate:3,filtro:'grayscale(1)'}])` |
| `NEX.brilho` | contorno brilhante no recorte (aplique no pai da pessoa) | `NEX.brilho(pai,3,{cor:'#fff',halo:'#5cf'})` |
| `NEX.grao` | grão de filme com semente | `NEX.grao(raiz,{forca:.06})` |
| `NEX.fita` | fita que passa por trás e pela frente: órbita, ou caminho livre que entra e sai (`pontos` [x,y,z], `sai`) | `NEX.fita(atras,frente,{t:2,pontos:[[-200,500,-1],[540,1200,-1],[1300,1400,1]],sai:3})` |
| sombra | pelo CSS do formato | `filter: drop-shadow(0 18px 30px #0008)` |
| `NEX.mover` | entrada e saída genérica de qualquer elemento | `NEX.mover(el,0,{entra:1,sai:3,dy:120})` |
| `NEX.aoTempo` | sua função a cada quadro | `NEX.aoTempo(el,t=>{...})` |
| `NEX.p` `NEX.E` `NEX.chaves` `NEX.por` `NEX.sorte` | progresso, curvas, chaves, transformação e acaso com semente | `NEX.p(t,1,.3,NEX.E.ricochete)` |
| `NEX.som` | marca um momento de som (`window.SONS`, vira `eventos.json`) | `NEX.som(raiz,1.2,'pop',.5)` |
| `NEX.borrar` | marca movimento rápido para o borrão | `NEX.borrar(raiz,1.2,.2)` |

`NEX.mover`, `NEX.texto`, `NEX.camera`, `NEX.cursor`, `NEX.fita`, `NEX.icone` e afins já registram som e borrão.

## A página

Carregue `kit/kit.css`; depois do GSAP e de `words.js`: `midia/midia.js`, `base.js`, `kit/nucleo.js`, `kit/midia.js`, `kit/texto.js`, `kit/camera.js`, `kit/interface.js`, `kit/acabamento.js`, `kit/lugar.js` (só com a pessoa na sala) e as cenas. Chame `NEX.pronto()` depois de carregar as fontes (senão a largura sai errada):

```js
Promise.all([...document.fonts].map(f => f.load())).then(() => NEX.pronto());
```

## Render

`node render.mjs video saida.mp4 [fps]`, com `--tamanho 1920x1080` (padrão 1080x1920), `--de 1 --ate 4`, `--largura 540`, `--fps 60`, `--paginas 3`, `--borrao 6` (0 desliga). O borrão é a média de subquadros (obturador de 180°) só nos intervalos marcados.
