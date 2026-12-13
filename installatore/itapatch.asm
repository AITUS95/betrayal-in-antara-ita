; ITAPATCH.COM - installatore della patch italiana di Betrayal in Antara
; Gira in DOS, Windows 3.x, Windows 9x (e NT a 32 bit).
; Cartella del gioco: quella indicata, altrimenti la corrente se contiene RESOURCE.WIN,
; altrimenti C:\SIERRA\ANTARA. Se lanciato da un'altra cartella copia ITA nel gioco.
;   ITAPATCH [cartella]        installa (modifica RESOURCE.WIN, originale in RESOURCE.ENG)
;   ITAPATCH /C     installa + correzione per CPU veloci (originale in ANTARAR.ORG)
;   ITAPATCH /U     ripristina la versione inglese
; nasm -f bin itapatch.asm -o ITAPATCH.COM
        cpu 8086
        org 100h
INBUF   equ 4000h               ; resource.win originale (max 16K)
OUTBUF  equ 8000h               ; resource.win nuovo
CPBUF   equ 0C000h              ; buffer di copia (12K)
CPSIZE  equ 3000h

start:  mov dx, msg_title
        call puts
        mov ah, 19h
        int 21h
        mov [odrive], al
        mov di, pkg               ; cartella da cui e' stato lanciato (quella del pacchetto)
        call getcwd
        ; --- opzioni e cartella del gioco ---
        mov si, 81h
        mov di, arg
.opt:   lodsb
        cmp al, 13
        je  .optend
        cmp al, ' '
        je  .opt
        cmp al, 9
        je  .opt
        cmp al, '/'
        jne .path
        lodsb
        or al, 20h
        cmp al, 'c'
        jne .o2
        mov byte [fixcpu], 1
.o2:    cmp al, 'u'
        jne .opt
        mov byte [uninst], 1
        jmp .opt
.path:  stosb
        lodsb
        cmp al, 13
        je  .pe
        cmp al, ' '
        je  .pe
        cmp al, 9
        jne .path
.pe:    dec si
        mov byte [di], 0
        jmp .opt
.optend:
        cmp byte [arg], 0
        je  .noarg
        mov si, arg
        call gotodir
        jc  err_nodir
        jmp .godir
.noarg: mov dx, f_reswin          ; il gioco e' nella cartella corrente?
        call exists
        jnc .godir
        mov si, defdir            ; altrimenti C:\SIERRA\ANTARA
        call gotodir
        jc  err_nogame
.godir: mov di, gdir
        call getcwd
        mov dx, msg_game
        call puts
        mov si, gdir
        call putz
        mov dx, msg_nl
        call puts
        cmp byte [uninst], 1
        jne install
        jmp uninstall

; ================= installazione =================
install:
        mov dx, f_reswin
        call exists
        jc  err_nogame
        ; se il pacchetto e' in un'altra cartella, copia ITA nella cartella del gioco
        mov si, pkg
        mov di, gdir
.cmp:   mov al, [si]
        cmp al, [di]
        jne .diff
        or al, al
        jz  .nocopy
        inc si
        inc di
        jmp .cmp
.diff:  mov di, srcbuf
        mov si, pkg
        call scopy
        mov si, s_itas
        call scopy
        mov [srcname], di
        mov si, s_chk
        call scopy
        mov byte [di], 0
        mov dx, srcbuf
        call exists
        jc  .nocopy
        mov dx, msg_copy
        call puts
        mov ah, 39h
        mov dx, s_ita
        int 21h                   ; crea ITA (errore ignorato se esiste)
        mov ah, 1Ah
        mov dx, dta
        int 21h
        mov di, [srcname]
        mov si, s_all
        call scopy
        mov byte [di], 0
        mov ah, 4Eh
        xor cx, cx
        mov dx, srcbuf
        int 21h
