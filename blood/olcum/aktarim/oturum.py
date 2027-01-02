"""Oturum dosyalarını okumayı (kayıt ve düz metin) ve kayıtların hafızaya işlenmesini iki tarafa yaptırır, harfi harfine karşılaştırır.
oturum.py PROGRAM [TOHUM [ADIM [GRUP]]]   (GRUP: sondaki listede; boşsa hepsi). Oturumlar, sözler ve parolalar uydurmadır."""
import pathlib, sys, time; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'ogrenme'))
import ikiz; from ikiz import *
from council import history as H, transfer as X
EV = T / 'ev'; KL = EV / '.claude' / 'projects' / '-proje'; KL.mkdir(parents=True); BIT = time.time() - 9000
DILIM = ['UTC', 'Europe/Istanbul', 'America/St_Johns', 'Asia/Kathmandu', 'America/New_York']
def dilimde(ad):   # Python ile yeni açılan okuyucu aynı saat diliminde
    global q; os.environ['TZ'] = ad; time.tzset(); q = subprocess.Popen([sys.argv[1], 'oturumlar'], stdin=-1, stdout=-1)
def duz(x):   # eşi olmayan yarım harf Blood'da \ufffd olur (OKU.md)
    if isinstance(x, str): return re.sub('[\ud800-\udfff]', '\ufffd', x)
    return {k: duz(v) for k, v in x.items()} if isinstance(x, dict) else x
def okut(ad, a, is_, **g):
    bekci = threading.Timer(40, q.kill); bekci.start(); q.stdin.write((json.dumps({'is': is_, **g}) + '\n').encode()); q.stdin.flush(); s = q.stdout.readline(); bekci.cancel()
    if not s: sys.exit(f'Blood durdu: {is_} {str(g)[:300]}')
    a = duz(a); b = json.loads(s); say[ad] += 1
    if a and a != {'hata': 'dosya', 'soz': ''}: say[ad + ' (boş olmayan)'] += 1
    if json.dumps(a) != json.dumps(b): fark(ad, {**g, 'dosya': pathlib.Path(g['yol']).read_bytes()[:3000] if pathlib.Path(g['yol']).is_file() else ''}, a, b)
    return a

SOZ = ['bahçe', 'sunucu', 'şifre: Kedi2024!', 'parola', 'yazı\niki satır', '`kod`', '# başlık', 'token=abc123', 'Bearer x9y8z7', 'ghp_abcdefghij', ' · ', '…', '👍', '<system-reminder>gizli</system-reminder>', '<task-notification>bitti', '--- collaborator message ---', '\ud83d', '\u00a0', '"tırnak"', 'sk-abcdefgh', 'https://a:b1@c.test']
def cumle(n=6): return r.choice([' ', ' ', '']).join(r.choice(SOZ) for _ in range(r.randint(0, n)))
TUHAF = [None, True, False, 0, 1, -0.0, 1.5, 1e20, '', 'x', [], ['a'], {}, {'kind': 'human'}]
def damga():
    t = f'2026-{r.randint(1, 12):02}-{r.randint(1, 28):02}T{r.randint(0, 23):02}:{r.randint(0, 59):02}:{r.randint(0, 59):02}'
    return r.choice([t + '.123Z'] * 8 + [t, t + 'Z', t + '+03:00', t + '.5-09:30', t + 'Z\n', t + 'z', t + '.Z', t + '+24:00', t + '+0300', t[:-1], ' ' + t, '2026-02-30T10:00:00Z', '2026-01-01T24:00:00Z', '2026-01-01T10:00:60Z', '1969-12-31T23:59:59Z', '1905-05-05T05:05:05Z', '٢026-01-01T10:00:00Z', '', None, 5, ['a']])
def icerik():
    k = r.random()
    if k < .5: return cumle()
    if k < .9: return [r.choice([{'type': 'text', 'text': cumle()}, {'type': 'text', 'text': cumle()}, {'type': 'image'}, {'type': 'tool_result', 'content': 'x'}, {'type': 'tool_use', 'name': r.choice(['Read', None, 5, {'a': "it's"}])}, {'type': 'tool_use'}, {'type': 'text', 'text': r.choice(TUHAF)}, r.choice(TUHAF)]) for _ in range(r.randint(0, 4))]
    return r.choice(TUHAF)
