"""Mesajdan asıl isteği ayırmayı ve mesaja uyan beceriyi bulmayı Python ile Blood'a yaptırır; cevap, sıra ve puan aynı olmalı.
Beceriler uydurmadır, klasör geçicidir.   raf.py PROGRAM [TOHUM [ADIM [PARCA]]]   (PARCA: istek ya da raf, yalnız o yarısı)"""
import collections, json, logging, os, pathlib, random, shutil, subprocess, sys, tempfile, threading
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3]))
from council import learn as L, recall as R; from council.store import Store, StoreError
logging.disable(logging.CRITICAL)
TOHUM = int(sys.argv[2]) if len(sys.argv) > 2 else 7; ADIM = int(sys.argv[3]) if len(sys.argv) > 3 else 200; PARCA = sys.argv[4] if len(sys.argv) > 4 else ''
r = random.Random(TOHUM); T = pathlib.Path(tempfile.mkdtemp()).resolve(); K = T / 'vault'; K.mkdir()
P = Store.__new__(Store); P.vault = K; P.data = T; O = L.Learning(P)
p = subprocess.Popen([sys.argv[1], 'dinle', str(K)], stdin=-1, stdout=-1)
def sor(is_, **g):
    bekci = threading.Timer(30, p.kill); bekci.start()
    try: p.stdin.write((json.dumps({'is': is_, **g}, ensure_ascii=r.random() < .5) + '\n').encode()); p.stdin.flush(); s = p.stdout.readline()
    except BrokenPipeError: s = b''
    finally: bekci.cancel()
    if not s: sys.exit(f'Blood durdu: {is_} {str(g)[:400]}')
    return json.loads(s)
say = collections.Counter(); farkli = []
def esit(ad, f, is_, **g):
    try: a = f()
    except StoreError as e: a = {'hata': 'ret', 'soz': str(e)}
    except (KeyError, TypeError, AttributeError, RecursionError): a = {'hata': 'bozuk kayıt'}
    except OSError: a = {'hata': 'dosya'}
    a = json.loads(json.dumps(a)); b = sor(is_, **g)
    if isinstance(b, dict) and b.get('hata') != 'ret': b.pop('soz', 0)
    say[ad] += 1; say[ad + ' (dolu)'] += bool(a and a != [[], 0])
    if a != b:
        farkli.append((ad, g, a, b))
        if 'ILK_FARKTA_DUR' in os.environ: print('· farklı', ad); p.kill(); shutil.rmtree(T); sys.exit(1)
    return a

# ---- asıl istek: kalıptaki her söz, yarım hâli ve çevresi
TAMAM = 'sorunsuz|çözüldü|hallettim|halledildi|halledi|düzeldi|hata yok|sorun yok|sorun  yok|bozuk bir şey yok|sorun da çıkmadı|düzgün çalışıyor|düzgün bir biçimde çalışıyor|düzgünce çalışıyordu|work well|works fine|works perfectly|working fine|is fine|is good|look resolved|looks fixed|looks sorted|look bad|no issue|no issues|no problem|no problems|without a miss|without issues|not really broken|nobody broken|nobody\'s is broken|nobody! is, broken|not. broken|in good shape|in decent shape|in bad shape|not looking to|happy with|unhappy with|Is Fine|İS FİNE'.split('|')
GECIS = ['. ', '; ', '! ', '? ', '.', ', ama ', ' ama ', ' ancak ', ',but ', ' instead ', ', şimdi ', '\nama\n', ' , ama ', '.\u00a0', ' amade ', ', ', ' ']
OLUMSUZ = 'değil değildi hiç not never hardly barely longer no çalışmıyor olmadı bulamadı gelmez gelmezdi gelmezse gitmemiş açılmayacak bitmeyecek mimiyor amadi don\'t isn’t can\'table knot nots hiçbir'.split()
GERI = 'bunu buna bunun bunda bundan bunlar bunları bununla şunu şuna şunun onu ona onun böyle it its this that them these those items itself thesis "it" bu-nu'.split()
DUZ = 'rapor tabloyu düzelt sonra fotoğraf bahçe planı please write the report table garden photos move check Ünlü iş 2026 x_y é 漢字 👍 - ... a.b U.S. ς Σ İ'.split()
def sozler(n, *c): return r.choice([' '] * 9 + ['  ', '\n', '\u2003', '\x1f']).join(r.choice(r.choices([DUZ, *c], [6, *[1] * len(c)])[0]) for _ in range(r.randint(0, n)))
def istek():
    o = ''
    for _ in range(r.choice([1, 1, 1, 2, 3])): o += sozler(6, OLUMSUZ) + r.choice([' ', ' ', '', '. ', '? ']) + r.choice(TAMAM) + r.choice(['', '', ' ' + sozler(3, OLUMSUZ)]) + r.choice(GECIS) + sozler(r.choice([3, 4, 5, 14]), GERI, OLUMSUZ)
    return r.choice(['', '', ' ']) + o + r.choice(['', '.', ' '])
