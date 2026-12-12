# Port of Mark Adler's blast.c (PKWare DCL explode)
import struct
LITLEN=bytes([11,124,8,7,28,7,188,13,76,4,10,8,12,10,12,10,8,23,8,9,7,6,7,8,7,6,55,8,23,24,12,11,7,9,11,12,6,7,22,5,7,24,6,11,9,6,7,22,7,11,38,7,9,8,25,11,8,11,9,12,8,12,5,38,5,38,5,11,7,5,6,21,6,10,53,8,7,24,10,27,44,253,253,253,252,252,252,13,12,45,12,45,12,61,12,45,44,173])
LENLEN=bytes([2,35,36,53,38,23])
DISTLEN=bytes([2,20,53,230,247,151,248])
BASE=[3,2,4,5,6,7,8,9,10,12,16,24,40,72,136,264]
EXTRA=[0,0,0,0,0,0,0,0,1,2,3,4,5,6,7,8]
def construct(rep):
    length=[]
    for b in rep:
        l=(b&15)+2; length+=[b>>4 & 0 or (b&15)]*0
        length+= [ (b & 15) ] * ((b>>4)+1)
    n=len(length); MAXBITS=13
    count=[0]*(MAXBITS+1)
    for l in length: count[l]+=1
    offs=[0]*(MAXBITS+1)
    for l in range(1,MAXBITS): offs[l+1]=offs[l]+count[l]
    symbol=[0]*n
    for s,l in enumerate(length):
        if l: symbol[offs[l]]=s; offs[l]+=1
    return count,symbol
class Blast:
    def __init__(s,data): s.d=data; s.p=0; s.bitbuf=0; s.bitcnt=0
    def bits(s,need):
        val=s.bitbuf
        while s.bitcnt<need:
            val|=s.d[s.p]<<s.bitcnt; s.p+=1; s.bitcnt+=8
        s.bitbuf=val>>need; s.bitcnt-=need
        return val&((1<<need)-1)
    def decode(s,h):
        count,symbol=h; code=first=index=0
        bitbuf=s.bitbuf; left=s.bitcnt; length=1
        while True:
            while left:
                code|=(bitbuf&1)^1; bitbuf>>=1
                c=count[length]
                if code<first+c:
                    s.bitbuf=bitbuf; s.bitcnt=(s.bitcnt-length)&7
                    return symbol[index+(code-first)]
                index+=c; first+=c; first<<=1; code<<=1; length+=1; left-=1
            left=(13+1)-length
            if left==0: raise Exception('ran out of codes')
            bitbuf=s.d[s.p]; s.p+=1
            if left>8: left=8
H_LIT=construct(LITLEN); H_LEN=construct(LENLEN); H_DIST=construct(DISTLEN)
def explode(data):
    s=Blast(data); out=bytearray()
    lit=s.bits(8); dictb=s.bits(8)
    if lit>1 or not 4<=dictb<=6: raise Exception('bad header %d %d'%(lit,dictb))
    while True:
        if s.bits(1):
            sym=s.decode(H_LEN); ln=BASE[sym]+s.bits(EXTRA[sym])
            if ln==519: break
            sym=2 if ln==2 else dictb
            dist=s.decode(H_DIST)<<sym; dist+=s.bits(sym); dist+=1
            for _ in range(ln): out.append(out[-dist])
        else:
            out.append(s.decode(H_LIT) if lit else s.bits(8))
    return bytes(out)
