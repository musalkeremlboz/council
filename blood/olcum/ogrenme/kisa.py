"""Uzun notları kısaltmayı iki eş klasörde Python ile Blood'a yaptırır: yeni satırın eskisinin yerine geçip geçemeyeceği, sunulan
satırlar, yazma, geri alma, duyuru.   kisa.py PROGRAM [TOHUM [ADIM [PARCA]]]   (PARCA: sondaki listede; boşsa hepsi)"""
import types; import ikiz; from ikiz import *
from council import shorten as K; from council.learn import Learning
NO = [0]; K.uuid = L.uuid = types.SimpleNamespace(uuid4=lambda: types.SimpleNamespace(hex=f'{NO[0]:08x}')); K.now_local = S.now_local
SANIYE = [1.8e9]; K.time = types.SimpleNamespace(time=lambda: SANIYE[0]); O = Learning(P); Z = K.Shortener(P)
NOT = ['core.md', 'rules.md', 'threads.md', 'projects/bahce/rules.md', 'skills/uzun.md', 'projects/bahce/skills/uzun.md']
SOZ = '''rapor raporu tablo tabloyu grafik şube gider bütçe çalışma saksı toprak sulama yedek klasör taşıma kargo müşteri takvim İstanbul ışık
the report table every month branch backup folder before after files'''.split()
OZEL = ['değil', 'yok', 'hiç', 'asla', 'yasaktır', 'not', 'never', 'no', 'none', 'without', 'gitmez', 'yapmazlar', "don't", 'can’t', 'yapma', 'gitmeyin', 'yapmayan', 'gelmeyiniz', 'olmasın', 'gitmeden', 'yapmadan', 'yalnız', 'yalnızca', 'only', 'sadece', 'nothing', 'no_x', 'mez', 'amez', 'xxmaz', 'note',
    '`kod`', '`uzun kod`', '``', '`', 'https://ornek.com/a?b=1', 'http://x', 'https://', '[[projects/x/a]]', '[[a]', '[[[b]]', '(arka plan bilgisi)', '(iç (iç) dış)', '"alıntı söz"', '“eğri alıntı”', '"', '(', '12', '2026', '٣٤', '3.5', 'v2', 'x²', '漢字', '👍', 'é', 'I', '_']
NOKTA = [', ', '; ', ': ', '. ', '! ', '? ', ' · ', ' – ', ' — ', ' - ', ' ', ' ', ' ', ' ', ' ', ' ', ' ', '  ', ',', '.', '\u00a0', '\t', '\r', ' ·', '…']
def satir(n): return ''.join(r.choice(OZEL if r.random() < .22 else SOZ) + r.choice(NOKTA) for _ in range(n)).strip()
def kisasi(s):   # çoğu zaman kabul edilebilecek bir kısaltma
    p = re.split(r'(\s+)', s); k = r.random()
    if k < .1: return satir(r.randint(1, 8))
    oran = r.choice([.05, .1, .2, .4, .7]); c = ''.join(x for x in p if r.random() > oran)
    if r.random() < .15: c += ' ' + satir(r.randint(1, 3))
    return c if r.random() < .9 else r.choice([' ' + c, c + ' ', '- ' + c, c + '\n', c + '\nx', '', s])
BAS = ['', '', '- ', '- ', '- 2026-01-02: ', '* ', '+ ', '1. ', '12) ', '٣. ', '  - ', '- 2026-01-02/03-04: ', '- 2026-01-02 10:20: ', '- 2026-01-02: 2026-01-03: ', '- 2026-01-02:', '-', '- - ', '2026-01-02: ', '> ', '| ', '#', '\t- ', '\x0b* ', '- 2026-01-02 10:20 ', '1.', '\u00a0- ']
def yazi_(y, boy, bas=''):
    c = []
    while sum(map(len, c)) < boy:
        k = r.random()
        c.append('```' if k < .03 else '## Bölüm' if k < .06 else '' if k < .1 else satir(3) if k < .15 else r.choice(BAS) + satir(r.randint(10, 60)) + r.choice(['', '', '', ' ', '\r']))
        if y == 'threads.md' and r.random() < .05: c.append(r.choice(['## Closed', '## Closed topics', '## Closedx', '## Closed_', '##  Closed', '## Closedé']))
    g = '\n'.join(c)
    return bas + (f"# Uzun\n\n- **When:** {'ne zaman ' * 12}\n- **Status:** candidate\n\n## Steps\n{g}\n\n## Pitfalls\n{satir(30)}\n\n## Learned from\n{satir(20)}\n" if '/skills/' in '/' + y else g + r.choice(['', '\n', '\n\n']))
