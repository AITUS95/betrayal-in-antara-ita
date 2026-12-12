import sys, os, subprocess, re
OUT = sys.argv[1]; sys.argv = ['x']
D = os.path.dirname(os.path.abspath(__file__))
exec(open(f'{D}/sci.py').read()); exec(open(f'{D}/gfx.py').read())
from PIL import Image
os.makedirs(OUT, exist_ok=True)
res = read_map(GAME + '/resmap.001'); vol = open(GAME + '/ressci.001', 'rb').read()
pal = parse_pal(load(11, 999, res, vol))
words = set(w.strip().lower() for w in open('/usr/share/dict/words')) if os.path.exists('/usr/share/dict/words') else None
log = open(f'{OUT}/ocr.tsv', 'w')
for t, n in sorted(res):
    if t != 0 or 7800 <= n <= 9999: continue
    try:
        d = load(t, n, res, vol)
        for l, c, ch, m in view_cels(d):
            if m or c > 0: continue
            cel = decode_cel(d, ch); w, h = cel[0], cel[1]
            if w < 30 or h < 10 or w * h > 400 * 300: continue
            im = to_img(cel, pal).convert('L').resize((w * 3, h * 3), Image.LANCZOS)
            p = f'{OUT}/v{n}_{l}.png'; im.save(p)
            txt = subprocess.run(['tesseract', p, '-', '--psm', '6', '-l', 'eng'], capture_output=True, text=True).stdout
            ws = re.findall(r'[A-Za-z]{3,}', txt)
            good = [x for x in ws if words is None or x.lower() in words]
            if good:
                log.write(f'{n}\t{l}\t{w}x{h}\t{" ".join(good)}\t{" ".join(txt.split())[:80]}\n'); log.flush()
            else:
                os.remove(p)
    except Exception as e:
        log.write(f'{n}\terr\t{e}\n')
