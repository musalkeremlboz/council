"""Python, Blood aramasını nasıl çağırsın? Aynı soruları üç yolla sorar: bugünkü Python, yanında açık duran program, aynı
süreçte kütüphane. Süre, bellek ve çökünce ne olduğu ölçülür.   olc.py KLASÖR   (önce hazirla.py KLASÖR, ARAMA'da kopya/ notları)"""
import concurrent.futures as cf, ctypes, json, os, pathlib, random, signal, statistics as st, subprocess, sys, threading, time
T = pathlib.Path(sys.argv[1]).resolve(); KOK = pathlib.Path(__file__).resolve().parents[3]; sys.path.insert(0, str(KOK)); K = str(T / 'kopya')
SO = T / ('kopru.dylib' if sys.platform == 'darwin' else 'kopru.so')

class Program:
    """Süre dolarsa ya da program düşerse yeniden açar, klasörü eşitler, isteği bir kez daha sorar."""
    def __init__(s): s.kilit = threading.Lock(); s.acilis = 0; s.ac()
    def ac(s):
        s.p = subprocess.Popen([str(T / 'program'), 'dinle', K], stdin=-1, stdout=-1, stderr=subprocess.DEVNULL); s.acilis += 1; s.yaz({'is': 'esitle'})
    def yaz(s, g, sure=5):
        bekci = threading.Timer(sure, s.p.kill); bekci.start()
        try: s.p.stdin.write(json.dumps(g).encode() + b'\n'); s.p.stdin.flush(); c = s.p.stdout.readline()
        finally: bekci.cancel()
        if not c: raise BrokenPipeError
        return json.loads(c)
    def sor(s, g, sure=5):
        with s.kilit:
            try: return s.yaz(g, sure)
            except OSError:
                s.p.kill(); s.p.wait(); s.ac(); return s.yaz(g, sure) if g['is'] not in ('cok', 'yigin', 'takil') else None

class Kutuphane:
    def __init__(s):
        s.l = ctypes.CDLL(str(SO)); s.kilit = threading.Lock(); u, c, z = ctypes.c_uint64, ctypes.c_char_p, ctypes.c_size_t
        s.l.kopru_ac.restype = s.l.kopru_sor.restype = s.l.kopru_al.restype = u
        s.l.kopru_ac.argtypes = [c, z]; s.l.kopru_sor.argtypes = [u, c, z]; s.l.kopru_al.argtypes = [u, c, z]; s.l.blood_last_trap_code.restype = ctypes.c_int32
        s.oda = s.l.kopru_ac(K.encode(), len(K.encode())); s.sor({'is': 'esitle'})
    def sor(s, g):
        b = json.dumps(g).encode()
        with s.kilit:
            n = s.l.kopru_sor(s.oda, b, len(b)); t = s.l.blood_last_trap_code()
            if t: return {'tuzak': t}
            if not n: return {'oda': 'kapalı'}
            y = ctypes.create_string_buffer(n); s.l.kopru_al(s.oda, y, n); return json.loads(y.raw)

class Bugun:
    def __init__(s):
        from council.index import Index
        (T / 'i.db').unlink(missing_ok=True); s.ix = Index(T / 'i.db'); s.ix.sync(pathlib.Path(K))
    def sor(s, g):
        if g['is'] == 'ara': return [[h['path']] for h in s.ix.search(g['q'], limit=8, synonyms=True)]
        if g['is'] == 'guncelle': return s.ix.update_file(g['yol'], g['metin'])
        return s.ix.sync(pathlib.Path(K), incremental=True)

def mb(pid='self'):
    try: return round(int(next(l for l in open(f'/proc/{pid}/status') if l.startswith('VmRSS')).split()[1]) / 1024, 1)
    except OSError: return round(int(subprocess.run(['ps', '-o', 'rss=', '-p', str(os.getpid() if pid == 'self' else pid)], capture_output=True, text=True).stdout) / 1024, 1)
