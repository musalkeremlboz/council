"""Notları okuyan iki tarafa aynı işleri yaptırır: yol denetimi, okuma, özet kodu, listeler, başlıktan bölme, uzun metni
parçalama. Her cevap ve her hata aynı olmalı. Notlar uydurmadır, geçici bir klasörde durur.
karsilastir.py PROGRAM [TOHUM [ADIM]]"""
import collections, json, os, pathlib, random, shutil, subprocess, sys, tempfile, threading
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3]))
import council.index as ix; from council.store import Store, StoreError, sha_of
TOHUM = int(sys.argv[2]) if len(sys.argv) > 2 else 7; ADIM = int(sys.argv[3]) if len(sys.argv) > 3 else 1500
r = random.Random(TOHUM); T = pathlib.Path(tempfile.mkdtemp()).resolve(); K = T / 'vault'; K.mkdir(); DIS = T / 'dis'; DIS.mkdir(); (DIS / 'd.md').write_text('dışarısı'); (T / 'vault2').mkdir(); (T / 'vault2/a.md').write_text('komşu')
P = Store.__new__(Store); P.vault = K
p = subprocess.Popen([sys.argv[1], 'dinle', str(K)], stdin=-1, stdout=-1)
def sor(is_, **g):
    b = (json.dumps({'is': is_, **g}, ensure_ascii=r.random() < .5) + '\n').encode(); bekci = threading.Timer(20, p.kill); bekci.start()   # takılırsa durdurulur
    try: p.stdin.write(b); p.stdin.flush(); s = p.stdout.readline()
    except BrokenPipeError: s = b''
    finally: bekci.cancel()
    if not s: sys.exit(f'Blood durdu: {is_} {g}')
    return json.loads(s)
say = collections.Counter(); dolu = collections.Counter(); farkli = []
def esit(ad, f, is_, **g):
    try: a = f(); a = list(a) if not isinstance(a, (list, tuple, str, bool, type(None))) else a
    except StoreError as e: a = {'hata': 'ret', 'soz': str(e)}
    except UnicodeDecodeError: a = {'hata': 'bozuk yazı'}
    except ValueError: a = {'hata': 'sıfırlı yol'}
    except RuntimeError: a = {'hata': 'döngü'}
    except OSError: a = {'hata': 'dosya'}
    b = sor(is_, **g); a = json.loads(json.dumps(a))
    if isinstance(b, dict): say['hata: ' + (' '.join(b['soz'].split()[:3]) if b['hata'] == 'ret' else b['hata'])] += 1
    if isinstance(b, dict) and b['hata'] != 'ret': b.pop('soz')
    say[ad] += 1; dolu[ad] += bool(a) and not isinstance(a, dict)
    if a != b: farkli.append((ad, g, a, b))
    if farkli and 'ILK_FARKTA_DUR' in os.environ: print('· farklı', farkli[0][0]); p.kill(); shutil.rmtree(T); sys.exit(1)

BOS = [' ', '  ', '\t', '\u00a0', '\u3000', '\x1f', '\u200b', '\u2003']; SON = ['\n'] * 12 + ['\r\n', '\r', '\x0b', '\x0c', '\x1c', '\x1d', '\x1e', '\x85', '\u2028', '\u2029', '\n\n', '']
SOZ = 'Bahçe bahce SULAMA Şifre İş ığdır ΛΟΓΟΣ λόγος Σ > >> # ## ``` - * 1. 2) ٣) ² 🥑 漢字 é e\u0301 a\u0301 Ǆ ẞ kitap raf plan 2026-01-02 2026-12-31 ٢٠٢٦-٠١-٠٢ 2026-1-2 09:15 9:15'.split()
def cumle(n=8): return r.choice([' '] * 8 + BOS).join(r.choice(SOZ) for _ in range(r.randint(0, n)))
def tarih(): return f'20{r.randint(20, 29)}-{r.randint(1, 12):02}-{r.randint(1, 28):02}' + r.choice(['', '', f' {r.randint(0, 23):02}:{r.randint(0, 59):02}', ' 1:2', ' 12:3x', 'x'])
def satir():
    k = r.random()
    if k < .35: return r.choice(['', '', '', '', ' ', '\ufeff']) + '#' * r.choice([1, 1, 2, 2, 3, 3, 4, 5]) + r.choice([' '] * 8 + BOS + ['']) + r.choice([cumle(3), cumle(3), tarih(), ''])
    if k < .5: return r.choice(['- ', '* ', '+ ', '1. ', '١٢) ', '-', '²) ', '  - ']) + r.choice([cumle(), tarih() + ' ' + cumle(3)])
    if k < .56: return r.choice(['', '  ', '\u00a0', 'x']) + '```' + r.choice(['', 'py'])
    return r.choice(['', *BOS]) if k < .65 else cumle(20)
