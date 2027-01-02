"""Hatırlatma metnini iki eş klasörde Python ile Blood'a yazdırır: mesajla giden notlar ve beceriler, oturum başı metni, dersler,
haftalık satır, notların günleri, ekrana yazılan listeler. Her cevap harfi harfine aynı olmalı. Notlar uydurmadır.
karsilastir.py PROGRAM [TOHUM [ADIM [GRUP]]]   (GRUP: sondaki listede; boşsa hepsi)"""
import pathlib, sys, types; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'ogrenme'))
import ikiz; from ikiz import *
from council import context as C, history as H, shorten as K, similar as B_; from council.learn import Learning
NO = [0]; K.uuid = LB.uuid = L.uuid = types.SimpleNamespace(uuid4=lambda: types.SimpleNamespace(hex=f'{NO[0]:08x}')); K.now_local = B_.now_local = S.now_local
SANIYE = [1.8e9]; K.time = types.SimpleNamespace(time=lambda: SANIYE[0]); O = Learning(P); GORULEN = [C.SessionSeen()]
HABER = {'yedek': '', 'guncelleme': '', 'raf': ''}
C.start_line = lambda s: HABER['raf']; C.notion = types.SimpleNamespace(start_lines=lambda s: ''); C.update_notice = lambda d: HABER['guncelleme']; P.backup_problem = lambda: HABER['yedek'] or None
bolum_ = H.start_section; H.start_section = lambda s, kim='', gos=frozenset(), now=None: bolum_(s, kim, gos, ZAMAN[0].astimezone())
def gunu(y): P.wait_dates(); return S.Store.updated(P, y)   # Python haritayı arka planda kurar; karşılaştırma hazır olmasını bekler
P.updated = gunu

HECE = [a + b for a in 'bdgkmnprstvyzçş' for b in 'aeıioöuü']
KOK = '''bahçe domates fide sulama çiçek bisiklet tamir kitap raf okuma şiir yağmur iskele çay İstanbul Iğdır küçük görev araç karar liste tarih sunucu
bağlantısı anahtar arama bunu istiyorum lazım nasıl ve bir the garden water bike proje project projesi plan not'''.split()
KOK += [''.join(r.choice(HECE) for _ in range(r.choice([2, 3, 3, 4]))) for _ in range(260)]; EK = ['', '', '', '', 'lar', 'da', 'ın', 'ları', "'den"]
def soz(): return KOK[min(int(r.expovariate(1 / 60)), len(KOK) - 1)] + r.choice(EK)
def cumle(n, en=1): return r.choice([' '] * 20 + ['  ', '\u00a0']).join(soz() for _ in range(r.randint(en, max(n, en))))
PROJE = ['bahce', 'bahce-plani', 'Yeni Ev', 'ev', 'şiir', 'a', 'proje', 'kargo2']
def notu(bolum=4): return ''.join(r.choice(['', f'{"#" * r.randint(1, 3)} {cumle(4)}\n']) + r.choice([cumle(12), cumle(40), cumle(260), ''.join(f'- {cumle(9)}\n' for _ in range(r.choice([2, 12])))]) + '\n\n' for _ in range(r.randint(1, bolum)))
def koy(y, m, ham=b''):
    for k in (KA, KB): f = k / y; f.parent.mkdir(parents=True, exist_ok=True); f.write_bytes(m.encode() + ham)
    P.index.update_file(y, m); sor('guncelle', yol=y, metin=m)
def sil(y):
    for k in (KA, KB): (k / y).unlink(missing_ok=True)
    P.index.remove_file(y); sor('sil', yol=y)
def notlar(): return sorted(str(f.relative_to(KA)) for f in KA.rglob('*.md') if '.git' not in f.parts)
def veriye(ad, m):
    for d in (A, B): (d / ad).unlink(missing_ok=True) if m is None else (d / ad).write_bytes(m if isinstance(m, bytes) else m.encode())
def her(*a, gun='2026-10-05T12:00:00 +0300'):   # iki klasörde aynı git işi, aynı saatle
    for k in (KA, KB): subprocess.run(['git', '-C', str(k), *a], capture_output=True, env={**os.environ, 'GIT_AUTHOR_DATE': gun, 'GIT_COMMITTER_DATE': gun, **{f'GIT_{x}_{z}': 'x' for x in ('AUTHOR', 'COMMITTER') for z in ('NAME', 'EMAIL')}})
