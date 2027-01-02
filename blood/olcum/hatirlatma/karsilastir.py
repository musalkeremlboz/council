"""Hatırlatmanın hazır parçalarını iki tarafa yaptırır: gizli söz bulma, beceri notunu okuma, benzer beceri ve kural kümeleri,
başka yardımcıların geçmiş kayıtları. Her cevap aynı olmalı. Notlar ve "gizli sözler" uydurmadır, geçici klasörde durur.
karsilastir.py PROGRAM [TOHUM [ADIM]]"""
import collections, datetime as dt, json, os, pathlib, random, shutil, subprocess, sys, tempfile, threading
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3]))
from council import history, learn, similar; from council.store import Store, StoreError
TOHUM = int(sys.argv[2]) if len(sys.argv) > 2 else 7; ADIM = int(sys.argv[3]) if len(sys.argv) > 3 else 400
r = random.Random(TOHUM); T = pathlib.Path(tempfile.mkdtemp()).resolve(); K = T / 'vault'; K.mkdir()
P = Store.__new__(Store); P.vault = K; P.data = T
p = subprocess.Popen([sys.argv[1], 'dinle', str(K)], stdin=-1, stdout=-1)
def sor(is_, **g):
    bekci = threading.Timer(30, p.kill); bekci.start()
    try: p.stdin.write((json.dumps({'is': is_, **g}, ensure_ascii=r.random() < .5) + '\n').encode()); p.stdin.flush(); s = p.stdout.readline()
    except BrokenPipeError: s = b''
    finally: bekci.cancel()
    if not s: sys.exit(f'Blood durdu: {is_} {g}')
    return json.loads(s)
say = collections.Counter(); dolu = collections.Counter(); farkli = []
def esit(ad, f, is_, **g):
    try: a = f()
    except StoreError as e: a = {'hata': 'ret', 'soz': str(e)}
    except UnicodeDecodeError: a = {'hata': 'bozuk yazı'}
    except ValueError: a = {'hata': 'sıfırlı yol'}
    except RuntimeError: a = {'hata': 'döngü'}
    except OSError: a = {'hata': 'dosya'}
    a = json.loads(json.dumps(a)); b = sor(is_, **g)
    if isinstance(b, dict) and b['hata'] != 'ret': b.pop('soz')
    say[ad] += 1; dolu[ad] += bool(a) and not isinstance(a, dict)
    if isinstance(a, dict): say['hata: ' + a['hata']] += 1
    if a != b: farkli.append((ad, g, a, b))
    if farkli and 'ILK_FARKTA_DUR' in os.environ: print('· farklı', ad); p.kill(); shutil.rmtree(T); sys.exit(1)
    return a

