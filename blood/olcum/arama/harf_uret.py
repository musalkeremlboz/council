"""SQLite'ın kendi sözcük ayırıcısına ve Python'un kendisine her harfi sorar, sonucu Blood tablosu olarak yazar.
Python 3.12 ile çalıştırılır: sonraki sürümler yeni harfler tanır, tablo değişir."""
import sqlite3, os, sys
c = sqlite3.connect(':memory:')
c.execute("create virtual table t using fts5(a, tokenize='unicode61 remove_diacritics 2')")
c.execute("create virtual table v using fts5vocab(t,'instance')")
TR = {ord(a): ord(b) for a, b in zip("ıİçÇğĞöÖşŞüÜâÂîÎûÛ", "iIcCgGoOsSuUaAiIuU")}
H = 0x110000
cps = [i for i in range(1, H) if not 0xD800 <= i < 0xE000]
c.executemany("insert into t(rowid,a) values(?,?)", ((i, 'a' + chr(TR.get(i, i)).lower() + 'b') for i in cps))
k = [0] * H
doc = {}
for term, d, col, off in c.execute("select term,doc,col,offset from v"):
    doc.setdefault(d, []).append(term)
for i in cps:
    t = doc[i]
    if len(t) == 1:
        k[i] = 1 if t[0] == 'ab' else ord(t[0][1]) if len(t[0]) == 3 else 1
def dizi(ad, xs, tip, not_):
    sat = [", ".join(map(str, xs[j:j + 24])) for j in range(0, len(xs), 24)]
    return f"/// {not_}\npriv const {ad}: [{tip}; {len(xs)}] = [\n    " + ",\n    ".join(sat) + "\n]\n"
ar, bas = [], None
yabanci = 0
for i in range(0x600, H + 1):
    h = i < H and k[i] > 1 and not 0x1E00 <= i < 0x2000
    if h and k[i] != (k[x] if (x := ord(chr(i).lower())) != i else i): yabanci += 1
    if h and bas is None: bas = i
    if not h and bas is not None: ar += [bas, i]; bas = None
s = "/// Bu dosyayı harf_uret.py yazdı, elle değiştirme.\nnamespace arama\n\n"
s += dizi("KATLA", k[:0x600], "u16", "0 ayraç, 1 düşen işaret, gerisi sade harf: Ş ve ş burada s olur") + "\n"
s += dizi("KATLA_EK", k[0x1E00:0x2000], "u16", "Ek Latin ve Yunan harfleri, aynı düzende") + "\n"
s += dizi("ARALIK", ar, "u32", "Kalan alfabelerin harf aralıkları: baş, son, baş, son") + "\n"
s += "pub fn sade(c: u32) -> u32 {\n    if c < 1536 { return KATLA[c.to_u64()].to_u32() }\n    if c >= 7680 && c < 8192 { return KATLA_EK[(c - 7680).to_u64()].to_u32() }\n"
s += f"    let a: u64 = 0\n    let b: u64 = {len(ar)//2}\n    while a < b {{\n        let o = (a + b) / 2\n        if c < ARALIK[o * 2] {{ b = o }} else if c >= ARALIK[o * 2 + 1] {{ a = o + 1 }} else {{\n            let x = kucuk(c)\n            return if x == c {{ c }} else {{ sade(x) }}\n        }}\n    }}\n    0\n}}\n"
# Python'un gözüyle: \w sözcük harfleri, küçük harf, Σ'nın sözcük sonunda ς olması için harf türü
import re
PY = [chr(i) for i in range(128, 0x110000) if not 0xD800 <= i < 0xE000]
def araliklar(f):
    c = []
    for x in map(ord, filter(f, PY)):
        if c and c[-1] == x: c[-1] = x + 1
        else: c += [x, x + 1]
    return c
def tur(x): return 1 if (x + 'Σ').lower()[-1] == 'ς' else 2 if ('A' + x + 'Σ').lower()[-1] == 'ς' else 0
W = re.compile(r'\w')
kucuk = [(ord(x), ord(x.translate(TR).lower())) for x in PY if x.translate(TR).lower() != x]
s += "\n" + dizi("SOZCUK", araliklar(W.match), "u32", "Python'un sözcük saydığı harfler (ASCII dışı): baş, son, baş, son")
s += "\n" + dizi("RAKAM", araliklar(re.compile(r"\d").match), "u32", "Python'un rakam saydıkları (ASCII dışı), aynı düzende")
s += "\n" + dizi("BUYUK", [a for a, _ in kucuk], "u32", "council/index.py içindeki fold'un değiştirdiği harfler (ASCII dışı)")
s += "\n" + dizi("KUCUK", [b for _, b in kucuk], "u32", "Aynı sırada, dönüştükleri")
s += "\n" + dizi("HARFLI", araliklar(lambda x: tur(x) == 1), "u32", "Büyüğü küçüğü olan harfler: Σ bunlardan sonra sözcük sonundaysa ς olur")
s += "\n" + dizi("ATLANIR", araliklar(lambda x: tur(x) == 2), "u32", "Σ'nın komşusuna bakılırken üstünden atlananlar")
s += "\n" + dizi("YAZILMAZ", araliklar(lambda x: not x.isprintable()), "u32", "Python'un repr'de kaçış dizisine çevirdikleri (ASCII dışı), aynı düzende")
s += """
/// Sıralı dizide c'den büyük olmayan kaç sayı var
priv fn kacinci(t: [u32], c: u32) -> u64 {
    let a: u64 = 0
    let b = t.len()
    while a < b {
        let o = (a + b) / 2
        if t[o] <= c { a = o + 1 } else { b = o }
    }
    a
}

pub fn sozcuk_harfi(c: u32) -> bool {
    if c < 128 { return (c >= 97 && c <= 122) || (c >= 65 && c <= 90) || (c >= 48 && c <= 57) || c == 95 }
    kacinci(SOZCUK, c) % 2 == 1
}

pub fn rakam_mi(c: u32) -> bool { if c < 128 { c >= 48 && c <= 57 } else { kacinci(RAKAM, c) % 2 == 1 } }

pub fn kucuk(c: u32) -> u32 {
    if c < 128 { return if c >= 65 && c <= 90 { c + 32 } else { c } }
    let i = kacinci(BUYUK, c)
    if i > 0 && BUYUK[i - 1] == c { KUCUK[i - 1] } else { c }
}

/// Python'un repr'de olduğu gibi yazdığı harf mi
pub fn yazilir_mi(c: u32) -> bool { if c < 128 { c >= 32 && c < 127 } else { kacinci(YAZILMAZ, c) % 2 == 0 } }

/// 1 büyüğü küçüğü olan harf, 2 Σ için üstünden atlanan, 0 ikisi de değil
pub fn harf_turu(c: u32) -> u32 {
    if c < 128 {
        if (c >= 97 && c <= 122) || (c >= 65 && c <= 90) { return 1 }
        return if ASCII_ATLANIR { 2 } else { 0 }
    }
    if kacinci(HARFLI, c) % 2 == 1 { 1 } else if kacinci(ATLANIR, c) % 2 == 1 { 2 } else { 0 }
}
""".replace("ASCII_ATLANIR", " || ".join(f"c == {i}" for i in range(128) if tur(chr(i)) == 2))
open(sys.argv[1], 'w').write(s)
if yabanci: sys.exit(f'{yabanci} harf bu tabloyla yanlış sadeleşir')
print(len(ar)//2, 'aralık')