.cl:    jc  .cdone
        mov di, [srcname]
        mov si, dta + 1Eh
        call scopy
        mov byte [di], 0
        mov di, dstbuf
        mov si, s_itas
        call scopy
        mov si, dta + 1Eh
        call scopy
        mov byte [di], 0
        mov si, srcbuf
        mov di, dstbuf
        call copyfile
        jc  err_io
        inc word [ncopy]
        test word [ncopy], 31
        jnz .cn
        mov dl, '.'
        mov ah, 2
        int 21h
.cn:    mov ah, 4Fh
        int 21h
        jmp .cl
.cdone: mov dx, msg_nl
        call puts
.nocopy:
        mov dx, f_itachk
        call exists
        jc  err_noita
        ; backup una sola volta
        mov dx, f_reseng
        call exists
        jnc .havebak
        mov si, f_reswin
        mov di, f_reseng
        call copyfile
        jc  err_io
.havebak:
        ; leggi RESOURCE.ENG
        mov ax, 3D00h
        mov dx, f_reseng
        int 21h
        jc  err_io
        mov bx, ax
        mov ah, 3Fh
        mov cx, 3FFFh
        mov dx, INBUF
        int 21h
        jc  err_io
        mov [inlen], ax
        mov ah, 3Eh
        int 21h
        ; percorso assoluto: X:\cartella\ITA
        mov di, path
        mov si, gdir
        call scopy
        mov si, s_ita
        call scopy
        mov [pathend], di
        ; --- trasforma riga per riga ---
        mov si, INBUF
        mov bx, si
        add bx, [inlen]          ; bx = fine input
        mov di, OUTBUF
.line:  cmp si, bx
        jae .done
        mov [lstart], si
        ; trova fine riga
        mov dx, si
.eol:   cmp dx, bx
        jae .eolf
        mov bp, dx
        cmp byte [bp], 10
        je  .eolf
        cmp byte [bp], 13
        je  .eolf
        inc dx
        jmp .eol
.eolf:  mov [lend], dx
        ; salta spazi iniziali, leggi chiave
        mov bp, si
.sk:    cmp bp, dx
        jae .copy
        cmp byte [bp], ' '
        je  .sk1
        cmp byte [bp], 9
        jne .key
.sk1:   inc bp
        jmp .sk
.key:   ; confronta con le chiavi note
        push di
        mov di, keys
.knext: cmp byte [di], 0
        je  .knone
        call matchkey            ; bp=riga, di=chiave; CF=0 se corrisponde, ax=puntatore al valore
        jnc .kfound
.kskip: cmp byte [di], 0
        je  .kn2
        inc di
        jmp .kskip
.kn2:   add di, 2                ; zero + codice
        jmp .knext
.knone: pop di
        jmp .copy
.kfound:
.kz:    cmp byte [di], 0
        je  .kz2
        inc di
        jmp .kz
.kz2:   mov cl, [di+1]           ; codice: 1=view/pic/moviedir 2=message 3=font/map (tolte) 4=resAud
        mov [valp], ax
        ; scrivi chiave originale (senza spazi finali)
        mov si, bp
        pop di
        cmp cl, 3
        je  .skipline            ; le vecchie righe font= vengono tolte
.wk:    lodsb
        cmp al, '='
        je  .wk2
        cmp al, ' '
        je  .wk
        cmp al, 9
        je  .wk
        stosb
        jmp .wk
.wk2:   stosb
        call putpath
        cmp cl, 4
        jne .wk3
        mov al, '\'              ; resAud=<gioco>\ITA\  (archivio audio italiano)
        stosb
        call crlf
        jmp .next
.wk3:   mov al, ';'
        stosb
        mov si, [valp]
.wv:    cmp si, [lend]
        jae .wv2
        lodsb
        stosb
        jmp .wv
.wv2:   call crlf
        cmp cl, 2
        jne .next
        mov si, s_font
        call scopy
        call putpath
        mov si, s_fontv
        call scopy
        call crlf
        mov si, s_map            ; map=<gioco>\ITA  (mappe del parlato italiano)
        call scopy
        call putpath
        call crlf
        jmp .next
.copy:  mov si, [lstart]
.cp1:   cmp si, [lend]
        jae .cp2
        lodsb
        stosb
        jmp .cp1
