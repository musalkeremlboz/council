"""İki eş klasör: birinde Python, birinde Blood çalışır. `esit` aynı işi ikisine yaptırır, cevabı ve yazan işlerden sonra diskteki
her dosyayı ve git geçmişini karşılaştırır. karsilastir.py ve ogren.py kullanır: BETİK PROGRAM [TOHUM [ADIM [PARCA]]]"""
import collections, datetime as dt, json, logging, os, pathlib, random, re, shutil, subprocess, sys, tempfile, threading
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3]))
import council.store as S; from council import flags as F, learn as L, librarian as LB, recall as R; from council.index import chunks; from council.store import StoreError
logging.disable(logging.CRITICAL)
TOHUM = int(sys.argv[2]) if len(sys.argv) > 2 else 7; ADIM = int(sys.argv[3]) if len(sys.argv) > 3 else 150; PARCA = sys.argv[4] if len(sys.argv) > 4 else ''   # PARCA: isaret ya da geri, yalnız o yarısı
os.environ |= {'GIT_CONFIG_COUNT': '1', 'GIT_CONFIG_KEY_0': 'maintenance.auto', 'GIT_CONFIG_VALUE_0': 'false'}; os.environ.pop('COUNCIL_LANG', None)
r = random.Random(TOHUM); T = pathlib.Path(tempfile.mkdtemp()).resolve(); A, B = T / 'a', T / 'b'
ZAMAN = [dt.datetime(2026, 11, 3, 9, 5)]; S.now_local = F.now_local = R.now_local = L.now_local = LB.now_local = lambda: ZAMAN[0].astimezone()
P = S.Store(A); shutil.copytree(A, B, symlinks=True); KA, KB = A / 'vault', B / 'vault'
def ac(**k): return subprocess.Popen([sys.argv[1], 'dinle', str(KB)], stdin=-1, stdout=-1, **k)
p = ac()
def kapat():
    p.stdin.close(); return p.wait()
def yeniden_ac():   # ortam değişkeni değişince
    global p; kapat(); p = ac()
def bitir():
    kod = kapat(); shutil.rmtree(T)
    print(f'tohum {TOHUM} · ' + ' · '.join(f'{k} {n}' for k, n in say.items()) + f' · farklı {len(farkli)}')
    for ad, g, x, y in farkli[:6]:
        x, y = repr(x), repr(y); i = max(0, next((i for i, (k, l) in enumerate(zip(x, y)) if k != l), 0) - 150); x, y = x[i:], y[i:]   # ilk ayrılan yerden az önce
        print('  ', ad, repr(g)[:600], '\n      Python', x[:600], '\n      Blood ', y[:600])
    sys.exit(bool(farkli) or kod != 0)
def sor(is_, /, **g):
    bekci = threading.Timer(40, p.kill); bekci.start()
    try: p.stdin.write((json.dumps({'is': is_, **g}, ensure_ascii=r.random() < .5) + '\n').encode()); p.stdin.flush(); s = p.stdout.readline()
    except BrokenPipeError: s = b''
    finally: bekci.cancel()
    if not s: sys.exit(f'Blood durdu: {is_} {str(g)[:400]}')
    try: return json.loads(s)
    except ValueError: return {'hata': 'okunmayan cevap', 'soz': s[:300].decode(errors='replace')}
ek = {}   # yazan her isteğe eklenen alanlar
say = collections.Counter(); farkli = []; SAYAC = [0]
def fark(ad, g, a, b):
    farkli.append((ad, g, a, b))
    if 'ILK_FARKTA_DUR' in os.environ: print('· farklı', ad); p.kill(); shutil.rmtree(T); sys.exit(1)
def git(k, *a): return subprocess.run(['git', '-C', str(k), *a], capture_output=True).stdout
def gecmisler():   # son üç kayıt ve bekleyen değişiklikler; dört git birlikte çalışır
    ps = [subprocess.Popen(['git', '-C', str(k), *a], stdout=-1) for k in (KA, KB) for a in (('log', '--format=%T %s', '-3'), ('status', '--porcelain'))]
    c = [q.communicate()[0].decode() for q in ps]; return c[0] + c[1], c[2] + c[3]
def disk(d): return {str(f.relative_to(d)): (f.is_symlink(), f.stat().st_mode if f.exists() else 0, f.read_bytes() if f.is_file() else b'') for f in d.rglob('*') if '.git' not in f.parts and f.name not in ('index.sqlite', 'index.sqlite-wal', 'index.sqlite-shm', '.write.lock', '.skill.lock') and not f.name.startswith('index.')}
def esit(ad, f, is_, /, yazar=False, **g):
    try: a = f()
    except StoreError as e: a = {'hata': 'çakışma' if isinstance(e, S.Conflict) else 'ret', 'soz': str(e)}
    except (KeyError, TypeError, AttributeError, RecursionError, UnicodeEncodeError, OverflowError): a = {'hata': 'bozuk kayıt'}   # elle bozulmuş durum dosyası
    except UnicodeDecodeError: a = {'hata': 'bozuk yazı'}
    except ValueError as e: a = {'hata': 'sıfırlı yol' if 'null' in str(e) else 'bozuk kayıt'}
    except RuntimeError: a = {'hata': 'döngü'}
    except OSError: a = {'hata': 'dosya'}
    if yazar:
        for ad_ in ('flags', 'learning'): (A / f'.{ad_}.json.tmp').unlink(missing_ok=True)   # yarım harfi yazamayan Python boş geçici dosyayı bırakır (OKU.md)
    a = json.loads(re.sub(r'\\ud[89ab]..\\ud[c-f]..|\\ud[89a-f]..', lambda m: m[0] if len(m[0]) > 6 else '\\ufffd', json.dumps(a)))   # yarım harf Blood'da durmaz, cevapta yerine \ufffd gelir (OKU.md)
    b = sor(is_, **g, **({'saat': f'{ZAMAN[0]:%Y-%m-%d %H:%M}', **ek} if yazar else {}))
    if isinstance(b, dict) and b.get('hata') not in (None, 'ret', 'çakışma'): b.pop('soz')
    say[ad] += 1
    if isinstance(a, dict) and 'hata' in a: say['hata: ' + ' '.join(a.get('soz', a['hata']).split()[:3])] += 1
    elif a: say[ad + ' (boş olmayan)'] += 1
    if json.dumps(a) != json.dumps(b): fark(ad, g, a, b)   # alanların sırasına da bakılır; NaN kendine eşit değildir
    SAYAC[0] += 1
    if yazar:
        for ad_ in ('.flags.json', '.learning.json'):   # her yazan işten sonra
            x, y = ((d / ad_).read_bytes() if (d / ad_).is_file() else None for d in (A, B))
            if x != y: fark(ad + ': ' + ad_, g, x, y)
    if yazar and ('hata' not in (a or {}) or a != b or SAYAC[0] % 10 == 0):   # geri çevrilen işte on seferde bir bakılır; kalan fark sonraki bakışta görünür
        x, y = disk(A), disk(B)
        if x != y: k = next(k for k in sorted({*x, *y}) if x.get(k) != y.get(k)); fark(ad + ': disk ' + k, g, x.get(k), y.get(k))
        x, y = gecmisler()
        if x != y: fark(ad + ': git', g, x, y)
    return a