def istek_bak(m): esit('asıl istek', lambda: L.current_request(m), 'simdiki_istek', metin=m)
if PARCA != 'raf':
    for t in TAMAM:
        for g in GECIS: istek_bak(f'rapor {t}{g}yeni tabloyu hemen bugün yaz')
    for w in OLUMSUZ + GERI:
        for m in (f'rapor {w} sorunsuz. tabloyu hemen bugün yaz', f'{w} rapor. sorunsuz {w}. tabloyu hemen bugün yaz', f'rapor sorunsuz. tabloyu {w} hemen bugün yaz', *(f'rapor sorunsuz. {"a " * n}{w} yaz x y z' for n in (7, 8, 9, 10))): istek_bak(m)
    for n in (30, 31, 32, 33, 38, 39, 40, 41): istek_bak('x not ' + 'a' * n + ' broken. yeni tablo yaz bugün hemen'); istek_bak('x düzgün' + ' ' * n + 'çalışıyor. yeni tablo yaz bugün hemen')
    for m in ('', ' ', 'sorunsuz', 'sorunsuz.', 'sorunsuz. a b c', 'sorunsuz. a b c d', 'sorunsuz.a b c d e', 'düzgün\nçalışıyor. a b c d', 'not a\nb broken. a b c d', 'bir? sorunsuz. iki üç dört beş', 'çözüldü. bu çözüldü. a b c d e', 'works fine but but works fine but a b c d'): istek_bak(m)
    for _ in range(ADIM * 30): istek_bak(istek())

# ---- raftaki beceriler
AD = 'tab rap gir bütçe rapor bahçe sulama fotoğraf arşiv tarayıcı giriş slayt sunum oturum kısaltma şube ders hesap tablo takvim bildirim yedek kargo kargocular kargaşalı tablolar tablamız'.split()
EK = ['', '', '', 'yi', 'ler', 'leri', 'nın', 'sı', 'lik', 'de']
def s_(): return r.choice(AD) + r.choice(EK) if r.random() < .8 else r.choice(DUZ + ['ve', 'bir', 'the', 'ab'])
def cumle(n, en=0): return ' '.join(s_() for _ in range(r.randint(en, n)))
def beceri_notu(tur='recipe'): return f'# bütçe rapor\n\n- **When:** bütçe raporu bahçe\n- **Status:** established\n- **Kind:** {tur}\n\n## Steps\nx\n\n## Learned from\nx\n'
def beceri():
    a = f'# {cumle(5, 1)}\n\n- **When:** {cumle(12, 1)}\n- **Status:** {r.choice(["candidate", "established", "established", "retired", "yok"] if r.random() < .5 else ["candidate", "established"])}\n'
    if r.random() < .3: a += f'- **Kind:** {r.choice(["lesson", "lesson", "recipe", "x"])}\n'
    if r.random() < .2: a += '- **Critical:** yes\n'
    if r.random() < .8: a += f'- **Source:** {r.choice(["2026-01-0%d" % r.randint(1, 9), "2026-01-05, session abcd", "kullanıcı", "٢٠٢٦-٠١-٠٥", "2026-1-5"])}\n'
    if r.random() < .4: a += f'- **Revised:** {r.choice(["2026-02-0%d" % r.randint(1, 9), "dün", ""])}\n'
    return a + f'\n## Steps\n{cumle(40, 1)}\n' + (f'\n## Pitfalls\n{cumle(10)}\n' if r.random() < .4 else '') + f'\n## Learned from\n{r.choice(["kullanıcı " + cumle(5), "", "x", "x"])}\n'