def koy(y, m, ham=b''):
    for k in (KA, KB): f = k / y; f.parent.mkdir(parents=True, exist_ok=True); f.write_bytes(m.encode() + ham)
def durum_koy(h):
    for d in (A, B): (d / L.STATE_FILE).write_text(h)
def durumu():
    try: return json.loads((A / L.STATE_FILE).read_text())
    except (OSError, ValueError): return {}
def yap(ad, f, is_, /, **g):
    NO[0] += 1; ikiz.ek |= {'kimlik': f'{NO[0]:08x}', 'an': ZAMAN[0].astimezone().isoformat(timespec='seconds')}
    return esit(ad, f, is_, True, **g)
def kisalt(y, s=None, kod='', ot=''): return yap('kısaltma' if s else 'sunma', lambda: Z.apply(y, s, kod, ot), 'kisalt', yol=y, satirlar=[[k, v] for k, v in (s or {}).items()], kod=kod, oturum=ot)
def duyur(): return yap('duyuru', Z.notice, 'kisalt_duyuru', saniye=SANIYE[0])
def ipucu(y):
    try: m = P.read(y).text
    except (StoreError, UnicodeDecodeError): return
    esit('ipucu', lambda: Z.hint(y, m), 'kisalt_ipucu', yol=y, metin=m)
def al(ot=''): return yap('geri alma', lambda: O.unlearn(ot), 'geri_al', oturum=ot)
def tur(y, hepsi=False, ot=''):   # sunulanların tutanını bulup yazar
    c = kisalt(y)
    if not c.get('lines'): return c
    v = {}
    for n, e in c['lines'].items():
        for _ in range(25):
            k = ' '.join(w for w in e.split(' ') if r.random() > r.choice([.1, .3, .5]))
            if not K.problem(e, k.strip()): v[n] = k; break
    if hepsi or not v: v |= {r.choice(list(c['lines'])): kisasi(e)}
    return kisalt(y, v, c['sha'], ot)

def satirlar():   # yeni satır eskisinin yerine geçer mi
    for _ in range(ADIM * 20):
        e = satir(r.randint(3, 25)); y = kisasi(e)
        if r.random() < .8: y = y.strip()
        esit('satır', lambda: K.problem(e, y), 'satir_sorunu', metin=e, sonraki=y)
        if farkli[5:]: return
    for a in OZEL:   # her özel söz: kalırsa, giderse, başkasıyla değişirse
        for b in ['', *OZEL]: e = f'rapor hazırlanırken {a} tabloyu bahçeye şimdi uzun uzadıya koyun'; y = f'rapor hazırlanırken {b} tabloyu bahçeye'; esit('satır', lambda: K.problem(e, y), 'satir_sorunu', metin=e, sonraki=y)
    for n in range(1, 42): e = 'ab cd ef gh ' * 3 + 'rapor'; esit('satır', lambda: K.problem(e, e[-n:].strip()), 'satir_sorunu', metin=e, sonraki=e[-n:].strip())

