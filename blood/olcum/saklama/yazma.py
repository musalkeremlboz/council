"""Aynı yazma işlerini iki eş klasörde yaptırır: birinde council/store.py, birinde Blood. Cevap, diskteki her dosya ve git
geçmişi aynı olmalı. Ardından yazma yarıda kesilir: not ya eski ya yeni hâliyle, bütün durmalı. Notlar uydurmadır, klasörler
geçicidir.   yazma.py PROGRAM [TOHUM [ADIM]]"""
import collections, datetime as dt, fcntl, json, os, pathlib, random, resource, shutil, subprocess, sys, tempfile, threading, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3]))
import council.store as S
BL = sys.argv[1]; TOHUM = int(sys.argv[2]) if len(sys.argv) > 2 else 3; ADIM = int(sys.argv[3]) if len(sys.argv) > 3 else 120
r = random.Random(TOHUM); T = pathlib.Path(tempfile.mkdtemp()).resolve(); A, B = T / 'a', T / 'b'
ZAMAN = [dt.datetime(2026, 11, 3, 9, 5)]; S.now_local = lambda: ZAMAN[0].astimezone()
os.environ |= {'GIT_CONFIG_COUNT': '1', 'GIT_CONFIG_KEY_0': 'maintenance.auto', 'GIT_CONFIG_VALUE_0': 'false'}   # git arkada temizliğe başlarsa klasör kopyalanırken altından dosya kaybolur
P = S.Store(A); shutil.copytree(A, B, symlinks=True); KA, KB = A / 'vault', B / 'vault'
class Blood:
    def __init__(s, kok, **k): s.p = subprocess.Popen([BL, 'dinle', str(kok)], stdin=-1, stdout=-1, **k); s.dolu = 0
    def yolla(s, is_, **g): s.p.stdin.write((json.dumps({'is': is_, **g}, ensure_ascii=r.random() < .5) + '\n').encode()); s.p.stdin.flush()
    def sor(s, is_, **g):
        bekci = threading.Timer(40, s.p.kill); bekci.start()
        try: s.yolla(is_, **g); c = s.p.stdout.readline()
        except BrokenPipeError: c = b''
        finally: bekci.cancel()
        if not c: sys.exit(f'Blood durdu: {is_} {str(g)[:300]}')
        return json.loads(c)
b = Blood(KB); b.sor('esitle'); say = collections.Counter(); farkli = []; basla = time.time()
def fark(ad, g, x, y):
    farkli.append((ad, g, x, y))
    if 'ILK_FARKTA_DUR' in os.environ: print('· farklı', ad); b.p.kill(); shutil.rmtree(T); sys.exit(1)
def git(k, *a): return subprocess.run(['git', '-C', str(k), *a], capture_output=True).stdout
def disk(k):
    c = {}
    for f in sorted(k.rglob('*')):
        y = f.relative_to(k)
        if y.parts[0] != '.git': c[str(y)] = ('bağ', os.readlink(f)) if f.is_symlink() else ('klasör', f.stat().st_mode) if f.is_dir() else (f.read_bytes(), f.stat().st_mode)
    return c
def gecmisler(kac=('-20',)):   # iki klasörün son işleri ve bekleyen değişiklikleri; dört git birlikte çalışır
    ps = [subprocess.Popen(['git', '-C', str(k), *a], stdout=-1, stderr=-3) for k in (KA, KB) for a in (['log', *kac, '--format=%s%x00%b%x00%T'], ['status', '--porcelain=v1', '-uall'])]
    c = [p.communicate()[0] for p in ps]; return c[:2], c[2:]
