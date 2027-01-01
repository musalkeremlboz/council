"""Bugünkü arama: aynı notlar, aynı sorular. Sonuçları ve süreleri dosyaya yazar."""
import sys, json, time, random, re, statistics as st, importlib.util as u
B = __import__('os').environ['ARAMA']+'/'
sys.path.insert(0, B + 'eski')
from pathlib import Path
from council.index import Index, note_paths, chunks
V = Path(B + 'kopya')
s = u.spec_from_file_location('g', B + 'soru/gold.py'); g = u.module_from_spec(s); s.loader.exec_module(g)
S = [dict(tur='84', q=q, sinif=c, cevap=a) for c, q, a in g.GOLD] + [dict(tur='84', q=x['q'], sinif=x['cat'], cevap=x['answers']) for x in json.load(open(B + 'soru/gold2.json'))]
S += [dict(tur='17', q=x['question'], beklenen=x['expect']) for x in json.load(open(B + 'soru/questions.json'))]
S += [dict(tur='disi', q=q) for q in g.OFFTOPIC]
yollar = sorted(note_paths(V))
metin = {p: (V / p).read_text(encoding='utf-8', errors='replace') for p in yollar}
r = random.Random(20270101)
havuz = [w for t in metin.values() for w in re.findall(r'\S+', t)]
for i in range(600):
    a = r.randrange(len(havuz) - 12); S.append(dict(tur='rastgele', q=' '.join(havuz[a:a + r.randint(1, 10)])))
for q in ['', ' ', 'a', '_', 'council_search', '__init__', 'note_query ne', 'ŞİFRE', 'şi̇fre', 'ş', 'café É', 'iş', 'memur', 'ne nasıl', 'x' * 400, '🍅 domates', '"tırnak" AND OR NOT', "I'm İstanbul'da", '2026-12-31', '٣ ١٢', 'привет мир', 'ne ne ne', 'kaç not var', '-- * ( )']:
    S.append(dict(tur='uc', q=q))
json.dump([x['q'] for x in S], open(B + 'sorular.json', 'w'), ensure_ascii=False)
json.dump(S, open(B + 'sorular-tam.json', 'w'), ensure_ascii=False)
json.dump([[p, h, b] for p in yollar for h, b in chunks(metin[p])], open(B + 'eski-parca.json', 'w'), ensure_ascii=False)
db = Path(B + 'eski.sqlite3'); db.unlink(missing_ok=True)
t = time.perf_counter(); ix = Index(db)
with ix.db:
    for p in yollar: ix.update_file(p, metin[p])
kur = time.perf_counter() - t
out, sure = [], []
for x in S:
    en = []
    for _ in range(3):
        t = time.perf_counter(); h = ix.search(x['q'], limit=8, synonyms=True); en.append(time.perf_counter() - t)
    sure.append(min(en) * 1000); out.append([[a['path'], a['heading'], a['text'], a['score'], a.get('via', '')] for a in h])
json.dump(dict(sonuc=out, sure=sure, kur=kur, parca=ix.size()), open(B + 'eski.json', 'w'), ensure_ascii=False)
n = [s for s, x in zip(sure, S) if x['tur'] in ('84', '17')]
print('parça', ix.size(), 'kurma sn', round(kur, 2), 'soru ms orta', round(st.median(n), 2), 'en çok', round(max(n), 2), '| dosya MB', round(db.stat().st_size / 1e6, 1), '| eşanlam grubu', len(ix.synonym_groups()))
