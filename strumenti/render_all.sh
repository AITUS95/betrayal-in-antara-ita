#!/bin/bash
# re-render every translated movie with the current tools
cd /home/aitus/antara-ita
for d in movies/*/; do
  n=$(basename $d)
  [ -f $d/it.json ] && [ -f $d/captions.json ] || continue
  grep -q '"it"\|": "' $d/it.json || continue
  src=$(ls discs/disc*/RESOURCE/$n.VMD | head -1)
  python3 -I tools/movie_render.py $src $d $d/$n.VMD --preview 2>&1 | tail -1 | sed "s/^/$n: /"
done
for n in 500 630 1000 2000 3000 4000 5000 6000 7000 8200 8500; do python3 -I tools/movie_title.py $n; done