def bak(ad, f, is_, **g):
    try: x = f(); x = [x.path, x.text, x.sha] if isinstance(x, S.Note) else x
    except S.Conflict as e: x = {'hata': 'çakışma', 'soz': str(e)}
    except S.StoreError as e: x = {'hata': 'ret', 'soz': str(e)}
    except UnicodeDecodeError: x = {'hata': 'bozuk yazı'}
    except ValueError: x = {'hata': 'sıfırlı yol'}
    except RuntimeError: x = {'hata': 'döngü'}
    except OSError: x = {'hata': 'dosya'}
    y = b.sor(is_, **g); say[ad] += 1
    # yarım kalan çoklu yazmada Blood diske yazılanları dizine işler, Python işlemez (OKU.md): dizinler yeniden eşitlenir
    if is_ == 'cok_yaz' and isinstance(y, dict) and y['hata'] == 'dosya': P.index.sync(KA); b.sor('esitle')
    if isinstance(y, dict):
        say['hata: ' + (' '.join(y['soz'].split()[:3]) if y['hata'] in ('ret', 'çakışma') else y['hata'])] += 1
        if y['hata'] not in ('ret', 'çakışma'): y.pop('soz')
    else: say['başarılı'] += 1
    if x != y: return fark(ad, g, x, y)
    if (d1 := disk(KA)) != (d2 := disk(KB)): return fark(ad + ' · disk', g, {k: v for k, v in d1.items() if d2.get(k) != v}, {k: v for k, v in d2.items() if d1.get(k) != v})
    h1, h2 = gecmisler()
    if h1 != h2: return fark(ad + ' · geçmiş', g, h1[0][:300] + h1[1][:200], h2[0][:300] + h2[1][:200])

SOZ = 'bahçe Şifre iş kitap 🥑 · · ## # - [[a.md]] "x" \\ \u00a0 \u2028 é 漢 2026-01-02 $x ${y} %s'.split(' '); SID = ['aaaa1111-x', 'bbbb2222', 'c_-3', 'ş!d4', 'aaaa1111zz', 'e5', 'f6', 'g7', 'h8', 'i9', 'j10', 'k11', 'l12', 'm13', '', '!!', '٣٤']
def cumle(n=8): return r.choice([' '] * 9 + ['  ', '\t', '\u3000']).join(r.choice(SOZ) for _ in range(r.randint(0, n)))
def metin(): return ''.join(r.choice(['', '', '# ', '## ', '- ', '## Active']) + cumle() + r.choice(['\n'] * 9 + ['\r\n', '\r', '\n\n\n', '\x0b', '']) for _ in range(r.choice([0, 1, 4, 15])))
def yol(): return r.choice(['', '', 'projects/a/', 'log/', 'sessions/', 'yeni/iç/', 'a.md/', 'bag/']) + r.choice(['a', 'b', 'ş', 'iki söz', "tır'nak", '-x', '*', ':(top)', '[a]', 'çift"', 'x' * 249, 'x' * 252]) + '.md'
def yol_(): v = P.list(); return r.choice(v) if v and r.random() < .6 else r.choice(['../x.md', '.g/a.md', 'a.txt', '', 'bag.md', 'son .md.', 'x\0.md', 'klasor.md', 'bozuk.md']) if r.random() < .15 else r.choice(['', '', '', ' ', '/']) + yol()
def neden(): return r.choice(['', '', '', 'iki satır\n\nalt', ' ', '\n', '#', '-m', cumle(3) or 'x', 'x\0y' if r.random() < .1 else 'düz'])
def ikisi(f):
    for k in (KA, KB): f(k)
def kar(k):   # elle yapılan değişiklikler, iki klasörde aynı
    def f(kok):
        if k == 0: (kok / 'elle.md').write_text(f'elle {len(farkli)} {adim}\n')
        elif k == 1: (kok / 'elle.md').write_text(f'hazır {adim}\n'); git(kok, 'add', 'elle.md')
        elif k == 2 and hedef: git(kok, 'rm', '-q', '--cached', '--', hedef)
        elif k == 3 and hedef: (kok / hedef).unlink(); git(kok, 'add', '-A', '--', hedef)
        elif k == 4 and hedef: (kok / hedef).write_bytes(ham)
        elif k == 5 and hedef: (kok / hedef).unlink()
    v = P.list(); hedef = r.choice(v) if v else ''; ham = metin().encode() + r.choice([b'', b'\xff', b'\r\n']); ikisi(f)
