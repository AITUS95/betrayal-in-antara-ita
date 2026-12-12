import struct
def parse_font(d):
    lo,cnt,h=struct.unpack_from('<HHH',d,0)
    offs=struct.unpack_from('<%dH'%cnt,d,6)
    glyphs=[]
    for o in offs:
        w,gh=d[o],d[o+1]; rb=(w+7)//8; rows=[]
        for y in range(gh):
            row=d[o+2+y*rb:o+2+(y+1)*rb]; rows.append([(row[x//8]>>(7-x%8))&1 for x in range(w)])
        glyphs.append((w,gh,rows))
    return lo,h,glyphs
def build_font(lo,h,glyphs):
    cnt=len(glyphs); data=bytearray(); offs=[]
    base=6+2*cnt
    for w,gh,rows in glyphs:
        offs.append(base+len(data)); data+=bytes([w,gh]); rb=(w+7)//8
        for r in rows:
            b=bytearray(rb)
            for x,v in enumerate(r):
                if v: b[x//8]|=0x80>>(x%8)
            data+=b
    return struct.pack('<HHH',lo,cnt,h)+struct.pack('<%dH'%cnt,*offs)+bytes(data)
def render(glyphs,text,scale=3):
    from PIL import Image
    W=sum(glyphs[ord(c)][0] for c in text)+2; H=max(g[1] for g in glyphs)+2
    im=Image.new('L',(W,H),255); x=1
    for c in text:
        w,gh,rows=glyphs[ord(c)]
        for y,r in enumerate(rows):
            for xx,v in enumerate(r):
                if v: im.putpixel((x+xx,1+y),0)
        x+=w
    return im.resize((W*scale,H*scale),0)