def kaydet(gun='2026-10-05T12:00:00 +0300'): her('add', '-A'); her('commit', '-qm', 'notlar', gun=gun)
def beceri(ad=None, tur=None):
    return (f'# {ad or cumle(4)}\n\n- **When:** {cumle(r.choice([8, 50]), 3)}\n- **Status:** {r.choice(["candidate", "established", "established", "retired"])}\n- **Kind:** {tur or r.choice(["lesson", "recipe", "recipe"])}\n'
            f'- **Source:** 2026-0{r.randint(1, 9)}-11\n\n## Steps\n{r.choice(["1. ", ""])}{r.choice([cumle(6), cumle(40), "x" * 170, cumle(6) + " " + "y" * 200])}\n\n## Learned from\nkullanıcı\n')
def kart(): return f'## 2026-11-0{r.randint(1, 3)} 10:0{r.randint(0, 9)} · {cumle(5)} · {r.choice(KOD)}\n\n{r.choice([cumle(20), notu(1).replace("## ", "# "), cumle(200)])}\n\n'
KOD = ['abcd1234', 'ffff0000', 'x-y_z000']
def gecmis():
    t = ZAMAN[0] - dt.timedelta(minutes=r.randint(0, 20 * 1440)); return f'## {t:%Y-%m-%d %H:%M} · {r.choice(["Claude Code", "Codex"])} · {r.choice(PROJE)} · {cumle(r.choice([4, 90]))} · {r.choice(KOD)}\n- First request: "x"\n'
def sabit(boy):
    def dolu(s, n):
        c = ''
        while len(c) < n: c += s()
        return c
    koy('core.md', r.choice(['', '# Çekirdek\n\n']) + dolu(lambda: f'- {cumle(12)}\n', boy * .3)); koy('rules.md', dolu(lambda: f'- 2026-01-02: {cumle(12)}\n', boy * .2))
    koy('threads.md', '# Konular\n\n## Active\n\n' + dolu(lambda: f'### {cumle(5)}\n{cumle(30)}\n\n', boy * .2) + r.choice(['', '## Closed\n### eski\nx\n'])); koy('sessions.md', '# Sessions\n\n' + ''.join(kart() for _ in range(r.randint(0, 4))))
