import sys, json, glob
from PIL import Image, ImageDraw
wd, out = sys.argv[1], sys.argv[2]
caps = json.load(open(f'{wd}/captions.json'))
ims = []
for c in caps:
    im = Image.open(f'{wd}/crops/c{c["id"]:03d}_rgb.png'); ims.append((c['id'], im))
W = 900; y = 0; rows = []
x = 0; rowh = 0; pos = []
for i, im in ims:
    if x + im.width + 40 > W: x = 0; y += rowh + 18; rowh = 0
    pos.append((i, im, x, y)); x += im.width + 40; rowh = max(rowh, im.height)
sheet = Image.new('RGB', (W, y + rowh + 20), (20, 20, 60)); d = ImageDraw.Draw(sheet)
for i, im, x, y in pos:
    sheet.paste(im, (x, y + 14)); d.text((x, y), f'#{i}', fill=(0, 255, 0))
sheet.save(out); print(sheet.size)
