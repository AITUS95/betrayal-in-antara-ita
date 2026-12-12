# 10210: compass letters. SW->SO, W->O, NW->NO (O drawn in the same hard black pixel style)
exec(open('/home/aitus/antara-ita/tools/ui_text.py').read())
from collections import Counter
N = 10210; d, cs = view(N); out = {}
INK = {1}
def redo(k, y0, y1, shape, sy):
    c = cs[k].copy()
    for y in range(y0, y1):
        row = [v for v in c.px[y] if v not in INK and v != c.skip]
        fill = Counter(row).most_common(1)[0][0] if row else 16
        for x in range(c.w):
            if c.px[y][x] in INK: c.px[y][x] = fill
    for j, line in enumerate(shape):
        for i, ch in enumerate(line):
            if ch == '#': c.px[sy + j][1 + i] = 1
    out[k] = c
SMALL = ['..#####..',
         '.##...##.',
         '.##...##.',
         '.##...##.',
         '.##...##.',
         '..#####..']
BIG = ['...###...',
       '.##...##.',
       '##.....##',
       '##.....##',
       '##.....##',
       '##.....##',
       '##.....##',
       '##.....##',
       '##.....##',
       '##.....##',
       '.##...##.',
       '...###...']
redo((0, 5), 12, 19, SMALL, 13)
redo((0, 7), 12, 19, SMALL, 13)
redo((0, 6), 6, 19, BIG, 6)
write_view(N, d, out)
save_sheet('/tmp/claude-1000/s/880867585149/scratchpad/agUI/chk_%d.png' % N, [('%d.%d' % k, cs[k], out[k]) for k in sorted(out)], 8)
