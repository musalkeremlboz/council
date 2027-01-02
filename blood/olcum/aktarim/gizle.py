"""Gizli söz ayıklamasını Python ile Blood'a yaptırır, harfi harfine karşılaştırır; ayrıca uydurma her anahtarın gerçekten gizlendiğine bakar.
gizle.py PROGRAM [TOHUM [ADIM [GRUP]]]   (GRUP: sondaki listede; boşsa hepsi). Bütün parolalar ve anahtarlar uydurmadır."""
import collections, json, os, pathlib, random, string, subprocess, sys, tempfile, threading
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3])); from council import transfer as T
TOHUM = int(sys.argv[2]) if len(sys.argv) > 2 else 1; ADIM = int(sys.argv[3]) if len(sys.argv) > 3 else 20000; GRUP = sys.argv[4] if len(sys.argv) > 4 else ''
r = random.Random(TOHUM); say = collections.Counter(); farkli = []; KOK = tempfile.mkdtemp()
def fark(ad, g, a, b):
    farkli.append((ad, g, a, b))
    if 'ILK_FARKTA_DUR' in os.environ: print('· farklı', ad); sys.exit(1)
def sor(istekler):   # hepsi tek seferde gönderilir
    p = subprocess.Popen([sys.argv[1], *(['dinle', KOK] if istekler[0]['is'] == 'gizle' else ['oturumlar'])], stdin=-1, stdout=-1); bekci = threading.Timer(150, p.kill); bekci.start()
    c = p.communicate('\n'.join(json.dumps(i, ensure_ascii=r.random() < .5) for i in istekler).encode() + b'\n')[0].decode().split('\n')[:-1]; bekci.cancel()
    if len(c) != len(istekler): sys.exit(f'Blood durdu: {str(istekler[len(c)])[:400]}')
    return [json.loads(x) for x in c]
def karsilastir(ad, f, istekler):
    for i, b in zip(istekler, sor(istekler)):
        a = f(i); say[ad] += 1; say[ad + ' (değişen)'] += a != i.get('metin', i.get('yol'))
        if a != b: fark(ad, i, a, b)
def gizle(ad, ms): karsilastir(ad, lambda i: T.mask(i['metin']), [{'is': 'gizle', 'metin': m} for m in ms])

SOZ = ['password', 'passwd', 'pwd', 'pw', 'şifre', 'sifre', 'parola', 'token', 'secret', 'api key', 'api_key', 'apikey', 'api-key', 'anahtar', 'bearer', 'basic', 'authorization', 'mysql', 'mysqldump', 'mariadb']
ONEK = ['ghp_', 'gho_', 'ghu_', 'ghs_', 'ghr_', 'github_pat_', 'sk-', 'xoxb-', 'xoxz-', 'xox1-', 'AKIA', 'AIza', 'eyJ', '://', '-p', '-P', '-----BEGIN ', '-----END ', 'PRIVATE KEY-----', 'RSA ', '-----', 'PRIVATE KEY']
ARA = [' ', ' ', ' ', '  ', '\t', '\n', '\u00a0', '', '', '_', '-', '"', "'", ':', '=', ' = ', ': ', '@', '/', '.', ',', '\x1c', '\u2028', '\x85', '\0', '\r']
TUHAF = ['ş', 'Ş', 'ı', 'İ', 'ſ', 'K', 'é', '²', '٣', '\u0301', '…', '👍', '\ufffd', 'ª', '中', '_', '!', '+', '=', '/', '-', '#', '`', '$', 'ß', 'Ⅷ', '\u200b']
HARF = string.ascii_letters + string.digits
def dizi(n, ek=''): return ''.join(r.choice(HARF + ek) for _ in range(n))
def eg(s):   # büyük küçük ve Python'un aynı saydığı harfler
    k = r.random()
    if k < .5: return s
    if k < .6: return s.upper()
    if k < .7: return s.title()
    return ''.join(r.choice([c, c.upper(), {'i': r.choice('ıİ'), 's': 'ſ', 'k': 'K'}.get(c, c)]) for c in s)
def parca():
    k = r.random()
    if k < .3: return eg(r.choice(SOZ)) + r.choice(['', '', '', 'si', 'm', 'ını', '_x', '2', 'é'])
    if k < .45: return r.choice(ONEK)
    if k < .55: return r.choice(TUHAF)
    if k < .7: return dizi(r.choice([1, 2, 5, 6, 7, 8, 11, 12, 13, 19, 20, 21]), r.choice(['', '', '-_', '+/=', '!#']))
    if k < .76: return dizi(r.choice([23, 24, 25, 39, 40, 41, 60]), r.choice(['', '', '+/=', '-_', '=', '/']))
    if k < .8: return r.choice(string.ascii_letters) * r.choice([23, 24, 40]) + r.choice(['', '1', '=', '+', '-'])
    if k < .9: return r.choice(['ile', 'gir', 'bahçe', 'root', 'kullanıcı', 'Kedi2024!', 'a', '1', 'x.y', 'git', 'https', 'user', 'https://kisi:', 'kedi!', '!'])
    return ''.join(r.choice(string.printable) for _ in range(r.randint(1, 12)))
