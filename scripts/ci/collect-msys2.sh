#!/usr/bin/env bash
# Como collect.sh, pero para compilaciones MinGW (MSYS2): copia además las DLL de MSYS2 de las
# que depende el ejecutable y despliega Qt con windeployqt6 si está disponible.
# Uso (dentro de un shell de MSYS2): collect-msys2.sh <id> <nombre-exe> <carpeta-de-busqueda>
set -euo pipefail
id=$1; exe=$2; root=$3
bash "$(dirname "$0")/collect.sh" "$id" "$exe" "$root"
dest="out/emulators/$id"
target="$dest/$(basename "$(find "$dest" -maxdepth 1 -iname "$exe" | head -1)")"
if command -v windeployqt6 >/dev/null; then
  windeployqt6 --release --no-translations "$target" || echo "::warning::windeployqt6 falló"
fi
# DLL de MinGW de las que depende (varias pasadas por las dependencias transitivas)
for pass in 1 2 3; do
  for f in "$dest"/*.exe "$dest"/*.dll; do
    [ -f "$f" ] || continue
    ldd "$f" 2>/dev/null | awk '/=> \/(ucrt64|clang64|mingw64)\//{print $3}' | while read -r dll; do
      [ -f "$dest/$(basename "$dll")" ] || cp -n "$dll" "$dest/"
    done
  done
done
ls "$dest" | wc -l
