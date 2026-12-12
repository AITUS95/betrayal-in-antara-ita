import struct
def parse_pal(d):
    n=d[10]; e=13+2*n
    start=d[e+10]; cnt=struct.unpack_from('<H',d,e+14)[0]; shared=d[e+17]
    pal=[(255,0,255)]*256; p=e+22
    for i in range(cnt):
        if shared: pal[start+i]=tuple(d[p:p+3]); p+=3
        else: pal[start+i]=tuple(d[p+1:p+4]); p+=4
    return pal
def decode_cel(d, ch):
    w,h=struct.unpack_from('<HH',d,ch); ox,oy=struct.unpack_from('<hh',d,ch+4)
    skip=d[ch+8]; comp=d[ch+9]
    px=bytearray([skip])*(w*h)
    if comp==0:
        off=struct.unpack_from('<I',d,ch+24)[0]; px[:]=d[off:off+w*h]
    else:
        ctl,dat,unc=struct.unpack_from('<III',d,ch+24)
        for y in range(h):
            c=ctl+struct.unpack_from('<I',d,unc+y*4)[0] if False else None
        # row tables: control row offsets at unc, literal row offsets at unc+4*h
        for y in range(h):
            cp=ctl+struct.unpack_from('<I',d,unc+y*4)[0]
            lp=dat+struct.unpack_from('<I',d,unc+h*4+y*4)[0]
            x=0; row=y*w
            while x<w:
                c=d[cp]; cp+=1
                if not c&0x80:
                    n=c; px[row+x:row+x+n]=d[lp:lp+n]; lp+=n
                elif c&0x40:
                    n=c&0x3f; px[row+x:row+x+n]=bytes([skip])*n
                else:
                    n=c&0x3f; px[row+x:row+x+n]=bytes([d[lp]])*n; lp+=1
                if n==0: raise ValueError('zero run')
                x+=n
    return w,h,ox,oy,skip,comp,px
def view_cels(d):
    hs=struct.unpack_from('<H',d,0)[0]; nloops=d[2]; lhs=d[12]; chs=d[13]
    out=[]
    for l in range(nloops):
        lh=hs+2+lhs*l; mir=d[lh]
        L = d[lh] if d[lh]!=0xff else l
        lh2=hs+2+lhs*L
        cc=d[lh2+2]; co=struct.unpack_from('<I',d,lh2+12)[0]
        for c in range(cc): out.append((l,c,co+chs*c,mir!=0xff))
    return out
def to_img(cel,pal):
    from PIL import Image
    w,h,ox,oy,skip,comp,px=cel
    im=Image.new('RGB',(max(w,1),max(h,1)),(255,0,255))
    im.putdata([pal[p] if p!=skip else (255,0,255) for p in px] if w and h else [(0,0,0)])
    return im