# ---- gizli söz
HR = 'abcXYZ019'
def dizi(n, h=HR): return ''.join(r.choice(h) for _ in range(max(0, n + r.choice([-1, 0, 0, 0, 1, 9]))))
ONCE = ['', '', ' ', '\n', '-', '_', 'a', 'é', '٣', '.', '(', '👍', '\u0301', '/']
TUHAF = [' ', '\t', '\u00a0', '\u2003', '\n', '\x1c', '', '  ']
def karis(s): return ''.join(r.choice([c, c, c.upper(), {'i': 'İ', 's': 'ſ', 'k': '\u212a'}.get(c, c), 'ı' if c == 'i' else c]) for c in s)
def gizli():
    b = r.choice(TUHAF)
    return r.choice(ONCE) + r.choice([
        lambda: '-----BEGIN ' + r.choice(['', 'RSA ', 'OPENSSH ', 'Rsa ', 'PRIVATE KEY ', 'A  B ']) + r.choice(['PRIVATE KEY', 'PRIVATE KEY', 'PUBLIC KEY']) + r.choice(['-----', '-----', '----']),
        lambda: 'sk-' + dizi(20, HR + '_-'), lambda: r.choice(['ghp_', 'gho_', 'ghu_', 'ghs_', 'ghr_', 'ghx_']) + dizi(20), lambda: 'ntn_' + dizi(30), lambda: 'xox' + r.choice('baprsx') + '-' + dizi(10, HR + '-'),
        lambda: 'AKIA' + dizi(16, 'ABZ09'), lambda: 'Bearer' + b * r.choice([1, 2]) + dizi(20, HR + '._~+/=-'), lambda: 'eyJ' + '.'.join(dizi(5, HR + '_-') for _ in range(r.choice([3, 3, 2, 4]))), lambda: 'AIza' + dizi(35, HR + '_-'),
        lambda: r.choice(['', '1', '+', '.', 'é', 'x_']) + karis(r.choice(['https', 'k', 'git+ssh', 's3', 'i.-9'])) + '://' + dizi(3, 'aé:/@ ') + r.choice([':', ':', '', '/']) + dizi(3, 'b:é@/') + r.choice(['@', '@', '']) + 'x',
        lambda: karis(r.choice(['password', 'passwd', 'parola', 'şifre', 'sifre', 'secret', 'token', 'api_key', 'api-key', 'apikey', 'sifr'])) + r.choice(['', ' ', '\t ', '\u00a0']) + r.choice(':=:=-') + r.choice(['', ' ', '\t', '\n']) + dizi(6, r.choice(['abcé', 'ab1', 'ab٣²', 'é漢1'])),
    ])() + r.choice(ONCE)

# ---- beceri ve kural
SOZ = 'oturum oturumu oturumun oturumlar başı basi notları notlar notu bütçe bütçeyi butce kısaltma kisaltma threads rules şube şubesi tarayıcı tarayıcıdan okuma okur girişi giriş banka hesabı slayt sunum ders ve bir bunu misin istiyorum için ÎŞ İş ığdır 漢字 é e\u0301 ab abcd abcde abcdef ٣ x_y 2026 Σας ΟΔΟΣ'.split()
def cumle(n): return r.choice([' '] * 8 + ['  ', '\u00a0', ', ']).join(r.choice(SOZ) for _ in range(r.randint(0, n)))
def beceri():
    a = [r.choice(['# '] * 9 + ['#', '## ', ' # ', '#  ']) + cumle(8) + r.choice(['', '', ' '])]
    alan = [f'- **When:** {cumle(10)}', f'- **Status:** {r.choice(["candidate", "established", "established", "retired", "candidate ", "Candidate", "x", ""])}', f'- **Kind:** {r.choice(["lesson", "recipe", "lesson ", "Lesson", ""])}', f'- **Source:** {r.choice(["kullanıcı", "2026-01-02, session ab"])}', f'- **Revised:** {r.choice(["2026-02-03", "", " x "])}', f'- **Critical:** {r.choice(["yes", "YES", "Evet", "no", "yes."])}']
    if r.random() < .2: r.shuffle(alan)
    if r.random() < .15: alan.pop(r.randrange(6))
    if r.random() < .15: alan.append(r.choice([f'- **When:**{cumle(4)}', '- **Status:** retired', ' - **When:** boşluklu', '- **when:** küçük']))
    bolum = ['## Steps', f'1. {cumle(5)} a', '## Pitfalls', '- ' + cumle(3), '## Learned from', 'kullanıcı söyledi']
    if r.random() < .25: i = r.randrange(6); bolum[i] = r.choice(['', '## Steps', '## Learned from \t', '## Steps x', '## Learned from\u00a0', '- **Status:** retired', '- **When:** sonra', ' ', gizli()])
    if r.random() < .1: bolum += ['## Steps', r.choice(['', 'yine'])]
    return r.choice(['\n'] * 9 + ['\n\n', '\r\n', '\x0b']).join([*a, *alan, *bolum]) + r.choice(['', '\n'])
