# O que mudou

O plugin não usa número de versão fixo: cada mudança publicada no ramo `main` conta como versão nova, e o botão **Atualizar** do marketplace no Claude (ou `/plugin marketplace update nex-video-gen` no Claude Code) traz a mais recente.

## Próxima versão

**Do pedido ao vídeo**
- A cena vem primeiro: antes do formato e do texto, o Claude decide o que acontece na tela e como uma imagem vira a outra.
- Menos perguntas: só o que o pedido não disse.
- Cores, letras e estilo partem sempre da sua orientação: o pedido, a sua marca, uma referência ou uma direção que você escolhe.
- Rascunho em movimento e amostra de 5 a 7 segundos para aprovar antes do vídeo inteiro.
- `/novo-video` escolhe sozinho o caminho: curto, longo, muitos anúncios, pessoa gravada, referência ou música.

**Novidades**
- Carrossel (`/novo-carrossel`): guarda marca, persona e objetivo, escreve cinco capas e duas versões, mostra o exemplo e gera os cartões pelo Codex/ChatGPT, sem custo de API. O design system fica preso para os próximos.
- Estilo tech no carrossel: peças de interface, ícones e letras prontas para os cartões em HTML, e objeto gerado em fundo transparente que passa na frente do título (`"recorte": true`).
- Funciona no Codex: como plugin (`codex plugin marketplace add nextags/nex-video-gen`) ou numa pasta de vídeos. Lá o comando é `$novo-video`.
- Pasta de vídeos (`nex pasta`): marca, material e vídeos no mesmo lugar, com um `AGENTS.md` que o Claude e o Codex leem. `nex pasta --atualizar` traz a versão nova.
- Vídeo longo para YouTube (16:9), com capítulos, legenda, título, descrição, miniaturas e cortes: `nex-longo` e `nex-roteiro-longo`.
- Canal como projeto: cores, letras e ritmo guardados para os próximos vídeos (`nex-canal`).
- Telas de aplicativo recriadas e animadas (`nex-telas`).
- Pessoa gravada: cortes, voz, cor, recorte e uma sala neutra e desfocada como padrão (`nex-pessoa`). O fundo da gravação fica se você pedir.
- Campanha de anúncios com muitas aberturas, poucos meios e poucos finais (`nex-campanha`).
- Dois estilos com peças prontas, para vídeo curto, longo ou canal novo: Mesa de Papel (papel recortado) e Linha Acesa (giz no escuro).
- Cena 3D com lente, luz, matéria e física (`nex estudio <projeto> cena3d`), também dentro do vídeo longo. Usa um pacote novo: rode `nex preparar` uma vez.
- O estúdio sob medida desenha em 9:16, 16:9 e 1:1.
- Imagem e vídeo por IA, com o preço aprovado item por item ou com um guia para gerar sem chave (`nex-gerar`).
- Edição no tempo da música (`nex-musica`), com clipes ou só com fotos: `nex foto` dá profundidade, luz e movimento a uma foto parada.
- Edição de vídeo gravado, com a referência medida plano a plano e busca de materiais reais (`nex-edicao`).

**Escrita**
- Aberturas ditas em um fôlego, frases ligadas entre si e cinco opções bem diferentes para escolher.
- Com referência, o roteiro recria a surpresa dela em vez de copiar só a forma.

**Som e voz**
- Efeito sonoro só de gravação de verdade: `nex material <projeto> som <busca>` procura no Wikimedia Commons e anota autor e licença.
- Som do lugar (chuva, rua, sala) com volume próprio, separado da música.
- Voz de estúdio em todo vídeo: no Mac, a IA de voz do próprio sistema tira ruído, eco e fundo, e o motor acerta cor do som, volume das frases, "s" e compressão. Vale para voz gravada, importada, gerada, de clipe e de vídeo longo, sem custo e sem enviar a voz para fora. `nex voz-estudio <arquivo>` trata um arquivo avulso.
- O volume não balança mais no meio da música nem da fala, e o áudio final sai em 256 kbps.
- A música abaixa sob a fala do mesmo jeito em todos os tipos de vídeo.
- Depois de gerar a voz, o motor compara o que foi dito com o texto e aponta a palavra e o segundo.

**Mudou**
- No estúdio sob medida a legenda vem desligada; o Claude só liga por conta própria com pessoa falando em vídeo em pé.
- O que o `preparar` baixa e os formatos salvos ficam em `~/.nex-video-gen`: atualizar não apaga.
- O motor não troca um arquivo que você pôs ou editou, a não ser com `--trocar`.
- Voz, imagem e vídeo já pagos não são cobrados de novo sozinhos.

## 2026-12-08
- Formatos novos, prontos pelo roteiro: `dialogo-3d` (conversa em 3D entre a pessoa e a IA) e `nanquim` (história em tinta com letras animadas).
- Voz por personagem em vídeos de diálogo: `nex.py voz --vozes voce=ID,ia=ID`.
- `nex.py validar` confere os campos dos dois formatos; `nex.py estudio <projeto> dialogo-3d|nanquim` abre o estúdio pelo nome.
- Referências novas: barra de qualidade da animação (nex-video) e roteiro para os formatos prontos (nex-roteiro).
- Instalação pelo marketplace, com atualização por um clique.

## 2026-12-07
- Motores extras sob demanda, efeitos sonoros e mixagem, formato sob medida, página de instruções.