def adimi():
    y = yol_(); k = r.random(); n = neden(); var = None
    try: var = P.read(y)
    except Exception: pass
    kod = r.choice(['', var.sha, var.sha, var.sha, 'yanlis']) if var else r.choice(['', '', '', 'yanlis'])
    if k < .25: m = metin() if not var or r.random() < .9 else var.text; bak('yaz', lambda: P.write(y, m, kod, n), 'yaz', yol=y, metin=m, kod=kod, neden=n)
    elif k < .5:
        t = var.text if var else 'abc'; ds = []
        for _ in range(r.choice([0, 1, 1, 1, 2, 3])): i = r.randint(0, len(t)); ds.append({'old': t[i:i + r.choice([0, 1, 6, 30, 30])], 'new': r.choice(['', cumle(), metin()])})
        bak('düzenle', lambda: P.edit(y, ds, kod, n), 'duzenle', yol=y, duzenler=ds, kod=kod, neden=n)
    elif k < .56: bak('kaldır', lambda: P.remove(y, n), 'kaldir', yol=y, neden=n)
    elif k < .64: z = yol_(); bak('taşı', lambda: P.move(y, z, n), 'tasi', yol=y, hedef=z, neden=n)
    elif k < .7:
        fs = {yol_() if r.random() < .3 else yol(): metin() for _ in range(r.randint(0, 3))} | ({var.path: var.text} if var else {})
        def cok():
            with P._locked(): return P._write_many(fs, n)
        bak('çok yaz', cok, 'cok_yaz', dosyalar=[[a, c] for a, c in fs.items()], neden=n)
    elif k < .85: s, l, g = r.choice(SID), r.choice(['', cumle(3), 'ş' * 100, ' \n ']), metin(); bak('oturum', lambda: P.upsert_session(s, l, g), 'oturum', oturum=s, baslik=l, metin=g, saat=f'{ZAMAN[0]:%Y-%m-%d %H:%M}')
    elif k < .95: s, a, g, rf = r.choice(SID), r.choice(['', 'claude', 'ajan · x']), r.choice([cumle(), metin()]), [yol_() for _ in range(r.choice([0, 0, 1, 2]))]; bak('günlük', lambda: P.append_log(g, rf, s, a), 'gunluk', metin=g, baglar=rf, oturum=s, ajan=a, saat=f'{ZAMAN[0]:%Y-%m-%d %H:%M}')
    else: g = f'### {cumle(3)}\n{cumle()}\n'; bak('konu', lambda: P.open_thread(g, n or 'konu'), 'konu_ac', metin=g, neden=n or 'konu')

