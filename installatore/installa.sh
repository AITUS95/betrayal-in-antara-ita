#!/bin/bash
# Patch italiana di Betrayal in Antara - installazione (Linux / Wine)
# Uso: ./installa.sh [cartella del gioco] [--fix-cpu]   (senza cartella: quella dello script)
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"; G="${1:-$HERE}"; [ "$1" = "--fix-cpu" ] && { G="$HERE"; set -- "$HERE" --fix-cpu; }
RW=$(ls "$G" 2>/dev/null | grep -i "^resource\.win$" | head -1); RW=${RW:-resource.win}
[ -f "$G/$RW" ] || { echo "Non trovo resource.win in '$G': indica la cartella dove è installato il gioco."; exit 1; }
[ "$(cd "$G" && pwd)" = "$HERE" ] || cp -r "$HERE/ITA" "$G/"
[ -f "$G/RESOURCE.ENG" ] || cp "$G/$RW" "$G/RESOURCE.ENG"
tr -d '\r' < "$G/RESOURCE.ENG" | awk '
  /^(font|map)[ \t]*=/ {next}
  /^resAud[ \t]*=/ {print "resAud=.\\ITA\\"; next}
  /^(view|pic|message|moviedir)[ \t]*=/ { split($0,a,"="); k=a[1]; gsub(/[ \t]/,"",k); v=substr($0,index($0,"=")+1); print k "=.\\ITA;" v; if(k=="message") { print "font=.\\ITA;CD:\\resource"; print "map=.\\ITA" }; next }
  {print}' | sed 's/$/\r/' > "$G/$RW"
echo "Patch installata. Per tornare all'inglese: ./disinst.sh \"$G\""
if [ "$2" = "--fix-cpu" ]; then
  EXE=""
  for f in "$G"/*; do case "$(basename "$f" | tr A-Z a-z)" in antarar.exe) [ "$(md5sum "$f" | cut -d' ' -f1)" = "0c92b49c2d213ebad58474fbf8682628" ] && EXE=$(basename "$f");; esac; done
  [ -n "$EXE" ] || { echo "antarar.exe originale non trovato (già corretto?): fix CPU non applicato"; exit 0; }
  cp "$G/$EXE" "$G/ANTARAR.ORG"
  w(){ printf "$2" | dd of="$G/$EXE" bs=1 seek=$1 conv=notrunc status=none; }
  w 384 '\x00\xc2'
  w 943266 '\xe9\xe9\x60\x01\x00'
  w 1033616 '\x8b\x4c\x24\x0c\x85\xc9\x75\x01\x41\x8b\x44\x24\x04\xf7\x64\x24\x08\x39\xca\x73\x03\xf7\xf1\xc3\x83\xc8\xff\xc3'
  echo "Fix CPU applicato (originale salvato in ANTARAR.ORG)."
fi
