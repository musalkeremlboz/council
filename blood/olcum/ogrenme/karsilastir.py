"""Not işaretlerini ve geri çekilmiş konuları iki eş klasörde yaptırır: birinde Python, birinde Blood. Cevap, diskteki her
dosya ve git geçmişi aynı olmalı. Notlar uydurmadır, klasörler geçicidir.   karsilastir.py PROGRAM [TOHUM [ADIM [PARCA]]]"""
import collections, datetime as dt, json, logging, os, pathlib, random, re, shutil, subprocess, sys, tempfile, threading
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3]))
import council.store as S; from council import flags as F, recall as R; from council.index import chunks; from council.store import StoreError
logging.disable(logging.CRITICAL)
TOHUM = int(sys.argv[2]) if len(sys.argv) > 2 else 7; ADIM = int(sys.argv[3]) if len(sys.argv) > 3 else 150; PARCA = sys.argv[4] if len(sys.argv) > 4 else ''   # PARCA: isaret ya da geri, yalnız o yarısı
os.environ |= {'GIT_CONFIG_COUNT': '1', 'GIT_CONFIG_KEY_0': 'maintenance.auto', 'GIT_CONFIG_VALUE_0': 'false'}; os.environ.pop('COUNCIL_LANG', None)
r = random.Random(TOHUM); T = pathlib.Path(tempfile.mkdtemp()).resolve(); A, B = T / 'a', T / 'b'
ZAMAN = [dt.datetime(2026, 11, 3, 9, 5)]; S.now_local = F.now_local = R.now_local = lambda: ZAMAN[0].astimezone()
P = S.Store(A); shutil.copytree(A, B, symlinks=True); KA, KB = A / 'vault', B / 'vault'
def ac(**k): return subprocess.Popen([sys.argv[1], 'dinle', str(KB)], stdin=-1, stdout=-1, **k)
p = ac()
def sor(is_, **g):
    bekci = threading.Timer(40, p.kill); bekci.start()
    try: p.stdin.write((json.dumps({'is': is_, **g}, ensure_ascii=r.random() < .5) + '\n').encode()); p.stdin.flush(); s = p.stdout.readline()
    except BrokenPipeError: s = b''
    finally: bekci.cancel()
    if not s: sys.exit(f'Blood durdu: {is_} {str(g)[:400]}')
    try: return json.loads(s)
    except ValueError: return {'hata': 'okunmayan cevap', 'soz': s[:300].decode(errors='replace')}
say = collections.Counter(); farkli = []; SAYAC = [0]
def fark(ad, g, a, b):
    farkli.append((ad, g, a, b))
    if 'ILK_FARKTA_DUR' in os.environ: print('· farklı', ad); p.kill(); shutil.rmtree(T); sys.exit(1)
def git(k, *a): return subprocess.run(['git', '-C', str(k), *a], capture_output=True).stdout
def gecmisler():   # son üç kayıt ve bekleyen değişiklikler; dört git birlikte çalışır
    ps = [subprocess.Popen(['git', '-C', str(k), *a], stdout=-1) for k in (KA, KB) for a in (('log', '--format=%T %s', '-3'), ('status', '--porcelain'))]
    c = [q.communicate()[0].decode() for q in ps]; return c[0] + c[1], c[2] + c[3]
