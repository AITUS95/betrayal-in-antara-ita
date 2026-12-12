#!/bin/bash
G="${1:-$(cd "$(dirname "$0")" && pwd)}"
RW=$(ls "$G" 2>/dev/null | grep -i "^resource\.win$" | head -1); RW=${RW:-resource.win}
[ -f "$G/RESOURCE.ENG" ] || { echo "Backup RESOURCE.ENG non trovato in '$G'"; exit 1; }
cp "$G/RESOURCE.ENG" "$G/$RW" 
[ -f "$G/ANTARAR.ORG" ] && for f in "$G"/*; do case "$(basename "$f" | tr A-Z a-z)" in antarar.exe) cp "$G/ANTARAR.ORG" "$f";; esac; done
echo "Ripristinata la versione inglese."
