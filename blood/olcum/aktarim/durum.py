"""Kayıtları gönderme ve izleme: iki eş ev klasöründe aynı işleri Python ile Blood'a yaptırır; cevapları, gönderilen kayıtları ve durum dosyasını
karşılaştırır. durum.py PROGRAM [TOHUM [ADIM]]   Oturumlar uydurmadır; hiçbir yere bağlanılmaz, hafızanın cevabı da uydurulur."""
import contextlib, collections, io, json, os, pathlib, random, re, shutil, subprocess, sys, tempfile, threading, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3])); from council import transfer as X
TOHUM = int(sys.argv[2]) if len(sys.argv) > 2 else 1; ADIM = int(sys.argv[3]) if len(sys.argv) > 3 else 1500
r = random.Random(TOHUM); say = collections.Counter(); farkli = []; T = pathlib.Path(tempfile.mkdtemp()).resolve(); A, B = T / 'a', T / 'b'
AN = [1.8e9]; X.time = type('S', (), {'time': staticmethod(lambda: AN[0])}); q = subprocess.Popen([sys.argv[1], 'oturumlar'], stdin=-1, stdout=-1)
def sor(**g):
    b = threading.Timer(40, q.kill); b.start(); q.stdin.write((json.dumps(g) + '\n').encode()); q.stdin.flush(); s = q.stdout.readline(); b.cancel()
    if not s: sys.exit(f'Blood durdu: {str(g)[:400]}')
    return json.loads(s)
def fark(ad, g, a, b):
    farkli.append((ad, g, a, b))
    if 'ILK_FARKTA_DUR' in os.environ: print('· farklı', ad); q.kill(); shutil.rmtree(T); sys.exit(1)
def durum(k): f = k / 'durum/history.json'; return f.read_bytes() if f.exists() else None
def esit(ad, f, is_, acik=True, yol=None, **g):
    soz = []; env = X.Env(home=A, state=A / 'durum', hook=A / 'hook.py', enabled=acik, post=None, set_enabled=None, say=soz.append)
    try: a = f(env, soz)
    except (TypeError, AttributeError, KeyError) as e: a = {'hata': type(e).__name__}   # elle bozulmuş durum
    b = sor(**{'is': is_}, ev=str(B), durum=str(B / 'durum'), acik=acik, simdi=AN[0], **({'yol': str(yol).replace(str(A), str(B))} if yol is not None else {}), **g)
    a = json.loads(json.dumps(a).replace(str(A), str(B))); say[ad] += 1; say[ad + ' (boş olmayan)'] += bool(a)
    if json.dumps(a) != json.dumps(b): fark(ad, {'yol': str(yol), **g}, a, b)
    x, y = durum(A), durum(B)
    if x != y:
        fark(ad + ': durum dosyası', g, x, y)
        for k in (A, B): (k / 'durum/history.json').unlink(missing_ok=True)
    elif x and y and (A / 'durum/history.json').stat().st_mode != (B / 'durum/history.json').stat().st_mode: fark('dosya izni', g, '', '')
    return a
PROJE = ['-a', '-b', 'c d', '.gizli']; AD = [f'{h}{n}' for h in ('abcd1234-', 'abcd12345', 'ffff00', 'şşşşşşşş') for n in range(4)] + ['a.b', 'kisa']
def satir(): return r.choice([lambda: {'type': 'user', 'message': {'content': r.choice(['soru', 'şifre: Kedi2024!', 'uzun ' * 60, '', '<ci-event>x'])}, 'timestamp': f'2026-1{r.randint(0, 2)}-0{r.randint(1, 9)}T10:0{r.randint(0, 9)}:00Z', 'cwd': r.choice(['/x/proje', '/y'])}] * 5 + [lambda: {'type': 'custom-title', 'customTitle': r.choice(['Ad', 'Yeni ad', 'token: q1', ' ', 5])}, lambda: {'type': 'assistant', 'message': {'content': [{'type': 'text', 'text': 'cevap'}]}}, lambda: {'type': 'user', 'entrypoint': 'openbot'} if r.random() < .2 else {'type': 'system'}])()
def dosyaya(y, c, ekle, an):
    for k in (A, B): f = k / '.claude/projects' / y; f.parent.mkdir(parents=True, exist_ok=True); f.open('ab' if ekle else 'wb').write(c); os.utime(f, (an, an))
def klasore(y):   # iki klasörün zamanı eşitlenir: Mac'in dosya saati ardı ardına açılan iki klasörü ayırır
    for k in (A, B): f = k / '.claude/projects' / y; f.mkdir(parents=True, exist_ok=True); os.utime(f, (AN[0], AN[0]))