def satir():
    k = r.random()
    if k < .12: return {'type': 'custom-title', 'customTitle': r.choice([cumle(9), cumle(40), ' ', '', 'Ad', 5, None])}
    d = {'type': r.choice(['user'] * 7 + ['assistant'] * 4 + ['system', None]), 'message': r.choice([{'role': 'user', 'content': icerik()}] * 12 + [None, 'x', []])}
    if r.random() < .9: d['timestamp'] = damga()
    if r.random() < .9: d['cwd'] = r.choice([str(EV), str(EV / 'a'), '/srv/x', str(EV) + 'x', 'C:\\x\\y', '', None, 5, ['a', "b'c"]])
    if r.random() < .8: d['gitBranch'] = r.choice(['main', 'dal/x', '', None, True])
    for ad, pay, v in (('origin', .25, r.choice([{'kind': 'human'}] * 4 + [{'kind': 'agent'}] + TUHAF)), ('turnOrigin', .2, r.choice(['human', 'human', 'agent', None])), ('isSidechain', .1, r.choice(TUHAF)), ('isMeta', .1, r.choice(TUHAF)), ('isCompactSummary', .05, r.choice(TUHAF)), ('rowSource', .05, r.choice(TUHAF)), ('entrypoint', .1, r.choice(['cli'] * 12 + ['openbot', None])), ('not', .05, 'custom-title')):
        if r.random() < pay: d[ad] = v
    return d
def yaz(d):
    s = json.dumps(d, ensure_ascii=r.random() < .5, separators=r.choice([(',', ':'), (', ', ': ')])).encode('utf-8', 'surrogatepass'); k = r.random()
    if k < .02: return s[:r.randint(0, len(s))]
    if k < .03: i = r.randint(0, len(s)); return s[:i] + bytes([r.randint(128, 255)]) + s[i:]
    if k < .04: return b'\xef\xbb\xbf' + s
    if k < .05: return r.choice([b'', b'null', b'[{"type":"user"}]', b'"custom-title"', b'{"type":"user","type":"assistant"}', s.replace(b'{', b'{"n":NaN,', 1), s + b' ', s + b'x', b' \t' + s, s + b'\r', b'{"type":"user","message":{"content":' + b'[' * 1200])
    return s
