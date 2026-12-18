#!/bin/sh
# Copia CSS, JS e font di Tabler da node_modules nella cartella servita dall'app.
# Uso: sh docker/vendor-assets.sh <node_modules> <destinazione>
set -e
SRC="${1:?percorso di node_modules}"
DEST="${2:?cartella di destinazione}"
mkdir -p "$DEST/tabler/css" "$DEST/tabler/js" "$DEST/tabler-icons/fonts"
cp "$SRC/@tabler/core/dist/css/tabler.min.css" "$DEST/tabler/css/"
cp "$SRC/@tabler/core/dist/js/tabler.min.js" "$DEST/tabler/js/"
cp "$SRC/@tabler/icons-webfont/dist/tabler-icons.min.css" "$DEST/tabler-icons/"
cp "$SRC"/@tabler/icons-webfont/dist/fonts/tabler-icons.*.woff2 "$DEST/tabler-icons/fonts/"
