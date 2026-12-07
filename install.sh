#!/usr/bin/env bash
# Liga cada skill do nex-video-gen em ~/.claude/skills/ (para /novo-video aparecer no Claude Code)
# e confere o ambiente. Rode de novo depois de um git pull.
set -euo pipefail
RAIZ="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DEST="${CLAUDE_SKILLS_DIR:-$HOME/.claude/skills}"
mkdir -p "$DEST"
for d in "$RAIZ"/skills/*/; do
  nome=$(basename "$d")
  if [ -e "$DEST/$nome" ] && [ ! -L "$DEST/$nome" ]; then
    echo "pulei $nome: $DEST/$nome ja existe e nao e um atalho"
    continue
  fi
  ln -sfn "${d%/}" "$DEST/$nome"
  echo "ligado /$nome"
done
python3 -c "import PIL" 2>/dev/null || python3 -m pip install --user pillow 2>/dev/null || python3 -m pip install --user --break-system-packages pillow || echo "instale o Pillow: python3 -m pip install pillow"
python3 "$RAIZ/motor/nex.py" doutor