def ms(f): t = time.perf_counter(); f(); return (time.perf_counter() - t) * 1000

def hiz(ad):
    m0 = mb(); t = time.perf_counter(); y = {'bugun': Bugun, 'program': Program, 'kutuphane': Kutuphane}[ad](); kur = time.perf_counter() - t
    r = random.Random(3); N = sorted(pathlib.Path(K).rglob('*.md')); h = [w for p in N[:150] for w in p.read_text().split()]
    qs = [' '.join(r.choice(h) for _ in range(r.randint(1, 7))) for _ in range(300)]; ara = lambda q: y.sor({'is': 'ara', 'q': q, 'kac': 8, 'esanlam': True})
    for q in qs[:20]: ara(q)
    s = sorted(ms(lambda: ara(q)) for q in qs); n = N[len(N) // 2]
    g = st.median(ms(lambda: y.sor({'is': 'guncelle', 'yol': str(n.relative_to(K)), 'metin': n.read_text()})) for _ in range(15))
    e = st.median(ms(lambda: y.sor({'is': 'esitle', 'artimli': True})) for _ in range(9))
    bos = st.median(ms(lambda: y.sor({'is': 'boy'})) for _ in range(300)) if ad != 'bugun' else 0
    with cf.ThreadPoolExecutor(4) as ex: t = time.perf_counter(); list(ex.map(ara, qs)); dort = time.perf_counter() - t
    print(json.dumps(dict(yol=ad, not_=len(N), acilis_sn=round(kur, 2), soru_orta_ms=round(st.median(s), 2), soru_95_ms=round(s[int(len(s) * .95)], 2), yalniz_kopru_ms=round(bos, 3), not_yenileme_ms=round(g, 2), esitleme_ms=round(e, 2), dort_kol_soru_sn=round(len(qs) / dort), bellek_artisi_mb=round(mb() - m0 + (mb(y.p.pid) if ad == 'program' else 0), 1)), ensure_ascii=False))

def cokme(ad, is_):
    y = {'program': Program, 'kutuphane': Kutuphane}[ad](); ara = lambda: y.sor({'is': 'ara', 'q': 'bahçe domates', 'kac': 3})
    once = ara(); t = time.perf_counter(); c = y.sor({'is': is_}); g = time.perf_counter() - t; sonra = ara()
    print(f'Python ayakta · işin cevabı {c} · {g:.2f} sn sonra arama {"aynı sonucu veriyor" if sonra == once else f"çalışmıyor: {str(sonra)[:80]}"}', flush=True)
    if ad == 'kutuphane' and sonra != once: y = Kutuphane(); print('  kütüphanede yeni oda açınca:', 'aynı sonuç' if ara() == once else 'çalışmıyor', flush=True)

if __name__ == '__main__':
    if len(sys.argv) > 2: (hiz(sys.argv[3]) if sys.argv[2] == 'hiz' else cokme(sys.argv[3], sys.argv[4])); sys.exit()
    for ad in ('bugun', 'program', 'kutuphane'): subprocess.run([sys.executable, __file__, str(T), 'hiz', ad], check=True)
    for is_ in ('cok', 'yigin', 'takil'):
        for ad in ('program', 'kutuphane'):
            p = subprocess.Popen([sys.executable, __file__, str(T), 'cokme', ad, is_], stdout=-1, stderr=-1, text=True)
            try: o, e = p.communicate(timeout=20); s = o.strip() if p.returncode == 0 else f'PYTHON DA DÜŞTÜ: {signal.Signals(-p.returncode).name if p.returncode < 0 else p.returncode} {o.strip()} {e.strip()[-200:]}'
            except subprocess.TimeoutExpired: p.kill(); p.communicate(); s = 'PYTHON TAKILDI: 20 saniyede dönmedi, elle öldürüldü'
            print(f'{is_:6} {ad:9} {s}')