def metin():
    k = r.random()
    if k < .6: return ''.join(satir() + r.choice(SON) for _ in range(r.choice([0, 1, 3, 10, 40])))
    if k < .75:   # çok başlık: kısa liste kısalmak zorunda kalır
        en = r.choice([1, 2, 4]); ters = r.random() < .5; g = [f'20{20 + i // 300}-{i // 25 % 12 + 1:02}-{i % 25 + 1:02}' for i in range(r.choice([100, 140, 400]))]
        return r.choice(['', 'giriş\n']) + ''.join('#' * (1 if r.random() < .1 else r.randint(1, en)) + f' {d} {cumle(r.choice([0, 3]))}\n' + cumle(3) + '\n' for d in (g[::-1] if ters else g))
    if k < .8: return ''.join(r.choice(['é', 'x' * 9 + ' ', 'şu ']) * r.choice([1999, 2999, 3000, 6000, 6001, 9001]) + r.choice(SON) for _ in range(r.randint(1, 4)))
    if k < .85: return 'é' * r.choice([5999, 6000, 6001, 17999, 18000, 18001, 29999, 30000, 30001, 42000])
    return ''.join(satir() + (' ' + cumle(60) if r.random() < .6 else '') + r.choice(SON) for _ in range(r.choice([150, 500])))

AD = ['a', 'b', 'ş', 'Ş', 'A', 'not iki', '.gizli', 'skills', 'projects', 'iki:nokta', 'son ', 'son.', "tır'nak", 'çift"', '🥑', 'z\u200bw', 'n\nl', 'ters\\bölü']
def yol(): return '/'.join(r.choice(AD) for _ in range(r.choice([0, 0, 1, 1, 2, 3]))).replace('\\', r.choice(['', '\\'])) 
def not_yolu(): y = yol(); return (y + '/' if y else '') + r.choice(AD).replace('\\', '') + r.choice(['.md'] * 10 + ['.txt', '', '.MD', '.md.'])
def var(): return [str(f.relative_to(K)) for f in K.rglob('*')]
def diske():
    k = r.random(); v = sorted(var())
    try:
        if k < .6 or not v:
            f = K / r.choice([not_yolu, not_yolu, lambda: 'skills/' + r.choice(AD) + '.md', lambda: f'projects/{r.choice(AD)}/skills/{r.choice(AD)}.md'])(); b = metin()[:3000].encode()
            if r.random() < .2: i = r.randint(0, len(b)); b = b[:i] + r.choice([b'\xff', b'\xc3', b'\x00', b'\r', b'\xed\xa0\x80', b'\xef\xbb\xbf', b'\xf4\x90\x80\x80']) + b[i:]
            f.parent.mkdir(parents=True, exist_ok=True)
            if not f.is_symlink() and f.resolve().is_relative_to(K): f.write_bytes(b)
        elif k < .7:
            f = K / r.choice(v)
            if f.is_symlink() or f.is_file(): f.unlink()
            else: shutil.rmtree(f)
        elif k < .75: (K / not_yolu()).mkdir(parents=True, exist_ok=True)
        else:
            f = K / r.choice([not_yolu(), 'bag', 'bag.md', 'skills', 'projects', 'a', 'b/bag']); h = r.choice(v)
            f.symlink_to(r.choice([K / h, K, DIS, DIS / 'd.md', T / 'vault2', T / 'vault2/a.md', 'yok', '..', '../dis/d.md', '../vault/' + h, h, f.name, 'bag', './/a/../b', '/', 'a.md/..', 'yok/../' + f.name, 'bag/../a.md', 'b/bag/bag', './' + f.name + '/../a.md']))
    except OSError: pass
