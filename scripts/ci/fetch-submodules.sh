#!/usr/bin/env bash
# Los ZIP de GitHub no incluyen submódulos. Esto los trae del repositorio original
# (en su HEAD actual) y los copia a emulators/<id>/ sin tocar el resto del código.
# Uso: fetch-submodules.sh <url-upstream> <carpeta-del-emulador>
set -euo pipefail
url=$1; dir=$2
tmp=$(mktemp -d)
git clone --depth 1 --recurse-submodules --shallow-submodules -j8 "$url" "$tmp/up" \
  || { rm -rf "$tmp/up"; git clone --depth 1 --recurse-submodules -j8 "$url" "$tmp/up"; }
[ -f "$tmp/up/.gitmodules" ] || { echo "Sin submódulos en $url"; exit 0; }
git -C "$tmp/up" config -f .gitmodules --get-regexp '^submodule\..*\.path$' | awk '{print $2}' |
while read -r p; do
  [ -d "$tmp/up/$p" ] || continue
  mkdir -p "$dir/$p"
  # En Windows tar no puede crear symlinks (solo afecta a marcos de macOS y READMEs): se ignoran.
  (cd "$tmp/up/$p" && tar --exclude=.git -cf - .) | tar -C "$dir/$p" -xf - 2>/dev/null || true
  [ -n "$(ls -A "$dir/$p")" ] || { echo "::error::Submódulo vacío: $p"; exit 1; }
  echo "submódulo: $p"
done
rm -rf "$tmp"
