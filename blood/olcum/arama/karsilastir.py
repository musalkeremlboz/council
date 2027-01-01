import json, statistics as st
B=__import__('os').environ['ARAMA']+'/'
S=json.load(open(B+'sorular-tam.json')); E=json.load(open(B+'eski.json')); Y=json.load(open(B+'yeni.json'))
ep=json.load(open(B+'eski-parca.json')); yp=json.load(open(B+'yeni-parca.json'))
f=[i for i,(a,b) in enumerate(zip(ep,yp)) if a!=b]
print('bölme: eski',len(ep),'yeni',len(yp),'farklı',len(f) if len(ep)==len(yp) else '?', f[:3])
if f: print('  ilk fark not:',ep[f[0]][0],'| başlık aynı',ep[f[0]][1]==yp[f[0]][1],'| uzunluk',len(ep[f[0]][2]),len(yp[f[0]][2]))
tur={}
for i,(s,a,b) in enumerate(zip(S,E['sonuc'],Y['sonuc'])):
    ayni=len(a)==len(b) and all(x[:3]==y[:3] and x[4]==y[4] and abs(x[3]-y[3])<0.0011 for x,y in zip(a,b))
    puan=len(a)==len(b) and all(abs(x[3]-y[3])<0.0011 for x,y in zip(a,b))
    t=tur.setdefault(s['tur'],[0,0,0,[]]); t[0]+=1; t[1]+=ayni; t[2]+=puan
    if not ayni: t[3].append(i)
for k,(n,a,p,x) in tur.items(): print(f'{k:9} {n:4} soru, birebir aynı {a}, puanlar aynı {p}', x[:6])
def dogru(R,k=8):
    a=sum(any(c.lower() in (h[1]+'\n'+h[2]).lower() for h in r[:k] for c in s['cevap']) for s,r in zip(S,R) if s['tur']=='84')
    b=sum(any(h[0] in s['beklenen'] for h in r[:k]) for s,r in zip(S,R) if s['tur']=='17')
    return a,b
print('84 soruda cevap bulundu: eski',dogru(E['sonuc'])[0],'yeni',dogru(Y['sonuc'])[0],'| 17 kayıtlıda: eski',dogru(E['sonuc'])[1],'yeni',dogru(Y['sonuc'])[1])
for ad,R in(('eski',E),('yeni',Y)):
    n=sorted(x for x,s in zip(R['sure'],S) if s['tur'] in('84','17')); h=sorted(R['sure'])
    print(ad,'gerçek soru ms: orta',round(st.median(n),3),'%95',round(n[int(len(n)*.95)],3),'en çok',round(n[-1],3),'| tümü orta',round(st.median(h),3))
print('kurma: eski sn',round(E['kur'],2),'| yeni ms',Y['oku'],'+',Y['kur'],'| sözcük',Y['soz'])
