# credits pics 10001-10013: translate only the roles (names untouched)
exec(open('/home/aitus/antara-ita/tools/ui_pics_run.py').read().split("T = (282")[0])
INK = (33, 33, 40)
GUTTER = False
def credits(n, items):
    d, c = load_pic(n); o = c.copy(); ERASED.clear()
    colors = {v for r in c.px for v in r if v != 255}
    for box, lines, scale, align in items: erase_box(c, box, pad=1)
    for box, lines, scale, align in items:
        k = len(lines); hh = (box[3] - box[1]) / k
        for i, t in enumerate(lines):
            bx = (box[0], round(box[1] + i * hh), box[2], round(box[1] + (i + 1) * hh))
            x0, x1 = draw_line(c, t, bx, scale, colors, align, ink=INK)
            print(n, t, x0, x1)
    finish(n, d, c, o)
S1, S2 = 2.0, 1.45
credits(10001, [((272, 205, 410, 239), ['Progettazione'], S1, 'c')])
credits(10002, [((193, 196, 504, 227), ['Programmatori capo'], S1, 'c')])
credits(10003, [((254, 203, 443, 230), ['Direzione artistica'], S1, 'c')])
credits(10004, [((268, 209, 418, 240), ['Produttore'], S1, 'c')])
credits(10005, [((140, 206, 321, 224), ['Programmatori di gioco'], S2, 'c'),
                ((379, 227, 537, 266), ['Programmatore 3D/', 'Sistemi di squadra'], S2, 'c')])
credits(10006, [((177, 183, 284, 197), ['Grafica di gioco'], S2, 'c'),
                ((358, 230, 546, 248), ['Illustratore graphic novel'], 1.25, 'c')])
credits(10007, [((150, 181, 315, 200), ['Assistenza progettazione'], 1.3, 'c'),
                ((365, 171, 538, 207), ['Musica, dialoghi', 'ed effetti sonori'], S2, 'c'),
                ((187, 293, 272, 309), ['Controllo qualità'], S2, 'c'),
                ((378, 277, 542, 313), ['Testi dei dialoghi/', 'Direzione doppiaggio'], S2, 'c')])
credits(10008, [((120, 160, 336, 183), ['Programmatori di sistema'], 1.3, 'c'),
                ((365, 162, 545, 200), ['Creatori ed editor', 'del mondo 3D'], S2, 'c'),
                ((235, 306, 430, 325), ['Assistenza mondo 3D'], S2, 'c')])
credits(10009, [((135, 166, 327, 226), ['Testi del manuale', 'e testi aggiuntivi', 'del gioco'], S2, 'c'),
                ((389, 171, 536, 210), ['Altri autori', 'di ambientazione'], S2, 'c'),
                ((242, 339, 482, 357), ['Assistenza effetti sonori'], S2, 'c')])
credits(10010, [((250, 120, 435, 144), ['Impaginazione manuale'], 1.6, 'c'),
                ((215, 206, 472, 233), ['Programmazione contenuti'], 1.6, 'c'),
                ((221, 324, 461, 377), ['Guru di QA/collaudo e', 'domatore di dati'], 1.6, 'c')])
credits(10011, [((202, 129, 493, 165), ['Ringraziamenti speciali a'], 2.2, 'c')])
credits(10012, [((128, 128, 362, 152), ['Altri ringraziamenti a . .'], 1.6, 'l')])
credits(10013, [((185, 165, 342, 192), ['Responsabile QA'], 1.6, 'r')])
