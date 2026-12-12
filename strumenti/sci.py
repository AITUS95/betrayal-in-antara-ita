import struct, sys, os, json
GAME = sys.argv[1] if len(sys.argv)>1 else '/home/aitus/antara-ita/discs/disc1'

def lzs(data, outlen):
    out = bytearray(); pos=0; bitbuf=0; nbits=0
    def bits(n):
        nonlocal pos, bitbuf, nbits
        while nbits < n:
            bitbuf = (bitbuf<<8) | (data[pos] if pos < len(data) else 0); pos+=1; nbits+=8
        nbits -= n
        return (bitbuf >> nbits) & ((1<<n)-1)
    def complen():
        v = bits(2)
        if v<3: return v+2
        v = bits(2)
        if v<3: return v+5
        l=8
        while True:
            n=bits(4); l+=n
            if n!=15: return l
    while len(out) < outlen:
        if bits(1):
            if bits(1):
                off = bits(7)
                if off==0: break
            else:
                off = bits(11)
            l = complen()
            for _ in range(l): out.append(out[-off])
        else:
            out.append(bits(8))
    return bytes(out)

def read_map(path):
    m = open(path,'rb').read()
    types=[]; i=0
    while True:
        t=m[i]; off=struct.unpack_from('<H',m,i+1)[0]; types.append((t,off)); i+=3
        if t==0xff: break
    res={}
    for (t,off),(_,end) in zip(types,types[1:]):
        for j in range(off,end,6):
            num,o=struct.unpack_from('<HI',m,j); res[(t,num)]=o
    return res

def load(t,num,res,vol):
    o=res[(t,num)]
    rt,rn,ps,us,comp=struct.unpack_from('<BHIIH',vol,o)
    d=vol[o+13:o+13+ps]
    if comp==0: return d
    if comp==32: return lzs(d,us)
    raise Exception('comp %d'%comp)

def parse_msg(d):
    ver,_,_,cnt=struct.unpack_from('<IHHH',d,0)
    recs=[]
    for k in range(cnt):
        b=10+k*11
        n,v,c,s,tk=d[b:b+5]; so=struct.unpack_from('<H',d,b+5)[0]
        e=d.index(0,so)
        recs.append(dict(noun=n,verb=v,cond=c,seq=s,talker=tk,ref=list(d[b+7:b+11]),text=d[so:e].decode('cp1252')))
    return ver,recs

def msg_meta(d):
    v,a,b,cnt=struct.unpack_from('<IHHH',d,0)
    return dict(b=b, trailer=d[a+6:].hex())

def build_msg(ver, recs, b=0, trailer=b'', enc='cp1252'):
    cnt=len(recs); head=10+cnt*11
    strs=bytearray(); offs=[]; seen={}
    dedup = sum(len(r['text'].encode(enc))+1 for r in recs)+head > 65000
    for r in recs:
        tb=r['text'].encode(enc)
        if dedup and tb in seen: offs.append(seen[tb]); continue
        seen[tb]=head+len(strs); offs.append(seen[tb]); strs+=tb+b'\0'
    assert head+len(strs)-6 < 65536, 'message resource too large'
    body=bytearray(struct.pack('<IHHH',ver,head+len(strs)-6,b,cnt))
    for r,o in zip(recs,offs):
        body+=bytes([r['noun'],r['verb'],r['cond'],r['seq'],r['talker']])+struct.pack('<H',o)+bytes(r['ref'])
    return bytes(body+strs+trailer)

def write_patch(path, j, enc='cp1252'):
    d=build_msg(j['version'],j['records'],j['b'],bytes.fromhex(j['trailer']),enc)
    open(path,'wb').write(bytes([15,0])+d)
