#!/usr/bin/env python3
"""Lancador: acha o motor do nex-video-gen (pasta motor/) e repassa o comando para ele.
Este arquivo e igual em todas as skills do nex-video-gen. Uso:  python3 scripts/nex.py <comando> ..."""
import os
import subprocess
import sys


def candidatos():
    if os.environ.get('NEX_VIDEO_GEN_HOME'):
        yield os.environ['NEX_VIDEO_GEN_HOME']
    d = os.path.dirname(os.path.realpath(__file__))
    while True:
        yield d
        cima = os.path.dirname(d)
        if cima == d:
            break
        d = cima
    casa = os.path.expanduser('~')
    for p in ('nex-video-gen', os.path.join('.claude', 'nex-video-gen'), os.path.join('Documents', 'nex-video-gen')):
        yield os.path.join(casa, p)


for raiz in candidatos():
    motor = os.path.join(raiz, 'motor', 'nex.py')
    if os.path.exists(motor):
        sys.exit(subprocess.call([sys.executable, motor] + sys.argv[1:]))
sys.exit('ERRO: nao achei o motor do nex-video-gen (a pasta "motor" com nex.py).\n'
         'As skills do nex-video-gen precisam ficar dentro do repositorio/plugin, ao lado da pasta "motor".\n'
         'Conserto: instale o plugin inteiro, ou aponte a variavel NEX_VIDEO_GEN_HOME para a pasta do repositorio.')
