#!/bin/bash
# Builds dist/ANTARA_I (contents go straight into the game folder) and dist/ANTARA_I.ZIP. All names are 8.3.
set -e
R=/home/aitus/antara-ita
OUT=$R/dist/ANTARA_I
rm -rf "$OUT" $R/dist/Antara_ITA $R/dist/Antara_ITA.zip; mkdir -p "$OUT/ITA"
cp $R/build/msg/*.msg $R/build/fonts/*.fon "$OUT/ITA/"
cp $R/build/views/*.v56 $R/build/views/*.p56 "$OUT/ITA/"
for f in $R/movies/*/[0-9]*.VMD; do n=$(basename "$f" .VMD); cp "$f" "$OUT/ITA/$n.VMD"; done
( cd "$OUT/ITA" && for f in *; do u=$(echo "$f" | tr a-z A-Z); [ "$f" = "$u" ] || mv "$f" "$u"; done )
nasm -f bin $R/tools/pkg/itapatch.asm -o $R/tools/pkg/ITAPATCH.COM
cd $R/tools/pkg
cp INSTALLA.BAT INSTCPU.BAT DISINST.BAT ITAPATCH.COM LEGGIMI.TXT "$OUT/"
cp itapatch.ps1 "$OUT/ITAPATCH.PS1"; cp installa.sh disinst.sh "$OUT/"
( cd "$OUT" && md5sum ITA/* | sed 's/$/\r/' > ITA.MD5 )
cd "$OUT"; ls | awk -F. '{if(length($1)>8||length($2)>3||NF>2)print "NOT 8.3:",$0}'
ls ITA | awk -F. '{if(length($1)>8||length($2)>3||NF>2)print "NOT 8.3: ITA/"$0}'
rm -f ../ANTARA_I.ZIP; zip -qr -X ../ANTARA_I.ZIP .
echo "files: $(ls ITA | wc -l)  size: $(du -sh . | cut -f1)  zip: $(du -h ../ANTARA_I.ZIP | cut -f1)"
