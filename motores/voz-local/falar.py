"""Voz local (Kokoro) num processo so dela: roda no Python em que a voz foi instalada, que pode nao ser o do motor.
Uso:  python falar.py <pasta do modelo> <voz> <velocidade> <saida.wav>      (o texto entra pela entrada padrao, em UTF-8)"""
import sys

import soundfile
from kokoro_onnx import Kokoro

modelo, voz, vel, saida = sys.argv[1:5]
texto = sys.stdin.buffer.read().decode('utf-8')
amostras, sr = Kokoro(f'{modelo}/kokoro-v1.0.onnx', f'{modelo}/voices-v1.0.bin').create(texto, voice=voz, speed=float(vel), lang='pt-br')
soundfile.write(saida, amostras, sr)