def sorulan():
    k = r.random(); v = sorted(var()) or ['a.md']; y = r.choice(v) if k < .55 else not_yolu() if k < .8 else r.choice(['', ' ', '/', '.', './', '..', '../dis/d.md', 'a/../b.md', '.md', 'a/.md', 'x..md', 'a.md/', 'bag/d.md', 'bag/yok/x.md', 'bag.md/x.md', 'bag/a.md', 'a.md/b.md', 'x\0y.md', 'x\0y', '\0', '.\0.md', 'ö' * 200 + '.md', 'ö/' * 30 + 'a.md', 'C:/a.md', "'\".md", '\x7f\xad\u2028\U000e0001\U0001f951'])
    if k > .97: y = y + chr(r.choice([r.randrange(0x3000), r.randrange(0xe000, 0x110000)])) + r.choice(['', '.md'])
    if r.random() < .25: y = r.choice(['/', '//', './', *BOS, '\n']) + y + r.choice(['', '', '/', *BOS])
    return y.replace('/', r.choice(['/', '/', '/', '//', '\\', '/./']))

def metni_sor(m):
    S = lambda s: [s['heading'], s['level'], s['text']]; B = lambda rs: [[s['heading'], s['level'], s['chars']] for s in rs]
    esit('kod', lambda: sha_of(m), 'kod', metin=m); esit('bolumler', lambda: [S(s) for s in ix.sections(m)], 'bolumler', metin=m); esit('basliklar', lambda: B(ix.outline(m)), 'basliklar', metin=m)
    esit('kisa', lambda: (lambda x: [B(x[0]), x[1]])(ix.short_outline(m)), 'kisa', metin=m); esit('yenisi_sonda', lambda: ix.newest_last(m), 'yenisi_sonda', metin=m); esit('parcalar', lambda: ix.parts(m), 'parcalar', metin=m)
    hs = [s['heading'] for s in ix.sections(m)]; dolu['kısaltılan'] += ix.short_outline(m)[1] > 0; dolu['birden çok parça'] += len(ix.parts(m)) > 1
    for _ in range(4):
        h = r.choice(hs); q = r.choice([h, h.split(' > ')[-1], h.split(' > ', 1)[-1], h.upper(), h.lower(), ix.fold(h), '## ' + h, ' #' + h, h.replace(' ', '  '), cumle(2), ''])
        esit('bolum_bul', lambda: (lambda s: s and [S(s), s['subsections']])(ix.find_section(m, q)), 'bolum_bul', metin=m, aranan=q)

# Rastgele denemenin seyrek denk geldiği durumlar, her seferinde
for ad, h in {'b/g.md': '../../vault2/a.md', 'b/h.md': '../a.md', 'd1.md': 'd1.md', 'd2.md': 'd3.md', 'd3.md': 'd2.md', 'skills/bag.md': '../a.md', 'skills/asil.md': None, 'a.md': None, 'y.md': 'yok/../y.md', 'z.md': 'd1.md/../a.md', 'e0': '.', **{f'e{i}': f'e{i - 1}/e{i - 1}' for i in range(1, 31)}, **{f'k{i}.md': f'k{i + 1}.md' for i in range(600)}, 'u.md': b'\xff.md'}.items():
    f = K / ad; f.parent.mkdir(exist_ok=True); os.symlink(h, os.fsencode(f) if isinstance(h, bytes) else f) if h else f.write_text('# A\n')