PROJE = ['bahce', 'bahce-plani', 'sunum-2026', 'ab', 'proje', 'kargo', 'Büyük Ad', 'ab-xy']
def yol():
    ad = r.choice(AD + ['a b', 'A', 'x-y', '-a', 'bahce-sula', 'ab-c', 'kargo-takip', 'a\\b']).replace('ç', 'c').replace('ı', 'i') + str(r.choice(['', '', 1, 2, 3]))
    return r.choice(['skills', 'skills', f'projects/{r.choice(PROJE)}/skills', f'projects/{r.choice(PROJE)}/skills', 'skills/retired', 'baska']) + f'/{ad}.md'
def yaz(y, m, ham=b''): f = K / y; f.parent.mkdir(parents=True, exist_ok=True); f.write_bytes(m.encode() + ham)
def soru():
    k = r.random()
    if k < .1: return istek()
    if k < .25: return cumle(6) + ' ' + r.choice(['sorunsuz. ', 'çözüldü, ama ']) + cumle(9, 4)   # baştaki söz sayılmaz ama uzunluğa katılır
    if k < .35: return r.choice(PROJE + ['bahç', 'karg', 'kargolar', 'sunum 2026', 'pusula', 'yelken', 'yelk', 'genel', 'planlar', 'kulüp', 'okulu takip']) + ' ' + cumle(3)
    if k < .45: return f'{r.choice(["karg", "tabl"])} ' + ' '.join(r.sample(['kargocular', 'kargoya', 'kargaşalı', 'tablolar', 'tablamız', 'rapor', 'bütçe'], 5))   # bir sözün birkaç yazılışı, sayıları farklı
    return cumle(r.choice([3, 6, 10, 60]))
def durum():
    ys = [*(str(f.relative_to(K)) for f in K.rglob('*.md')), 'yok.md']
    def giris(): return r.choice([{'unopened': r.choice([0, 1, 3, 4, 5, -4, 4.0, 1e9, True, None, '4', 10 ** 30, [4]])}, {'unopened': 4}, {}, None, 4, [4]])
    return r.choice([lambda: json.dumps({'skills': {y: giris() for y in r.sample(ys, min(4, len(ys)))}}), lambda: json.dumps({'skills': r.choice([[], None, 3])}), lambda: '[]', lambda: '{', lambda: '{"skills": {"%s": {"unopened": 9}, "%s": {"unopened": 0}}}' % (ys[0], ys[0]), lambda: '', lambda: '[' * 100000])()
def bak(m):
    esit('uyan beceri', lambda: O.match(m), 'beceri_uyan', metin=m, kac=2); esit('uyan beceri, çok', lambda: O.match(m, 50), 'beceri_uyan', metin=m, kac=50); esit('önerilen', lambda: O.offer(m), 'beceri_oner', metin=m)
    b, a, n = r.choice([3000, 400, 200, 120, 0]), r.choice([0, 0, 50]), r.choice([5, 5, 50, 1, 0])
    for q in (m, None): esit('oturum başı dizini', lambda: O.index(b, a, q, n), 'beceri_dizini', butce=b, ayrilan=a, soru=q, kac=n)