def kural():
    g = f'20{r.randint(20, 29)}-{r.randint(1, 12):02}-{r.randint(1, 31):02}'
    return r.choice(['- '] * 12 + ['-  ', '* ', '  - ']) + r.choice([g] * 8 + [g + '/03', g + '/3', '2026-1-2', '٢٠٢٦-٠١-٠٢', g + ' ', '']) + r.choice([':'] * 9 + ['', ' :']) + r.choice([' '] * 6 + ['', '  ', '\u00a0', '\t']) + r.choice(['', '', '', '', '[kapsam: a] ', '[kapsam']) + cumle(10)
def kurallar(): return ''.join(kural() + r.choice(['\n'] * 9 + ['\r\n', '\x0b', '\u2028', '\x85']) for _ in range(r.randint(0, 8)))

# ---- geçmiş kaydı
def saat_yaz(t):
    s = f'{t:%Y-%m-%d %H:%M}'; k = r.random()
    if k < .75: return s
    return r.choice([lambda: f'{t.year}-{t.month}-{t.day} {t.hour}:{t.minute}', lambda: f'{t:%Y-%m}- {t.day} {t:%H:%M}', lambda: s.replace(' ', r.choice(['  ', '\u00a0', '\t', '', 'T'])), lambda: s.translate({48 + int(c): 0x660 + int(c) for c in r.sample('0123456789', r.randint(1, 4))}),
        lambda: s[:i] + r.choice('٣0²३x:- ') + s[i + 1:] if (i := r.randrange(16)) >= 0 else s, lambda: s + r.choice([':00', ' ', '\u00a0', 'x', '0']), lambda: f'{t:%Y}-02-{r.choice([28, 29, 30])} 24:00', lambda: f'{t:%Y}-02-{r.choice([28, 29, 30])} 09:60', lambda: f'{t:%Y-%m-%d} 2{r.choice("34٣")}:0{r.choice("9٩")}', lambda: '0000-01-01 00:00', lambda: '\U0001d7f2\U0001d7d0\U0001d7ce\U0001d7e0-01-01 0:0'])()
KOD = ['abcd1234', 'ffff0000', '12345678', 'x-y_z000', 'kod', '']
def kayit(simdi):
    t = simdi - dt.timedelta(minutes=r.choice([0, 1, 60, 1440, 14 * 1440 - 1, 14 * 1440, 14 * 1440 + 1, r.randint(-900, 45 * 1440)])); ara = r.choice([' · '] * 12 + ['·', ' ·  ', ' · · '])
    bas = cumle(r.choice([3, 3, 12])) * (1 if r.random() < .8 else 1 + r.randint(0, 60)) + r.choice(['', '', ' · iki', ' · ', '  '])
    p_ = [saat_yaz(t), r.choice(['Claude Code'] * 4 + ['Codex', ' Claude Code ', '']), r.choice(['council', 'proje iki', '-', '', 'é' * r.choice([3, 300])]), bas, r.choice(KOD) + r.choice(['', '', ' '])]
    if r.random() < .05: p_.pop(r.randrange(5))
    return r.choice(['## '] * 15 + ['##', '### ', ' ## ', '##  ']) + ara.join(p_) + '\n' + r.choice(['- First request: "x"\n', '', '\n', '- Transcript: `x`\n'])
def simdi_():
    k = r.choice([dt.datetime(2027, 1, 2, 9, 15), dt.datetime(2026, 3, 1), dt.datetime(2024, 3, 14, 23, 59), dt.datetime(2026, 12, 31, 12), dt.datetime(2024, 1, 31, 0, 1)]) + dt.timedelta(minutes=r.randint(0, 9999))
    return k + r.choice([dt.timedelta(0), dt.timedelta(seconds=r.randint(0, 59)), dt.timedelta(microseconds=r.choice([1, 999999]))])
def yaz(f, m):
    f.parent.mkdir(parents=True, exist_ok=True)
    if f.is_symlink() or f.is_file(): f.unlink()
    b = m.encode(errors='replace')
    if r.random() < .02: b += r.choice([b'\xff', b'\xc3'])
    if r.random() < .015: f.symlink_to(r.choice([f.name, '../a.md', 'yok.md'])); return
    f.write_bytes(b)

