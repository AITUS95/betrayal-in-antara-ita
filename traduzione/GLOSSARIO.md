# Betrayal in Antara: istruzioni di traduzione in italiano

Gioco di ruolo fantasy Sierra del 1997. Protagonisti: **Aren Cordelaine** (ragazzo di villaggio, maschio), **William Escobar** (giovane nobile, maschio), **Kaelyn** (femmina), **Raal** (maschio, un Grrrlf). Il tono è quello di un romanzo fantasy: scorrevole e naturale, non letterale. I dialoghi devono suonare come italiano parlato credibile per ogni personaggio (popolani più alla buona, nobili più formali).

## Formato
- Input: righe JSONL `{"id": "...", "en": "..."}`. Output: righe JSONL `{"id": "...", "it": "..."}`, con lo stesso id, nello stesso ordine e nessuna riga in meno.
- Traduci TUTTO il testo inglese visibile.

## Codici da conservare ESATTAMENTE
- `%s`, `%d`: invariati e nello stesso numero.
- `<clang>`: è un effetto sonoro inserito tra le parole. Conservane lo stesso numero, distribuito tra le parole italiane.
- `\r\n`: interruzioni di riga. Mantieni lo STESSO numero di `\r\n`, e le righe vuote dove ci sono. Negli elenchi puntati mantieni `* ` a inizio riga.
- Indicazioni di regia tra parentesi in MAIUSCOLO, es. `(LAUGHS)`, `(OVERWHELMED)`: lasciale IDENTICHE, in inglese e nella stessa posizione.
- Doppi spazi dopo il punto: lo stile originale usa due spazi tra le frasi. Mantienilo.

## Simboli dei personaggi (MOLTO IMPORTANTE)
Il gioco sostituisce questi simboli con il personaggio che sta agendo:
- `@` = nome del personaggio (Aren, William, Kaelyn o Raal). Usalo come un nome proprio.
- `^` = pronome soggetto: diventa **"lui"** o **"lei"**. Usalo solo dove in italiano serve davvero un pronome soggetto esplicito; spesso conviene ometterlo ("^ was tired" → "@ era stanc$" oppure "era stanc$").
- `#` = pronome tonico complemento: diventa **"lui"** o **"lei"** (es. "intorno a #", "dentro di #").
- `$` = **desinenza di genere**: diventa **"o"** per i maschi e **"a"** per le femmine. Mettilo in fondo ad aggettivi e participi riferiti al personaggio: `stanc$`, `andat$`, `sorpres$`, `pront$`, `sol$`. NON usarlo più come "his/her": il possessivo italiano concorda con l'oggetto, quindi scrivi direttamente "suo/sua/suoi/sue" ("$ finger" → "il suo dito").
- Se una forma non funziona per entrambi i generi (es. "un/una", "lo/la", "-tore/-trice"), riformula in modo neutro.

## Caratteri ammessi
- Solo caratteri Windows-1252. Usa normalmente le lettere accentate: à è é ì ò ù, À È É Ì Ò Ù (es. "È" maiuscola, "perché", "più", "città").
- Virgolette: usa solo `"` e `'` dritti, come nell'originale. NIENTE virgolette curve “ ” ‘ ’, NIENTE « », NIENTE "…" (scrivi "..."), NIENTE trattino lungo — (usa "--" come l'originale).

## Tu / Voi
- Tra i compagni, tra amici, verso bambini e popolani di pari rango: **tu**.
- Verso nobili, autorità, sacerdoti, mercanti con cui si ha un rapporto formale: **voi** (stile medievale, NON "Lei").
- Nobili e autorità verso i popolani: di solito **tu**.

