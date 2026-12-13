# Patch italiana di Betrayal in Antara - versione per Windows NT/2000/XP/Vista/7/8/10/11
# Uso: INSTALLA.BAT [cartella del gioco], INSTCPU.BAT (con correzione CPU), DISINST.BAT
# Senza cartella: quella del pacchetto se contiene RESOURCE.WIN, altrimenti C:\SIERRA\ANTARA
$Mode = ''; $Dir = ''
foreach ($x in $args) { if ("$x" -match '^/') { $Mode = "$x".ToLower() } elseif ("$x") { $Dir = "$x" } }
$ErrorActionPreference = 'Stop'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
if ($Dir) { $Game = $Dir } elseif (Test-Path (Join-Path $here 'resource.win')) { $Game = $here } else { $Game = 'C:\SIERRA\ANTARA' }
if (-not (Test-Path (Join-Path $Game 'resource.win'))) { Write-Host "Gioco non trovato in $Game. Indica la cartella del gioco, per esempio: INSTALLA D:\GIOCHI\ANTARA"; exit 1 }
$Game = (Resolve-Path $Game).Path
Write-Host "Cartella del gioco: $Game"
$rw = Join-Path $Game 'resource.win'; $bak = Join-Path $Game 'RESOURCE.ENG'
$exe = Join-Path $Game 'antarar.exe'; $org = Join-Path $Game 'ANTARAR.ORG'
if (-not (Test-Path $rw)) { exit 1 }
if ($Mode -match '^/u') {
  if (-not (Test-Path $bak)) { Write-Host 'RESOURCE.ENG non trovato: la patch non sembra installata.'; exit 1 }
  Copy-Item -Force $bak $rw
  if (Test-Path $org) { Copy-Item -Force $org $exe }
  Write-Host 'Ripristinata la versione inglese. Ora puoi cancellare la cartella ITA.'; exit 0
}
if (($Game -ne $here) -and (Test-Path (Join-Path $here 'ITA\500.FON'))) {
  Write-Host 'Copia dei file della traduzione in corso...'
  New-Item -ItemType Directory -Force (Join-Path $Game 'ITA') | Out-Null
  Copy-Item -Force (Join-Path $here 'ITA\*') (Join-Path $Game 'ITA')
}
if (-not (Test-Path (Join-Path $Game 'ITA\500.FON'))) { Write-Host 'Cartella ITA non trovata: lancia l''installazione dalla cartella del pacchetto.'; exit 1 }
if (-not (Test-Path $bak)) { Copy-Item $rw $bak }
$out = @()
foreach ($x in Get-Content $bak) {
  if ($x -match '^\s*(font|map)\s*=') { continue }
  if ($x -match '^\s*resAud\s*=') { $out += 'resAud=.\ITA\'; continue }
  if ($x -match '^\s*(view|pic|message|moviedir)\s*=\s*(.*)$') {
    $out += "$($matches[1])=.\ITA;$($matches[2])"
    if ($matches[1] -eq 'message') { $out += 'font=.\ITA;CD:\resource'; $out += 'map=.\ITA' }
  } else { $out += $x }
}
Set-Content -Path $rw -Value $out -Encoding ASCII
Write-Host 'Patch italiana installata.'
if ($Mode -match '^/c') {
  if (-not (Test-Path $exe)) { Write-Host 'ANTARAR.EXE non trovato.'; exit 0 }
  $b = [IO.File]::ReadAllBytes($exe)
  $md5 = [BitConverter]::ToString([Security.Cryptography.MD5]::Create().ComputeHash($b)).Replace('-','')
  if ($md5 -ne '0C92B49C2D213EBAD58474FBF8682628') { Write-Host 'ANTARAR.EXE non e'' la versione originale del CD (o e'' gia'' corretto): correzione CPU non applicata.'; exit 0 }
  if (-not (Test-Path $org)) { Copy-Item $exe $org }
  $p = @{ 384 = @(0x00,0xc2); 943266 = @(0xe9,0xe9,0x60,0x01,0x00);
          1033616 = @(0x8b,0x4c,0x24,0x0c,0x85,0xc9,0x75,0x01,0x41,0x8b,0x44,0x24,0x04,0xf7,0x64,0x24,0x08,0x39,0xca,0x73,0x03,0xf7,0xf1,0xc3,0x83,0xc8,0xff,0xc3) }
  foreach ($o in $p.Keys) { $v = $p[$o]; for ($i = 0; $i -lt $v.Count; $i++) { $b[$o + $i] = [byte]$v[$i] } }
  [IO.File]::WriteAllBytes($exe, $b)
  Write-Host 'Correzione CPU applicata (originale salvato in ANTARAR.ORG).'
}
