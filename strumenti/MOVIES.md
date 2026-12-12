# Traduzione delle didascalie nei filmati VMD

Cartella di lavoro: `/home/aitus/antara-ita`. Lancia sempre gli script da lì con `python3 -I`.
Filmato di esempio già completato: `movies/1000/` (guarda il suo `it.json`).

## Procedura per un filmato N (es. 2000, sul disco D = disc1|disc2|disc3)

1. Analisi (trova le didascalie gialle, ~15 s):
   `python3 -I tools/movie_analyze.py discs/D/RESOURCE/N.VMD movies/N`
   Crea `movies/N/captions.json` (id, box, best = fotogramma migliore, frames, over_pic, crisp, ocr)
   e `movies/N/crops/cNNN_rgb.png` (ritaglio della didascalia nel fotogramma migliore).
2. Foglio dei ritagli da leggere:
   `python3 -I tools/crop_sheet.py movies/N SCRATCH/cN.png`, poi taglialo in pezzi alti ~1000 px e guardali con Read.
   L'OCR in captions.json è solo indicativo: il testo vero va letto dalle immagini.
   Ignora i rilevamenti con `crisp < 0.4` (dissolvenze o non testo) e quelli che non sono testo (fulmini, fiamme, ritagli di immagini).
3. Se una didascalia sembra tagliata (righe mancanti, di solito quando il testo sta sopra un'immagine),
   guarda il fotogramma intero (`movies/N/frames.npz`: idx, pals; RGB = pals[k][idx[k]]) e indica un riquadro manuale `mbox`.
4. Scrivi `movies/N/it.json`: chiave = id della didascalia (stringa), valore = testo italiano oppure un oggetto:
   - `it`: testo italiano (obbligatorio)
   - `mbox`: [x0,y0,x1,y1] riquadro che contiene TUTTO il testo originale (pixel gialli presi dal fotogramma `best`)
   - `tbox`: [x0,y0,x1,y1] dove disporre il testo italiano (di default è calcolato da solo)
   - `align`: left|center|right; `valign`: top|center|bottom; `indent`: rientro della prima riga in px
   - `keep`: lista di riquadri da NON cancellare (es. un capolettera decorato)
   - `size` (default 16) e `pitch` (interlinea, calcolata dall'originale)
   - le chiavi che iniziano con `_` sono note (es. `"_note": "..."`)
   Gli id assenti da it.json non vengono toccati. Ogni didascalia inglese leggibile va tradotta.
5. Rendering + verifica:
   `python3 -I tools/movie_render.py discs/D/RESOURCE/N.VMD movies/N movies/N/N.VMD --preview`
   Deve stampare `verify True`. Le anteprime sono in `movies/N/preview/KKK.png`.
   Controllale (affiancate a gruppi, confrontate con l'originale): niente testo inglese residuo, niente
   fantasmi italiani dove l'originale non ha testo, testo che non esce dalla pagina e non copre immagini importanti.
   Le dissolvenze incrociate tra due frasi sono normali (ci sono anche nell'originale).

## Regole di traduzione
- Segui `work/GLOSSARIO.md` (tu/voi, nomi propri non tradotti, termini fissi, solo caratteri cp1252,
  virgolette dritte `"` e `'`, `...` e `--` come nell'originale).
- Lunghezza: l'italiano deve stare nello spazio della pagina; sii conciso ma fedele.
- Capolettera decorato (lettera grande ornata a inizio frase, es. la "A" di "A rocky shore"):
  NON cancellarla: mettila in `keep` e scegli una traduzione che inizi con la STESSA lettera,
  poi `tbox` a destra del capolettera, `indent: 0` (vedi id "0" in movies/1000/it.json).
- Pagine-titolo in caratteri gotici scuri ("Chapter One" ecc.) NON sono gialle e non vanno toccate:
  annotale in `"_titoli"` con fotogrammi e testo.
- Didascalie spezzate in più parti consecutive (frase che continua nella didascalia successiva): traduci in modo che
  ogni parte resti coerente con la sua posizione.
