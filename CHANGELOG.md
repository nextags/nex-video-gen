# O que mudou

O plugin não usa número de versão fixo: cada mudança publicada no ramo `main` conta como versão nova, e o botão **Atualizar** do marketplace no Claude (ou `/plugin marketplace update nex-video-gen` no Claude Code) traz a mais recente.

## 2026-12-08
- Formatos novos, prontos pelo roteiro: `dialogo-3d` (conversa em 3D entre a pessoa e a IA) e `nanquim` (história em tinta com letras animadas).
- Voz por personagem em vídeos de diálogo: `nex.py voz --vozes voce=ID,ia=ID`.
- `nex.py validar` confere os campos dos dois formatos; `nex.py estudio <projeto> dialogo-3d|nanquim` abre o estúdio pelo nome.
- Referências novas: barra de qualidade da animação (nex-video) e roteiro para os formatos prontos (nex-roteiro).
- Instalação pelo marketplace, com atualização por um clique.

## 2026-12-07
- Motores extras sob demanda, efeitos sonoros e mixagem, formato sob medida, página de instruções.