def gizliye(m): esit('gizli söz', lambda: learn.find_secret(m) or '', 'gizli_soz', metin=m)
def beceriye(m):
    def f(): x = learn._checked_fields(m); return x and [x[k] if k != 'critical' else 'kritik' * x[k] for k in ('title', 'when', 'status', 'steps', 'learned_from', 'pitfalls', 'kind', 'critical', 'source', 'revised')]
    esit('beceri okuma', f, 'beceri_oku', metin=m)
def kumeye(pay=.6, en_az=4):
    def f(): return [[[[m[k] for k in ('kind', 'path', 'label')] for m in g['members']], g['common'], similar.key(g)] for g in similar.groups(P, pay, en_az)]
    a = esit('benzer', f, 'benzer', pay=pay, en_az=en_az)
    if isinstance(a, list): say['küme'] += len(a); say['ikiden çok üyeli küme'] += sum(len(g[0]) > 2 for g in a)
def gecmise(simdi, kim=None, gos=()):
    if kim is None: kim = r.choice(['', '', 'claude-code', 'codex']); gos = r.sample(KOD, r.randint(0, 2))
    gos = list(gos)
    a = esit('geçmiş bölümü', lambda: history.start_section(P, kim, set(gos), simdi.astimezone()), 'gecmis', kim=kim, gosterilen=gos, saat=str(simdi))
    if isinstance(a, str): say['başlığı kısalan'] += '… · ' in a
    esit('geçmiş sayısı', lambda: history.count(P), 'gecmis_say')

# Rastgele denemenin seyrek denk geldiği durumlar, her seferinde
for ad, n in (('sk-', 20), ('ghp_', 20), ('ntn_', 30), ('xoxb-', 10), ('AKIA', 16), ('Bearer ', 20), ('AIza', 35), ('sifre: ', 6), ('ſİfre=', 6), ('PAROLA\t:\t', 6), ('\u212a://a:', 1), ('1k://a:', 1), ('1+k://a:', 1), ('ék://a:', 1), ('é+k://a:', 1)):
    for once in ('', '-', 'é', '٣', '.'):
        for k in (n - 1, n): gizliye(once + ad + '1' * k + ('@' if '//' in ad else ''))
for m in ('token: abcdef', 'token: abcde٣', 'token: 12345', 'token: é2345', 'token: a\u00a012345', 'token : = 123456', 'sk-' + '1' * 20 + ' -----BEGIN PRIVATE KEY-----', 'token: 123456 sk-' + '1' * 20, 'eyJ11111.11111.11111', 'eyJ1111.11111.11111', 'eyJ11111.1111.11111', 'eyJ11111.11111.1111', 'AKIA' + '1' * 16 + 'a', 'a://b:c@', 'a://b:c/@', 'a://b/:c@', 'a://:c@', 'a://b:@', 'a://b:c:d@', 'a://b c:d@', 'ı://a:b@', 'şıfre: 123456'): gizliye(m)
for w in ('password', 'passwd', 'parola', 'şifre', 'sifre', 'secret', 'token', 'api_key', 'api-key', 'apikey', 'x://a:b@'):   # her harfin yerine benzeri
    for i in range(len(w)):
        for c in 'ıİçÇğĞöÖşŞüÜâÂîÎûÛſ\u212aåÅ\u0307' + w[i].upper(): gizliye(w[:i] + c + w[i + 1:] + ': 123456')
tam = lambda son: '# Ad\n- **When:** iş\n- **Status:** candidate\n## Steps\n1. yap\n## Learned from\n' + son
for m in ('söz', 'token: 123456', 'token: abcdef', ''): beceriye(tam(m))
for m in ('abc abcd elma armut\nabc elma armut kiraz', 'abcdx uvwxy elma armut\nabcdy uvwxy elma armut'):
    (K / 'rules.md').write_text(''.join(f'- 2026-01-02: {x}\n' for x in m.split('\n')))
    for pay, en_az in ((1.0, 3), (.6, 4), (.6, 3), (.75, 3), (.76, 3)): kumeye(pay, en_az)
