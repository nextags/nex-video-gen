"""Roda os testes em paralelo, um processo por teste:  python3 motor/testes/rodar.py"""
import os
import subprocess
import sys
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

AQUI = Path(__file__).resolve().parent


def ids(s):
    for t in s:
        yield from ids(t) if isinstance(t, unittest.TestSuite) else [t.id()]


def um(nome):
    t = time.time()
    r = subprocess.run([sys.executable, '-m', 'unittest', nome], cwd=AQUI, capture_output=True, text=True)
    return nome, r.returncode, time.time() - t, r.stderr + r.stdout


if __name__ == '__main__':
    comeco, falhou = time.time(), 0
    sys.path.insert(0, str(AQUI))
    nomes = list(ids(unittest.defaultTestLoader.discover(str(AQUI))))
    with ThreadPoolExecutor(os.cpu_count() or 4) as ex:
        for nome, cod, seg, texto in ex.map(um, nomes):
            if cod:
                falhou += 1
                print(f'===== {nome} ({seg:.1f}s) =====\n{texto.strip()[-3000:]}')
    print(f'\n{len(nomes)} testes, {falhou} com falha, {time.time() - comeco:.1f}s')
    sys.exit(1 if falhou else 0)