def rastgele(): return ''.join(parca() + r.choice(ARA) for _ in range(r.randint(1, 12)))

def grup_karisik():
    for _ in range(0, ADIM, 5000): gizle('karışık metin', [rastgele() for _ in range(min(ADIM, 5000))])
ORNEK = ['password: x1', 'şifre= ab', 'sifresi Kedi!2 x', 'api key: q', 'secret:a', 'token =b', 'anahtar: 1', 'Bearer abc', 'Authorization: Basic abc', 'Basic abcdefg1 x', 'https://k:p@h', 'ghp_abcdef', 'sk-abcdef', 'xoxb-abcdef', 'AKIA0123456789AB',
         'AIza01234567890123456789', 'eyJa.b.c', 'mysql -u x -pgiz', 'mysqldump\t-pq', 'mariadb a -pb', '-----BEGIN RSA PRIVATE KEY-----\na\n-----END RSA PRIVATE KEY----- son', 'x' * 23 + '1', 'a' * 39 + '=', 'pw:1', 'parolam a-b', 'PASSWD\t1', '-----BEGIN PRIVATE KEY-----x', 'Basic şşşş1 x', 'mysql\n -pq', 'basic şşşşşşş1']
def grup_harf():   # her örneğin her yerine her türden harf konur, eklenir ve örnek oradan kesilir
    cs = TUHAF + [chr(c) for c in range(128)] + ['\x85', '\u00a0', '\u2003', '\u3000', '\u180e', '\u0660', '\U0001d7d8', 'Å', 'ﬁ']
    for o in ORNEK: gizle('bir harfi değişen örnek', [x for i in range(len(o) + 1) for c in (cs if len(o) < 30 else r.sample(cs, 40)) for x in (o[:i] + c + o[i:], o[:i] + c + o[i + 1:])] + [o[i:j] for i in range(len(o)) for j in range(i, len(o) + 1)])
def grup_butun():   # bütün harfler: sözcük harfi, rakam, boşluk ve aynı sayılan harf ayrımı Python'unki mi
    hepsi = [chr(c) for c in range(0x110000) if not 0xd800 <= c < 0xe000]
    if 'ILK_FARKTA_DUR' in os.environ: hepsi = hepsi[:0x3100]
    for kalip in ('{}ghp_abcdef', 'parola {}', 'parola:{}x', 'parola{}1', 'parola a{}b'):
        gizle('bütün harfler', ['\n'.join(kalip.format(c) + ' |' for c in hepsi[i:i + 64] if c != '\n') for i in range(0, len(hepsi), 64)])
    gorulen = set()
    for s in ('token', 'password', 'api key', 'basic', 'mariadb', 'şifre', 'authorization basic'):
        son = {'basic': ' abcdefg1', 'mariadb': ' -pq', 'authorization basic': ' q'}.get(s, ':q')
        for i in range(len(s)):
            if s[i] in gorulen: continue
            gorulen.add(s[i]); gizle('aynı sayılan harf', ['\n'.join(s[:i] + c + s[i + 1:] + son for c in hepsi[:0x10000][k:k + 64] if c != '\n') for k in range(0, min(len(hepsi), 0xf800), 64)])

def dolgu(): return ' '.join(r.choice(['bahçe', 'için', 'bunu', 'dene', 'sunucu', 'yaz', 'the', 'server']) for _ in range(r.randint(1, 5)))
def sir():   # (metin, içinde görünmemesi gereken söz)
    g = dizi(r.randint(9, 14)) + r.choice(['7', '3!x', '9#a']); u = lambda n, ek='': dizi(n, ek) + '7q'
    s, x = r.choice([
        lambda: (f'{eg(r.choice(SOZ[:12] + ["anahtar"]))}{r.choice(["", "m", "si", "ını"])}{r.choice([":", "=", " : ", " =", "=  "])}{g}', g), lambda: (f'{eg(r.choice(["şifre", "parola", "password", "pwd"]))}{r.choice(["", "m", "si"])} {g}', g),
        lambda: (r.choice(['DB_', 'x-', '']) + f'PASSWORD={g}', g), lambda: (f'Authorization: {eg("bearer")} {g}', g), lambda: (f'Authorization: Basic {g}=', g), lambda: (f'{r.choice(["https", "postgres"])}://kisi:{g.replace("/", "")}@ornek.test/x', g),
        lambda: ((a := r.choice(ONEK[:4] + ONEK[5:8]) + u(20)), a), lambda: ((a := 'AKIA' + dizi(16).upper()), a), lambda: ((a := 'AIza' + u(33, '-_')), a), lambda: ((a := f'eyJ{u(20)}.{u(30)}.{u(40, "-_")}'), a),
        lambda: (f'mysql -u root -p{g} ornek', g), lambda: (f'-----BEGIN {r.choice(["", "RSA ", "OPENSSH "])}PRIVATE KEY-----\n{(a := u(50))}\n{dizi(30)}' + r.choice(['', '\n-----END PRIVATE KEY-----']), a), lambda: ((a := u(38) + '+' + u(9) + '='), a), lambda: ((a := u(24)), a)])()
    return s, x
