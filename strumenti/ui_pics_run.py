exec(open('/home/aitus/antara-ita/tools/ui_pics.py').read().replace("if __name__ == '__main__':", "if False:"))
OUTD = '/home/aitus/antara-ita/'
def run(n, items):
    d, c = load_pic(n); o = c.copy(); ERASED.clear()
    colors = set(v for r in c.px for v in r)
    colors = {v for v in colors if v != 255}
    for boxes, lines, scale, align in items:
        if align == 'title': continue
        for bx in boxes: erase_box(c, bx)
    for boxes, lines, scale, align in items:
        # distribute new lines over the original vertical span
        t = min(b[1] for b in boxes); btm = max(b[3] for b in boxes); l = min(b[0] for b in boxes); r = max(b[2] for b in boxes)
        n_ = len(lines); hh = (btm - t) / n_ if n_ > 1 else (btm - t)
        if n_ != len(boxes) and n_ > 1:
            step = max(hh, 13 * scale)
            mid = (t + btm) / 2; t = mid - step * n_ / 2; hh = step
        for i, txt in enumerate(lines):
            if n_ == len(boxes): bx = boxes[i]
            else: bx = (l, round(t + i * hh), r, round(t + (i + 1) * hh))
            if align == 'title': draw_title_from_letters(c, bx, scale, colors); x0 = x1 = 0
            elif align == 'big': x0, x1 = draw_big(c, txt, bx, scale, colors)
            else: x0, x1 = draw_line(c, txt, bx, scale, colors, align)
            print(n, txt, x0, x1)
    finish(n, d, c, o)
def finish(n, d, c, o):
    d2 = bytearray(d); set_cel(d2, c.ch, c.w, c.h, c.flat())
    for p in [OUTD + 'build/views/%d.p56' % n, OUTD + 'game/resource/%d.p56' % n]: save_pic_patch(p, d2)
    raw = open(OUTD + 'build/views/%d.p56' % n, 'rb').read()[len(PIC_HDR):]
    cc = decode_cel(raw, c.ch); assert bytes(cc[6]) == c.flat()
    a = to_img((o.w, o.h, 0, 0, o.skip, 0, o.flat()), PAL); b = to_img((c.w, c.h, 0, 0, c.skip, 0, bytes(cc[6])), PAL)
    sh = Image.new('RGB', (1280, 480)); sh.paste(a, (0, 0)); sh.paste(b, (640, 0)); sh.save(SCR + 'chk_pic%d.png' % n)
T = (282, 55, 446, 100)
run(10126, [([(282, 52, 446, 102)], ['Opzioni'], [0, 1, 'z', 3, 4, 5, 3], 'title'),
            ([(190, 129, 283, 149)], ['Passo'], 1.3, 'c'),
            ([(190, 278, 288, 298)], ['Rotazione'], 1.3, 'c'),
            ([(411, 141, 520, 155), (411, 157, 520, 171)], ['Pannello', 'bloccato'], 1.3, 'c'),
            ([(413, 188, 506, 203), (413, 206, 506, 221)], ['Centra', 'pagina'], 1.3, 'c'),
            ([(412, 239, 536, 254), (431, 258, 517, 272)], ['Movimento a', 'bassa risoluzione'], 1.3, 'c')])
run(10128, [([(256, 52, 424, 102)], ['Opzioni'], [0, 1, 'z', 3, 4, 5, 3], 'title'),
            ([(166, 130, 322, 151), (197, 155, 298, 171)], ['Note automatiche', 'mappa'], 1.3, 'c'),
            ([(182, 198, 226, 211)], ['Forzieri'], 1.3, 'l'),
            ([(182, 229, 299, 244)], ['Locande e taverne'], 1.3, 'l'),
            ([(183, 261, 225, 276)], ['Personaggi'], 1.3, 'l'),
            ([(183, 292, 221, 305)], ['Sacchi'], 1.3, 'l'),
            ([(183, 322, 225, 338)], ['Negozi'], 1.3, 'l'),
            ([(182, 353, 238, 369)], ['Templi'], 1.3, 'l'),
            ([(183, 385, 270, 401)], ['Sotterranei'], 1.3, 'l'),
            ([(396, 135, 519, 150), (418, 155, 497, 169)], ['Abilità', 'automatiche'], 1.3, 'c'),
            ([(393, 190, 518, 205), (393, 209, 518, 224)], ['Ricerca incantesimi', 'automatica'], 1.2, 'c'),
            ([(393, 246, 544, 261), (439, 266, 504, 284)], ['Mantieni combattimento', 'automatico'], 1.2, 'c')])

def nuova_partita():
    d, c = load_pic(10124); o = c.copy(); ERASED.clear()
    colors = {v for r in c.px for v in r if v != 255}
    _, c6 = load_pic(10126)
    A4 = title_letters(c, (236, 122, 462, 172)); A6 = title_letters(c6, (282, 52, 446, 102))
    a4 = lambda i: norm_letter(A4[i][0], A4[i][1], A4[i][2], 141)
    a6 = lambda i: norm_letter(A6[i][0], A6[i][1], A6[i][2], 66)
    Ne = a4(0); Nw = [x for x in range(Ne[1]) if sum(v for (px, py), v in Ne[0].items() if px == x and 8 <= py <= 20) < 0.5]
    print('N/e gap columns', Nw)
    ncut = 36
    N = crop_letter(Ne, 0, ncut)
    w_ = a4(1); a_ = a4(3); o_ = a6(4); n_ = a6(5); p_ = a6(1); t_ = a6(2); i_ = a6(3)
    u_ = rot180(n_, 23)
    v_ = crop_letter(w_, w_[1] - 22, w_[1])
    r_ = ({**crop_letter(n_, 0, 13)[0], **crop_letter(n_, 13, 19, (-20, 8))[0]}, 15)
    for b in [(236, 122, 462, 172), (161, 188, 313, 208), (383, 188, 523, 208)]: erase_box(c, b)
    w1 = [N, u_, o_, v_, a_]; w2 = [p_, a_, r_, t_, i_, t_, a_]
    x1 = 347 - 6 - word_width(w1)
    paint_word(c, w1, x1, 141, colors); end = paint_word(c, w2, 347 + 6, 141, colors)
    print('Nuova partita', x1, end)
    for bx, txt in [((161, 188, 313, 208), 'Esperienza'), ((383, 188, 523, 208), 'Difficoltà')]:
        draw_line(c, txt, bx, 1.35, colors, 'c')
    finish(10124, d, c, o)

nuova_partita()
