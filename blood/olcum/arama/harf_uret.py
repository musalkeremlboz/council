"""SQLite'ın kendi sözcük ayırıcısına her harfi sorar, sonucu Blood tablosu olarak yazar."""
import sqlite3, os, sys
c = sqlite3.connect(':memory:')
c.execute("create virtual table t using fts5(a, tokenize='unicode61 remove_diacritics 2')")
c.execute("create virtual table v using fts5vocab(t,'instance')")
TR = {ord(a): ord(b) for a, b in zip("ıİçÇğĞöÖşŞüÜâÂîÎûÛ", "iIcCgGoOsSuUaAiIuU")}
H = 0x32000
cps = [i for i in range(1, H) if not 0xD800 <= i < 0xE000]
c.executemany("insert into t(rowid,a) values(?,?)", ((i, 'a' + chr(TR.get(i, i)) + 'b') for i in cps))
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
    h = i < H and k[i] > 1 and not 0x1E00 <= i < 0x1F00
    if h and k[i] != i: yabanci += 1
    if h and bas is None: bas = i
    if not h and bas is not None: ar += [bas, i]; bas = None
s = "/// Bu dosyayı harf_uret.py yazdı, elle değiştirme.\nnamespace arama\n\n"
s += dizi("KATLA", k[:0x600], "u16", "0 ayraç, 1 düşen işaret, gerisi sade harf: Ş ve ş burada s olur") + "\n"
s += dizi("KATLA_EK", k[0x1E00:0x1F00], "u16", "Ek Latin harfleri, aynı düzende") + "\n"
s += dizi("ARALIK", ar, "u32", "Kalan alfabelerin harf aralıkları: baş, son, baş, son") + "\n"
s += "pub fn sade(c: u32) -> u32 {\n    if c < 1536 { return KATLA[c.to_u64()].to_u32() }\n    if c >= 7680 && c < 7936 { return KATLA_EK[(c - 7680).to_u64()].to_u32() }\n"
s += f"    let a: u64 = 0\n    let b: u64 = {len(ar)//2}\n    while a < b {{\n        let o = (a + b) / 2\n        if c < ARALIK[o * 2] {{ b = o }} else if c >= ARALIK[o * 2 + 1] {{ a = o + 1 }} else {{ return c }}\n    }}\n    0\n}}\n"
open(sys.argv[1], 'w').write(s)
print(len(ar)//2, 'aralık;', yabanci, 'büyük harf katlanmadan kalır')
