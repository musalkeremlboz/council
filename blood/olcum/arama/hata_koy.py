"""Karşılaştırma kör mü? Blood aramasının geçici kopyasına bilerek birer hata koyar; adimlar.py her birini yakalamalı.
hata_koy.py   (BLOOD derleyiciyi, ARAMA geçici klasörü gösterir)"""
import concurrent.futures as cf, os, pathlib, shutil, subprocess, sys
B = pathlib.Path(__file__).resolve().parent; KAYNAK = B.parents[1] / 'arama'; T = pathlib.Path(os.environ['ARAMA']) / 'hatali'
HATA = [
    ('tek nota göre süzülmüyor', 'dizin.blood', '!yol.starts_with(s.icinde) || ', ''),
    ('dışarıda bırakılan klasör bırakılmıyor', 'dizin.blood', 's.disinda.len() > 0 && yol.starts_with(s.disinda)', 'false'),
    ('geri çekilmiş not gizlenmiyor', 'dizin.blood', 'j >= kac || gizli(yol)', 'j >= kac'),
    ('eşit puanda sıra ters', 'dizin.blood', 'd.sira[c[j - 1].parca.to_u64()] > d.sira[p]', 'd.sira[c[j - 1].parca.to_u64()] < d.sira[p]'),
    ('eşit puanda yazılış sırası değil yer numarası', 'dizin.blood', 'd.sira[c[j - 1].parca.to_u64()] > d.sira[p]', 'c[j - 1].parca > g'),
    ('silinen notun sözcükleri kalıyor', 'dizin.blood', 'retain { y => !olu[y.parca.to_u64()] }', 'retain { y => !olu[y.parca.to_u64()] || y.konum == 3 }'),
    ('silinen notun boyu düşülmüyor', 'dizin.blood', 'd.toplam -= akis.len() * 2', 'd.toplam -= akis.len()'),
    ('günlükler geri atılmıyor', 'dizin.blood', 'puan[p] * 0.5', 'puan[p] * 0.55'),
    ('sözlük notu sonuçta', 'dizin.blood', 'yol == ESANLAM && !s.icinde.starts_with(ESANLAM)', 'false'),
    ('sözlük değişince gruplar eski kalıyor', 'dizin.blood', 'if yol == ESANLAM { d.gruplar = esanlam_oku(yeni) }', 'if yol == ESANLAM && d.gruplar.len() == 0 { d.gruplar = esanlam_oku(yeni) }'),
    ('konusuz soru yine aranıyor', 'soru.blood', 'yalniz_konu || hepsi.any', 'hepsi.any'),
    ('é ile e karışıyor', 'soru.blood', 'else { kucuk(h[j]) }', 'else if sade(h[j]) > 1 { sade(h[j]) } else { kucuk(h[j]) }'),
    ('Σ sözcük sonunda ς olmuyor', 'soru.blood', 'h[j] == 931 && sonda_mi(h, j)', 'false'),
    ('ağırlık yanlış', 'soru.blood', '1.0 + d.boy().to_f64()', '2.0 + d.boy().to_f64()'),
    ('geçmeyen sözde sınır yok', 'soru.blood', 'bakilan.len() == EN_COK_BAKILAN || ', ''),
    ('özet bir harf kayıyor', 'soru.blood', 'yer[j].0 < a + boy', 'yer[j].0 <= a + boy'),
    ('silinen dosya dizinde kalıyor', 'klasor.blood', 'for yol in silinen { d.sil(yol) }', ''),
    ('bağlantıya giriliyor', 'klasor.blood', 'if e.kind is .Dir {', 'if e.kind is .Dir | .Symlink {'),
    ('gizli klasöre giriliyor', 'klasor.blood', 'if e.name.starts_with(".") { continue }', ''),
    ('değişen dosya okunmuyor', 'klasor.blood', 'eski == damga', 'eski.no == damga.no'),
    ('satır sonu çevrilmiyor', 'klasor.blood', 'if !m.contains("\\r") { return m }', 'if m.len() > 0 { return m }'),
    ('yabancı rakam madde sayılmıyor', 'parca.blood', 'if !rakam_mi(h.c) { break }', 'if h.c > 127 || !rakam_mi(h.c) { break }'),
    ('uzun sözcük kesilmiyor', 'dizin.blood', 'if soz.len() <= 32768 { return }', 'if soz.len() > 0 { return }'),
]
def dene(i):
    ad, dosya, eski, yeni = HATA[i]; k = T / str(i); shutil.copytree(KAYNAK, k / 'arama'); f = k / 'arama' / dosya; m = f.read_text()
    if m.count(eski) != 1: return ad, f'BAYAT: değiştirilecek yer {m.count(eski)} kez var'
    f.write_text(m.replace(eski, yeni)); (k / 'eski').symlink_to(B.parents[2])
    d = subprocess.run([os.environ.get('BLOOD', 'blood'), 'build', '--release', '-o', str(k / 'program')], cwd=k / 'arama', capture_output=True, text=True)
    if d.returncode: return ad, 'DERLENMEDİ: ' + (d.stdout + d.stderr)[-400:]
    d = subprocess.run([sys.executable, str(B / 'adimlar.py'), str(k / 'program'), '5', '1500'], env={**os.environ, 'ARAMA': str(k)}, capture_output=True, text=True)
    return ad, 'yakalandı' if d.returncode == 1 and ('· farklı' in d.stdout or 'Blood durdu' in d.stderr) else 'KAÇTI ' + d.stderr[-300:]
if __name__ == '__main__':
    shutil.rmtree(T, ignore_errors=True)
    with cf.ThreadPoolExecutor(3) as ex: R = list(ex.map(dene, range(len(HATA))))
    n = sum(s == 'yakalandı' for _, s in R); print(f'bilerek konan {len(R)} hatanın {n} tanesi yakalandı')
    for ad, s in R:
        if s != 'yakalandı': print('  ', ad, '·', s)
    shutil.rmtree(T); sys.exit(n != len(R))
