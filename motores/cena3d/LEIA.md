# cena3d: câmera, luz e matéria

Cada quadro é a média de 40 fotos com lente, obturador e sol de verdade. Medidas em metros, tempo em segundos do plano. Onde há `t =>`, vale também um valor fixo.

```
nex.py estudio <projeto> cena3d              abre o estúdio com voz, tempos, legenda e som; web = <projeto>/estudio/sobmedida/web
node cena3d.mjs buscar textura|ceu|modelo "wood" --saida x.jpg   (em inglês; cada miniatura leva o nome)
node cena3d.mjs baixar web                   traz o que os planos citam (vídeo longo: <projeto>/longo); depois roda sem internet
node cena3d.mjs video web arquivo.mp4 id     vídeo para tela
node cena3d.mjs conferir web 0,1.5 --saida x.jpg   rascunho e avisos, com peça e segundo: assunto cortado, estouro, metal preto, cena escura
```
Fotos, rascunho, amostra e render: os comandos de sempre do nex, com o motor `cena3d`. O quadro segue a proporção do projeto. Sem o nex: `node cena3d.mjs abrir web`.

**A fala manda:** `NEX.quando('palavra', vez, reserva)` é o segundo do filme em que ela é dita.

**Vídeo longo:** em `longo/cenas/<id>.js`, `c.cena3d(async (p, k) => {...})`; `k` traz o que aqui se importa. Exemplo: `motores/longo/exemplo-3d/`.

```js
// web/planos/1.js, importado em web/filme.js
import { plano, materia, chao, modelo, vista } from '../cena3d/cena3d.js';
plano('nome', 0, 4, async p => {            // início e fim no filme
  await p.mundo({ ceu, fundo });            // primeiro, sempre com await
  p.sol({ de, cor });
  p.por(chao(await materia('...')), objeto);
  p.camera({ lente, foco, trilho });
  p.cadaQuadro(t => { objeto.rotation.y = t; });
});
```

**Antes de escrever, decida:** qual objeto real prova a frase; onde ele está; de que lado vem a luz; duas cores do assunto; o que muda do primeiro ao último quadro.

## Lugar e luz
- `await p.mundo({ceu:'hdri'|['#topo','#horizonte','#chão'], fundo:'ceu'|'#cor'|['#cima','#baixo'], luzCeu:1, giro})`: a cor do fundo sai na tela como pedida. Fundo escuro vira faixa preta quando a câmera desce: ponha `parede` ou `ciclorama` atrás.
- `p.sol({de:[x,y,z]|'ceu', cor, forca:4, suave:1, recorte})`: suave em graus (5 = nublado); recorte `'janela'|'persiana'|'folhas'` ou `{tipo,tam,dist}`.
- `p.painel({de, olha, tam:[l,a], cor, forca})` refletor; `p.contorno({cor,forca,lado:1|-1})` descola do fundo; `p.lampada({em,cor,forca,alcance})`. Com `so:peça` ou `so:[peças]`, a luz vale só para elas.
- `p.nevoa({cor,densidade:.25,raios:1})`, `p.poeira({area,em})`.
- `p.filme({clima:'clara'|'media'|'escura', exposicao:'auto+0.5', satura, contraste, brilho, sombras:'#', luzes:'#', escuro:true})`: `escuro` diz que a noite, o apagão ou o fundo preto é de propósito.

## Câmera
`p.camera({lente:50, abertura:.03, foco:objeto, trilho:[{t:0,de,olha,foco}, …], mao:.3, segue:{objeto,longe:[x,y,z]}, obturador:.5})`
- lente em mm: 24 abre, 50 natural, 85 fecha. abertura: 0 tudo nítido, .03 retrato, .07 macro.
- `...vista(objeto|[objetos], [direção], ocupa:.65, lente, {sobe,lado})` calcula `de` e `olha` para o assunto ocupar a fração do quadro. Use em cada ponto do trilho; acima de 1 corta.
- `de: recuo({alvo,direcao,de:.5,ate:200,t,dura})` afasta de centímetros a centenas de metros.

## Matéria
- `await materia('nome', {tamanho, cor, relevo:1, molhado:0, veio:'em pé'|'deitado'})`: textura completa; `.molhado(v)` anima. `cor` tinge, `tinge:1` troca; `.tinta('#cor')` anima.
- `fosco(cor)`, `esmalte`, `plastico`, `metal('latao'|'cobre'|'ouro'|'aco'|'prata'|'bronze'|'ferro'|'cromo'|'#cor',{gasto:.35,escovado,rugoso})`, `papel`, `tecido`, `organico(cor,{translucido})` (pele, fruta, massa, cera), `luminoso(cor,forca)`. Opções: `{manchas,granulo,poros:{tam,funda},cima:'#cor'}`; `.poros(v)` e `.cima(v)`, de 0 a 1, animam furos e a cor que nasce no topo (tostar).
- `vidro({fino:true})` copo; `vidro({espessura,redondo:true})` bola; `agua({cor,funda,redondo})`; `gelo({tam,turvo})` para o que fica dentro da água ou de vidro grosso. `textura`, `imagem`, `portal` são de uso interno.