ikisi(lambda k: [(k / 'klasor.md').mkdir(), (k / 'bozuk.md').write_bytes(b'\xff'), (k / 'bag').symlink_to('projects'), (k / 'bag.md').symlink_to('threads.md')])
# Rastgele denemenin seyrek denk geldiği durumlar, her seferinde
adim = 0; bak('konu', lambda: P.open_thread('### yeni\n', 'konu'), 'konu_ac', metin='### yeni\n', neden='konu')
bak('yaz', lambda: P.write('sil.md', 'x'), 'yaz', yol='sil.md', metin='x'); ikisi(lambda k: git(k, 'rm', '-q', '--cached', 'sil.md')); bak('kaldır', lambda: P.remove('sil.md'), 'kaldir', yol='sil.md')
bak('yaz', lambda: P.write('elle.md', 'bir iki'), 'yaz', yol='elle.md', metin='bir iki')
for ds, kod in (([{'old': 'bir', 'new': 'x'}], 'yanlis'), ([{'old': 'i', 'new': 'x'}], ''), ([], '')): bak('düzenle', lambda: P.edit('elle.md', ds, kod), 'duzenle', yol='elle.md', duzenler=ds, kod=kod)
for y, kod in (('elle.md', ''), ('elle.md', 'yanlis'), ('yok.md', 'yanlis')): bak('yaz', lambda: P.write(y, 'x', kod), 'yaz', yol=y, metin='x', kod=kod)
bak('taşı', lambda: P.move('elle.md', 'core.md'), 'tasi', yol='elle.md', hedef='core.md'); bak('günlük', lambda: P.append_log('x', ['yok.md']), 'gunluk', metin='x', baglar=['yok.md'], saat=f'{ZAMAN[0]:%Y-%m-%d %H:%M}')
for s in ('ilk', 'iki', 'uc', 'iki'): ZAMAN[0] += dt.timedelta(hours=1); bak('oturum', lambda: P.upsert_session(s, s * 40, s), 'oturum', oturum=s, baslik=s * 40, metin=s, saat=f'{ZAMAN[0]:%Y-%m-%d %H:%M}')
ikisi(lambda k: (k / 'elle.md').write_text('elle')); bak('yaz', lambda: P.write('*.md', 'yıldız'), 'yaz', yol='*.md', metin='yıldız')
for adim in range(ADIM):
    ZAMAN[0] += dt.timedelta(hours=r.choice([0, 1, 30, 200]))
    if r.random() < .2: kar(r.randint(0, 5))
    if r.random() < .04: ikisi(lambda k: (k / '.git/index.lock').touch()); adimi(); ikisi(lambda k: (k / '.git/index.lock').unlink())
    else: adimi()
    if adim % 20 == 19 and (x := P.index.lag(KA)) != (y := b.sor('geride')): fark('dizin', '', x, y)
    if len(farkli) > 4: break
# 1. kart arşivi her tohumda: on beş oturum, aralarında tarihi okunamayan kart
ikisi(lambda k: (k / 'sessions.md').write_text('# S\n\n## eski · kart · zz\n\nx\n\n## ٢٠٢٦-٠١-٠٢ 10:00 · rakam · yy\n\ny\n'))
for i in range(14): ZAMAN[0] += dt.timedelta(days=9); bak('arşiv', lambda: P.upsert_session(f'kart{i}', 'k', 'g\n## iç · x\n'), 'oturum', oturum=f'kart{i}', baslik='k', metin='g\n## iç · x\n', saat=f'{ZAMAN[0]:%Y-%m-%d %H:%M}')
h1, h2 = gecmisler(())
if h1 != h2: fark('bütün geçmiş', '', len(h1[0]), len(h2[0]))
for z in ('2027-0é02 09:15', 'a' * 16, '', '2027-01-02 09:1٥'):
    if b.sor('gunluk', metin='x', saat=z).get('hata') != 'ret': fark('bozuk saat', z, 'ret', '')
b.p.stdin.close(); b.p.wait(); sure = [time.time() - basla]

# 2. yarıda kesilen yazma: program yazarken öldürülür, ya da disk dolmuş gibi dosya boyu sınırlanır
N = KB / 'kesik.md'; eski = 'ESKİ ' * 300000; yeni = 'YENİ! ' * 300000; kes = collections.Counter(); git(KB, 'config', 'gc.auto', '0'); git(KB, 'add', '-A'); git(KB, 'commit', '-qm', 'temiz')
def olc(ad):
    s = N.read_text()
    kes[f'{ad}: ' + ('eski' if s == eski else 'yeni' if s == yeni else 'BOZUK')] += 1
    if s not in (eski, yeni): fark('yarıda kesilen yazma', ad, len(eski), len(s))
