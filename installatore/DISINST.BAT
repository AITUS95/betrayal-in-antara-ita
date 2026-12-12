@ECHO OFF
REM Betrayal in Antara - patch italiana.
REM Uso: DISINST.BAT [cartella del gioco]   (predefinita: C:\SIERRA\ANTARA)
IF "%OS%"=="Windows_NT" GOTO NT
ITAPATCH.COM /U %1
GOTO FINE
:NT
PUSHD "%~dp0"
IF NOT EXIST "%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" GOTO VDM
powershell -NoProfile -ExecutionPolicy Bypass -File ITAPATCH.PS1 /U %1
GOTO NTFINE
:VDM
ITAPATCH.COM /U %1
:NTFINE
POPD
:FINE
PAUSE
