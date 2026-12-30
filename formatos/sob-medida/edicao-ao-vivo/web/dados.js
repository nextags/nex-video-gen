// TROQUE AQUI o conteudo de cada video. O resto (cenas.js) nao muda.
window.DADOS = {
  video: 'apresentador',            // id da midia:  nex.py recorte <projeto> video.mp4 apresentador
  dur: 5,
  titulo: ['A IA EDITOU', 'ESTE *VÍDEO*'],
  subtitulo: 'enquanto eu tomava café',
  rotulos: { cru: 'CRU', pronto: 'pronto ✓' },
  legendas: ['Pense', 'em tudo o que', 'você faz hoje', 'para conquistar', 'um novo cliente'],
  // cada clique acontece na palavra falada (o numero e o segundo usado se a palavra nao existir)
  cliques: { corte: ['em', .8], texto1: ['você', 1.44], texto2: ['hoje', 1.9], cor: ['para', 2.36], texto3: ['conquistar', 2.58], efeito: ['um', 3.12], texto4: ['cliente', 3.38], volta: [null, 4.22] },
  palavras: ['VOCÊ', 'HOJE', 'CONQUISTAR', 'CLIENTE'],          // vao atras da pessoa nos cliques de texto
  // enquadramento do video editado (px dentro da janela de 722x910): largura, x, y, foco e zoom do corte
  quadro: { w: 880, x: -62, y: 85, foco: [353, 290], zoom: 1.26 }
};
