# Voz local gratuita (opcional)

O motor aceita a voz Kokoro rodando no seu computador: sem custo e sem internet depois de instalada. A qualidade é inferior à da ElevenLabs e a voz soa mais robótica; serve para rascunho e teste.

```bash
python3 motor/nex.py preparar --voz-local
```

O comando instala a voz num ambiente só dela, em `~/.nex-video-gen/voz-local`, sem mexer no seu Python. No fim, ele pede os dois arquivos do modelo (`kokoro-v1.0.onnx` e `voices-v1.0.bin`): baixe na página de releases do projeto kokoro-onnx (https://github.com/thewh1teagle/kokoro-onnx/releases) e ponha na pasta que ele mostrar.

Já tem a voz instalada em outro lugar? Aponte em `~/.nex-video-gen.env`:

```
NEX_KOKORO_PYTHON=/caminho/do/ambiente/bin/python
NEX_KOKORO_DIR=/caminho/da/pasta/com/os/dois/arquivos
NEX_KOKORO_VEL=1.05
```

Uso:

```bash
python3 motor/nex.py voz <projeto> --opcao kokoro-local --voz pf_dora
```

Vozes em português do Brasil do Kokoro v1.0: `pf_dora` (feminina), `pm_alex` e `pm_santa` (masculinas). Se o nome de uma voz não for aceito, confira a lista na página do projeto: ela muda entre versões.

A voz local não devolve o tempo de cada palavra. Para legenda sincronizada com precisão, instale também `faster-whisper` (`python3 -m pip install faster-whisper`); sem ele, a sincronia é estimada pelos silêncios.
