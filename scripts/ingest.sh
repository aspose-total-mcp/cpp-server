#!/bin/sh
set -eu
ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
PRODUCT=words
case "${1:-}" in
  words|tex|cells) PRODUCT=$1; shift ;;
  ''|--*) ;;
  *) echo 'Usage: ingest.sh [words|tex|cells] [ingestion options]' >&2; exit 2 ;;
esac
WORKSPACE="$ROOT/engine"
if [ "$PRODUCT" = cells ]; then WORKSPACE="$ROOT/workspaces/cells-cpp"; fi
for arg in "$@"; do
  case "$arg" in
    --workspace*|--catalog*|--python*) echo 'Use the fixed deployment workspace, catalog and interpreter.' >&2; exit 2 ;;
  esac
done
exec sh "$ROOT/scripts/run-engine.sh" -m adcs.plugins.cli "aspose.$PRODUCT.cpp" \
  --catalog "$ROOT/config/product-platform-plugins.json" --workspace "$WORKSPACE" \
  --python "$ROOT/plugins/$PRODUCT-cpp/.venv/bin/python" "$@"
