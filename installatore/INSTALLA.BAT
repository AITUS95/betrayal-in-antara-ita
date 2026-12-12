@ECHO OFF
REM Betrayal in Antara - patch italiana.
REM Uso: INSTALLA.BAT [cartella del gioco]   (predefinita: C:\SIERRA\ANTARA)
IF "%OS%"=="Windows_NT" GOTO NT
ITAPATCH.COM  %1
GOTO FINE
:NT
PUSHD "%~dp0"
IF NOT EXIST "%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" GOTO VDM
powershell -NoProfile -ExecutionPolicy Bypass -File ITAPATCH.PS1  %1
GOTO NTFINE
:VDM
ITAPATCH.COM  %1
:NTFINE
POPD
:FINE
PAUSE
