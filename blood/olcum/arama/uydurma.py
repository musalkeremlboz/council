"""Karşılaştırma için uydurma notlar: $ARAMA/kopya altına yazar. Gerçek bir hafızadan hiçbir şey içermez."""
import os, pathlib, random
K = pathlib.Path(os.environ['ARAMA']) / 'kopya'; r = random.Random(2027)
S = '''bahçe domates fide sulama çiçek toprak gübre saksı bisiklet tamir zincir lastik kitap raf kütüphane okuma sayfa yazar
şiir öykü yağmur güneş rüzgâr bulut deniz kıyı martı vapur iskele çay kahve ekmek peynir zeytin kiraz ceviz ıhlamur şeker
İstanbul İzmir Iğdır ŞEKER ÇAY küçük büyük mavi kırmızı yeşil sarı eski yeni hızlı yavaş kolay zor görev iş memur toplantı
karar plan liste tarih saat hafta ay yıl sabah akşam ders sınav ödev proje sürüm sunucu bağlantı anahtar kelime arama dizin
garden tomato water bike repair chain book shelf library reading page weather harbour ferry tea bread cherry walnut meeting
decision plan list date week server version search index note memory agent session council_search note_query don't it's
2026-12-31 14:05 v0.7.1 %15 12,5 3.000 #7 naïve café Ünal'ın notları'ndan kitaplarımızdan bahçedekiler yapılacaklar 🍅 😀'''.split()
EK = ['', '', '', 'lar', 'ler', 'da', 'den', 'ın', 'im', 'ları', 'lerimiz', 's', 'ing']
def soz(): return r.choice(S) + r.choice(EK)
def cumle(n): return ' '.join(soz() for _ in range(r.randint(2, n))).capitalize() + r.choice(['.', '.', '?', ':', ''])
def blok():
    k = r.random()
    if k < .45: return ' '.join(cumle(14) for _ in range(r.choice([1, 2, 4, 20]))) + '\n'
    if k < .75: return ''.join(f"{r.choice(['- ', '* ', f'{i}. ', '  - '])}{cumle(12)}\n" for i in range(r.choice([2, 5, 40])))
    if k < .82: return '```\n# ' + cumle(5) + '\n' + cumle(9) + '\n```\n'
    if k < .9: return '| ' + ' | '.join(soz() for _ in range(3)) + ' |\n|---|---|---|\n' + ''.join('| ' + ' | '.join(soz() for _ in range(3)) + ' |\n' for _ in range(4))
    return '> ' + cumle(20) + '\n\n**' + soz() + ':** ' + cumle(8) + '\n'
for i in range(160):
    p = K / r.choice(['', 'log', 'knowledge', 'projects/a', 'projects/b/skills', 'sessions']) / f'{soz()}-{i}.md'.replace('/', '-')
    t = ''.join((('#' * r.choice([1, 2, 2, 3, 3, 4, 5]) + ' ' + cumle(6) + '\n' + r.choice(['', '\n'])) if r.random() < .6 else '') + blok() + r.choice(['', '\n']) for _ in range(r.randint(1, 25)))
    p.parent.mkdir(parents=True, exist_ok=True); p.write_text(t, encoding='utf-8')
print('uydurma not', i + 1)
