"""Karşılaştırma kör mü? Blood kodunun geçici kopyasına bilerek birer hata koyar, derler, karşılaştırmaya verir; her biri
yakalanmalı. Parçaların hata_koy.py'si kullanır. BLOOD derleyiciyi gösterir."""
import concurrent.futures as cf, os, pathlib, queue, shutil, subprocess, sys, tempfile
B = pathlib.Path(__file__).resolve().parents[1]; PARCALAR = ('arama', 'baglam', 'hatirlatma', 'ogrenme', 'program', 'saklama'); ISCI = 3
def dene(hatalar, parca, komut, cevre=lambda k: {}):
    """hatalar: (ad, dosya, eski, yeni[, grup]). komut(program, dosya[, grup]) karşılaştırmayı, cevre(klasör) ek ortam değişkenlerini verir."""
    T = pathlib.Path(tempfile.mkdtemp()); yerler = queue.Queue(); hatalar = [h for h in hatalar if len(sys.argv) < 2 or sys.argv[1] in h[0] or sys.argv[1] == h[1]]
    for i in range(ISCI):   # kopyalar yeniden kullanılır: derleyici yalnız değişeni derler
        k = T / str(i); k.mkdir(); (k / 'workspace.blood').write_text('Workspace { members: ["arama", "baglam", "hatirlatma", "ogrenme", "program", "saklama"] }\n'); yerler.put(k)
        for x in PARCALAR: shutil.copytree(B / x, k / x)
    def bir(h):
        ad, dosya, eski, yeni, *ek = h; k = yerler.get(); f = k / parca / dosya; m = f.read_text(); p = k / 'hatali'
        try:
            if m.count(eski) != 1: return ad, f'BAYAT: değiştirilecek yer {m.count(eski)} kez var'
            f.write_text(m.replace(eski, yeni)); p.unlink(missing_ok=True)
            d = subprocess.run([os.environ.get('BLOOD', 'blood'), 'build', '--release', '-o', str(p)], cwd=k / 'program', capture_output=True, text=True)
            if d.returncode: return ad, 'DERLENMEDİ: ' + (d.stdout + d.stderr)[-500:]
            d = subprocess.run([sys.executable, *komut(str(p), dosya, *ek)], env={**os.environ, 'ILK_FARKTA_DUR': '1', **cevre(k)}, capture_output=True, text=True)
            return ad, 'yakalandı' if d.returncode == 1 and ('· farklı' in d.stdout or 'Blood durdu' in d.stderr) else 'KAÇTI ' + d.stderr[-300:]
        finally: f.write_text(m); yerler.put(k)
    with cf.ThreadPoolExecutor(ISCI) as ex: R = list(ex.map(bir, hatalar))
    n = sum(s == 'yakalandı' for _, s in R); print(f'bilerek konan {len(R)} hatanın {n} tanesi yakalandı')
    for ad, s in R:
        if s != 'yakalandı': print('  ', ad, '·', s)
    shutil.rmtree(T); sys.exit(n != len(R) or not R)
