#!/usr/bin/env bash
# Copia la carpeta que contiene el ejecutable compilado a out/emulators/<id>/.
# Uso: collect.sh <id> <nombre-exe> <carpeta-de-busqueda>
set -euo pipefail
id=$1; exe=$2; root=$3
found=$(find "$root" -type f -iname "$exe" -printf '%T@ %p\n' | sort -rn | head -1 | cut -d' ' -f2-)
[ -n "$found" ] || { echo "::error::No se encontró $exe en $root"; exit 1; }
echo "Ejecutable: $found"
dest="out/emulators/$id"
mkdir -p "$dest"
cp -a "$(dirname "$found")/." "$dest/"
find "$dest" -name '*.pdb' -delete
ls "$dest" | head -30
