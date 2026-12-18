#!/bin/sh
# Copia CSS, JS e font di Tabler, Alpine.js (build CSP) e il font Inter da node_modules nella cartella servita dall'app.
# Uso: sh docker/vendor-assets.sh <node_modules> <destinazione>
set -e
SRC="${1:?percorso di node_modules}"
DEST="${2:?cartella di destinazione}"
mkdir -p "$DEST/tabler/css" "$DEST/tabler/js" "$DEST/tabler-icons/fonts"
cp "$SRC/@tabler/core/dist/css/tabler.min.css" "$DEST/tabler/css/"
cp "$SRC/@tabler/core/dist/js/tabler.min.js" "$DEST/tabler/js/"
cp "$SRC/@tabler/icons-webfont/dist/tabler-icons.min.css" "$DEST/tabler-icons/"
cp "$SRC"/@tabler/icons-webfont/dist/fonts/tabler-icons.*.woff2 "$DEST/tabler-icons/fonts/"

# Alpine.js nella build CSP: funziona anche con una Content-Security-Policy senza unsafe-eval
mkdir -p "$DEST/alpine"
cp "$SRC/@alpinejs/csp/dist/cdn.min.js" "$DEST/alpine/alpine-csp.min.js"

# Inter (variabile): solo i sottoinsiemi latin e latin-ext, servono all'italiano
mkdir -p "$DEST/inter"
cp "$SRC"/@fontsource-variable/inter/files/inter-latin-wght-normal.woff2 \
   "$SRC"/@fontsource-variable/inter/files/inter-latin-ext-wght-normal.woff2 "$DEST/inter/"
cat > "$DEST/inter/inter.css" <<'CSS'
@font-face {
  font-family: "Inter Variable";
  font-style: normal;
  font-display: swap;
  font-weight: 100 900;
  src: url(inter-latin-ext-wght-normal.woff2) format("woff2-variations");
  unicode-range: U+0100-02BA, U+02BD-02C5, U+02C7-02CC, U+02CE-02D7, U+02DD-02FF, U+0304, U+0308, U+0329, U+1D00-1DBF, U+1E00-1E9F, U+1EF2-1EFF, U+2020, U+20A0-20AB, U+20AD-20C0, U+2113, U+2C60-2C7F, U+A720-A7FF;
}
@font-face {
  font-family: "Inter Variable";
  font-style: normal;
  font-display: swap;
  font-weight: 100 900;
  src: url(inter-latin-wght-normal.woff2) format("woff2-variations");
  unicode-range: U+0000-00FF, U+0131, U+0152-0153, U+02BB-02BC, U+02C6, U+02DA, U+02DC, U+0304, U+0308, U+0329, U+2000-206F, U+20AC, U+2122, U+2191, U+2193, U+2212, U+2215, U+FEFF, U+FFFD;
}
CSS
