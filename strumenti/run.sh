#!/bin/bash
# usage: run.sh start|shot NAME|click X Y|key K|stop
export DISPLAY=:77 WINEPREFIX=/home/aitus/antara-ita/wineprefix WINEDEBUG=-all
S=/tmp/claude-1000/s/880867585149/scratchpad
win(){ xdotool search --name '^Betrayal in Antara$' | tail -1; }
case $1 in
start)
  pgrep -x Xvfb >/dev/null || (Xvfb :77 -screen 0 1024x768x24 >/dev/null 2>&1 &); sleep 2
  cd /home/aitus/antara-ita/game && (timeout 7200 wine antarar.exe >$S/run.log 2>&1 &)
  sleep 12; xdotool key Return; sleep 25;;
shot) import -window root $S/$2.png;;
click) xdotool mousemove $2 $3 click 1; sleep ${4:-3};;
key) xdotool key $2; sleep ${3:-3};;
stop) kill $(pgrep -x antarar.exe) 2>/dev/null;;
esac