def disk(d): return {str(f.relative_to(d)): (f.is_symlink(), f.stat().st_mode if f.exists() else 0, f.read_bytes() if f.is_file() else b'') for f in d.rglob('*') if '.git' not in f.parts and f.name not in ('index.sqlite', 'index.sqlite-wal', 'index.sqlite-shm', '.write.lock') and not f.name.startswith('index.')}
def esit(ad, f, is_, yazar=False, **g):
    try: a = f()
    except StoreError as e: a = {'hata': 'çakışma' if isinstance(e, S.Conflict) else 'ret', 'soz': str(e)}
    except (KeyError, TypeError, AttributeError, RecursionError, UnicodeEncodeError): a = {'hata': 'bozuk kayıt'}   # elle bozulmuş durum dosyası
    except UnicodeDecodeError: a = {'hata': 'bozuk yazı'}
    except ValueError: a = {'hata': 'sıfırlı yol'}
    except RuntimeError: a = {'hata': 'döngü'}
    except OSError: a = {'hata': 'dosya'}
    if a == {'hata': 'bozuk kayıt'}: (A / '.flags.json.tmp').unlink(missing_ok=True)   # yazamayan Python geçici dosyayı bırakır
    a = json.loads(re.sub(r'\\ud[89ab]..\\ud[c-f]..|\\ud[89a-f]..', lambda m: m[0] if len(m[0]) > 6 else '\\ufffd', json.dumps(a)))   # yarım harf Blood'da durmaz, cevapta yerine \ufffd gelir (OKU.md)
    b = sor(is_, **g, **({'saat': f'{ZAMAN[0]:%Y-%m-%d %H:%M}'} if yazar else {}))
    if isinstance(b, dict) and b.get('hata') not in (None, 'ret', 'çakışma'): b.pop('soz')
    say[ad] += 1
    if isinstance(a, dict) and 'hata' in a: say['hata: ' + ' '.join(a.get('soz', a['hata']).split()[:3])] += 1
    elif a: say[ad + ' (boş olmayan)'] += 1
    if a != b and json.dumps(a) != json.dumps(b): fark(ad, g, a, b)   # NaN kendine eşit değildir
    SAYAC[0] += 1
    if yazar and ('hata' not in (a or {}) or a != b or SAYAC[0] % 10 == 0):   # geri çevrilen işte on seferde bir bakılır; kalan fark sonraki bakışta görünür
        x, y = disk(A), disk(B)
        if x != y: k = next(k for k in sorted({*x, *y}) if x.get(k) != y.get(k)); fark(ad + ': disk ' + k, g, x.get(k), y.get(k))
        x, y = gecmisler()
        if x != y: fark(ad + ': git', g, x, y)
    return a

BOS = [' '] * 9 + ['  ', '\t', '\u00a0', '\x1f', '\u2003']
SOZ = 'bahçe sulama Şifre iş ığdır kitap raf plan eski bitti kapandı garden done closed é 漢字 👍 "tırnak" `kod` a\\b <x> · – # - \x07 \x7f \u2028'.split(' ')
def cumle(n=6): return r.choice(BOS).join(r.choice(SOZ) for _ in range(r.randint(0, n)))
YOL = ['a.md', 'bahçe.md', 'core.md', 'rules.md', 'threads.md', 'sessions.md', 'projects/x/a.md', 'projects/x/b.md', 'projects/x/alt/c.md', 'projects/x-2/a.md', 'projects/y/a.md', 'skills/s.md', 'skills/retired/t.md', 'log/2026-11.md', 'history/2026-11.md']
KONU = ['projects/x/', 'projects/x/a.md', 'projects/x/alt/', 'projects/x-2/', 'projects/y/', 'a.md', 'bahçe.md', 'skills/s.md', 'projects/yok/']
TERS = ['', '/', ' ', 'projects/', 'skills/', 'skills/retired/', 'history/', 'history/2026-11.md', 'history/a/', 'log/', 'log/2026-11.md', 'core.md', 'rules.md', R.RECALL, 'bagdastirici-rafi.md', '.council/', 'projects//x/', 'projects/./x/', '../a.md', 'projects/../x/', 'a.txt', 'a', 'a`b.md', 'a\nb.md', 'a\x85b.md', 'a\x7fb.md', 'a\u00a0b.md', 'x:y.md', 'projects/x /', 'projects/x./', 'A.md', '//a.md', 'a\\b.md', 'projects\\x\\', "tır'nak/", 'a/b/c/d/', 'history', 'historyx/a/']
def konu():
    k = r.random(); y = r.choice(KONU) if k < .7 else r.choice(TERS)
    return r.choice([' ', '/', '\\', '\n']) + y + r.choice(['', ' ']) if r.random() < .1 else y
def metin():
    return ''.join(r.choice(['# ', '## ', '### ', '']) + cumle() + r.choice(['\n', '\n', '\n\n', '\r\n', '\x0b']) + cumle(30) + '\n' for _ in range(r.randint(0, 6)))
def ikisi(f):
    for k in (KA, KB): f(k)
