# -*- coding: utf-8 -*-
"""Pronunciation respellings used ONLY for speech synthesis (on-screen text is unchanged).
Foreign names are rewritten the way an Italian reader should say them."""
import re
P = {
 'William': 'Uìlliam', 'Kaelyn': 'Kèilin', 'Sheffield': 'Scèffild', 'Caverton': 'Càverton', 'Scott': 'Scòt',
 'Finch': 'Fìnc', 'Bryce': 'Bràis', 'Phoebe': 'Fìbi', 'Chunese': 'Ciunìs', 'Chuno': 'Ciùno', 'Chail': 'Cèil',
 'Chailan': 'Ceilàn', 'chailano': 'ceilàno', 'chailani': 'ceilàni', 'Kahleth': 'Kàlet', 'Khaleth': 'Kàlet', 'Khorus': 'Kòrus',
 'Coulaine': 'Kulèin', 'Cordelaine': 'Kordelèin', 'Henne': 'Ènni', 'Senaedrin': 'Senèdrin', 'TrKaa': 'Terkà',
 'Grrrlf': 'Gròlf', 'grrrlf': 'gròlf', 'Karrruf': 'Karrùf', 'Krrrfrrrlaak': 'Kerfèrlak', 'Grrrfalag': 'Grerfàlag',
 'krrrshkuf': 'kerscùf', 'Krrrshkuf': 'Kerscùf', 'Gaarrrl': 'Gàrl', 'Harrr': 'Àrr', 'Senwater': 'Senuòter',
 'Sencream': 'Senkrìm', 'sencream': 'senkrìm', 'Januli': 'Giànuli', 'Julep': 'Giùlep', 'Mehrat': 'Mèrat',
 'Levosch': 'Lèvosc', 'Warren': 'Uòrren', 'Fair Current': 'Fèr Càrrent', 'Durst': 'Dèrst', 'Byra': 'Bàira',
 'Fellich': 'Fèllic', 'Birge': 'Bìrg', 'Mackey': 'Mèchi', 'Poul': 'Pòl', 'Kalibanque': 'Kalibànc',
 'Torrance': 'Tòrrans', 'Vaughn': 'Vòn', 'Jason': 'Gèison', 'Shira': 'Scìra', 'Chee': 'Cì', 'Korellyn': 'Korèllin',
 'Ghan': 'Gàn', 'ghanese': 'ganèse', 'ghanesi': 'ganèsi', 'Ghanese': 'Ganèse', 'ghanish': 'gànisc', 'Siarrah': 'Siàrra',
 'Usher': 'Àscer', 'Corlene': 'Korlìn', 'Jaeger': 'Iègher', 'jaeger': 'iègher', 'Roselle': 'Rosèl', 'Lorelei': 'Lòrelai',
 'Ridgewood': 'Rìgiuud', 'Choth': 'Còt', 'Burns': 'Bèrns', 'Mashu': 'Màsciu', 'Tyee': 'Tàii', 'Beluckre': 'Belùker',
 'Janson': 'Gènson', 'Nathan': 'Nèitan', 'Zephyr': 'Zèfir', 'milady': 'milèdi', 'Fifakree': 'Fifakrì', 'Kyree': 'Kairì',
 'masliths': 'màzlits', 'Burlene': 'Burlìn', 'Burlen': 'Bùrlen', 'Farray': 'Farrèi', 'Phorlia': 'Fòrlia',
 'Quivain': 'Kuivèin', 'Shoan': 'Sciòan', 'Miller': 'Mìller', 'Breland': 'Brèland', 'Jhana': 'Giàna', 'carlith': 'kàrlit',
 'Liam': 'Lìam', 'Bale': 'Bèil', 'Simon': 'Sàimon', 'Misha': 'Mìscia', 'Triune': 'Triùn', 'Phoebe': 'Fìbi',
 'Flaar': 'Flàar', 'Raal': 'Ràal', 'Noal': 'Nòal', 'Gazrim': 'Gàzrim', 'Garvin': 'Gàrvin', 'Marston': 'Màrston',
 'Valorian': 'Valòrian', 'Octomont': 'Òctomont', 'Enkudi': 'Enkùdi', 'Imazi': 'Imàzi', 'Panizo': 'Panìzo',
}
# interjections XTTS cannot say: dropped
INTERJ = r"\b(?:h+m+|hmph|hm+ff|mpf)\b[.,!]*"   # "Ehm" and "Mmm" are kept: XTTS says them well inside a sentence
_rx = re.compile(r'\b(' + '|'.join(sorted(map(re.escape, P), key=len, reverse=True)) + r')\b')
def respell(t):
    t = re.sub(INTERJ, ' ', t, flags=re.I)
    return _rx.sub(lambda m: P[m.group(1)], t)
