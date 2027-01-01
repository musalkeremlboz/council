"""Notları bilerek bozar; iki arama da aynı dosyaları aynı bölmeli ve aynı bulmalı. Notlar uydurma.py'den ya da bir kopyadan gelir.
boz.py ARAMA_PROGRAMI"""
import sys, json, random, shutil, subprocess, pathlib, unicodedata
B=__import__('os').environ['ARAMA']+'/'; sys.path.insert(0,B+'eski')
from council.index import Index, chunks
r=random.Random(7); K=pathlib.Path(B+'bozuk'); shutil.rmtree(K,ignore_errors=True); K.mkdir()
kay=sorted(pathlib.Path(B+'kopya').rglob('*.md')); ek=[b'\r\n',b'\r',b'\x0b',b'\x1c',b'\xc2\x85',b'\xe2\x80\xa8',b'\xff',b'\xc3',b'\xf0\x9f',b'```\n',b'# ',b'\n#### \xc5\x9e\xc4\xb0 \n',b'\n#####x\n',b'\xc2\xa0',b'- ',b'12) ',b'\x00','s\u0327i\u0307'.encode(),'\u0915\u094d\u0937 \u05d0\u05d1 \u6f22\u5b57 \uff21\uff22'.encode(),b'_',b'=']
def yaz(ad,b): p=K/ad; p.parent.mkdir(exist_ok=True,parents=True); p.write_bytes(b)
for i in range(260):
    b=bytearray(r.choice(kay).read_bytes()[:r.randint(0,9000)])
    for _ in range(r.choice([0]*12+list(range(1,31)))):   # bir kısmı bozulmadan kalır
        o=r.randint(0,len(b)); b[o:o+r.choice([0,0,1,3])]=r.choice(ek)
    yaz(f"{r.choice(['log','a','knowledge'])}/{i}.md",bytes(b))
for i,b in enumerate([b'',b'\n\n',b'#',b'# ',b'# \n',b'#### a',b'##### a',b'```',b'```\n# a\n```\n# b',b'x'*3000,b'# '+b'b'*900,b'# b\n'+b'- m m\n'*400,'ş'.encode()*701,'ş'.encode()*700,b'#x\n'+b'- y\n'*500,b'\xef\xbb\xbf# bom',b'- \n- \n'*300]): yaz(f'uc/{i}.md',b)
yaz('knowledge/esanlamlar.md','# Eş\n- iş = memur = görev\n- görev = vazife\n* uzun dört sözcüklük bir cümle = x\n```\na = b\n```\n- araba=oto = binek araç\n'.encode())
yol=sorted(str(p.relative_to(K)) for p in K.rglob('*.md')); met={p:(K/p).read_text(encoding='utf-8',errors='replace') for p in yol}
p=pathlib.Path(B+'bozuk.sqlite3'); p.unlink(missing_ok=True); ix=Index(p)
for y in yol: ix.update_file(y,met[y])
h=[w for t in met.values() for w in t.split()]; qs=[' '.join(r.choice(h) for _ in range(r.randint(1,7))) for _ in range(380)]+['iş','görev ver','binek araç','oto','vazife memur','x = y','ŞİFRE _a_b','漢字 אב','क्ष','\u0301','a\u0301 b','__','_ab','ab_','\x00']
qs=[q.encode('utf-8','replace').decode() for q in qs]; json.dump(qs,open(B+'boz-soru.json','w'),ensure_ascii=False)
A=sys.argv[1]
for a in (['parca',str(K),B+'boz-parca.json'],['olc',str(K),B+'boz-soru.json',B+'boz-yeni.json']):
    x=subprocess.run([A]+a,capture_output=True,text=True); print(a[0],'çıkış',x.returncode,x.stderr[:200])
yp=json.load(open(B+'boz-parca.json')); ep=[[p,a,b] for p in yol for a,b in chunks(met[p])]
f=[i for i,(a,b) in enumerate(zip(ep,yp)) if a!=b]; print('bölme',len(ep),len(yp),'farklı',len(f))
for i in f[:3]: print('  ',ep[i][0],repr(ep[i][1][:60]),repr(yp[i][1][:60]),repr(ep[i][2][:80]),repr(yp[i][2][:80]))
Y=json.load(open(B+'boz-yeni.json'))['sonuc']; n=0; fark=[]
for q,b in zip(qs,Y):
    a=[[x['path'],x['heading'],x['text'],x['score'],x.get('via','')] for x in ix.search(q,limit=8,synonyms=True)]
    ok=len(a)==len(b) and all(x[:3]==y[:3] and x[4]==y[4] and abs(x[3]-y[3])<.0011 for x,y in zip(a,b)); n+=ok
    if not ok: fark.append((q,[(x[0],x[3],x[4]) for x in a][:3],[(x[0],round(x[3],3),x[4]) for x in b][:3]))
print('soru',len(qs),'aynı',n)
for x in fark[:6]: print('  ',repr(x[0])[:110],x[1],x[2])
sys.exit(bool(f or fark or len(ep)!=len(yp)))