def grup_oku():
    for n in range(ADIM):
        if n % max(ADIM // 5, 1) == 0: dilimde(DILIM[(n * 5 // ADIM) % 5])
        f = KL / r.choice(['aaaa-1.jsonl', 'a.b.jsonl', '.jsonl', 'x y.jsonl']); f.unlink(missing_ok=True)
        c = b'\n'.join(yaz(satir()) for _ in range(r.choice([0, 1, 2, 5, 12]))) + r.choice([b'\n', b'', b'\n\n']); f.write_bytes(c)
        t = r.choice([BIT, time.time(), r.randint(10 ** 8, 2 * 10 ** 9)]); ns = int(t) * 10 ** 9 + r.choice([0, 5, 999999400, 999999600, 999999999, r.randint(0, 999999999)]); os.utime(f, ns=(ns, ns)); m = f.stat().st_mtime; s = m + r.choice([0, 1799, 1799.9999, 1800, 1800.1, 90000, -5])
        pc = r.choice(['Evdeki-Mac', '']); okut('kayıt', X.read_session(f, EV, now=s, computer=pc or None), 'oturum_oku', yol=str(f), ev=str(EV), simdi=s, bilgisayar=pc)
        k = r.choice([40000, 40000, 200, 51, 7, 1, 0, -5]); okut('düz metin', X.render(f, k), 'oturum_yaz', yol=str(f), sinir=k)
def grup_buyuk():   # dilim sınırına düşen satırlar, araç sonuçlarıyla dolu dosya, olmayan dosya ve klasör
    dilimde('Europe/Istanbul'); f = KL / 'buyuk.jsonl'
    for boy in (262143, 262144, 262145, 524288, 700000):
        bas = yaz({'type': 'user', 'message': {'content': 'ilk istek'}, 'timestamp': '2026-12-19T11:53:07Z'}); son = json.dumps({'type': 'user', 'message': {'content': 'şifre: Kedi2024! ' * 50}}, separators=(',', ':')).encode()
        for ek in range(-3, 4): f.write_bytes(bas + b'\n' + b'{"type":"user","x":"' + b'a' * (boy - len(bas) - 24 + ek) + b'"}\n' + son); m = BIT; os.utime(f, (m, m)); okut('büyük dosya', X.read_session(f, EV, now=m + 5000, computer='a'), 'oturum_oku', yol=str(f), ev=str(EV), simdi=m + 5000, bilgisayar='a'); okut('büyük dosya metni', X.render(f), 'oturum_yaz', yol=str(f), sinir=40000)
    f.write_bytes(b''.join(r.choice([b'{"type":"user","message":{"content":[{"type":"tool_result","content":"' + b'x' * 5000 + b'"}]}}', yaz(satir())]) + b'\n' for _ in range(3000))); m = f.stat().st_mtime; okut('büyük dosya', X.read_session(f, EV, now=m, computer='a'), 'oturum_oku', yol=str(f), ev=str(EV), simdi=m, bilgisayar='a'); okut('büyük dosya metni', X.render(f, 10 ** 7), 'oturum_yaz', yol=str(f), sinir=10 ** 7)
    for y in (KL / 'yok.jsonl', KL): okut('olmayan dosya', X.read_session(y, EV), 'oturum_oku', yol=str(y), ev=str(EV)); okut('olmayan dosya', {'hata': 'dosya', 'soz': ''}, 'oturum_yaz', yol=str(y))

def grup_belli():   # rastgelede seyrek çıkan durumlar
    dilimde('Europe/Istanbul'); f = KL / 'belli.jsonl'; u = lambda m, **k: {'type': 'user', 'message': {'content': m}, **k}; y = lambda *b: {'type': 'assistant', 'message': {'content': list(b)}}; t = lambda m: {'type': 'text', 'text': m}; A_ = 'ghp_abcdefghij'
    for c in ([u('-----BEGIN PRIVATE KEY-----'), u('gizlisoz'), y(t('gizlisoz2')), u('-----END PRIVATE KEY----- son')], [u('mysql'), y(t('parola:')), u('x1')], [u('a ' * 95 + 'parola: gizlideger')], [u('b ' * 99 + A_)], [u('x' * 190 + ' ghp_abcd' + 'e' * 30)], [u('a', cwd=f'/x/{A_}', gitBranch=f'dal-{A_}')], [u('a', cwd='/x/password: q1', gitBranch='şifre Kedi2024!')],
              [u('a'), {'type': 'custom-title', 'customTitle': 'c ' * 55 + 'parola: gizlideger'}], [u('a'), y({'type': 'tool_use', 'name': ' Read  x\n'}, {'type': 'tool_use', 'name': A_})], [u('a'), y(t(['a\ufffd', "it's"]), t({'parola: q1': [1.5, None]}))], [u('a'), y(t('  iki  \n uç  '))]):
        f.write_bytes(b'\n'.join(json.dumps(x, separators=(',', ':')).encode() for x in c)); okut('belli durum', X.read_session(f, EV, now=BIT, computer='a'), 'oturum_oku', yol=str(f), ev=str(EV), simdi=BIT, bilgisayar='a'); okut('belli durum metni', X.render(f), 'oturum_yaz', yol=str(f))
    for v in (['\ufffdpassword: gizlideger \ud83d'], {'Basic abcdefg\ud83d': 1}, [['x', {'a': 'sk-abcdefgh\udcff'}]]):   # OKU.md: bütünü gizlenir
        f.write_bytes(json.dumps(y(t(v), {'type': 'tool_use', 'name': v})).encode()); okut('bütünü gizlenen', 'Assistant: [hidden]\n[tool: [hidden]]', 'oturum_yaz', yol=str(f))
    for ham in (b'\xed\x80\x80\xed\xa0\x80', b'\xed\x9f\xbf\xed\xbf\xbf', b'\xed\xa0', b'\xed\x9f\xbf\xff', b'\xee\x80\x80\xed\xb0\x80'): f.write_bytes(b'{"type":"user","message":{"content":"a' + ham + b' b"}}'); okut('ham bayt', X.read_session(f, EV, now=BIT, computer='a'), 'oturum_oku', yol=str(f), ev=str(EV), simdi=BIT, bilgisayar='a')
KIMLIK = ['abcd1234-0001', 'abcd1234-0002', 'ffff0000', 'x_y-z000', 'A' * 64, 'kisa', 'A' * 65, 'abcd 1234', 'abcd1234\n', 'şşşşşşşş', '', None, 5]
def kayit_():
    t = f'2026-{r.choice([10, 11, 11, 12]):02}-{r.choice([1, 5, 28]):02}T{r.choice([0, 9, 23]):02}:{r.choice([0, 30]):02}:07'; z = r.choice(['+03:00', '+03:00', '', 'Z', '-09:30'])
    d = {'id': r.choice(KIMLIK[:5] * 6 + KIMLIK), 'assistant': r.choice(['claude-code'] * 20 + ['codex', None, 5]), 'started': r.choice([t + z] * 15 + [' ' + t + z + '\n', t[:10], '20261105T0930', '2026-W45-4T10', '', None, 5, 'dün', '2026-02-30', '9999-12-31T23:59:59-09:30', '1000-01-01T00:00:00+14:00']),
         'ended': r.choice([None, t + z, t[:8] + '28T23:45:00+00:00', t[:8] + '28T23:45:00', '2027-01-01T00:10:00-05:00', 'x', 5]), 'requests': r.choice([None, 0, 1, 2, 17, -1, True, 1.0, '3', 10 ** 25]),
         'title': r.choice([cumle(3), cumle(30), '## ' + cumle(3), ' `#` x', '', None, 5]), 'first_request': r.choice([cumle(4), cumle(60), None, '# # a']), 'folder': r.choice(['~/a · b', '~', '', '~/Projects/şiir', '/x/.claude/worktrees/w', ' · ', '~/· ·a·', None, '/a/' + cumle(3)]), 'branch': r.choice(['main', '', None, cumle(20)]), 'computer': r.choice(['Evdeki-Mac', '', None, '`x`', cumle(12)])}
    for k in list(d):
        if r.random() < .02: del d[k]
    return r.choice([d] * 60 + [None, [], 'x', 5])
def ekle(ks): return esit('kayıt ekleme', lambda: H.upsert(P, ks), 'gecmis_ekle', yazar=True, kayitlar=ks)
def yarimsiz(x): return json.loads(re.sub(r'\\ud[89ab]..(?!\\ud[c-f])', 'y', json.dumps(x)))   # yarım harfi Python nota yazamaz (OKU.md)
def grup_ekle():
    for n in range(ADIM // 3):
        ay = f'history/2026-{r.choice([10, 11])}.md'
        if r.random() < .12:   # elle değiştirilmiş not
            m = (KA / ay).read_text() if (KA / ay).exists() else ''; i = r.randint(0, len(m))
            m = r.choice([m[:i], m[:i] + '\n## elle yazılmış\nx\n' + m[i:], m.replace('\n\n', '\n\n\n'), m.replace('\n', '\r\n'), '\n\n' + m, '', 'yalnız giriş', m + '\n\n\n', m.replace('## ', '\t## ', 1), m.replace('- First', '- First ## ', 1), m.replace('sessions show ', 'sessions show  ', 1), m[:i] + '## 2026-11-05 09:30' + m[i:], '## x\n`python3 ~/.council/hook.py sessions show abcd1234-0001`'])
            for k in (KA, KB): (k / ay).parent.mkdir(exist_ok=True); (k / ay).write_bytes(m.encode() + (b'\xff' if r.random() < 0 else b''))
        ekle([yarimsiz(kayit_()) for _ in range(r.choice([0, 1, 1, 3, 12]))])
def grup_uc():
    for x in (None, {}, 'x', 5, [None] * 201, [None] * 200, [{'id': 'abcd1234', 'assistant': []}], [{'id': 'abcd1234', 'assistant': {}}], [{'id': 'abcd1234', 'assistant': 'claude-code', 'started': '2026-11-05T09:30:00+03:00', 'ended': '0001-01-01T00:00:00+14:00'}], *([{'id': 'abcd1234', 'assistant': 'claude-code', 'started': f'2026-11-05T09:30:00{z}', 'ended': e + z}] for e, z in (('0001-01-01T09:30:00', '+14:00'), ('9999-12-31T23:00:00', '-05:00')))): esit('uç durum', lambda: uc(x), 'gecmis_ekle', yazar=True, kayitlar=x)
    k = {'id': 'abcd1234', 'assistant': 'claude-code', 'started': '2026-11-05T09:30:00+03:00', 'title': 'a'}; ekle([k]); ekle([k]); ekle([k, {**k, 'title': 'b'}, k]); ekle([{**k, 'id': f'kimlik{i:04}', 'started': f'2026-{i % 12 + 1:02}-05T{i % 24:02}:00:00'} for i in range(200)])
    for d in (KA, KB): (d / 'history/2026-11.md').write_bytes(b'\xff bozuk')
    ekle([k])
    for d in (KA, KB): (d / 'history/2026-11.md').unlink(); (d / 'history/2026-11.md').mkdir()
    ekle([k])
def uc(x):
    try: return H.upsert(P, x)
    except ValueError as e: raise StoreError(str(e))
for ad, f in [(k[5:], v) for k, v in dict(globals()).items() if k.startswith('grup_')]:
    if PARCA in ('', ad): f()
bitir()