def notlar():
    for i in range(max(ADIM // 8, 6)):
        ZAMAN[0] += dt.timedelta(days=r.choice([0, 1, 20])); y = NOT[i % len(NOT)]
        koy(y, yazi_(y, r.choice([1500, 2600, 3100, 4500, 6500, 9000]), '' if i % 5 else '\ufeff')); ot = r.choice(['', 'oturum-aaaaaaaaaaaaa']); ipucu(y)
        for _ in range(r.choice([1, 2, 3])): tur(y, r.random() < .2, ot)
        if r.random() < .5: duyur(); SANIYE[0] += r.choice([1, 7199.5, 7200, 1e5])
        if r.random() < .4:
            m = (KA / y).read_bytes().decode(); koy(y, r.choice([m + '\nek satır', m.replace('rapor', 'belge', 1), m * 2, m]))
        if r.random() < .6: al(r.choice(['', ot]))
        ipucu(y); kisalt(y)
        if farkli[5:]: return

def kenarlar():
    for y in ['', 'yok.md', 'log/2026-01-01.md', '../x.md', ' core.md ', '/core.md', 'projects/bahce/a.md', 'projects/x/y/rules.md', 'skills/retired/uzun.md']: kisalt(y); kisalt(y, {'1': 'x'}, 'k')
    koy('projects/bahce/a.md', 'x' * 9000); kisalt('projects/bahce/a.md'); ipucu('projects/bahce/a.md'); koy('skills/bozuk.md', 'x' * 4000); kisalt('skills/bozuk.md'); ipucu('skills/bozuk.md'); koy('rules.md', 'a', b'\xff'); kisalt('rules.md'); kisalt('core.md'); duyur()
    uzun = 'rapor hazırlanırken tabloyu şubeye göre ayır ve grafiği güncelle sonra klasöre koy ve yedeği başka diske al'
    for a, b, c in [(2700, 1800, 1485), (2700, 1800, 1486), (2701, 1800, 1800), (4000, 1000, 984), (4000, 1000, 985), (4000, 1000, 986), (5000, 3000, 100), (100, 6000, 100), (3000, 2000, 2000), (9000, 9000, 9000)]:
        durum_koy('{}')
        for y, n in zip(NOT, (a, b, c)): koy(y, (f'- 2026-01-02: {uzun}\n' * (n // 100 + 1))[:n - 1] + 'x\n')
        for y in NOT[:3]: kisalt(y)
        duyur(); duyur()
    # boylar: 80 harflik satır, 3000 ve 6000 harflik not, yüzde beş kesinti
    koy('projects/bahce/rules.md', '\n'.join('- ' + 'a' * n for n in (78, 79, 80, 81)) + '\n' + ('b' * 70 + '\n') * 90); kisalt('projects/bahce/rules.md')   # kısa satırlar açığı kapatmaz, sunulabilecek her satır sunulur
    for n in (5999, 6000, 6001, 6002, 6300, 6400):
        y = 'projects/bahce/rules.md'; koy(y, f'- önce {uzun} (bu da)\n- {uzun} (bu sözler gidebilir)\n' + 'c' * n); koy(y, (KA / y).read_text()[:n]); ipucu(y); c = kisalt(y)
        durum_koy('{}'); ipucu(y); ilk = (KA / y).read_text(); kod = S.sha_of(ilk)
        for s in ({'1': uzun[:-20]}, {'2': uzun}, {'1': 'önce ' + uzun, '2': uzun}, {'2': '- ' + uzun, '02': uzun[:-15]}, {' 2 ': uzun}, {'٢': uzun}, {'3': uzun}, {'0': uzun}, {'-1': uzun}, {'x': uzun}, {'': uzun}, {'99999999999999999999999': uzun}, {'2': uzun[:-15] + ' sk-' + 'a' * 25}): kisalt(y, s, kod); al(); koy(y, ilk)
        kisalt(y, {'2': uzun}, ''); kisalt(y, {'2': uzun}, 'yanlis')
    for k in ('\x1f1', '1\x1c', '0' * 4301 + '1'):   # Python beklenmeyen hata verir, Blood satır saymaz; ikisi de yazmaz
        m = disk(A); c = sor('kisalt', yol=y, satirlar=[[k, 'önce ' + uzun]], kod=kod, saat='2026-11-03 09:05', **ikiz.ek); say['ters sıra'] += 1
        if 'error' not in c or disk(B) != m: fark('ters sıra', k[:9], 'yazılmaz', c)
    for b in ('## Closed', '## Closed x', '## Closedx', '## Closed_', '## Closed-', '## Closedé', '##  Closed', ' ## Closed'): koy('threads.md', f'- {uzun}\n' * 90 + b + f'\n- kapalı {uzun}\n' * 5); durum_koy('{}'); kisalt('threads.md')
    # bir kez kısalan not ancak yüzde on büyüyünce istenir; kısalınca hedefe varan kısa kesinti de olur
    for oran in (1000, 1099, 1100, 1101, 1200): koy(y, 'd' * 7 * oran); durum_koy(json.dumps({'shorten': {'left': {y: 7000}}})); ipucu(y)
    y = 'skills/uzun.md'; koy(y, f"# Uzun\n\n- **When:** {uzun} {uzun}\n- **Status:** candidate\n\n## Steps\n1. {uzun} (bu kısım gidebilir)\n\n## Learned from\n{('e' * 70 + chr(10)) * 42}\n"); c = kisalt(y); kisalt(y, {n: uzun for n in c['lines'] if n != '12'} or {'1': 'x'}, c['sha'])
    al(); koy(y, (KA / y).read_text().replace('1. ', '2. ')); al()
    y = 'projects/bahce/rules.md'; koy(y, f'- {uzun} (gidebilir)\n' + 'g' * (5990 - len(uzun))); durum_koy('{}'); c = kisalt(y); kisalt(y, {'1': uzun}, c['sha']); koy(y, f'- {uzun}\n' + (KA / y).read_text()); al()
    # oturumun sırası, kısaltmanın beceri işleriyle karışması
    koy('core.md', (uzun + ' (arka plan)\n') * 50 + '- son satır ' + uzun + ' (gidebilir)'); c = kisalt('core.md'); kisalt('core.md', {'51': 'son satır ' + uzun}, c['sha'], 'o1'); yap('kural', lambda: O.add_rule('kısa kural'), 'kural_ekle', metin='kısa kural'); al('o1'); al(); al()

def bozuklar():   # elle bozulmuş learning.json
    deger = [None, 3, True, 1.5, 'yazı', [], {}, [None], {'core.md': 'x'}]
    uzun = 'rapor hazırlanırken tabloyu şubeye göre ayır ve grafiği güncelle sonra klasöre koy ve yedeği başka diske al'
    hal = [json.dumps({'shorten': v}) for v in deger] + [json.dumps({'shorten': {a: v}}) for a in ('left', 'asked') for v in [*deger, SANIYE[0], SANIYE[0] - 7199, SANIYE[0] - 7200, SANIYE[0] + 1, -1, 1e400]]
    hal += [json.dumps({'shorten': {'left': {'core.md': v}, 'x': 1}}) for v in [*deger, float('nan'), float('inf'), -5, 7000, 6363, 6364, 1e9]]
    kayit = {'id': 'q', 'ts': '2026-01-01', 'kind': 'shortened', 'path': 'core.md', 'pairs': [[uzun, 'eski']], 'session': '', 'undone': False}
    for v in [*deger, [[uzun, 'eski'], ['- iki', 'x']], [[uzun, 5]], [[uzun]], [[uzun, 'a', 'b']], [[5, 'a']], [['yok', 'a'], 5], [5, ['yok', 'a']], [[uzun, 'a'], [uzun, 'b']], [[uzun, '- iki'], ['- iki', 'z']], [[uzun, 'a\nb']]]: hal.append(json.dumps({'ledger': [{**kayit, 'pairs': v}]}))
    for a in ('path', 'id', 'kind'): hal += [json.dumps({'ledger': [{**kayit, a: v}]}) for v in [*deger, 'yok.md', '']] + [json.dumps({'ledger': [{k: v for k, v in kayit.items() if k != a}]})]
    for h in [*hal, '', '[', 'null']:
        koy('core.md', f'{uzun}\n- iki\n' + 'f' * 7000 + f'\n- {uzun} (gidebilir)'); durum_koy(h); duyur(); durum_koy(h); ipucu('projects/bahce/rules.md'); al(); durum_koy(h); kisalt('core.md')
        if farkli[5:]: return
for ad, f in (('satir', satirlar), ('not', notlar), ('kenar', kenarlar), ('bozuk', bozuklar)):
    if PARCA in ('', ad): f()
bitir()