for y in ('b/g.md', 'b/h.md', 'd1.md', 'd2.md', 'd1.md/x.md', 'skills/bag.md', 'a.md', 'y.md', 'z.md', 'e30/a.md', 'k0.md', 'u.md', 'd1.md/../a.md', '.a\'b".md', ".a'.md", '.a".md'): esit('oku', lambda: (lambda n: [n.path, n.text, n.sha])(P.read(y)), 'oku', yol=y)
esit('beceriler', P.skill_paths, 'beceriler'); esit('liste', P.list, 'liste'); shutil.rmtree(K); K.mkdir()
uc = lambda n: 'x' * n + ' '
for m in ['- 2026-01-02 09:15 a\n- 2026-01-02 10:15 b\n', '- 2026-01-02 09:15 a\n- 2026-01-02 b\n', *(f'{g}' + f'## {"b" * 60}\nc\n' * 99 for g in ('# A\n' * 4, '# A\n' * 5)),
          *(''.join(f'# {"b" * k}\n' for _ in range(51)) for k in (59, 60, 61)), 'kelime ' * 4000, ('x' * 1999 + '\n') * 9, ('x' * 900 + '\r\n') * 20, *((uc(n) + 'y' * 4000 + ' é' * 2500) * 3 for n in (2999, 3000, 3001, 5998, 5999, 6000))]: metni_sor(m)

for adim in range(ADIM):
    for _ in range(r.choice([1, 1, 4])): diske()
    for _ in range(6):
        y = sorulan(); esit('oku', lambda: (lambda n: [n.path, n.text, n.sha])(P.read(y)), 'oku', yol=y); esit('var', lambda: P.exists(y), 'var', yol=y)
    o = r.choice(['', '', ' /', 'a', 'projects/', '/skills/', 'ş', 'yok', '\u3000b', 'b/']); esit('liste', lambda: P.list(o), 'liste', yol=o); esit('beceriler', P.skill_paths, 'beceriler')
    for y in r.sample(l := P.list() + ['yok.md'], min(2, len(l))): esit('listeden', lambda: P.read_listed(y), 'listeden', yol=y)
    metni_sor(metin())
    if len(farkli) > 5: break
for c in range(0x3100) if not farkli else ():   # ad sonuna tek tek harfler: kırpma ve hata yazısı
    if chr(c) != '/': y = f'..{chr(c)}'; esit('harf harf', lambda: P.exists(y), 'var', yol=y)
(T / 'asil').mkdir(); (T / 'asil/a.md').write_text('x'); shutil.rmtree(K); K.symlink_to(T / 'asil'); esit('klasör bağlantı oldu', lambda: P.exists('a.md'), 'var', yol='a.md'); K.unlink(); K.mkdir()
shutil.rmtree(K); esit('klasör yok', P.list, 'liste'); K.write_text('klasör değil'); esit('klasör değil', P.list, 'liste'); esit('klasör değil', P.skill_paths, 'beceriler'); esit('klasör değil', lambda: P.exists('a.md'), 'var', yol='a.md')
p.stdin.close(); p.wait(); shutil.rmtree(T)
print(f'tohum {TOHUM} · adım {adim + 1} · ' + ' · '.join(f'{k} {n}' + (f' (boş olmayan {dolu[k]})' if 'hata' not in k else '') for k, n in say.items()) + f' · kısaltılan {dolu["kısaltılan"]}, birden çok parça {dolu["birden çok parça"]} · farklı {len(farkli)}')
for ad, g, a, b in farkli[:6]: print('  ', ad, repr(g)[:400], '\n      Python', repr(a)[:400], '\n      Blood ', repr(b)[:400])
sys.exit(bool(farkli) or p.returncode != 0)