def yaz(yol, m, ham=b''):
    def f(k): d = k / yol; d.parent.mkdir(parents=True, exist_ok=True); d.write_bytes(m.encode() + ham)
    ikisi(f)
def kayit():
    y = r.choice(KONU) if r.random() < .8 else r.choice(TERS)
    return r.choice(['- '] * 9 + ['-', '-  ', ' - ', '* ', '-\u00a0']) + f'`{y}`' + r.choice([' · '] * 9 + ['·', '  ·  ', ' · · ', ' - ', '\u00a0·\t']) + r.choice(['2026-10-01'] * 8 + ['2026-1-1', '٢٠٢٦-١٠-٠١', 'dün', '2026-10-011']) + r.choice([' · '] * 9 + ['·', ' ·', '\t·  ']) + r.choice([cumle(3) + 'x', cumle(3), '·', 'bitti  ']) + r.choice(['', '', ' '])
def liste():
    o = r.choice([['# Geri çekilenler', '', 'giriş', ''], [], ['elle yazılmış', '- `a.md` · 2026-10-01 · x']])
    for b in r.choice([[R.WITHDRAWN, R.KEPT, R.HISTORY]] * 5 + [[R.WITHDRAWN], [R.KEPT, R.WITHDRAWN], [R.HISTORY, R.WITHDRAWN, R.KEPT], [R.WITHDRAWN, 'Başka', R.WITHDRAWN, R.KEPT], []]):
        o.append(r.choice(['## '] * 9 + ['##  ', '##\t', '##', '### ', ' ## ', '##\u00a0']) + b + r.choice(['', '', '', ' ', 'x']))
        o += [r.choice([kayit, kayit, kayit, lambda: '', lambda: cumle(4), lambda: ' '])() for _ in range(r.randint(0, 5))]
        if r.random() < .6: o.append('')
    return r.choice(['\n'] * 9 + ['\r\n']).join(o) + r.choice(['', '\n', '\n\n'])
def ayikla(m): esit('ayıklama', lambda: (lambda x: [[[e.path, e.day, e.why] for e in x[0]], [[e.path, e.day, e.why] for e in x[1]], x[2], x[3]])(R.parse(m)), 'geri_ayikla', metin=m)
def geri_bak():
    K = R.Recall(P); esit('geri listesi', lambda: [[[e.path, e.day, e.why] for e in x] for x in K.entries()], 'geri_liste'); esit('geri sorunları', K.problems, 'geri_sorunlar')
    ys = YOL + r.sample(TERS, 5); esit('geri çekilmiş mi', lambda: [(e := K.finder()(y)) and e.path for y in ys], 'geri_mi', yollar=ys)
def uygula(a, y, w): esit('geri ' + (a if a in R.ACTIONS else '?'), lambda: R.Recall(P).apply(a, y, w), 'geri_uygula', True, tur=a, yol=y, neden=w)
def yeniden(y): esit('yeniden açma', lambda: R.Recall(P).reopen_if_inside(y, 'council_write'), 'geri_ac', True, yol=y, neden='council_write')
def isaretle(y, b, t, w, o=''): esit('işaret ' + (t.strip().lower() if t.strip().lower() in ('wrong', 'stale', 'clear') else '?'), lambda: F.Flags(P).set(y, b, t, w, o), 'isaretle', True, yol=y, bolum=b, tur=t, neden=w, oturum=o)
def metni(y):
    try: return P.read(y).text
    except (StoreError, UnicodeDecodeError): return 'x'
def isaret_bak():
    esit('işaretler', F.Flags(P).live, 'isaretler'); esit('işaret raporu', lambda: F.report(P), 'isaret_raporu')
    h = [(y, b, t) for y in ['a.md', 'core.md', *r.sample(YOL, 4)] for b, t in chunks(metni(y))]; h += [(y, b + 'x', t) for y, b, t in h[:2]] + [(y, b, t + 'x') for y, b, t in h[:2]] + [(y, b, ' ' + t + '\n') for y, b, t in h[:3]]
    esit('bulgu uyarıları', lambda: (lambda w: [w.get(i, []) for i in range(len(h))])(F.flag_lines(P, [dict(path=y, heading=b, text=t) for y, b, t in h])), 'bulgu_uyarilari', bulgular=h)
    for y in ['a.md', *r.sample(YOL, 2)]:
        m = metni(y); b = r.choice([None, r.choice(chunks(m))[0], 'yok']); esit('not uyarıları', lambda: [F.warning(f) for f in F.Flags(P).in_note(y, m, b)], 'not_uyarilari', yol=y, metin=m, bolum=b)