## Nomi propri: NON tradurre
Persone, luoghi, razze, casate, divinità: restano come sono. Esempi: Aren, Cordelaine, William, Escobar, Kaelyn, Raal, Grrrlf, Montari, Senaedrin, Henne, Kor, Ticoro, Mehrat, Burlen, Pianda, Gregor, Isten, Senwater, Imazi, Shira, Chailan, Ravenne, Aspreza, Chunese, Briala, Panizo, Etherea, Balmestri, Chuno, Verazza, Durst, Caverton, Contuso, Januli, Ramar, Lokath, Ligano, Perdugo, Carluda, Levosch, Ormede, Waterfork, Korus Landing, Ridgewood, Shieldstone, Diamondback, Valorian, Sheffield, Garson, Cherise, Sortiga, Jaeger (plurale "Jaeger"), Enkudi, Intapi, Mirabi, Fair Current (nome di nave).
- Aggettivi etnici: Antaran → antarano/a, Piandan → piandano/a, Ticoran → ticorano/a, Chunese resta Chunese.
- Valuta: **burla** / **burlas** (invariato).

## Termini da tradurre in modo coerente
| Inglese | Italiano |
|---|---|
| Empire / Antaran Empire | Impero / Impero Antarano |
| Emperor / Empress | Imperatore / Imperatrice |
| Imperial Consort / the Consort | Consorte Imperiale / il Consorte (Farril, MASCHILE: "del Consorte", "rapito") |
| His Majesty | Sua Maestà |
| Prince | Principe |
| Lord X / Lady X | Lord X / Lady X (invariati) |
| Sir (come appellativo) | signore / messere (nobili) |
| Master X | Mastro X |
| Captain | Capitano |
| Consul | Console |
| House X (casata) | Casata X |
| Shepherds (ordine) | Pastori |
| the Triune | il Triune |
| Sister / Brother (religiosi) | Sorella / Fratello |
| High Brother | Alto Fratello |
| Revered Hand | Venerata Mano |
| High Mage | Alto Mago |
| mage / magic | mago / magia |
| Academy | Accademia |
| Temple / Chapel | Tempio / Cappella |
| Wraith(s) | Spettro / Spettri |
| the Waste | la Desolazione |
| Moon | Luna |
| Liars' Festival | Festa dei Bugiardi |
| Liar's Prop | Sostegno del Bugiardo |
| Spitting Lion (locanda) | Leone Sputante |
| Feral Duck (locanda) | Anatra Selvatica |
| Feeblepox / the Pox | Peste Debilitante / la Peste |
| joymen (cantastorie) | giullari |
| party (il gruppo del giocatore) | il gruppo |
| inn / innkeeper / tavern | locanda / locandiere / taverna |
| chapter | capitolo |
| keyword / topic | argomento |
| inventory | inventario |
| flashback | ricordo |

## Abilità e interfaccia
Melee → Mischia; Archery → Tiro con l'arco; Defense → Difesa; Scouting → Esplorazione; Stealth → Furtività; Lockpick(ing) → Scasso; Mining → Estrazione; Gambling → Gioco d'azzardo; Assess(ing) → Valutazione; Repair → Riparazione; Haggle/Haggling → Contrattazione; Health → Salute; Stamina → Resistenza; Spell → Incantesimo; Combat → Combattimento; Chest → Forziere; Rest/Resting → Riposo/Riposare; Save/Load → Salva/Carica.
- Le stringhe brevi (nomi di oggetti, argomenti, voci di menu, sotto i 25 caratteri) vanno tenute CORTE, al massimo circa il 30% più lunghe dell'inglese.
- Nomi di oggetti: traducili ("Leg of Lamb" → "Cosciotto d'agnello", "Lockpicks" → "Grimaldelli"). Se contengono un nome proprio, mantienilo ("Henne's Horn" → "Corno di Henne").

## Canzoni e poesie
Traduci liberamente in italiano cantabile, mantenendo lo stesso numero di righe. La rima è gradita ma non obbligatoria. Il senso conta più della lettera.

## Testi uguali
Alcuni testi si ripetono in altri blocchi. Traduci comunque quello che hai davanti in modo coerente con il glossario.
