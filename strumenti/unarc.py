import sys,struct,os,re
sys.path.insert(0,os.path.dirname(__file__)); from blast import explode
arc,outdir=sys.argv[1],sys.argv[2]; os.makedirs(outdir,exist_ok=True)
d=open(arc,'rb').read(); p=6; ents=[]
while True:
    assert d[p:p+4]==b'DH91',p
    name=d[p+4:p+18].split(b'\0')[0].decode(); size=struct.unpack_from('<I',d,p+18)[0]; p+=26
    if name=='THE_END': break
    ents.append((name,size))
for name,size in ents:
    out=explode(d[p:p+size]); p+=size
    open(os.path.join(outdir,name),'wb').write(out)
print(len(ents),'files, end',p,'of',len(d))
