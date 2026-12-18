#!/usr/bin/env bash
# Los ZIP de GitHub no incluyen submódulos. Esto los trae del repositorio original
# (en su HEAD actual) y los copia a emulators/<id>/ sin tocar el resto del código.
# Los submódulos inaccesibles (repos retirados) se avisan y se omiten.
# Uso: fetch-submodules.sh <url-upstream> <carpeta-del-emulador>
set -uo pipefail
export GIT_TERMINAL_PROMPT=0
url=$1; dir=$2
tmp=$(mktemp -d)
git clone --depth 1 "$url" "$tmp/up" || { echo "::error::No se pudo clonar $url"; exit 1; }
[ -f "$tmp/up/.gitmodules" ] || { echo "Sin submódulos en $url"; exit 0; }
missing=0
while read -r p; do
  if git -C "$tmp/up" submodule update --init --depth 1 --recursive -- "$p" 2>/dev/null \
     || git -C "$tmp/up" submodule update --init --recursive -- "$p"; then
    mkdir -p "$dir/$p"
    # En Windows tar no puede crear symlinks (solo afecta a marcos de macOS y READMEs): se ignoran.
    (cd "$tmp/up/$p" && tar --exclude=.git -cf - .) | tar -C "$dir/$p" -xf - 2>/dev/null || true
    echo "submódulo OK: $p"
  else
    echo "::warning::Submódulo inaccesible (repo retirado?): $p"; missing=$((missing+1))
  fi
done < <(git -C "$tmp/up" config -f .gitmodules --get-regexp '^submodule\..*\.path$' | awk '{print $2}')
rm -rf "$tmp"
echo "Submódulos omitidos: $missing"
