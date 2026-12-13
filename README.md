# Betrayal in Antara — Traduzione italiana

Traduzione amatoriale completa in italiano di **Betrayal in Antara** (Sierra, 1997).

**Scarica la patch dalla pagina [Releases](https://github.com/AITUS95/betrayal-in-antara-ita/releases)** (file `ANTARA_I.ZIP`).

## Cosa è tradotto

- tutti i testi del gioco: dialoghi, descrizioni, libri, oggetti, incantesimi, menu e messaggi;
- i caratteri del gioco, con le lettere accentate (à è é ì ò ù);
- le didascalie dei filmati e le pagine-titolo gotiche (Prologo, Capitolo Uno… Nove, Epilogo);
- i pulsanti e le scritte grafiche dell'interfaccia: menu, Nuova partita, Opzioni, salvataggi, bussola, targhette, riconoscimenti;
- **dalla versione 1.2, il parlato**: tutte le 1.866 battute dei personaggi e del narratore durante il gioco
  e le voci di tutti i 26 filmati (con musica ed effetti originali).

### Voci italiane (v1.2)

Le voci sono sintetiche, generate con il modello [XTTS-v2 di Coqui](https://huggingface.co/coqui/XTTS-v2)
(Coqui Public Model License: solo uso non commerciale), e non imitano gli attori originali.
Ogni personaggio ha una voce propria (56 timbri), scelta per sesso e altezza della voce originale;
ogni battuta è stata ricontrollata con il trascrittore automatico Whisper e rigenerata se diversa dal testo.
Nei filmati la voce inglese è stata separata dalla musica (Demucs) e sostituita da quella italiana,
sincronizzata con le didascalie: dalla v1.2.1, se la frase italiana è più lunga, l'immagine resta ferma
finché la voce non ha finito, senza accelerare il parlato. Il parlato viene letto dal disco fisso (`ITA\RESOURCE.AUD`, circa 300 MB).

I nomi propri di persone e luoghi non sono tradotti. I salvataggi esistenti restano compatibili.

## Requisiti

Serve il gioco originale **già installato dal CD** (versione USA, 3 dischi). La patch non contiene il gioco.

Funziona sugli stessi sistemi su cui gira il gioco: Windows 3.1/3.11 (con Win32s), Windows 95/98/ME, i Windows successivi e Linux con Wine.

## Installazione

1. Estrai `ANTARA_I.ZIP` in una cartella qualsiasi (per esempio `C:\ITA_TEMP`).
2. Avvia **`INSTALLA.BAT`** da quella cartella (doppio clic; su Windows 3.x dal File Manager o dal prompt di DOS).
   Il programma trova il gioco in `C:\SIERRA\ANTARA`, ci copia la cartella `ITA` e modifica `RESOURCE.WIN`
   (l'originale viene salvato in `RESOURCE.ENG`).
3. Se il gioco è installato altrove, indica la cartella dal prompt: `INSTALLA D:\GIOCHI\ANTARA`.

**`INSTCPU.BAT`** fa la stessa cosa e in più corregge `ANTARAR.EXE` per i processori veloci, su cui il gioco originale
può bloccarsi con un errore di divisione per zero durante i filmati (l'originale viene salvato in `ANTARAR.ORG`).

**`DISINST.BAT`** ripristina la versione inglese.

Su Linux/Wine: `./installa.sh /percorso/della/cartella/del/gioco [--fix-cpu]`.

Istruzioni complete in `LEGGIMI.TXT`, dentro lo ZIP.

## Contenuto del repository

| Cartella | Contenuto |
|---|---|
| `traduzione/testi` | i testi italiani del gioco (un file per risorsa messaggi, formato JSON Lines) |
| `traduzione/filmati` | le didascalie italiane dei filmati e i parametri di impaginazione |
| `traduzione/voce` | voci assegnate ai personaggi, battute senza testo trascritte e tradotte, correzioni di chi parla nei filmati |
| `traduzione/GLOSSARIO.md` | le scelte terminologiche della traduzione |
| `installatore` | gli installatori (`ITAPATCH.COM` con il sorgente assembly 8086, script PowerShell e Linux) |
| `strumenti` | gli script Python usati per estrarre e ricostruire risorse SCI32, caratteri, grafiche e filmati VMD |
| `strumenti/voce` | sintesi vocale, controllo con Whisper, codifica SOL e mappe audio36, doppiaggio dei filmati |

Gli script sono strumenti di lavoro: presuppongono una cartella di lavoro con il gioco estratto
(i percorsi sono scritti negli script) e non sono pensati per l'uso diretto.

## Segnalazioni

Errori di traduzione, testi rimasti in inglese o problemi di installazione: apri una
[issue](https://github.com/AITUS95/betrayal-in-antara-ita/issues), indicando il punto del gioco e,
se possibile, uno screenshot.

## Note legali

Questo è un progetto amatoriale senza scopo di lucro, non affiliato né approvato da Sierra o dai suoi
successori. *Betrayal in Antara* e i relativi testi, grafiche e filmati sono proprietà dei rispettivi
titolari dei diritti. Per usare la patch è necessaria una copia originale del gioco.