.cp2:   call crlf
        jmp .next
.skipline:
.next:  mov si, [lend]
        cmp si, bx
        jae .done
        cmp byte [si], 13
        jne .n2
        inc si
.n2:    cmp si, bx
        jae .done
        cmp byte [si], 10
        jne .line
        inc si
        jmp .line
.done:  ; scrivi RESOURCE.WIN
        mov cx, di
        sub cx, OUTBUF
        push cx
        mov ah, 3Ch
        xor cx, cx
        mov dx, f_reswin
        int 21h
        pop cx
        jc  err_io
        mov bx, ax
        mov ah, 40h
        mov dx, OUTBUF
        int 21h
        jc  err_io
        mov ah, 3Eh
        int 21h
        mov dx, msg_ok
        call puts
        mov dx, path
        mov si, [pathend]
        mov byte [si], '$'
        call puts
        mov dx, msg_nl
        call puts
        cmp byte [fixcpu], 1
        jne quit
        jmp cpufix

; ================= correzione CPU =================
cpufix: mov ax, 3D02h
        mov dx, f_exe
        int 21h
        jc  err_noexe
        mov [hexe], ax
        ; dimensione
        mov bx, ax
        mov ax, 4202h
        xor cx, cx
        xor dx, dx
        int 21h
        cmp dx, 13h              ; 1253888 = 13 2200h
        jne .bad
        cmp ax, 2200h
        jne .bad
        ; gia' corretto?
        mov si, patches
        call cmpall              ; confronta con i byte nuovi
        jnc .already
        mov si, origs
        call cmpall
        jc  .bad
        mov ah, 3Eh
        mov bx, [hexe]
        int 21h
        ; copia di sicurezza
        mov dx, f_exeorg
        call exists
        jnc .hb
        mov si, f_exe
        mov di, f_exeorg
        call copyfile
        jc  err_io
.hb:    mov ax, 3D02h
        mov dx, f_exe
        int 21h
        jc  err_io
        mov [hexe], ax
        mov si, patches
.pl:    lodsw                    ; offset basso
        mov dx, ax
        lodsw                    ; offset alto
        mov cx, ax
        lodsw                    ; lunghezza
        or ax, ax
        jz .pdone
        push ax
        mov bx, [hexe]
        mov ax, 4200h
        int 21h
        pop cx
        mov dx, si
        mov ah, 40h
        int 21h
        jc  err_io
        add si, cx
        jmp .pl
.pdone: mov ah, 3Eh
        mov bx, [hexe]
        int 21h
        mov dx, msg_cpu
        call puts
        jmp quit
.already:
        mov ah, 3Eh
        mov bx, [hexe]
        int 21h
        mov dx, msg_cpuok
        call puts
        jmp quit
.bad:   mov ah, 3Eh
        mov bx, [hexe]
        int 21h
        mov dx, msg_cpubad
        call puts
        jmp quit

; confronta i blocchi della tabella si con il file; CF=1 se diversi
cmpall: lodsw
        mov dx, ax
        lodsw
        mov cx, ax
        lodsw
        or ax, ax
        jz .eq
        push ax
        mov bx, [hexe]
        mov ax, 4200h
        int 21h
        pop cx
        push cx
        mov ah, 3Fh
        mov dx, CPBUF
        int 21h
        pop cx
        mov di, CPBUF
        repe cmpsb
        jne .ne
        jmp cmpall
.ne:    stc
        ret
.eq:    clc
        ret

; ================= disinstallazione =================
uninstall:
        mov dx, f_reseng
        call exists
        jc  err_nobak
        mov si, f_reseng
        mov di, f_reswin
        call copyfile
        jc  err_io
        mov dx, f_exeorg
        call exists
        jc  .u2
        mov si, f_exeorg
        mov di, f_exe
        call copyfile
        jc  err_io
.u2:    mov dx, msg_uninst
        call puts
        jmp quit

; ================= routine =================
; matchkey: bp = inizio chiave nella riga, di = chiave (minuscola, zero finale)
; CF=0 se la riga e' "chiave[spazi]=" ; ax = puntatore al valore (spazi saltati)
matchkey:
        push di
        mov si, bp