for y in YOL:
    if not (KA / y).exists(): yaz(y, '# Ad\n' + metin() + '## Alt\niçerik\n### Altın altı\nderin\n')
for k in (KA, KB): git(k, 'add', '-A'); git(k, 'commit', '-qm', 'notlar')
# Rastgele denemenin seyrek denk geldiği durumlar, her seferinde
for m in ('', '## Kalıcı\n## Kalıcı\n', '## Geri çekilen konular\n- `a.md` · 2026-10-01 · x\n- `a.md` · 2026-10-02 · y\n## Kalıcı\n- `a.md` · 2026-10-01 · x', '## Geçmiş\n  - bir \n\n## Başka\n- iki\n', *(f'## Kalıcı\n- `{y}` · 2026-10-01 · x\n' for y in TERS)): ayikla(m)
if PARCA != 'isaret':
    for a in (*R.ACTIONS, 'sil', ''):
        for y in TERS: uygula(a, y, 'neden')
    for y, w in (('projects/x/', 'bitti'), ('projects/x/', 'yine bitti'), ('projects/x/a.md', '')): uygula('retract', y, w)
    geri_bak(); uygula('restore', 'projects/x/a.md', ''); uygula('retract', 'projects/x/a.md', 'o da'); uygula('restore', 'projects/x/a.md', ''); yeniden('projects/x/alt/c.md'); uygula('retract', 'projects/x/', 'x' * 200); uygula('retract', 'projects/x/alt/', 'y'); uygula('keep', 'projects/x/alt/c.md', 'dursun'); yeniden('projects/x/alt/c.md'); uygula('unkeep', 'projects/x/alt/c.md', ''); yeniden('projects/x/alt/c.md')
    uzun = 'projects/' + 'u' * 40 + '/' + 'v' * 60 + '/'; uygula('retract', uzun, 'uzun yol')
    for n in (76, 77, 78, 79, 80, 81, 82): uygula('keep', 'projects/' + 'é' * n + '/', 'z'); 
    def eski_liste(k): (k / R.RECALL).unlink()
    for m in ('## Geri çekilen konular\n- `a.md` · 2026-10-01 · x\n## Kalıcı\n## Geçmiş\nson', '## Geri çekilen konular\n## Kalıcı\n## Geçmiş', '## Kalıcı\n\n\n\n## Geçmiş\n\n\n', '# yalnız ad', ' \n \n', '## Geri çekilen konular\n- `projects/` · 2026-10-01 · geniş\n'):
        for a, y in (('retract', 'a.md'), ('keep', 'a.md'), ('restore', 'projects/')): yaz(R.RECALL, m); uygula(a, y, 'b'); geri_bak()
    for o in ('tr', 'en', 'TR-tr', ' En ', 'de', ''):   # gösterilen satırın dili
        p.stdin.close(); p.wait(); os.environ['COUNCIL_LANG'] = o; p = ac(); uygula('keep', 'a.md', r.choice(['done', 'bitmiş']))
    del os.environ['COUNCIL_LANG']; p.stdin.close(); p.wait(); p = ac()
    for w in ('bitmiş', 'bitti', 'IĞDIR', 'İ', 'ç ö ü'): uygula('keep', 'a.md', w)
    yaz(R.RECALL, '', b'\xff'); geri_bak(); uygula('keep', 'a.md', 'x'); yeniden('a.md'); ikisi(eski_liste)
    ikisi(lambda k: (k / R.RECALL).symlink_to('a.md')); geri_bak(); uygula('keep', 'a.md', 'x'); yeniden('a.md'); ikisi(eski_liste)
    ikisi(lambda k: (k / R.RECALL).mkdir()); geri_bak(); uygula('keep', 'a.md', 'x'); yeniden('a.md'); ikisi(lambda k: (k / R.RECALL).rmdir())
