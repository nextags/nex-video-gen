# Exemplo: carrinho abandonado

Um projeto completo de modelo (produto fictício), sem áudio. Para ver o vídeo dele:

```bash
mkdir -p nex-videos && cp -r exemplos/carrinho nex-videos/exemplo-carrinho
python3 motor/nex.py validar nex-videos/exemplo-carrinho
python3 motor/nex.py sincronizar nex-videos/exemplo-carrinho --estimar   # tempos de leitura, sem voz
python3 motor/nex.py quadros nex-videos/exemplo-carrinho                 # fotos de conferência
python3 motor/nex.py render nex-videos/exemplo-carrinho                  # saida/video.mp4 (mudo)
python3 motor/nex.py quadros nex-videos/exemplo-carrinho --formato pop   # o mesmo vídeo em outro formato
```

O depoimento do exemplo é inventado porque o produto é inventado. Em vídeo de verdade, a cena `prova` só leva depoimento real.
