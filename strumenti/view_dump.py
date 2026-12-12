import sys, os
OUT = sys.argv[1]; nums = [int(x) for x in sys.argv[2].split(',')]; sys.argv = ['x']
D = os.path.dirname(os.path.abspath(__file__))
exec(open(f'{D}/sci.py').read()); exec(open(f'{D}/gfx.py').read())
from PIL import Image, ImageDraw
os.makedirs(OUT, exist_ok=True)
res = read_map(GAME + '/resmap.001'); vol = open(GAME + '/ressci.001', 'rb').read()
pal = parse_pal(load(11, 999, res, vol))
for n in nums:
    d = load(0, n, res, vol); ims = []
    for l, c, ch, m in view_cels(d):
        if m: continue
        cel = decode_cel(d, ch); ims.append((f'{l}.{c}', to_img(cel, pal)))
    W = max(800, max(i.width for _, i in ims) + 10); x = y = rh = 0; pos = []
    for lab, im in ims:
        if x + im.width > W: x = 0; y += rh + 14; rh = 0
        pos.append((lab, im, x, y)); x += im.width + 6; rh = max(rh, im.height)
    sh = Image.new('RGB', (W, y + rh + 14), (40, 40, 40)); dr = ImageDraw.Draw(sh)
    for lab, im, x, y in pos: sh.paste(im, (x, y + 12)); dr.text((x, y), lab, fill=(255, 255, 0))
    sh.save(f'{OUT}/v{n}.png'); print(n, len(ims), sh.size)
