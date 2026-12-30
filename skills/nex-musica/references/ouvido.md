# Como a análise ouve, e o que pode usar

| Parte | Com o quê | Licença (código / pesos) | Sem ele |
|---|---|---|---|
| batida, golpes, energia | librosa | ISC / sem modelo | obrigatório |
| batida e primeiro tempo | beat_this (CPJKU), modelo `final0` (~80 MB) | MIT / MIT, declarado no repositório; o repositório avisa que parte do treino tem direitos de terceiros | o primeiro tempo sai da harmonia e do grave: confiança menor |
| voz e instrumental | openunmix, pesos `umxhq` | MIT / MIT (Zenodo 3370489); treinado no MUSDB18-HQ, conjunto de uso acadêmico | sem separação nem letra |
| letra | faster-whisper `small` | MIT / MIT | sem letra |
| profundidade da foto | Depth Anything V2 **Small** (`nex preparar --foto`) e onnxruntime | Apache-2.0 / Apache-2.0; MIT | planos simples: embaixo mais perto que em cima |

**Não usar:** Depth Anything V2 Base, Large e Giant (CC BY-NC: não comercial), `umxl` (padrão do openunmix, CC BY-NC-SA: não comercial), modelos do madmom (não comerciais), pesos do Demucs (licença dos pesos sem declaração clara).

```bash
python3 -m pip install torch openunmix faster-whisper soxr einops rotary-embedding-torch
python3 -m pip install --no-deps https://github.com/CPJKU/beat_this/archive/main.zip
```

O andamento é o que melhor encaixa nos ataques da faixa inteira, entre o detectado e o dobro, a metade, 2/3 e 3/4 dele. Se dois encaixam igual, o motor grava um `confere-<bpm>bpm.mp3` de cada: pergunte em qual o clique cai na batida.

Limites: compasso diferente de 4/4 é pouco testado; faixa sem salto de energia sai com virada de confiança baixa; verso e refrão são nomes pela energia; letra cantada erra muito.