def grup_sir():
    c = [(f'{dolgu()} {s}{r.choice(["", " ", chr(10), chr(9)])}' + ('' if 'BEGIN' in s else dolgu()) if r.random() < .8 else s, x) for s, x in (sir() for _ in range(ADIM // 4))]
    gizle('uydurma sır', [m for m, _ in c])
    for (m, x), b in zip(c, sor([{'is': 'gizle', 'metin': m} for m, _ in c])):
        say['gizlendiğine bakılan'] += 1
        if x in b or '[hidden]' not in b: fark('GÖRÜNEN SIR', m, '', b)
def grup_uzun():   # iki sır yan yana, uzun metin, kapanmayan anahtar
    gizle('uzun metin', [r.choice([' ', '\n', '']).join(r.choice([dolgu, lambda: sir()[0], rastgele])() for _ in range(r.choice([5, 60, 400]))) for _ in range(ADIM // 100)])
    gizle('uzun metin', ['x' * 100000 + ' parola: a1', 'a1' * 50000, 'password ' * 3000, ':// ' * 5000, 'mysql\n' * 3000 + ' -pq', '-----BEGIN PRIVATE KEY-----' * 300, '',
        '-----BEGIN PRIVATE KEY-----\n' + 'x y\n' * 20000, 'söz ' * 600000 + 'parola: gizli1', 'Authorization: ' + 'x ' * 9000 + 'Basic gizli', 'mysql ' + 'x ' * 9000 + '-pgizli', 'a1' * 11 + ' ' + 'a1' * 12])

def grup_soz():
    SAR = ['<system-reminder>', '</system-reminder>', '<openbot_x>', '</openbot_x>', '<openbot_ab_c>', '</openbot_ab_c>', '<openbot_>', '</openbot_>', '<openbot_a-b>', '</openbot_a-b>', '<task-notification>', '<ci-event>', '<-event>', '<a-event>', '<event>', '<Ab-event>', '<a-event', '<a--event >', '--- collaborator message ---', '--- collaborator message --', '<', '>', ' ', '\n', '\u00a0', 'söz', 'a b', '', '\x1c']
    karsilastir('yazılan sözler', lambda i: T.typed(i['metin']), [{'is': 'yazilan', 'metin': ''.join(r.choice(SAR) for _ in range(r.randint(0, 9)))} for _ in range(ADIM // 2)])
    karsilastir('tek satır', lambda i: T.one_line(i['metin'], i['sinir']), [{'is': 'tek_satir', 'metin': ''.join(r.choice(ARA + TUHAF + ['söz']) for _ in range(r.randint(0, 12))), 'sinir': r.randint(1, 14)} for _ in range(ADIM // 4)])
    EV = ['/Users/ornek', '/Users/ornek/', 'C:\\Users\\Örnek', 'c:/users/ornek', '/', '', '/Users/İpek', 'C:\\İş\\', '/Users/ornek//', 'C:\\ΟΔΟΣ', 'c:/οδος', 'C:\\aΣ', 'c:\\Aσ', 'C:\\Σ', 'c:\\σ.b']; ALT = ['', '/', '/Projects/ornek', '\\x', 'ler/x', '/.claude/worktrees/a', '/Claude/scratch-workspaces/b', '//a//', '/a/.claude/worktrees/b/c', '/.claude/worktrees', '/scratch-workspaces', '/Claude/scratch-workspaces']
    def yol(): e = r.choice(EV); return r.choice([e, e.upper(), e.lower(), e.replace('\\', '/'), e.rstrip('/\\')]) + r.choice(ALT)
    karsilastir('klasör adı', lambda i: T.folder_of(i['yol'], i['ev']), [{'is': 'klasor_adi', 'yol': yol(), 'ev': r.choice(EV)} for _ in range(ADIM // 4)])
    karsilastir('proje adı', lambda i: T.project_of(i['yol']), [{'is': 'proje_adi', 'yol': r.choice([yol(), T.folder_of(yol(), r.choice(EV))])} for _ in range(ADIM // 4)])
for ad, f in [(k[5:], v) for k, v in dict(globals()).items() if k.startswith('grup_')]:
    if GRUP in ('', ad): f()
os.rmdir(KOK); print(f'tohum {TOHUM} · ' + ' · '.join(f'{k} {n}' for k, n in say.items()) + f' · farklı {len(farkli)}')
for ad, g, a, b in farkli[:6]: print('  ', ad, repr(g)[:500], '\n      Python', repr(a)[:500], '\n      Blood ', repr(b)[:500])
sys.exit(bool(farkli))