if PARCA != 'geri':
    yaz('a.md', 'giriş\n# Bir\nx\n## İki\ny\n### Üç\nz\n## İkiz\nw\n')
    for b in ('', ' ', 'İki', '## iki', 'Bir', 'Bir > İki', 'yok', "y'ok"): isaretle('a.md', b, 'wrong', 'neden ' + b); isaret_bak()
    isaretle('a.md', 'İki', ' STALE ', 'x  y\n' + 'é' * 400, 'o' * 70); isaret_bak(); yaz('a.md', 'giriş\n# Bir\nx\n## İki\ny\n### Üç\nz\n## İkiz\nbaşka\n'); isaret_bak(); isaretle('a.md', 'Üç', 'wrong', 'dördüncü')
    for t, w in (('wrong', ''), ('yanlış', 'x'), ('', 'x'), ('clear', '')): isaretle('a.md', '', t, w)
    isaretle('yok.md', '', 'wrong', 'x'); isaretle('bahçe.md', '', 'wrong', 'x'); yaz('bahçe.md', ''); isaret_bak(); isaretle('bahçe.md', '', 'stale', 'boş not'); isaret_bak()
    pa = lambda b='': [list(x) for x in F._parts(metni('a.md'), b)]
    iyi = {'path': 'a.md', 'section': '', 'kind': 'başka', 'why': 'x', 'at': '2026-01-01 10:00', 'session': '', 'parts': pa(), 'ek': {'a': [1, 2.5, True, None, {}, []], 'b': '\u0001\f\b\x7f</é'}}
    def kayitli(**k): return json.dumps([{**iyi, **k}], ensure_ascii=False)
    def ekli(ham): return kayitli()[:-2] + ', "ek2": ' + ham + '}]'
    def bozuk_dosya(h):   # aynı dosya ikisine; okunur, üstüne işaret konur, sonra baştan konup işaret kaldırılır
        for t in ('stale', 'clear'):
            for d in (A, B): (d / 'flags.json').write_bytes(h if isinstance(h, bytes) else h.encode()); (d / '.flags.json.tmp').unlink(missing_ok=True)
            isaret_bak(); isaretle('core.md' if t == 'stale' else 'a.md', '', t, 'dosya bozuktu')
            for d in (A, B): (d / '.flags.json.tmp').unlink(missing_ok=True)   # yazamayan Python geçici dosyayı bırakır
    degerler = [None, 5, 0, 0.0, -2.5, True, False, '', [], {}, ['a', "b'c", None, 1e20, *range(9)], {'a': [True]}]
    for h in ('', '{}', 'null', '[', '[]', '[1, "a", null, {"parts": 3}, {"path": "a.md", "parts": []}]', '[]\x00', '[{"parts": []}]',
              json.dumps([{**iyi, 'parts': pa() + [[1, 2], ['a'], 'b', [], ['a', None], [*pa()[0], 'x']]}, {**iyi, 'at': '2025-01-01', 'section': 'Bir', 'parts': pa('Bir')}]),
              *(kayitli(parts=[x, *pa()]) for x in (3, None, True, [[1], 2], [{}], {}, dict.fromkeys(pa()[0], 1), 'ab')), kayitli(path='yok.md', parts=[3]),
              *(kayitli(**{k: v}) for k in ('path', 'section', 'kind', 'why', 'at', 'parts') for v in degerler), *(json.dumps([{k: v for k, v in iyi.items() if k != y}]) for y in iyi),
              json.dumps([{**iyi, 'path': '\ud83d.md'}, iyi]), json.dumps([iyi, {**iyi, 'path': 'core.md', 'at': None, 'parts': F._parts(metni('core.md'), '')}]), kayitli(parts=[['Bir', pa()[0][1]], pa()[1]]), json.dumps([iyi, {**iyi, 'at': '2025'}, {**iyi, 'at': ['x']}]), kayitli(at=['é', {'a': "'"}], section=3.0),
              kayitli()[:-2] + ', "path": "core.md"}]', '[{"path": "core.md", ' + kayitli()[2:], kayitli()[:-2] + ', "parts": []}]', '[{"parts": [], ' + kayitli()[2:], '\ufeff' + kayitli(), kayitli()[:-1] + ',]', kayitli() + ' x', '\u00a0' + kayitli(), '[\r\n\t' + kayitli()[1:] + '\r\n', kayitli().encode('utf-16'), kayitli().encode().replace(b'2026', b'\xff'),
              *map(ekli, '01 +1 .5 1. 1.e5 1e 1e+ -  0x1 tru True nan -NaN \'a\' [1,] {"a":1,} {"a"} {1:2} [1 "a "\\x" "\\u00G1" "\\u+123" "\\u12" "a\tb" '.split(' ') + ['"a\tb"', '"a\nb"', '{,}', '[,]', '1 2', '5' * 4301, '-' + '5' * 4301]),
              *map(ekli, ['NaN', 'Infinity', '[-Infinity]', '1e400', '-1e400', '-0', '-0.0', '0e5', '1E+2', '1e-7', '-1.50e-10', '1e15', '1e16', '123456789012345678.5', '1e-4', '1e-5', '5e-324', '1' * 30, '5' * 4300, '-' + '5' * 4300, '"\\ud83d"', '"\\udc00\\ud83d"', '"\\ud83d\\u0041"', '"\\ud83d\\udc4d"', '{"\\ud83d": 1}', '"\\u0000\\/\\u2028\\u00E9\x7f"', '{"a": 1, "b": 2, "a": {"": []}}', '[' * 900 + ']' * 900, '{"a":' * 900 + '1' + '}' * 900, '[' * 100000 + ']' * 100000, str([r.uniform(-1, 1) * 10 ** r.randint(-30, 30) for _ in range(300)])])): bozuk_dosya(h)
    def yedek(baglanti=None):
        for d in (A, B):
            (d / 'flags.json').unlink(); (d / 'vault/.council').mkdir(exist_ok=True); (d / 'vault/.council/flags.json').write_text(kayitli())
            if baglanti: (d / 'flags.json').symlink_to(baglanti)
        isaret_bak(); isaretle('a.md', 'Bir', 'wrong', 'yedekten'); isaret_bak()
    yedek(); yedek('yok.json'); yedek('flags.json')   # dosya yok; boşa giden bağlantı; kendine dönen bağlantı