def hafiza(n, bolum=4):
    for _ in range(n):
        k = r.random(); y = r.choice(['', 'log/', 'knowledge/', 'history/', 'shortened/', 'skills/retired/', 'skills/alt/', *(f'projects/{x}/' for x in PROJE)]) + f'n{r.randint(0, 99)}.md'
        koy(y, notu(bolum))
    for _ in range(max(n // 8, 3)): koy(r.choice(['skills/', f'projects/{r.choice(PROJE)}/skills/']) + f'b{r.randint(0, 30)}.md', beceri())
    koy(R.RECALL, '# Geri çekilenler\n\n## Geri çekilen konular\n- `projects/bahce-plani/` · 2026-01-01 · bitti\n- `n3.md` · 2026-01-01 · x\n\n## Kalıcı\n\n## Geçmiş\n'); koy('bagdastirici-rafi.md', notu()); koy('knowledge/esanlamlar.md', '- bahçe = garden\n')
    for a in ('2026-11', '2026-10'): koy(f'history/{a}.md', ''.join(gecmis() for _ in range(r.randint(0, 6))))

def soru():
    k = r.random(); ys = notlar()
    if k < .06: return r.choice(['', ' ', 've bir', 'bunu', '\n', '👍'])
    if k < .3:   # proje adı geçen mesaj
        a = r.choice(PROJE); return f'{cumle(4)} {r.choice([a, a.upper(), a + " ve " + r.choice(PROJE)])} {r.choice(["projesi", "projesinde", "projesi2", "project", "proje", "planı", "", cumle(1) + " projesi"])} {cumle(5)}' if r.random() < .8 else f'{cumle(3)} project {a} {cumle(5)}'
    if k < .75 and ys:   # bir notun sözleri
        m = (KA / r.choice(ys)).read_text(errors='replace').split(); i = r.randrange(len(m) or 1); return ' '.join(m[i:i + r.choice([2, 4, 8, 20])]) + ' ' + cumle(r.choice([1, 3]))
    if k < .85: return f'{cumle(4)} sorunsuz. {cumle(9, 4)}'
    return cumle(r.choice([2, 5, 12, 80]))
def ilgili(m, ot='', butce=3500, kac=5, taban=None):
    def f():
        t = {}; x = C.relevant(P, m, butce, kac, GORULEN[0].get(ot), t, taban); return {'text': x, **t}
    a = esit('mesajla giden notlar', f, 'ilgili', metin=m, oturum=ot, sinir=butce, kac=kac, taban=taban)
    SON[:] = [h['path'] for h in a['shown']]
    for ad, v in (('kesilen', '[…truncated' in a['text']), ('uyarılı', '⚠' in a['text']), ('hepsi elenen', not a['shown'] and a['top'] is not None), ('günlü', bool(re.search(r' · 20\d\d-', a['text'])))): say[ad] += v
    return a
def kutu(m, ot=''): return esit('mesajla giden beceriler', lambda: C.skills_block(O, m, GORULEN[0].get(ot)), 'beceri_kutusu', metin=m, oturum=ot)
def sifirla(ot): GORULEN[0].reset(ot); sor('oturum_sifirla', oturum=ot)
def saatler(): NO[0] += 1; ikiz.ek |= {'kimlik': f'{NO[0]:08x}', 'an': ZAMAN[0].astimezone().isoformat(timespec='seconds'), 'saniye': SANIYE[0], **HABER}
def basla(m='', butce=9000, kim='', kart=2):
    saatler(); a = esit('oturum başı', lambda: C.bootstrap(P, m, butce, kart, kim), 'baslangic', True, metin=m, sinir=butce, kim=kim, kart=kart)
    for ad, v in (('haberli', 'maintenance]'), ('geçmişli', "Other assistants"), ('notlu', '[Relevant notes]'), ('sığmayanlı', 'more '), ('kartlı', 'Latest sessions')): say[ad] += v in str(a)
    return a
def planla(m='', butce=9000, kart=2, duyur=False): saatler(); return esit('oturum başı planı', lambda: C.start_plan(P, butce, kart, duyur, m), 'baslangic_plani', True, metin=m, sinir=butce, kart=kart, duyur=duyur)
def raf(m=''): return esit('dersler ve tarifler', lambda: C.skills_start(O, m), 'beceri_basi', metin=m)
def hafta(): saatler(); return esit('haftalık satır', lambda: B_.weekly_line(P), 'haftalik', True)
def yazilar():
    esit('benzer listesi', lambda: B_.render(B_.groups(P)), 'benzer_yazisi'); esit('işaret listesi', lambda: F.render(F.report(P)), 'isaret_yazisi')
SON = []   # son mesajda çıkan notlar: işaret çoğu zaman onlardan birine konur
def isaretle():
    y = r.choice(SON or notlar()); b = r.choice(['', *(c[0] for c in chunks((KA / y).read_text(errors='replace')))]); t = r.choice(['wrong', 'stale'])
    try: F.Flags(P).set(y, b, t, 'yanlış ' + cumle(r.choice([3, 60])), 'o1')
    except StoreError: return
    veriye('flags.json', (A / 'flags.json').read_bytes())
def yardimci():
    if r.random() < .3: HABER['yedek'] = r.choice(['', 'The off-site backup failed.'])
    if r.random() < .3: HABER['guncelleme'] = r.choice(['', 'COUNCIL was updated.'])
    if r.random() < .3: HABER['raf'] = r.choice(['', '[COUNCIL connector shelf] x; y', '[raf] x\n[notion] ' + cumle(30)])

sor('esitle')
def sifirdan():   # iki dizin de notları aynı sırayla alır: eşit puanda yazılış sırası geçerlidir
    for y in notlar(): m = (KA / y).read_text(); sil(y); koy(y, m)
sifirdan()

def mesajlar():   # küçük hafıza: puan sınırı yok
    hafiza(40); kaydet()
    for i in range(ADIM):
        m = soru(); ot = r.choice(['', 'o1', 'o2', 'o3']); ilgili(m, ot, r.choice([3500, 3500, 900, 250, 199, 0]), r.choice([5, 5, 1, 12, 0]), r.choice([None] * 6 + [0, 1.5, 4])); kutu(m, ot)
        if r.random() < .1: sifirla(ot)
        if r.random() < .15: isaretle()
        if r.random() < .15: koy(r.choice(notlar()), notu())
        if r.random() < .05: sil(r.choice(notlar()))
        if r.random() < .05: kaydet(f'2026-10-{r.randint(1, 28):02}T{r.choice(["00:30", "12:00", "23:30"])}:00 {r.choice(["+0300", "-0800", "+0000"])}')
        if farkli[5:]: return

def buyuk():   # bin parçadan çok: puan ve pay sınırları
    hafiza(300, 9); kaydet(); esit('boy', lambda: P.index.size(), 'boy'); say['büyük hafıza'] += P.index.size() >= C.MIN_SCORE_SECTIONS; puan = collections.Counter()
    for i in range(ADIM):
        m = soru(); a = ilgili(m, r.choice(['', 'b1', 'b2'])); t = a['top'] or 0; puan['10+' if t >= 10 else '6-10' if t >= 6 else '0-6'] += 1
        if i % 10 == 0: basla(m, r.choice([9000, 5000]))
        if farkli[5:]: return
    for k, v in puan.items(): say['en iyi puan ' + k] += v

def sinir():   # tam bin parçanın iki yanı
    for y in notlar(): sil(y)
    koy('a.md', '# Elma armut\n\nelma armut kiraz\n\n# Armut\n\narmut ' + 'dolgu ' * 20); koy('projects/ev/b.md', '# Kiraz dolabı\n\nelma kiraz\n\n# Başka\n\nelma kiraz kiraz\n'); n = P.index.size()
    koy('dolgu.md', ''.join(f'# b{i}\n\nsöz{i} yazı\n\n' for i in range(997 - n)))
    for i in range(6):
        koy(f'ek{i}.md', f'ek{i} tek parça'); esit('boy', lambda: P.index.size(), 'boy')
        for m in ('elma armut', 'armut dolabı nerede', 'ev projesi elma kiraz dolabı', 'elma', 'ev projesi başka elma kiraz', 'kiraz elma hangi dolapta uzun uzun yazılmış başka sözler'): ilgili(m); basla(m)

    # adı geçen projenin içinde sıralama: başlığında konunun sözü olan, yakın puanlı olanın önüne geçer
    DOLU = ' '.join(f'dolgu{j}' for j in range(8))
    for p_ in ('ev', 'yelken', 'yelken-kulubu'):
        for j in range(7): koy(f'projects/{p_}/u{j}.md', f'çapa halat {DOLU} ' + 'x ' * j)
        for ad, b in (('b1', 'Çapa halatı'), ('b2', 'Yelken'), ('b3', 'Projeler'), ('b4', 'Pusu'), ('b5', 'Halat')): koy(f'projects/{p_}/{ad}.md', f'# {b}\n\nçapa halat pusu {DOLU} ' + 'y ' * 9)
        for j in range(0, 60, 6): koy(f'projects/{p_}/t{j}.md', f'# Yelken projesi\n\nçapa halat {DOLU} ' + 'w ' * j)   # adın ve "projesi"nin başlıkta olması öne geçirmez
        koy(f'projects/{p_}/z.md', f'# Halat\n\n{DOLU} {DOLU} {DOLU} {DOLU}'); koy(f'projects/{p_}/skills/alt/k.md', 'çapa halat')
    for m in ('ev projesi çapa halat', 'ev projesi çapa halat pusu', 'yelken projesi çapa halat', 'yelken kulubu projesi çapa', 'yelken kulubu projesinde halat', 'project ev çapa halat', 'çapa project ev', 'ev çapa projesi', 'ev projesi2 çapa', 'ev proje2 çapa halat', 'project2 ev çapa',
              'ev ve yelken projesi çapa', 'ev projesi yelken çapa halat', 'projesi ev çapa', 'EV PROJESİ ÇAPA', 'ev-projesi çapa', 'evi projesi çapa', 'ev planı çapa halat', 'yelken projesi projeler çapa halat', 'ev projesi pusu', 'ev projesi pusu halat', 'çapa', 'yok projesi çapa', 'ev projesi', 'ev projesi halat', 'çapa bir iki uzay'):
        ilgili(m); basla(m)
        for kac in (1, 3, 5, 12): ilgili(m, kac=kac, butce=20000, taban=0)   # taban verilince eleme yok, sıra görünür
    for y in notlar():
        if y.startswith('dolgu'): sil(y)
    for m in ('ev projesi çapa halat pusu', 'ev projesi halat', 'ev projesi dolgu1 dolgu2 halat'): ilgili(m); ilgili(m, kac=12, butce=20000)   # küçük hafızada taban aranmaz

def suzme():   # kendiliğinden verilmeyen notlar
    for y in notlar(): sil(y)
    b = '# elma\n\n- **When:** elma armut kiraz\n- **Status:** {}\n\n## Steps\nelma\n\n## Learned from\nelma\n'
    for y in ('a.md', 'core.md', 'rules.md', 'threads.md', 'sessions.md', 'sessions/2026-01.md', 'bagdastirici-rafi.md', R.RECALL, 'knowledge/esanlamlar.md', 'history/2026-01.md', 'history/a/b.md', 'history\\x.md', 'historya.md', 'shortened/a.md', 'shortenedx.md', 'skills/retired/r.md', 'projects/ev/skills/retired/r.md', 'skills/retired/alt/r.md', 'skills/duz.md', 'log/a.md', 'projects/bitti/a.md', 'projects/bitti2/a.md'): koy(y, 'elma')
    for s in ('candidate', 'retired', 'yok'): koy(f'skills/{s}.md', b.format(s)); koy(f'projects/ev/skills/{s}.md', b.format(s))
    for k in ('', '- `projects/bitti/` · 2026-01-01 · bitti\n'):
        koy(R.RECALL, f'elma\n\n## Geri çekilen konular\n{k}\n## Kalıcı\n\n## Geçmiş\n')
        for m in ('elma', 'ev projesi elma', 'bitti projesi elma'):
            for kac in (40, 3): ilgili(m, butce=20000, kac=kac)
            basla(m)

def baslar():
    for i in range(max(ADIM // 6, 12)):
        if i % 8 == 0:
            for y in notlar(): sil(y)
            hafiza(r.choice([0, 12, 30])); kaydet()
        if i % 2 == 0: sabit(r.choice([0, 500, 4000, 9000, 9500, 14000, 30000]))
        if r.random() < .1: sil(r.choice(['core.md', 'rules.md', 'threads.md', 'sessions.md']))
        ZAMAN[0] += dt.timedelta(days=r.choice([0, 0, 1, 7])); SANIYE[0] += r.choice([1, 8000]); yardimci(); m = soru() if r.random() < .6 else ''
        if r.random() < .5: isaretle()
        basla(m, r.choice([9000, 9000, 9000, 6000, 3000, 1500, 400, 100, 1, 0, -1, -7, 20000]), r.choice(['', 'claude-code', 'codex']), r.choice([2, 2, 1, 0, 5])); planla(r.choice(['', m]), r.choice([9000, 5000, 1200, 7]), 2, r.random() < .3); raf(m)
        if farkli[5:]: return
    koy('core.md', '# x', b'\xff'); basla('x'); planla()

def bolmeler():   # başlık ve kart bölmenin uç durumları
    for y in notlar(): sil(y)
    for t in ('### a\nx\n### b', 'giriş\n### a\n#### b\n### c', '\n\n### a', ' ### a\n###b\n### ', '### a\x0b### b\x1c### c\u2028### d', '### a\r### b', '## Closed\n### a', '### a\n## Closedx\n### b\n## Closed-\n### c', '', '### # a # b #', '# ## ###'):
        for b in (9000, 700, 400): koy('threads.md', t); koy('sessions.md', t.replace('### ', '## ') + ' · a · b ·  kod \n## son · · x'); planla('a b', b); planla('', b, 1); basla('a b', b)
    koy('threads.md', ''.join(f'### {c}\n{d}\n' for c, d in (('elma', 'x'), ('x', 'elma armut kiraz'), ('elma armut', ''), ('kiraz', 'elma'), ('y', 'y')))); koy('n.md', 'elma armut')
    for m in ('elma', 'elma armut', 'kiraz', 'elmalar armudu', 'yok'): planla(m); basla(m)
    for n in range(2060, 2130, 3): koy('core.md', 'k ' * 3200); koy('sessions.md', '## 2026 · a · kod\n' + 'c' * n); planla(); basla()   # son karta yer ayırma sınırı

def sinirlar():   # harf harf sayılan sınırların iki yanı
    for y in notlar(): sil(y)
    satir = lambda n: ('- ' + 'k' * 8 + '\n') * (n // 11) + 'x' * (n % 11)
    koy('sessions.md', '## 2026-11-03 · iş · iki · abcd1234\n' + 'c' * 900 + '\n## 2026-11-02 · b · ffff0000\nx')
    for n in (6209, 6211, 6250, 6299, 6300, 6301): koy('core.md', satir(n)); planla(); basla()
    for b in range(1500, 1524): planla('', b)
    for b in (-2 ** 63, 2 ** 63 - 1): planla('x', b); basla('elma', b); ilgili('elma', '', b)   # taşma olmaz
    koy('core.md', 'kısa'); koy('threads.md', ''.join(f'### {"b" * 90}{j}\n{"g" * 40}\n\n' for j in range(12)))
    for b in range(700, 1900, 31): planla('', b)
    koy('threads.md', '### x\nelma armut kiraz\n### elma\ny\n### armut\nz'); planla('elma armut kiraz'); planla('elma')
    HABER.update(yedek='Yedek alınamadı.', guncelleme='COUNCIL was updated.', raf='[raf] x'); koy('rules.md', '- 2026-01-02: elma armut kiraz ayva\n- 2026-01-03: elma armut kiraz ayva\n'); planla(); planla(duyur=True); basla(); basla(); HABER.update(yedek='', guncelleme='', raf='')
    koy('history/2026-11.md', ''.join(f'## 2026-11-0{j} 10:00 · Codex · ev · başka iş · {k}\n' for j, k in enumerate(['abcd1234', 'ffff0000', 'x-y_z000'], 1)))
    for b in (9000, 2600, 900): basla('', b); basla('', b, 'codex'); basla('', b, kart=1)
    sil('history/2026-11.md'); koy('core.md', satir(9000)); koy('not.md', 'üzüm ' + 'bağ ' * 60)   # ilk mesajın notlarına ayrılan yer sabit notlardan kısılır
    for b in range(4000, 4013): basla('üzüm nerede', b)
    for j in range(6): koy(f'uzun{j}.md', '# Çapa\n\n' + 'çapa halat ' * r.choice([60, 90, 200]))
    for b in range(9000, 9013): basla('çapa halat nerede', b)

def dersler():
    for i in range(max(ADIM // 8, 10)):
        for y in notlar(): sil(y)
        for j in range(r.choice([0, 1, 3, 8, 14])): koy(r.choice(['skills/', f'projects/{r.choice(PROJE)}/skills/']) + f'd{j}.md', beceri(tur=r.choice(['lesson', 'lesson', 'recipe'])))
        raf(); raf(soru()); m = soru(); kutu(m); kutu(m, 'd'); kutu(m, 'd')
        if farkli[5:]: return
    for y in notlar(): sil(y)
    on = '# ab\n\n- **When:** w\n- **Status:** established\n- **Kind:** lesson\n\n## Steps\n{}\n\n## Learned from\nx\n'
    for n in (157, 158, 159, 160, 161, 162): koy('skills/a.md', on.format('a b ' + 'c' * n)); raf(); koy('skills/a.md', on.format('c' * n)); raf(); koy('skills/a.md', on.format('a' * 156 + ' ' + 'b' * (n - 157))); raf()
    sil('skills/a.md')
    for j in range(5): koy(f'skills/a{j}.md', on.format('e' * 100))
    for n in range(1, 260, 2 if ADIM < 100 else 1): koy('skills/a0.md', on.format('e' * 100).replace('# ab', '# ' + 'b' * n)); raf()   # 900 harflik sınırın iki yanı, birer harf

    for y in notlar(): sil(y)
    for j in range(7): koy(f'projects/{"p" * 240}/skills/{"t" * (200 + j)}{j}.md', on.replace('lesson', 'recipe').format('x'))   # tariflerin yeri derslerden kalandır
    for j in range(5): raf(); raf('ab w ' + 'p' * 240); koy(f'skills/u{j}.md', on.format('e' * 120))

def haftalar():
    for y in notlar(): sil(y)
    koy('rules.md', '- 2026-01-02: elma armut kiraz ayva\n- 2026-01-03: elma armut kiraz ayva üzüm\n- 2026-01-04: yelken kürek dümen ıskota\n- 2026-01-05: yelken kürek dümen ıskota çapa\n'); yazilar(); ad = [B_.key(g) for g in B_.groups(P)]
    for g in [None, ad, ad[:1], ad[::-1] + ['x'], [], 0, 3, True, 1.5, '', 'yazı', {}, {ad[0]: 1}, {'x': 1}, [[1]], [{}], [None, 3, ad[1]], [[ad[0]], ad[1]], ['\ud83d' + ad[0]]]:
        for h in ('2026-W01', None, 5): veriye('similar.json', json.dumps({'week': h, 'groups': g})); hafta(); hafta()
    for m in ('', '[', 'null', '[]', '3', '{"week": "2026-W45"}', '\ufeff{}', b'\xff', None): veriye('similar.json', m); hafta()
    for y in range(2018, 2034):   # yılın ilk ve son haftaları
        for g in (dt.datetime(y, 1, 1), dt.datetime(y, 12, 28)):
            for n in range(8): ZAMAN[0] = g + dt.timedelta(days=n, hours=9); hafta()
    ZAMAN[0] = dt.datetime(2026, 11, 3, 9, 5); sil('rules.md'); veriye('similar.json', None); hafta(); yazilar()
    hafiza(30); yazilar(); koy('rules.md', '- 2026-01-02: elma armut kiraz ayva\n- 2026-01-03: elma armut kiraz ayva ' + 'ü' * 200 + '\n'); hafta(); yazilar()
    for _ in range(12): isaretle(); yazilar()
    d = json.loads((A / 'flags.json').read_text()) if (A / 'flags.json').exists() else None
    for a in ('path', 'kind', 'at', 'why', 'section'):
        for v in (None, 3, -1.5, True, [], ['x'], {}, 'uzunca', '', 'ş'):
            if d and isinstance(d, list): veriye('flags.json', json.dumps([{**d[0], a: v}])); yazilar()
    veriye('flags.json', None)

def oturumlar():   # en çok 500 oturum anımsanır, en eskisi unutulur
    for y in notlar(): sil(y)
    koy('a.md', 'elma armut'); koy('b.md', 'elma'); koy('skills/c.md', '# elma armut kiraz\n\n- **When:** elma armut kiraz ayva\n- **Status:** established\n\n## Steps\nx\n\n## Learned from\nx\n'); m = 'elma armut kiraz ayva'
    for i in range(499): ilgili('elma', f's{i}') if i < 3 else GORULEN[0].get(f's{i}') is None or sor('ilgili', metin='', oturum=f's{i}')
    for ot in ('s0', 's498', 'yeni1', 's1', 'yeni2', 's2', 's0', 's3', 's4', ''): ilgili('elma', ot); kutu(m, ot); kutu(m, ot)
    koy('a.md', 'elma armut üzüm'); ilgili('elma', 's0'); koy('a.md', 'elma armut'); ilgili('elma', 's0'); koy('c.md', 'elma armut'); ilgili('elma', 's0'); sifirla('s0'); ilgili('elma', 's0'); kutu(m, 's0'); sifirla('yok')

def gunler():
    for y in notlar(): sil(y)
    ad = ['a.md', 'ş ı.md', 'tırnak".md', 'ters\\.md', 'tab\t.md', 'x\u0085y.md', 'y\u2028a.md', "b'c.md", 'projects/ev/not.md', '-x.md', ':(top)z.md', '2026-01-02.md', '\x01k.md']
    def bak():
        for y in [*ad, 'yok.md', '../a.md']: sor('gunleri_kur') if r.random() < .05 else None
        for y in ad: ilgili('elma ' + str(ad.index(y)) + 'say', '', kac=20)
        ilgili('elma', '', 30000, 30)
    for i, y in enumerate(ad): koy(y, f'elma {i}say')
    bak(); kaydet('2026-03-01T23:30:00 +0000'); bak()
    for i, y in enumerate(ad[:6]): koy(y, f'elma {i}say yeni'); her('add', '-A'); her('commit', '-qm', 'x', gun=f'2026-04-{10 - i:02}T12:00:00 +0300')   # saati geri giden kayıtlar
    bak(); her('checkout', '-qb', 'yan'); koy('a.md', 'elma 0say yan'); kaydet('2026-05-01T12:00:00 +0300'); her('checkout', '-q', '-'); koy('b.md', 'elma 1say'); kaydet('2026-05-02T12:00:00 +0300')
    her('merge', '-q', '--no-edit', 'yan', gun='2026-05-09T12:00:00 +0300'); koy('a.md', (KA / 'a.md').read_text()); ad.append('b.md'); bak()
    her('mv', 'b.md', 'c.md'); sil('b.md'); koy('c.md', 'elma 1say'); ad.append('c.md'); kaydet('2026-06-01T12:00:00 +0300'); bak()
    her('reset', '-q', 'HEAD~2'); bak(); kaydet('2026-06-05T12:00:00 +0300'); bak(); her('commit', '-q', '--amend', '-m', 'y', gun='2026-07-05T12:00:00 +0300'); bak(); her('pack-refs', '--all'); bak()
    her('checkout', '-q', '--detach'); koy('a.md', 'elma 0say son'); kaydet('2026-08-01T12:00:00 +0300'); bak(); her('checkout', '-q', '-'); koy('a.md', (KA / 'a.md').read_text()); bak()
    for k in (KA, KB): (k / '.git' / 'HEAD').rename(k / '.git' / 'HEAD_')
    ilgili('elma', '', 30000, 30)   # baş kaydı okunamayınca eski günler de yazılmaz
    for k in (KA, KB): (k / '.git' / 'HEAD_').rename(k / '.git' / 'HEAD')
    bak()
    her('pack-refs', '--all')   # toplu dal dosyasının satır sonu Windows'unki olunca
    for k in (KA, KB): f = k / '.git/packed-refs'; f.write_bytes(f.read_bytes().replace(b'\n', b'\r\n'))
    P._dates_ok = False; P._dates = {}; yeniden_ac(); sor('esitle'); sifirdan(); ilgili('elma', '', 30000, 30)
    for k in (KA, KB): f = k / '.git/packed-refs'; f.write_bytes(f.read_bytes().replace(b'\r\n', b'\n'))
    her('checkout', '-q', '--orphan', 'bos'); ilgili('elma', '', 30000, 30); kaydet('2026-09-01T12:00:00 +0300'); bak()

def duzen():   # oturum başında raf düzeni: kullanılmayan tarif depoya gider, aynı metinde ve sonraki aramada görülür
    def eski(ad, tur='recipe'): return f'# {ad}\n\n- **When:** elma armut kiraz {ad}\n- **Status:** established\n- **Kind:** {tur}\n- **Source:** 2026-01-11\n\n## Steps\nelma {ad}\n\n## Learned from\nx\n'
    def olc(): m = 'elma armut kiraz'; basla(m); ilgili(m, kac=12, butce=9000); kutu(m); raf(m); basla(m); planla(m, duyur=True)
    def kur(n):
        for y in notlar(): sil(y)
        koy('n.md', 'elma armut kiraz'); koy('core.md', '- elma\n' * 1300); koy('skills/ders.md', eski('ders', 'lesson'))
        for j in range(n): koy(f'skills/e{j}.md', eski(f'bir{j} iki{j} üç{j}'))
        veriye('similar.json', None); veriye('learning.json', json.dumps({'librarian': {'since': '2026-01-01', 'checked': '2026-01-02'}})); kaydet(); ZAMAN[0] += dt.timedelta(days=30); SANIYE[0] += 86400
    for n in (3, 12, 45): kur(n); olc(); ZAMAN[0] += dt.timedelta(days=1); olc(); say['depoya giden'] += len(list((KA / 'skills/retired').glob('e*.md')))
    bozan = [('vault/.git/index.lock', lambda f: f.write_text('')), ('vault/.git/hooks/pre-commit', lambda f: (f.parent.mkdir(exist_ok=True), f.write_text('#!/bin/sh\nexit 1\n'), f.chmod(0o755))), ('vault/skills/retired', lambda f: f.write_text('x')), ('.skill.lock', lambda f: (f.unlink(missing_ok=True), f.mkdir()))]
    for ad, f in bozan:   # düzen yarıda kalır, oturum yine başlar
        for k in (KA, KB): shutil.rmtree(k / 'skills', ignore_errors=True)
        kur(3)
        for d in (A, B): f(d / ad)
        olc()
        for d in (A, B): (d / ad).rmdir() if (d / ad).is_dir() else (d / ad).unlink(missing_ok=True)
    for j in range(ADIM // 3):   # bozuk sayaçlar altında düzen ve kısaltma duyurusu
        if j % 10 == 0: kur(4)
        u = lambda: r.choice([None, 0, 3, -1, 1.5, True, 'x', '', '2026-11-01', '2026-01-01', [], {}, ['skills'], ['library', 3], [[1]], {'a': 1}, SANIYE[0] - 10, SANIYE[0]]); d = {}
        for k, a in (('shorten', ['asked', 'left']), ('librarian', ['checked', 'since', 'full'])): d[k] = {x: u() for x in a if r.random() < .6} if r.random() < .85 else u()
        d['skills'] = {y: {x: u() for x in ('unopened', 'opened', 'helped') if r.random() < .5} for y in ('skills/e0.md', 'skills/ders.md')}
        ZAMAN[0] += dt.timedelta(days=r.choice([0, 1, 7])); veriye('learning.json', json.dumps(d)); planla('elma', duyur=True); basla('elma')
        if farkli[5:]: return
for ad, f in (('mesaj', mesajlar), ('buyuk', buyuk), ('sinir', sinir), ('suzme', suzme), ('basla', baslar), ('bolme', bolmeler), ('sinirlar', sinirlar), ('ders', dersler), ('hafta', haftalar), ('oturum', oturumlar), ('gun', gunler), ('duzen', duzen)):
    if PARCA in ('', ad): f()
bitir()