(K / 'rules.md').unlink(); (K / 'skills').mkdir()
for durum in ('candidate', 'retired'):   # emekli beceri kümeye girmez
    for ad, du in (('a', 'candidate'), ('b', durum)): (K / f'skills/{ad}.md').write_text(tam('söz').replace('# Ad', '# elma armut kiraz ayva').replace('candidate', du))
    kumeye()
for ad in ('skills/c\\d.md', 'skills/\\e.md', 'projects/p\\q/skills/a.md', 'projects/\\p/skills/a.md'):   # ters bölü Python'da klasör ayracıdır
    f = K / ad; f.parent.mkdir(parents=True, exist_ok=True); f.write_text(tam('söz').replace('# Ad', '# elma armut kiraz ayva')); kumeye(); f.unlink()
(K / 'history').mkdir(); f = K / 'history/2024-03.md'; an = dt.datetime(2024, 3, 14, 9, 15)
satir = lambda t, ad: f'## {t} · Claude Code · p · {ad} · kod\n'
f.write_text(''.join(satir(f'2024-03-{i:02} 10:00', i) for i in range(1, 9))); gecmise(an, '')
for n in range(470, 600): f.write_text(satir('2024-03-02 10:00', 'x' * n)); gecmise(an, '')   # 700 harf sınırının iki yanı
f.unlink()
for y in (2024, 2023, 2000, 2100):
    (K / f'history/{y}-02.md').write_text(satir(f'{y}-02-29 09:15', 'a') + satir(f'{y}-02-28 09:15', 'b'))
    for g in (13, 14, 15): gecmise(dt.datetime(y, 3, g, 9, 15), '')
for adim in range(ADIM):
    for _ in range(12): gizliye(r.choice(['', cumle(4)]) + ''.join(gizli() for _ in range(r.choice([1, 1, 2]))) + r.choice(['', cumle(3)]))
    for _ in range(4): beceriye(beceri())
    if r.random() < .15: shutil.rmtree(K); K.mkdir()
    for _ in range(r.choice([1, 3, 6])): yaz(K / r.choice([lambda: f'skills/{r.choice("abcdefgh")}.md', lambda: f'projects/{r.choice("abç")}/skills/{r.choice("abcd")}.md', lambda: f'skills/retired/{r.choice("ab")}.md'])(), beceri())
    yaz(K / r.choice(['rules.md', 'rules.md', 'projects/a/rules.md', 'projects/ç b/rules.md', 'projects/a/b/rules.md', 'x/rules.md', 'projects/rules.md', 'a.md']), kurallar())
    kumeye()
    if r.random() < .5: kumeye(r.choice([.1, .5, .6, 1.0, 0.0]), r.choice([0, 1, 2, 3, 4]))
    yaz(K / 'rules.md', ''.join(kurallar() for _ in range(40))) if adim % 50 == 9 else None; s = simdi_(); onceki = s.replace(day=1) - dt.timedelta(days=1)
    for ay in (s, onceki):
        if r.random() < .8: yaz(K / f'history/{ay:%Y-%m}.md', r.choice(['# Sessions\n\n', '']) + ''.join(kayit(s) for _ in range(r.choice([0, 1, 1, 3, 9]))))
    gecmise(s)
    if len(farkli) > 5: break
p.stdin.close(); p.wait(); shutil.rmtree(T)
print(f'tohum {TOHUM} · adım {adim + 1} · ' + ' · '.join(f'{k} {n}' + (f' (boş olmayan {dolu[k]})' if k in dolu else '') for k, n in say.items()) + f' · farklı {len(farkli)}')
for ad, g, a, b in farkli[:6]: print('  ', ad, repr(g)[:500], '\n      Python', repr(a)[:500], '\n      Blood ', repr(b)[:500])
sys.exit(bool(farkli) or p.returncode != 0)
