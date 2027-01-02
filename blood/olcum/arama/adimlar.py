"""Aynı işleri aynı sırayla iki aramaya yaptırır: not yazma, silme, klasörle eşitleme, seçenekli arama ve aramanın yan
işleri. Her cevap aynı olmalı. Notlar uydurmadır, geçici bir klasörde durur.
adimlar.py ARAMA_PROGRAMI [TOHUM [ADIM]]"""
import collections, json, os, pathlib, random, shutil, subprocess, sys
B = pathlib.Path(os.environ['ARAMA']); sys.path.insert(0, str(B / 'eski'))
import council.index as asil
TOHUM = int(sys.argv[2]) if len(sys.argv) > 2 else 5; ADIM = int(sys.argv[3]) if len(sys.argv) > 3 else 2500
r = random.Random(TOHUM); K = B / 'adim'; shutil.rmtree(K, ignore_errors=True); K.mkdir()

# Python klasörü işletim sisteminin verdiği sırayla okur, bu sıra bilgisayardan bilgisayara değişir. Blood ada göre
# okur. Karşılaştırmada Python'a da ada göre verilir, yoksa eşit puanlı notların sırası ölçülemez.
class Sirali:
    def __init__(s, yer):
        with os.scandir(yer) as l: s.l = sorted(l, key=lambda e: e.name)
    def __enter__(s): return s.l
    def __exit__(s, *a): pass
class Os:
    scandir = Sirali
    def __getattr__(s, ad): return getattr(os, ad)
asil.os = Os()

SOZ = '''bahçe bahce domates fide sulama çiçek bisiklet tamir kitap raf okuma yazar şiir yağmur güneş deniz iskele çay ekmek İstanbul
ISPARTA Iğdır ŞEKER küçük mavi iş görev memur vazife araba oto binek araç karar plan liste tarih proje sunucu bağlantı
bağlantısı bağlanmasını anahtar arama dizin bunu istiyorum lazım nasıl ve bir da the garden water bike note_query _gizli a_b __ x9 42
café cafe naïve ΛΟΓΟΣ λόγος λογος ΟΔΟΣ Ünal'ın 🥑 kitap🥑raf 🍅 漢字 क्ष Ǆ ŉ ẞ Å ﬁ ½ ² ა Ა Ꭰ ꭰ xιy x\u1fbey \U000F02D7kapı kapı \U000F02D7 \U00032000a \ue0b0raf'''.split()
EK = ['', '', '', '', 'lar', 'da', 'ın', 'ları', 'lerimiz', '\u0301', 'Σ', '.Σ', "'den"]
def soz(): return r.choice(SOZ) + r.choice(EK)
def cumle(n=9): return ' '.join(soz() for _ in range(r.randint(1, n)))
def metin():
    s = ''
    for _ in range(r.choice([0, 1, 1, 2, 4, 9])):
        if r.random() < .5: s += '#' * r.randint(1, 5) + ' ' + cumle(3) + r.choice(['\n', '\n\n', '\r\n'])
        s += r.choice([lambda: cumle(20) + '\n', lambda m=r.choice(['-', '-', '1.', '٣)', '१.', '１)', '²)']): ''.join(f'{m} {cumle()}\n' for _ in range(r.choice([2, 30]))), lambda: cumle(200) + '\n', lambda: '```\n# ' + cumle() + '\n```\n'])()
    return s
KISA = ['# Bahçe\n\ndomates fide\n', 'bisiklet tamir\n', '# İş\n\ngörev karar\n', '']   # eşit puanlı notlar çoğalsın
def esanlam(): return '# Eş\n' + ''.join(r.choice(['- ', '- ', '١. ']) + ' = '.join(r.choice(['iş', 'memur', 'görev', 'vazife', 'araba', 'oto', 'binek araç', 'café', 'kitap', 'çay', 'a_b', 'ΛΟΓΟΣ']) for _ in range(r.randint(1, 4))) + '\n' for _ in range(r.randint(0, 5)))
KLASOR = ['', 'log/', 'log/', 'knowledge/', 'projects/a/', 'projects/a/skills/', 'projects/ab/', 'history/', '.gizli/', 'Ş/']
def yeni_yol(): return r.choice(KLASOR) + r.choice(['n', 'ş', 'N', '.n', '_']) + str(r.randint(0, 25)) + r.choice(['.md'] * 9 + ['.txt'])
def icerik(y): return esanlam() if y == asil.SYNONYMS_NOTE else r.choice(KISA) if r.random() < .5 else metin()

