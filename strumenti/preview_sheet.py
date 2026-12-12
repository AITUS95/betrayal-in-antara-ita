import sys, glob
from PIL import Image, ImageDraw
wd, out = sys.argv[1], sys.argv[2]; a, b = int(sys.argv[3]), int(sys.argv[4])
fs = sorted(glob.glob(f'{wd}/preview/*.png'))[a:b]
W, H = 224, 168; cols = 6; rows = (len(fs) + cols - 1) // cols
s = Image.new('RGB', (W * cols, H * rows)); d = ImageDraw.Draw(s)
for i, f in enumerate(fs):
    im = Image.open(f).resize((W, H)); x, y = (i % cols) * W, (i // cols) * H
    s.paste(im, (x, y)); d.text((x + 2, y + 2), f.split('/')[-1][:3], fill=(0, 255, 0))
s.save(out)
