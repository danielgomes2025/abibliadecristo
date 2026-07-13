#!/usr/bin/env bash
# Monta o vídeo final (final.mp4) com o Remotion: legendas animadas,
# música e cenas cortadas no tempo certo. Uso:
#     ./montar_remotion.sh 2026-07-09-tema-do-video
# ou com o caminho completo da pasta do vídeo.
set -euo pipefail

AQUI="$(cd "$(dirname "$0")" && pwd)"
ALVO="${1:-}"

if [ -z "$ALVO" ]; then
  echo "Uso: ./montar_remotion.sh <pasta-do-video>"
  echo "Ex.: ./montar_remotion.sh 2026-07-09-como-reprogramar-a-mente"
  exit 1
fi

# Aceita tanto o nome da subpasta quanto um caminho completo.
if [ -d "$AQUI/videos/$ALVO" ]; then
  PASTA="$AQUI/videos/$ALVO"
elif [ -d "$ALVO" ]; then
  PASTA="$(cd "$ALVO" && pwd)"
else
  echo "[ERRO] Pasta do vídeo não encontrada: $ALVO"
  exit 1
fi

if ! command -v node >/dev/null 2>&1; then
  echo "[ERRO] Node não encontrado. Instale com:  brew install node"
  exit 1
fi

echo "1/3 Preparando os dados para o Remotion…"
python3 "$AQUI/preparar_props.py" "$PASTA"

echo "2/3 Preparando o Remotion (só demora na 1ª vez)…"
cd "$AQUI/remotion"
if [ ! -d node_modules ]; then
  npm install
fi

echo "3/3 Renderizando o vídeo final (pode levar alguns minutos)…"
npx remotion render src/index.ts Video "$PASTA/final.mp4" \
  --props="$PASTA/remotion-props.json" \
  --public-dir="$PASTA"

echo ""
echo "✅ Pronto! Vídeo final: $PASTA/final.mp4"
echo "   Revise e poste usando o PUBLICAR.md da mesma pasta."