## Peças
Base em y=0; `{centro:true}` centra.
- `caixa([l,a,p],mat,{chanfro})`, `esfera(r,mat)`, `cilindro(r,h,mat)`, `torno([[raio,altura],…],mat)`, `tubo(pontos,r,mat)`, `massa(r,mat,{irregular,estica:[x,y,z],assenta})`, `silhueta(s=>desenho,espessura,mat)`, `peca(geometria,mat)`
- `cortar(malha, matDentro, {eixo:'z',onde:0,borda:{larg,cor}})` mostra o interior, voltado para o lado positivo do eixo.
- `deslocar(malha,quanto)` dá relevo real, em metros, a peça feita com `materia`.
- `chao(mat,{lado:20,relevo})` derrete no fundo; `.alturaEm(x,z)`. `parede(mat,{largura,z})`, `ciclorama(mat)`.
- `await modelo('nome'|'x.glb', {altura|maior, giro, parte})`
- `p.mar({cor,onda:.4,escala:3})`, `.alturaEm(x,z,t)`

## Ação
- `await p.cair([objetos],{t,quique,obstaculos:[…]})`: posicione no alto, eles assentam.
- `await p.quebrar(malha,{t,pedacos,ponto,oco,monta:true})`
- `p.jato({de,para,material,t,ate,n,forca,abre,tam})`: material `'po'|'poeira'|'farinha'|'cacau'|'giz'|'cinza'|'serragem'|'talco'` flutua; `p.nuvem({em,cor,tam,sobe,denso,t})` vapor (t negativo já começa cheio), `p.particulas(n,mat,(t,i,r)=>[x,y,z,tam])`
- `await p.enxame({forma:{texto,fonte}|{foto}|{malha}, de, tam, material})`
- `p.multidao(objeto,n,{onde:{grade:[c,l],passo}|{disco}|fn, cores, anima:(t,i,r,[x,y,z])=>({y,giro,escala})})`
- `p.corda({de,ate,folga,material,solta})`, `p.encher({perfil,nivel:t=>altura,material,jorro})`

## Texto, tela, pessoa
- `await letra('TXT',mat,{fonte,altura,espessura})`, `await placa(txt,mat,{tam,fonte,cor})`, `await etiqueta(txt,{tam,raio})`, `await p.fita(txt,pontos,{larg,cor,ate})`, `desenho(l,a,ctx=>{})`, `escrito`. Fontes em `web/fonts`.
- `await p.tela({video|foto|tex, tam, brilho, ilumina:40})`: `ilumina` é quanto a tela clareia a sala.
- **Gente** aparece por mão, sombra, vulto ou gravada; nunca corpo de formas simples, nem desfocado.
- `p.pessoa('id',{altura:1.75,luz:.7})`: recorte em `midia/id/p`; esconda a base atrás de uma mesa.
- `p.vulto({em:[x,y,z], dist:.7, pose:'parado'|'batendo'|'mao'|'telefone'|'andando', cabelo:'curto'|'longo'|'coque'|'bone', passa})`: sombra na parede de alguém fora do quadro; `em` é o pé da parede, `passa` o segundo em que cruza `em`. Com `vidro:[l,a]` (e `canelado:.03`, `longe`, `luz`, `roupa`) devolve a folha de vidro fosco com a pessoa atrás: ponha com `p.por`.

## Passagem
- `p.marca('nome',objeto)` nos dois planos e `plano(id,a,b,fn,{casa:{com:'plano',de:'nome',para:'nome',dura:.7}})`: entra no mesmo lugar, tamanho e velocidade.
- `p.atravessa(malha,'próximo plano',dura)`; `{funde:.3}`.

## Ajudas
`E.sai|entra|vai|macio|mola`, `p` (progresso: `p(t,início,duração,E.sai)`; importe como `p as prog`), `passo(a,b,x)`, `mistura(a,b,k)`, `prende`, `sorte(semente)`, `onda(t,i)`, `ruido3`, `nuvem3`, `centro(o)`, `raio(o)`, `cor`, `V`, `THREE`, `filme`.

## Três combinações
1. **Macro quente:** lente 85, abertura .06, contorno, vapor, fundo escuro.
2. **Fim de tarde:** sol baixo com persiana, poeira, parede com textura, lente 45.
3. **Escala:** `recuo` + `multidao` + névoa; um é diferente.

## O que custa tempo
- Esquecer `await` em `materia`, `modelo`, `letra`, `mundo`.
- Textura fora de escala: `tamanho` é quantos metros ela cobre.
- Luz de frente achata: ponha o sol de lado ou atrás.
- Luz toda de uma cor vira mancha: a principal quase branca, a cor só no contorno.
- Superfície lisa parece plástico: prefira `materia`, `poros` ou `granulo`.
- Quadro em pé é estreito e objeto pequeno some: use `vista`, com ocupa de .8 a 1.
- `Math.random` ou relógio quebram o render: use `sorte` e `t`.
- Peça flutuando: use `cair` ou `alturaEm`.
- **Placa de vídeo:** é o limite do render (final: .2 a .8 s por quadro num Mac M5). Sem placa, 3 a 15 s e metade da resolução: serve para conferir.

Modelos livres: Poly Haven (pelo nome), Quaternius, Kenney, Smithsonian 3D, NASA. Confira cada licença; créditos em `materiais.md`.