for adim in range(ADIM):
    if farkli[5:]: break
    ZAMAN[0] += dt.timedelta(minutes=r.choice([1, 60, 3000])); k = r.random()
    for _ in range(3): ayikla(liste())
    if k < .15: yaz(R.RECALL, liste(), r.choice([b''] * 9 + [b'\xff']))
    elif k < .3: yaz(r.choice(YOL), metin() + r.choice(['', '## Alt\niçerik\n']), r.choice([b''] * 19 + [b'\xc3']))
    elif k < .33: y = r.choice(YOL); ikisi(lambda q: (q / y).unlink(missing_ok=True))
    if PARCA != 'isaret':
        for _ in range(2): uygula(r.choice(['retract', 'retract', 'retract', 'restore', 'restore', 'keep', 'unkeep']), konu(), r.choice(['', cumle(), cumle(), 'bitti']))
        yeniden(r.choice(YOL + KONU + TERS)); geri_bak()
    if PARCA != 'geri': y = r.choice(YOL); isaretle(y, r.choice(['', '', 'Alt', 'Ad', 'Ad > Alt', r.choice(chunks(metni(y)))[0], cumle(1)]), r.choice(['wrong', 'wrong', 'stale', 'stale', 'clear', 'Wrong ', 'x']), r.choice([cumle(), 'neden', cumle(80)]), r.choice(['', 'oturum-1', 'é' * 80])); isaret_bak()
p.stdin.close(); p.wait(); shutil.rmtree(T)
print(f'tohum {TOHUM} · adım {adim + 1} · ' + ' · '.join(f'{k} {n}' for k, n in say.items()) + f' · farklı {len(farkli)}')
for ad, g, x, y in farkli[:6]: print('  ', ad, repr(g)[:400], '\n      Python', repr(x)[:600], '\n      Blood ', repr(y)[:600])
sys.exit(bool(farkli) or p.returncode != 0)