if PARCA != 'istek':
    yaz('skills/ders.md', beceri_notu(tur='lesson')); yaz('skills/tarif.md', beceri_notu()); yaz(R.RECALL, '## Geri çekilen konular\n- `skills/ders.md` · 2026-01-01 · x\n- `skills/tarif.md` · 2026-01-01 · x\n## Kalıcı\n')
    esit('canlılar', lambda: O.live_among(['skills/ders.md', 'skills/tarif.md']), 'beceri_canli', yollar=['skills/ders.md', 'skills/tarif.md']); bak('bütçe rapor bahçe')
    for c in (['skills/ders.md'] * 2, ['skills/ders.md', 'skills/./ders.md', '/skills/ders.md', 'skills/ders.md']): esit('canlılar', lambda: O.live_among(c), 'beceri_canli', yollar=c)   # aynı beceri bir kez
    yaz('projects/dikey/skills/is.md', beceri_notu())   # proje başlığı, Python'un satır saydığı her ayraçtan sonra da bulunur
    for a in '\n\r\x0b\x0c\x1c\x1d\x1e\x1f\x85\u2028\u2029': yaz('projects/dikey/project.md', f'giriş{a}# Yelkenli{a}son'); esit('oturum başı dizini', lambda: O.index(query='yelkenli ne oldu'), 'beceri_dizini', soru='yelkenli ne oldu')
    for a in 'proje projesi project notes notlar notları plan genel yelken'.split(): yaz('projects/dikey/project.md', f'# {a}\n'); esit('oturum başı dizini', lambda: O.index(query=f'{a} ne oldu'), 'beceri_dizini', soru=f'{a} ne oldu')   # genel söz proje adı değildir
    for a in [': ', ':', ' - ', ' – ', ' — ', ' · ', ' | ', ' (', '\u00a0(', '- ', ' ']:   # ad, başlığın ilk ayraca kadarıdır
        yaz('projects/dikey/project.md', f'# Pusula{a}yelken okulu\n')
        for m in ('pusula ne oldu', 'yelken ne oldu'): esit('oturum başı dizini', lambda: O.index(query=m), 'beceri_dizini', soru=m)
    r.seed(TOHUM)   # yukarıya durum eklemek aşağıdaki rastgele denemeyi değiştirmesin
    for adim in range(ADIM):
        if farkli[5:]: break
        for _ in range(r.choice([1, 2, 6]) if adim else 12): yaz(yol(), beceri(), r.choice([b''] * 30 + [b'\xff']))
        if r.random() < .15: shutil.rmtree(K / r.choice(['skills', 'projects']), ignore_errors=True)
        if r.random() < .6: yaz(f'projects/{r.choice(PROJE)}/project.md', r.choice(['# Pusula: yelken okulu\n', '# Yelken - kulüp\n', '# Genel plan', 'giriş\x0b# Kargolar · takip\n', '# a\u00a0(b) yelken', '## yok\n', '#  Pusula—yelken\n']), r.choice([b''] * 9 + [b'\xff']))
        if r.random() < .3: yaz(R.RECALL, '## Geri çekilen konular\n' + ''.join(f'- `{y}` · 2026-01-01 · bitti\n' for y in r.sample(['projects/bahce/', 'projects/sunum-2026/', *(x for x in O.skills() if '\\' not in x)], r.randint(0, 2))) + '## Kalıcı\n## Geçmiş\n')
        if r.random() < .4: (T / L.STATE_FILE).write_text(durum())
        esit('dersler', lambda: [x for x, _ in O.lessons()], 'dersler')
        for _ in range(3): bak(soru())
        m = soru(); (T / L.STATE_FILE).write_text('{}'); var = O.match(m, 9)   # uyan becerinin sayacı sınırda
        if var:
            for n in (3, 4, 10 ** 30, 4.0): (T / L.STATE_FILE).write_text(json.dumps({'skills': {var[0]['path']: {'unopened': n}}})); bak(m)
        ys = [str(f.relative_to(K)) for f in K.rglob('*.md')]; ys = r.sample(ys, min(6, len(ys))) + [r.choice(['', ' ', '/', '../x.md', 'skills', 'skills/A.md', 'skills/a.md', 'skills/./rapor.md', '/skills/rapor.md', 'skills\\rapor.md', ' skills/rapor.md', 'skills/retired/rapor.md', 'projects/bahce/skills/rapor.md', 'a\0.md', 'core.md']) for _ in range(5)]
        esit('canlılar', lambda: O.live_among(ys), 'beceri_canli', yollar=ys)
        for y in ys[-7:]: esit('canlı mı', lambda: O.is_live_skill(y), 'beceri_canli_mi', yol=y)
p.stdin.close(); p.wait(); shutil.rmtree(T)
print(f'tohum {TOHUM} · ' + ' · '.join(f'{k} {n}' for k, n in say.items()) + f' · farklı {len(farkli)}')
for ad, g, x, y in farkli[:6]: print('  ', ad, repr(g)[:500], '\n      Python', repr(x)[:500], '\n      Blood ', repr(y)[:500])
sys.exit(bool(farkli) or p.returncode != 0)
