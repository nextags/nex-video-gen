// TROQUE AQUI o conteudo de cada video. O resto (cenas.js) nao muda.
window.DADOS = {
  video: 'apresentador',            // id da midia:  nex.py recorte <projeto> video.mp4 apresentador
  dur: 5,
  // gatilhos = palavra da fala que dispara cada parte; o numero e o segundo usado se a palavra nao existir
  gatilhos: { dois: ['em', .9], viragem: ['para', 2.36], fim: ['um', 3.12], aviso: ['cliente', 3.38] },
  um: 'PENSE',                                                        // palavra gigante de abertura
  dois: { pequena: 'em tudo o que', grande: 'VOCÊ FAZ', final: 'HOJE', tempos: ['em', 'você', 'hoje'] },
  viragem: { pequena: 'para', grande: 'conquistar' },
  fim: { pequena: 'um novo', grande: 'CLIENTE' },
  aviso: { app: 'MENSAGENS', titulo: 'Nova mensagem', texto: 'Oi! Quero saber mais.', logo: null, fundo: '#25d366', depois: { titulo: 'Mais uma mensagem', texto: 'Tem horário amanhã?' } },
  // 4 icones: 2 atras da pessoa, 2 na frente. logo: 'img/arquivo.svg' (null = desenho generico)
  icones: [{ logo: null, fundo: '#fff' }, { logo: null, fundo: '#fff' }, { logo: null, fundo: '#fff' }, { logo: null, fundo: '#fff' }],
  // enquadramento: quanto o video desce (px) em cada parte, para sobrar lugar para a palavra atras da cabeca
  descer: { um: 290, viragem: 345, fim: 440 }
};
