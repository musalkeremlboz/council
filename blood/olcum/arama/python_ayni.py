"""Denetim ölçümü: Blood'daki yöntemin aynısı Python'da; bir de SQLite'ın bellekte duran hâli."""
import sys, json, time, math, bisect, statistics as st
from array import array
B=__import__('os').environ['ARAMA']+'/'
sys.path.insert(0,B+'eski')
import sqlite3
from council import index as I
S=json.load(open(B+'sorular-tam.json')); E=json.load(open(B+'eski.json')); ps=json.load(open(B+'eski-parca.json'))
gercek=[i for i,s in enumerate(S) if s['tur'] in('84','17')]
# 1) aynı yöntem, düz Python. Sözcük ayırma SQLite'tan alınır; yalnız soru süresi ölçülür
c=sqlite3.connect(':memory:'); c.execute("create virtual table t using fts5(a,tokenize='unicode61 remove_diacritics 2')"); c.execute("create virtual table v using fts5vocab(t,'instance')")
c.executemany("insert into t(rowid,a) values(?,?)",((i,I.fold(h+'\n'+b)) for i,(p,h,b) in enumerate(ps)))
yer={}; boy=[0]*len(ps)
for t,d in c.execute("select term,doc from v"): yer.setdefault(t,array('I')).append(d); boy[d]+=2
soz=sorted(yer); N=len(ps); ort=sum(boy)/N; log=[p.startswith('log/') for p,_,_ in ps]
K=[1.2*(.25+.75*b/ort) for b in boy]
def ara(q,kac=8):
    puan={}
    for s in I._subject_stems(q):
        if '_' in s: continue
        a=bisect.bisect_left(soz,s); say={}
        while a<len(soz) and soz[a].startswith(s):
            for d in yer[soz[a]]: say[d]=say.get(d,0)+1
            a+=1
        if not say: continue
        g=math.log((N-len(say)+.5)/(len(say)+.5)); g=g if g>0 else 1e-6
        for d,f in say.items(): puan[d]=puan.get(d,0)+g*(f*2.2/(f+K[d]))
    return sorted(((-(x*.5 if log[d] else x),d) for d,x in puan.items() if ps[d][0]!=I.SYNONYMS_NOTE))[:kac]
t1=[];ay=0
for i in gercek:
    m=9
    for _ in range(3): t=time.perf_counter(); r=ara(S[i]['q']); m=min(m,time.perf_counter()-t)
    t1.append(m*1000); ay+=[ps[d][2] for _,d in r]==[h[2] for h in E['sonuc'][i] if not h[4]]
print('düz Python, aynı yöntem: orta',round(st.median(t1),2),'en çok',round(max(t1),2),'ms | aynı sonuç',ay,'/',len(gercek))
# 2) bugünkü kod, dizin diskte değil bellekte
ix=I.Index(':memory:') if False else None
class M(I.Index):
    def __init__(s):
        super().__init__(I.Path(B+'bellek.sqlite3')); y=sqlite3.connect(':memory:',check_same_thread=False); sqlite3.connect(B+'eski.sqlite3').backup(y); s.db=y
ix=M(); t2=[]
for i in gercek:
    m=9
    for _ in range(3): t=time.perf_counter(); ix.search(S[i]['q'],limit=8,synonyms=True); m=min(m,time.perf_counter()-t)
    t2.append(m*1000)
print('bugünkü kod, dizin bellekte: orta',round(st.median(t2),2),'en çok',round(max(t2),2),'ms')
# 3) tek not değişince bugünkü maliyet
ix=I.Index(I.Path(B+'eski.sqlite3')); import os
t3=[]
for p in sorted({p for p,_,_ in ps})[::23]:
    m=open(B+'kopya/'+p,encoding='utf-8',errors='replace').read(); t=time.perf_counter(); ix.update_file(p,m); t3.append((time.perf_counter()-t)*1000)
print('tek not güncelleme ms: orta',round(st.median(t3),1),'en çok',round(max(t3),1))
