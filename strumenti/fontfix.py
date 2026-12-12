import sys, copy
sys.argv=['x']; exec(open('/home/aitus/antara-ita/tools/sci.py').read()); exec(open('/home/aitus/antara-ita/tools/font.py').read())
FONT_H=12
CP437={0xC7:0x80,0xFC:0x81,0xE9:0x82,0xE2:0x83,0xE4:0x84,0xE0:0x85,0xE5:0x86,0xE7:0x87,0xEA:0x88,0xEB:0x89,0xE8:0x8A,0xEF:0x8B,0xEE:0x8C,0xEC:0x8D,0xC4:0x8E,0xC5:0x8F,0xC9:0x90,0xE6:0x91,0xC6:0x92,0xF4:0x93,0xF6:0x94,0xF2:0x95,0xFB:0x96,0xF9:0x97,0xFF:0x98,0xD6:0x99,0xDC:0x9A,0xA2:0x9B,0xA3:0x9C,0xA5:0x9D,0xE1:0xA0,0xED:0xA1,0xF3:0xA2,0xFA:0xA3,0xF1:0xA4,0xD1:0xA5,0xAA:0xA6,0xBA:0xA7,0xBF:0xA8,0xA1:0xAD}
# accented letters to synthesize: target -> (base, kind)
SYN={0xE0:('a','g'),0xE1:('a','a'),0xE8:('e','g'),0xE9:('e','a'),0xEC:('i','g'),0xED:('i','a'),0xF2:('o','g'),0xF3:('o','a'),0xF9:('u','g'),0xFA:('u','a'),
     0xC0:('A','g'),0xC8:('E','g'),0xC9:('E','a'),0xCC:('I','g'),0xD2:('O','g'),0xD9:('U','g'),0xC1:('A','a'),0xCD:('I','a'),0xD3:('O','a'),0xDA:('U','a')}
def ink_rows(rows): return [y for y,r in enumerate(rows) if any(r)]
def ink_cols(rows): return [x for x in range(len(rows[0]) if rows else 0) if any(r[x] for r in rows)]
def synth(glyphs, base, kind, xtop_lower, captop):
    w,gh,rows=copy.deepcopy(glyphs[ord(base)])
    rows=[list(r) for r in rows]
    if base in 'iI' and base=='i':
        for y in range(0,xtop_lower): rows[y]=[0]*w   # remove dot
    top=min(ink_rows(rows)) if ink_rows(rows) else 0
    cols=ink_cols(rows); cx=(cols[0]+cols[-1])//2 if cols else w//2
    big = FONT_H>=16
    n = 3 if big else (2 if FONT_H>=10 else 1)
    gap = 1
    need = n+gap
    if top < need:
        # free rows by deleting duplicated rows inside the letter body, keep baseline
        ink = ink_rows(rows); mid=(ink[0]+ink[-1])/2
        cands = sorted([y for y in range(ink[0]+1, ink[-1]+1) if rows[y]==rows[y-1]], key=lambda y: abs(y-mid))
        k = need-top
        if len(cands) < k:
            if base in 'Aa': extra=[ink[0]+i for i in range(k)]   # flatten apex
            else: extra=sorted([y for y in range(ink[0]+1, ink[-1]) if y not in cands and rows[y]!=rows[ink[-1]]], key=lambda y: abs(y-mid))
            cands = cands + [y for y in extra if y not in cands]
        for y in sorted(set(cands[:k]), reverse=True): del rows[y]
        for _ in range(len(set(cands[:k]))): rows.insert(0,[0]*w)
        top = min(ink_rows(rows))
    ybot = top-gap-1
    x0 = cx - (n-1)//2
    for k in range(n):
        y = ybot - k
        if y < 0: break
        x = x0 + (n-1) - k if kind=='g' else x0 + k
        for xx in ([x, x+1] if big else [x]):
            if 0 <= xx < w: rows[y][xx]=1
    return (w,gh,rows)
def extend(glyphs, use437=False):
    g=list(glyphs[:128]); orig=glyphs
    sp=glyphs[32]
    xtop=min(ink_rows(glyphs[ord('n')][2])); captop=min(ink_rows(glyphs[ord('E')][2]))
    out=[]
    for c in range(128,256):
        if use437 and c in CP437 and CP437[c] < len(orig): out.append(orig[CP437[c]]); continue
        if c in SYN: out.append(synth(glyphs,*SYN[c],xtop,captop)); continue
        if c==0xA0: out.append(sp); continue
        out.append((sp[0],sp[1],[list(r) for r in sp[2]]))
    return g+out
if __name__=='__main__':
    from PIL import Image
    res=read_map(GAME+'/resmap.001'); vol=open(GAME+'/ressci.001','rb').read()
    import os; os.makedirs('/home/aitus/antara-ita/build/fonts',exist_ok=True)
    ims=[]
    for n in [2,500,501,502,503,999]:
        d=load(7,n,res,vol); lo,h,g=parse_font(d); FONT_H=h
        ng=extend(g, use437=(n==503))
        fd=build_font(lo,h,ng)
        assert parse_font(fd)[2][65]==ng[65]
        open(f'/home/aitus/antara-ita/build/fonts/{n}.fon','wb').write(bytes([7,0])+fd)
        t=''.join(chr(c) for c in [0xE0,0xE8,0xE9,0xEC,0xF2,0xF9,0xC0,0xC8,0xC9,0xCC,0xD2,0xD9])
        ims.append(render(ng,f'{n}: Perché è già così? '+t+' Città più',3))
    W=max(i.width for i in ims); H=sum(i.height for i in ims); out=Image.new('L',(W,H),200); y=0
    for i in ims: out.paste(i,(0,y)); y+=i.height
    out.save('/tmp/claude-1000/s/880867585149/scratchpad/fontsit.png')