def oturumlar(): return sorted((A / '.claude/projects').rglob('*.jsonl'))
def boz():
    try: d = {**json.loads(durum(A))}
    except (ValueError, TypeError): d = {'sessions': {}}
    k = r.random(); ss = d.get('sessions')
    if k < .25 or not isinstance(ss, dict) or not ss or not all(isinstance(x, dict) for x in ss.values()): y = r.choice([b'', b'{', b'[]', b'null', b'\xff', b'{"sessions": []}', b'{"sessions": {"abcd1234-0": 5, "x": {}}, "synced": "a", "unsupported": true}', b'{"synced": 1799999990, "unsupported": 1e9}', b'{"synced": NaN}'])
    else:
        e = ss[r.choice(list(ss))]; a = r.choice(['sig', 'size', 'mtime', 'final', 'record'])
        if r.random() < .3: e.pop(a, None)
        else: e[a] = r.choice([None, 0, 1, True, 'x', [], {}, {'id': 'abcd1234-0', 'title': 'x'}, {'b': 1, 'a': {'d': 1.5, 'c': ['"', '\n']}}])
        if r.random() < .3: d['not'] = 1
        y = json.dumps(d, ensure_ascii=r.random() < .5).encode()
    for k in (A, B): (k / 'durum').mkdir(exist_ok=True); (k / 'durum/history.json').write_bytes(y); os.chmod(k / 'durum/history.json', 0o600)
CEVAP = [{'total': 5, 'rejected': 0}] * 6 + [{'total': 7, 'rejected': 1}, {}, {'total': None}, {'unsupported': True}, None, [], 'x', {'rejected': 'x', 'total': '9'}, {'rejected': 1.5, 'total': 2.0}, {'rejected': True}]
def gonder(**k):
    cev = k.pop('cevaplar', None) or [r.choice(CEVAP) for _ in range(3)]; kuru = k.pop('deneme', r.random() < .15); acik = r.random() < .95
    def f(env, soz):
        giden = []; env = env._replace(post=lambda b: (giden.append(json.loads(json.dumps(b))), cev[len(giden) - 1] if len(giden) <= len(cev) else None)[1], enabled=True if acik else False)
        r_ = X.sync(env, dry_run=kuru, now=AN[0]); soz2 = []
        eski = X.sync; X.sync = lambda *a, **k: r_
        try: X._sync(env._replace(enabled=True, say=soz2.append), kuru, False)
        finally: X.sync = eski
        return [soz + soz2, giden]
    return esit('gönderme', f, 'gecmis_gonder', acik=acik, cevaplar=cev, deneme=kuru)
SON = []
def bekleyen(y, acik=True):
    a = esit('bekleyen kayıt', lambda env, s: X.pending({'transcript_path': str(y)}, env), 'gecmis_bekleyen', acik=acik, yol=y)
    if isinstance(a, dict) and 'id' in a: SON[:] = [a]
def gonderildi(k, c): esit('gönderildi', lambda env, s: X.mark_sent(k, env, answered=c), 'gecmis_gonderildi', kayit=k, cevapli=c)
def yetis(acik=True): say['yetişme (evet)'] += bool(esit('yetişme', lambda env, s: X.catch_up(env, spawn=lambda a: None), 'gecmis_yetis', acik=acik))
def liste(n): esit('liste', lambda env, s: (X._list(env, max(1, n)), s)[1], 'gecmis_liste', sinir=n)
def goster(k, n=40000): esit('gösterme', lambda env, s: (lambda kod: [*(re.sub('(could not be read): .*', r'\1', x) for x in s), str(kod)])(X._show(env, k, n)), 'gecmis_goster', yol=k, sinir=n)
# belli durumlar: 200'lük topluluklar, 5 milyon bayttan büyük ilk dosya, son 64 KB'deki ad, sınır süreleri
def sade(s, **k): return json.dumps({'type': 'user', 'message': {'content': s}, **k}).encode() + b'\n'
for i in range(401): dosyaya(f'-a/kimlik{i:03}.jsonl', sade(f'soru {i}'), False, AN[0] - 5000)
for c in ([{'total': 200}], [{'total': 200}, None], [{'total': 200}, {'total': 400}, {'unsupported': 1}], [{'total': 401}]): gonder(cevaplar=c, deneme=False)
AN[0] += 86400 * 2; gonder(cevaplar=[{'total': 401, 'rejected': 2}] * 3, deneme=False); liste(500); liste(3)
for k in (A, B): shutil.rmtree(k / '.claude/projects/-a')
ad = b'{"type":"custom-title","customTitle":"Yeni"}\n'
for boy, n in ((5000000, 0), (5000001, 1), (4999999, 2)): dosyaya(f'-b/buyukdosya{n}.jsonl', (b := sade('x')) + b'y' * (boy - len(b)), False, AN[0]); bekleyen(A / f'.claude/projects/-b/buyukdosya{n}.jsonl')
for n in (65536, 65535, 65537, 65536 - len(ad), 65537 - len(ad)):
    y = A / '.claude/projects/-b/uzunkuyruk.jsonl'; dosyaya('-b/uzunkuyruk.jsonl', sade('x'), False, AN[0]); gonder(cevaplar=[{'total': 1}], deneme=False); dosyaya('-b/uzunkuyruk.jsonl', ad + b'z' * (n - len(ad)), True, AN[0]); bekleyen(y); gonder(cevaplar=[{'total': 1}], deneme=False)