.m1:    mov al, [di]
        or al, al
        jz .m2
        mov ah, [si]
        or ah, 20h
        cmp ah, al
        jne .no
        inc si
        inc di
        jmp .m1
.m2:    cmp si, [lend]
        jae .no
        lodsb
        cmp al, ' '
        je .m2
        cmp al, 9
        je .m2
        cmp al, '='
        jne .no
.m3:    cmp si, [lend]
        jae .m4
        cmp byte [si], ' '
        jne .m4
        inc si
        jmp .m3
.m4:    mov ax, si
        pop di
        clc
        ret
.no:    pop di
        stc
        ret

; getcwd: di = buffer -> "X:\cartella\" zero-terminato
getcwd: mov ah, 19h
        int 21h
        add al, 'A'
        stosb
        mov ax, '\' * 256 + ':'
        stosw
        mov si, di
        mov ah, 47h
        xor dl, dl
        int 21h
.e:     cmp byte [di], 0
        je  .e2
        inc di
        jmp .e
.e2:    cmp byte [di-1], '\'
        je  .e3
        mov al, '\'
        stosb
        mov byte [di], 0
.e3:    ret

; gotodir: si = percorso (con o senza unita'); CF=1 se non esiste
gotodir:
        mov di, si                ; togli la barra finale (tranne "X:\")
.g1:    cmp byte [di], 0
        je  .g2
        inc di
        jmp .g1
.g2:    mov ax, di
        sub ax, si
        cmp ax, 3
        jbe .g3
        cmp byte [di-1], '\'
        jne .g3
        mov byte [di-1], 0
.g3:    cmp byte [si+1], ':'
        jne .g4
        mov dl, [si]
        and dl, 0DFh
        sub dl, 'A'
        mov ah, 0Eh
        int 21h
        mov ah, 19h
        int 21h
        cmp al, dl
        jne .gbad
.g4:    mov ah, 3Bh
        mov dx, si
        int 21h
        ret
.gbad:  stc
        ret

; torna all'unita' e cartella di partenza
restore:
        mov dl, [odrive]
        mov ah, 0Eh
        int 21h
        mov si, pkg
        mov di, si
.r1:    cmp byte [di], 0
        je  .r2
        inc di
        jmp .r1
.r2:    mov ax, di
        sub ax, si
        cmp ax, 3
        jbe .r3
        mov byte [di-1], 0
.r3:    mov ah, 3Bh
        mov dx, si
        int 21h
        ret

putz:   lodsb
        or al, al
        jz  .z
        mov dl, al
        mov ah, 2
        int 21h
        jmp putz
.z:     ret

putpath: push si
        mov si, path
.p1:    cmp si, [pathend]
        jae .p2
        lodsb
        stosb
        jmp .p1
.p2:    pop si
        ret

scopy:  lodsb
        or al, al
        jz .e
        stosb
        jmp scopy
.e:     ret

crlf:   mov ax, 0A0Dh
        stosw
        ret

; exists: dx = nome; CF=1 se manca
exists: mov ax, 4300h
        int 21h
        ret

; copyfile: si = sorgente, di = destinazione
copyfile:
        mov ax, 3D00h
        mov dx, si
        int 21h
        jc .e
        mov [hsrc], ax
        mov ah, 3Ch
        xor cx, cx
        mov dx, di
        int 21h
        jc .e
        mov [hdst], ax
.l:     mov ah, 3Fh
        mov bx, [hsrc]
        mov cx, CPSIZE
        mov dx, CPBUF
        int 21h
        jc .e
        or ax, ax
        jz .end
        mov cx, ax
        mov ah, 40h
        mov bx, [hdst]
        int 21h
        jc .e
        jmp .l
.end:   mov ah, 3Eh
        mov bx, [hsrc]
        int 21h
        mov ah, 3Eh
        mov bx, [hdst]
        int 21h
        clc
.e:     ret

puts:   mov ah, 9
        int 21h
        ret

err_nogame: mov dx, msg_nogame
        jmp errx
err_noita:  mov dx, msg_noita
        jmp errx
err_nobak:  mov dx, msg_nobak
        jmp errx
err_noexe:  mov dx, msg_noexe
        jmp errx
err_nodir:  mov dx, msg_nodir
        jmp errx
err_io:     mov dx, msg_io
errx:   call puts
        call restore
        mov ax, 4C01h
        int 21h
quit:   call restore
        mov ax, 4C00h
        int 21h

; ================= dati =================
fixcpu  db 0
uninst  db 0
f_reswin db 'RESOURCE.WIN',0
f_reseng db 'RESOURCE.ENG',0
f_itachk db 'ITA\500.FON',0
f_exe    db 'ANTARAR.EXE',0
f_exeorg db 'ANTARAR.ORG',0
s_font   db 'font=',0
s_map    db 'map=',0
s_ita    db 'ITA',0
s_itas   db 'ITA\',0
s_chk    db '500.FON',0
s_all    db '*.*',0
defdir   db 'C:\SIERRA\ANTARA',0
s_fontv  db ';CD:\resource',0
keys    db 'view',0,1, 'pic',0,1, 'moviedir',0,1, 'message',0,2, 'font',0,3, 'map',0,3, 'resaud',0,4, 0
patches dw 0180h,0, 2
        db 00h,0C2h
        dw 64A2h,0Eh, 5
        db 0E9h,0E9h,60h,01h,00h
        dw 0C590h,0Fh, 28
        db 8Bh,4Ch,24h,0Ch,85h,0C9h,75h,01h,41h,8Bh,44h,24h,04h,0F7h,64h,24h,08h,39h,0CAh,73h,03h,0F7h,0F1h,0C3h,83h,0C8h,0FFh,0C3h
        dw 0,0,0
origs   dw 0180h,0, 2
        db 8Eh,0C1h
        dw 64A2h,0Eh, 5
        db 55h,8Bh,0ECh,8Bh,45h
        dw 0C590h,0Fh, 28
        times 28 db 0
        dw 0,0,0
msg_title  db 'Betrayal in Antara - patch italiana',13,10,'$'
msg_ok     db 'Patch installata. Cartella della traduzione: $'
msg_nl     db 13,10,'$'
msg_cpu    db 'Correzione CPU applicata (originale salvato in ANTARAR.ORG).',13,10,'$'
msg_cpuok  db 'ANTARAR.EXE era gia',39,' corretto.',13,10,'$'
msg_cpubad db 'ANTARAR.EXE non e',39,' la versione originale del CD: correzione CPU non applicata.',13,10,'$'
msg_uninst db 'Ripristinata la versione inglese. Ora puoi cancellare la cartella ITA.',13,10,'$'
msg_nogame db 'Gioco non trovato (manca RESOURCE.WIN). Indica la cartella del gioco,',13,10,'per esempio:  INSTALLA D:\GIOCHI\ANTARA',13,10,'$'
msg_noita  db 'Cartella ITA non trovata: lancia l',39,'installazione dalla cartella del pacchetto.',13,10,'$'
msg_nodir  db 'La cartella indicata non esiste.',13,10,'$'
msg_game   db 'Cartella del gioco: $'
msg_copy   db 'Copia dei file della traduzione in corso$'
msg_nobak  db 'RESOURCE.ENG non trovato: la patch non sembra installata.',13,10,'$'
msg_noexe  db 'ANTARAR.EXE non trovato.',13,10,'$'
msg_io     db 'Errore di lettura/scrittura del disco.',13,10,'$'
inlen   dw 0
lstart  dw 0
lend    dw 0
valp    dw 0
pathend dw 0
hexe    dw 0
hsrc    dw 0
hdst    dw 0
path    times 80 db 0
odrive  db 0
ncopy   dw 0
srcname dw 0
arg     times 80 db 0
pkg     times 80 db 0
gdir    times 80 db 0
srcbuf  times 100 db 0
dstbuf  times 30 db 0
dta     times 64 db 0
