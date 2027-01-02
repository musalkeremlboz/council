"""Karşılaştırma kör mü? Blood kodunun geçici kopyasına bilerek birer hata koyar; karsilastir.py her birini yakalamalı.
hata_koy.py   [AD]   (BLOOD derleyiciyi gösterir; AD yalnız adında bu geçenleri dener)"""
import pathlib, sys
B = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(B.parent)); import hatali
D, N = 'depo.blood', 'bolum.blood'
HATA = [
    ('gizli yol geçiyor', D, 'adlar.any({ a => a.starts_with(".") })', 'adlar.any({ a => a == ".." })'),
    ('klasör dışına çıkılıyor', D, 'if !tam.starts_with("$kok/")', 'if false'),
    ('komşu klasör içeride sanılıyor', D, 'starts_with("$kok/") { fail', 'starts_with(kok) { fail'),
    ('bağlantı aslı gibi açılıyor', D, 'tam != "$kok/$duz" || ', ''),
    ('iki noktalı ad geçiyor', D, '!ad.contains(":") && ', ''),
    ('sondaki boşluk geçiyor', D, ' && !ad.ends_with(" ")', ''),
    ('bağlantıdaki .. yanlış', D, 'if n > 0 { n - 1 } else { 0 }', 'n'),
    ('dönen bağlantı görülmüyor', D, 'fail Hata.Dongu', 'return yeni'),
    ('ters bölü çevrilmiyor', D, 'std.text.replace(kirpik(yol), "\\\\", "/")', 'kirpik(yol)'),
    ('bozuk yazı gizleniyor', D, 'std.Malformed { .. } => fail Hata.BozukYazi', 'std.Malformed { .. } => ""'),
    ('satır sonu çevrilmiyor', D, 'if !m.contains("\\r")', 'if m.len() > 0'),
    ('özet kodu kısa', D, 'h[0..8]', 'h[0..7]'),
    ('liste sırasız', D, 'c.push(y.clone()) } }\n    c.sort()', 'c.push(y.clone()) } }'),
    ('bağlantı olan beceri listede', D, 'e.kind is .File && e', '!(e.kind is .Dir) && e'),
    ('açılamayan beceri listede', D, ' || !duz_ad(e.name)', ''),
    ('görünmeyen harf kaçışsız', D, 'arama.yazilir_mi(h.c)', '(h.c >= 32 && h.c != 127)'),
    ('tırnak seçimi yanlış', D, ' && !s.contains("\\"")', ''),
    ('NEL satır sonu sayılmıyor', N, 'b[i + 1] == 133u8', 'b[i + 1] == 1u8'),
    ('\\r\\n ikiye bölünüyor', N, 'if i + 1 < b.len() && b[i + 1] == 10u8 { 2 }', 'if false { 2 }'),
    ('kod bloğundaki başlık sayılıyor', N, 'if citte { continue }', ''),
    ('üst başlık düşmüyor', N, 'yigin.truncate(d - 1)', 'yigin.truncate(d)'),
    ('harf yerine bayt', N, 'boy: arama.harf_say(b, s.yer.a, s.yer.z) }', 'boy: s.yer.z - s.yer.a }'),
    ('yabancı rakam tarih değil', N, '!arama.rakam_mi(h.c)', 'h.c > 127 || !arama.rakam_mi(h.c)'),
    ('tarihte saat yok', N, '{ z = k }', '{ let _ = k }'),
    ('kısa liste hep baştan', N, 'let sonda = yenisi_sonda(m)', 'let sonda = false'),
    ('düşen başlığın boyu eklenmiyor', N, 'k[son].boy += s.boy', 'k[son].boy += 0'),
    ('beşten az başlık kalıyor', N, 'k.len() < 5', 'k.len() < 1'),
    ('sınır bir kayık', N, 'if b > yer { break }', 'if b >= yer { break }'),
    ('yarım yukarı yuvarlanıyor', N, 'artan == PARCA && n % 2 == 1', 'artan == PARCA'),
    ('uzun satır boşluktan kesilmiyor', N, 'if b[i] == 32u8 { return i + 1 }', ''),
    ('taş sınırı bir kayık', N, 'boy + n > en_cok', 'boy + n >= en_cok'),
    ('paragraf bölünmüyor', N, '(bos || arama', '(arama'),
    ('kod bloğu bölünüyor', N, '!citte && (bos', '(bos'),
    ('# işaretleri aranıyor', N, 'b[i] == 35u8 { i += 1 }', 'b[i] == 1u8 { i += 1 }'),
    ('yolun sonu aranmıyor', N, 'in 0u64..3 {\n        for', 'in 0u64..2 {\n        for'),
    ('alt başlıklar taşıyor', N, 'bs[j].duzey <= bs[i].duzey', 'bs[j].duzey < bs[i].duzey'),
]
hatali.dene(HATA, 'saklama', lambda p: [str(B / 'karsilastir.py'), p, '7', '400'])