for y in ('-b/tamkimlik.jsonl', '-b/tamkimlik2.jsonl', 'sigolan.jsonl', '-b/alt/derindeki.jsonl'): dosyaya(y, sade('x'), False, AN[0]); bekleyen(A / '.claude/projects' / y)
for k in (A, B): (k / '.claude/projects/-a').mkdir(exist_ok=True); (k / '.claude/projects/-a/a-kopuk.jsonl').symlink_to('/yok/yok')
klasore('-a/birklasor.jsonl')
gonder(cevaplar=[{'total': 1}], deneme=False); goster('birklasor'); liste(50)
dosyaya('-b/ajanoturumu.jsonl', b'{"type":"user","entrypoint":"openbot"}\n', False, AN[0]); bekleyen(A / '.claude/projects/-b/ajanoturumu.jsonl')
dosyaya('-b/buyukdosya1.jsonl', b'\n' + ad, True, AN[0]); bekleyen(A / '.claude/projects/-b/buyukdosya1.jsonl')
goster('tamkimlik'); goster('tamkimli'); goster('derindeki')
yetis(); [(AN.__setitem__(0, AN[0] + s), yetis()) for s in (599, 1, 599.5, .5, 601)]; gonderildi({'id': 'x'}, False); [(AN.__setitem__(0, AN[0] + s), yetis(), bekleyen(A / '.claude/projects/-b/buyukdosya0.jsonl')) for s in (86399, .5, .5)]
for k in (A, B): shutil.rmtree(k / '.claude/projects/-b'); shutil.rmtree(k / '.claude/projects/-a'); (k / 'durum/history.json').unlink()
cok = json.dumps({'sessions': {f'eski{i:05}': {'sig': 'a', 'size': i, 'mtime': 1.5, 'final': True, 'record': None} for i in range(2500)}, 'synced': 0.0, 'unsupported': 0.0})
for k in (A, B): (k / 'durum/history.json').write_text(cok)
dosyaya('-a/yenioturum.jsonl', sade('x'), False, AN[0]); gonder(cevaplar=[{'total': 1}], deneme=False)
for k in (A, B): (k / 'durum/history.json').unlink()
for _ in range(ADIM):
    k = r.random(); ys = oturumlar(); AN[0] += r.choice([0, 1, 300, 600, 1799, 1800, 1801, 90000])
    if k < .3: dosyaya(f'{r.choice(PROJE)}/{r.choice(AD)}{r.choice([".jsonl"] * 9 + [".txt"])}', b'\n'.join(json.dumps(satir(), separators=(',', ':')).encode() for _ in range(r.randint(0, 5))) + b'\n', r.random() < .6, AN[0] - r.choice([0, 0, 1799, 1800, 5000]) + r.choice([0, .123456]))
    elif k < .33 and ys: y = r.choice(ys).relative_to(A); [(d / y).unlink() for d in (A, B) if (d / y).is_file()]
    elif k < .36: klasore('-a/klasor.jsonl')
    elif k < .55: gonder()
    elif k < .78 and ys: y = r.choice(ys); bekleyen(r.choice([y] * 8 + [f'{y.parent}//./{y.name}', f'{y}/', f'{y.parent}/../{y.parent.name}/{y.name}', y.parent, '', 'x.jsonl', A / 'x.jsonl', y.parent / 'yok.jsonl', '/']), r.random() < .95)
    elif k < .86 and SON: gonderildi({**SON[0], **r.choice([{}, {}, {'ended': None}, {'ended': 'x'}, {'id': r.choice(AD)}])}, r.random() < .9)
    elif k < .9: yetis(r.random() < .9)
    elif k < .93: liste(r.choice([1, 2, 3, 20, 0, -1]))
    elif k < .97: goster(r.choice([r.choice(AD), 'abcd1234', 'abcd1234-', 'yokyokyok', 'kisa', 'şşşşşşşş', '']), r.choice([40000, 20]))
    else: boz()
q.stdin.close(); kod = q.wait(); shutil.rmtree(T); print(f'tohum {TOHUM} · ' + ' · '.join(f'{k} {n}' for k, n in say.items()) + f' · farklı {len(farkli)}')
for ad, g, a, b in farkli[:6]:
    a, b = repr(a), repr(b); i = max(0, next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), 0) - 200); print('  ', ad, repr(g)[:400], '\n      Python', a[i:i + 500], '\n      Blood ', b[i:i + 500])
sys.exit(bool(farkli) or kod != 0)