g = json.dumps({'is': 'yaz', 'yol': 'kesik.md', 'metin': yeni, 'kod': S.sha_of(eski), 'neden': 'x'}).encode() + b'\n'
def kos(ne):   # programa isteği verir, ne(p) onu durdurur
    N.write_text(eski); p = subprocess.Popen([BL, 'dinle', str(KB)], stdin=-1, stdout=-1, stderr=-3, preexec_fn=(lambda: resource.setrlimit(resource.RLIMIT_FSIZE, (400000, 400000))) if ne is None else None, start_new_session=True)
    try: p.stdin.write(g); p.stdin.flush()
    except BrokenPipeError: pass
    if ne: ne(p)
    else: p.stdout.readline()
    p.kill(); p.wait(); p.stdin.close(); p.stdout.close(); son = time.time() + 20   # başlattığı git ayrı süreçtir, işini bitirir; bitmeden klasöre dokunulmaz
    while subprocess.run(['pgrep', '-f', f'git -C {KB} '], stdout=-3).returncode == 0 and time.time() < son: time.sleep(.01)
    [x.unlink(missing_ok=True) for x in (KB / '.git').rglob('*.lock')]
t = time.perf_counter(); kos(lambda p: p.stdout.readline()); tam = time.perf_counter() - t; olc('kesilmeden')
for _ in range(3): kos(None); olc('dosya boyu sınırı')
def gecici_gorununce(p):   # gizli dosya belirdiği anda öldür: tam yazının ortası
    son = time.time() + 5; h = KB / '.kesik.md.tmp'; h.unlink(missing_ok=True)
    while not h.exists() and time.time() < son and N.stat().st_size == len(eski.encode()): pass
for _ in range(25): (KB / '.kesik.md.tmp').unlink(missing_ok=True); kos(gecici_gorununce); olc('yazının ortasında öldürme')
for i in range(25): kos(lambda p: time.sleep(tam * r.random())); olc('rastgele anda öldürme')
if any('.tmp' in y for y in S.Store(B).list()): fark('yarım gizli dosya listede', '', '', '')
if S.Store(B)._changes(): fark('kesilen yazma geçmişe işlenemedi', '', '', '')

# 3. kilit: Python kilidi tutarken Blood bekler; ikisi aynı klasöre birlikte yazınca kayıt kaybolmaz
sure.append(time.time() - basla); Q = S.Store(B); b = Blood(KB); once = Q.list()
with Q._locked(): b.yolla('yaz', yol='kilit.md', metin='x'); time.sleep(.4); erken = (KB / 'kilit.md').exists()
b.p.stdout.readline()
if erken or not (KB / 'kilit.md').exists(): fark('kilit', '', 'bekler', f'erken {erken}')
ts = [threading.Thread(target=lambda: [Q.append_log(f'py{i}', []) for i in range(15)]), threading.Thread(target=lambda: [b.sor('gunluk', metin=f'bl{i}', saat=f'{ZAMAN[0]:%Y-%m-%d %H:%M}') for i in range(15)])]
[x.start() for x in ts]; [x.join() for x in ts]; m = (KB / f'log/{ZAMAN[0]:%Y-%m}.md').read_text(); kayip = [f'{x}{i}' for x in ('py', 'bl') for i in range(15) if m.count(f'\n{x}{i}\n') != 1]
if kayip or Q._changes(): fark('birlikte yazma', '', 'kayıp yok', kayip or 'geçmişe işlenmedi')
b.p.stdin.close(); b.p.wait(); shutil.rmtree(T)
sure.append(time.time() - basla); print('saniye', *map(round, sure)); print(f'tohum {TOHUM} · adım {adim + 1} · ' + ' · '.join(f'{k} {n}' for k, n in say.items()) + ' · yarıda kesme: ' + ', '.join(f'{k} {n}' for k, n in kes.items()) + f' · farklı {len(farkli)}')
for ad, g, x, y in farkli[:5]: print('  ', ad, repr(g)[:400], '\n      Python', repr(x)[:300], '…', repr(x)[-120:], '\n      Blood ', repr(y)[:300], '…', repr(y)[-120:])
sys.exit(bool(farkli))