p = subprocess.Popen([sys.argv[1], 'dinle', str(K)], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
def sor(is_, **g):
    p.stdin.write((json.dumps({'is': is_, **g}) + '\n').encode()); p.stdin.flush(); s = p.stdout.readline()
    if not s: sys.exit(f'Blood durdu: {is_} {g}')
    return json.loads(s)
db = B / 'adim.sqlite3'; db.unlink(missing_ok=True); ix = asil.Index(db); ix.db.execute('PRAGMA synchronous=OFF')
say = collections.Counter(); dolu = collections.Counter(); farkli = []
def esit(ad, a, b, girdi):
    say[ad] += 1; dolu[ad] += bool(a)
    if a != b: farkli.append((ad, girdi, a, b))
    if farkli and 'ILK_FARKTA_DUR' in os.environ: print('· farklı', farkli[0][0]); p.kill(); sys.exit(1)

def diske(y, b): f = K / y; f.parent.mkdir(parents=True, exist_ok=True); f.write_bytes(b)
def notlar(): return sorted(str(f.relative_to(K)) for f in K.rglob('*') if f.is_file() and not f.is_symlink())
def disk():
    k = r.random(); var = notlar()
    if k < .55 or not var:
        y = r.choice(var) if var and r.random() < .5 else asil.SYNONYMS_NOTE if r.random() < .1 else yeni_yol(); b = icerik(y).encode()
        if r.random() < .15: i = r.randint(0, len(b)); b = b[:i] + r.choice([b'\xff', b'\xc3', b'\x00', b'\r', b'\xe2\x80\xa8', b'\xf0\x9f']) + b[i:]
        diske(y, b)
    elif k < .7: (K / r.choice(var)).unlink()
    elif k < .78: f = K / r.choice(var); f.write_bytes(f.read_bytes())                # saati değişir, içi aynı kalır
    elif k < .84: f = K / r.choice(var); f.write_bytes(f.read_bytes().replace(b'\n', b'\r\n'))
    elif k < .92: y = yeni_yol(); (K / y).parent.mkdir(parents=True, exist_ok=True); (K / r.choice(var)).replace(K / y)
    elif k < .925: shutil.rmtree(K if r.random() < .1 else K / 'projects', ignore_errors=True); K.mkdir(exist_ok=True)
    else:
        b = K / f'bag{r.randint(0, 3)}{r.choice(["", ".md"])}'
        if not b.is_symlink(): b.symlink_to(K / r.choice(var) if r.random() < .5 else K / 'log')
def soru():
    k = r.random()
    return r.choice(['', ' ', 'iş', 'ne', 'bunu nasıl', '__', '_', 'a', '🥑', '\u0301', 'Σ', 'domates fide', 'bisiklet tamir']) if k < .25 else cumle(r.choice([2, 6, 60]) if k < .95 else 300)
def ara():
    q = soru(); yollar = list(dict(ix.db.execute('SELECT path, 1 FROM files'))); az = lambda: set(r.sample(yollar, r.randint(0, len(yollar) * 2 // 3)))
    on = '' if r.random() < .6 else r.choice(['log/', 'projects/a', 'projects/a/', 'knowledge/', asil.SYNONYMS_NOTE, 'yok/', 'ş', *yollar[:3]])
    dis = '' if r.random() < .6 else r.choice(['log/', 'history/', 'projects/', on]); kac = r.choice([0, 1, 2, 3, 8, 8, 25]); konu = r.random() < .5; es = r.random() < .6
    haric = az() if r.random() < .3 else None; cekilen = az() if r.random() < .3 else set()
    a = [[h['path'], h['heading'], h['text'], h['score'], h.get('via', '')] for h in ix.search(q, kac, haric, konu, (lambda y: y not in cekilen) if cekilen else None, on, es, dis)]
    b = sor('ara', q=q, kac=kac, yalniz_konu=konu, esanlam=es, icinde=on, disinda=dis, gizli=sorted((haric or set()) | cekilen))
    puan = len(a) == len(b) and all(abs(x[3] - y[3]) < .00051 for x, y in zip(a, b))   # Python üç basamağa yuvarlar
    esit('ara', [x[:3] + x[4:] for x in a], [x[:3] + x[4:] for x in b] if puan else ['PUAN', [x[3] for x in a], b], dict(q=q, kac=kac, konu=konu, es=es, on=on, dis=dis))
    p_ = [x[3] for x in a if not x[4]]; dolu['eşit puanlı'] += len(set(p_)) < len(p_); dolu['eşanlamlı'] += any(x[4] for x in a); dolu['gizlisi olan'] += bool(a and (cekilen or haric)); dolu['süzülen'] += bool(a and (on or dis))
def yan():
    q = soru(); ms = [metin() for _ in range(3)] + [q, cumle()]
    a = ix.coverage(q, ms); b = sor('karsilar', q=q, metinler=ms)
    esit('karsilar', [x[0] for x in a], [x[0] for x in b] if all(abs(x[1] - y[1]) < 1e-12 for x, y in zip(a, b)) else ['PAY', a, b], q)
    kac = r.choice([0, 1, 8, 99]); esit('gecmeyen', ix.absent(q, kac), sor('gecmeyen', q=q, kac=kac), (q, kac))
    m = r.choice(ms); n = r.choice([0, 1, 5, 40, 300]); esit('ozetle', asil.excerpt(m, q, n), sor('ozetle', metin=m, q=q, kac=n), (m, q, n))
    esit('boy', ix.size(), sor('boy'), '')

for adim in range(ADIM):
    k = r.random()
    if k < .5 or adim < 30:
        for _ in range(r.choice([1, 1, 1, 6])): disk()
        if r.random() < .2: esit('geride', ix.lag(K), sor('geride'), '')
        if r.random() < .9: t = r.random() < .7; esit('esitle', ix.sync(K, incremental=t), sor('esitle', artimli=t), t)
    elif k < .65:
        y = asil.SYNONYMS_NOTE if r.random() < .2 else yeni_yol(); m = icerik(y); ix.update_file(y, m); sor('guncelle', yol=y, metin=m)
    elif k < .72:
        y = r.choice([x for x, in ix.db.execute('SELECT path FROM files')] + ['yok.md']); ix.remove_file(y); sor('sil', yol=y)
    elif k < .75: ix.invalidate(); sor('unut')
    for _ in range(3): ara()
    yan()
    if len(farkli) > 20: break
# klasör okunamayınca Python hata verir, dizin durur; Blood da aynı
K.rename(B / 'adim2'); K.write_text('klasör değil')
try: ix.sync(K); a = 'hata yok'
except NotADirectoryError: a = 'hata'
esit('klasör okunamıyor', a, 'hata' if isinstance(x := sor('esitle'), dict) and 'hata' in x else x, '')
K.unlink(); (B / 'adim2').rename(K); esit('boy', ix.size(), sor('boy'), 'okunamayan klasörden sonra')
# 32 KB'tan uzun sözcük
ix.update_file(asil.SYNONYMS_NOTE, m := '- kuş = ab ' + 'z' * 33000); sor('guncelle', yol=asil.SYNONYMS_NOTE, metin=m); ix.update_file('uzun.md', m := 'ab ' + 'z' * 33001); sor('guncelle', yol='uzun.md', metin=m)
esit('uzun sözcük', [h['path'] for h in ix.search('kuş', synonyms=True)], [h[0] for h in sor('ara', q='kuş', esanlam=True)], '')
p.stdin.close(); p.wait()
print(f'tohum {TOHUM} · adım {adim + 1} · ' + ' · '.join(f'{k} {n} (boş olmayan {dolu[k]})' for k, n in say.items()) + ' · aramaların ' + ', '.join(f'{dolu[k]} tanesi {k}' for k in ('eşit puanlı', 'eşanlamlı', 'gizlisi olan', 'süzülen')) + f' · farklı {len(farkli)}')
for ad, g, a, b in farkli[:5]: print('  ', ad, repr(g)[:300], '\n      Python', repr(a)[:500], '\n      Blood ', repr(b)[:500])
sys.exit(bool(farkli) or p.returncode != 0)
