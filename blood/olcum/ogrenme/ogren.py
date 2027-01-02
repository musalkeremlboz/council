"""Beceri ve kural yazmayı, geri almayı, geri bildirimi ve raf düzenini iki eş klasörde Python ile Blood'a yaptırır.
Notlar uydurmadır, klasörler geçicidir.   ogren.py PROGRAM [TOHUM [ADIM [PARCA]]]   (PARCA: sondaki listede; boşsa hepsi)"""
import ikiz, types; from ikiz import *
from council.learn import Learning; from council.librarian import Librarian
NO = [0]; uuid4 = lambda: types.SimpleNamespace(hex=f'{NO[0]:08x}' + 'f' * 24)
L.uuid = LB.uuid = types.SimpleNamespace(uuid4=uuid4); O = Learning(P); K = Librarian(O)
HATA = []   # görevi Python sunucusu bulur; burada uydurulur
class Atolye:
    def __init__(self, store): pass
    def learning_task(self, *a):
        if HATA[0][1]: raise StoreError(HATA[0][1])
        return HATA[0][0]
import council.workshop as W; W.Workshop = Atolye
def yap(ad, f, is_, /, **g):
    NO[0] += 1; ikiz.ek |= {'kimlik': f'{NO[0]:08x}', 'an': ZAMAN[0].astimezone().isoformat(timespec='seconds')}
    return esit(ad, f, is_, True, **g)
def durum_koy(h):
    for d in (A, B): (d / L.STATE_FILE).write_bytes(h if isinstance(h, bytes) else h.encode())
def durumu(): 
    try: return json.loads((A / L.STATE_FILE).read_text())
    except (OSError, ValueError, RecursionError): return {}

AD = ['Bütçe raporu', 'bütçe raporu', 'Bahçe  sulama', 'Fotoğraf arşivi', 'Slayt sunumu', 'Tarayıcı girişi', 'Yedek alma', 'Kargo takibi', 'Şube hesabı', 'Takvim bildirimi']
TERS_AD = ['', '  ', '漢字', 'con', 'COM1', 'com0', 'lpt9', 'retired', 'a' * 80, 'a' * 81, 'x' * 59 + ' yz', 'x' * 60 + ' y', "tır'nak", 'a\nb', '../x', 'sk-' + 'a' * 25, 'é ç', '-', 'nul']
NZ = ['ay sonunda gider tablosu hazırlanırken', 'Ay sonunda  gider tablosu hazırlanırken.', 'ay sonunda gider tablosu hazırlanırken şubeler için', 'bahçe saksıları yazın sulanırken', 'fotoğraf klasörü taşınırken yedek alınırken', 'yeni sunum için slayt şablonu seçilirken', 'kısa', 'kargo gecikince müşteri arandığında']
AZ = ['1. Tabloyu aç\n2. Giderleri şubeye göre topla\n3. Grafiği güncelle', '- Tabloyu aç\n- Giderleri şubeye göre topla\n- Grafiği güncelle!', 'Tabloyu aç, giderleri şubeye göre topla, grafiği güncelle ve gönder', '* saksıları sabah erken sula\n* toprağı yokla', '1) yedeği başka diske al\n2) klasörü taşı\n3) sayıları karşılaştır', 'şablonu aç; renkleri değiştir; kaydet', '  •  tek adım', 'x', 'adım `komut` ## ara\n### alt başlık\n- **Status:** established']
TERS_AZ = ['', ' \n', '# baş\nx', 'x\n## iki', 'x\x0b## iki', 'x\n### üç', 'a' * 4000, 'parola: abc123', '٣. rakam', ' # boşluklu']
KY = ['kullanıcı düzeltti', 'Kullanıcı düzeltti.', 'ay sonu raporunda grafik eskiydi', 'taşımada iki dosya kayboldu', '漢字 👍']
PR = ['', '', '', ' ', 'bahce', 'Bahçe İşi', 'x', '漢', 'retired']
OT = ['', 'oturum-aaaaaaaaaaaa-1', 'oturum-bbbbbbbbbbbb-2', 'oturum-cccccccccccc-3', ' oturum-d ', 'é' * 20]
GR = ['', '', 'gorev-1', 'gorev-2', 'gorev-3']
SN = ['gelecek ay aynı rapor yeniden istenecek', 'her ay sonunda şubeler tabloyu bekliyor', 'kaybolan dosyaları yeniden aramayı önler', 'yanlış grafiğin müdüre gitmesini önler', 'rapor tablo useful critical', 'useful important', 'çok kritik risk yüksek', 'bir iki', '', ' ', 'a' * 301, 'token: abc123', 'x_y_z risk', 'bahçe saksıları yazın sulanırken']
def yaz_(ad='Bütçe raporu', nz=NZ[0], az=AZ[0], ky=KY[0], tz='', pr='', kod='', ot='', tur='', yd=False, dy=None, kn='', yn='', gk='', sn='', fy='', gr='', gh='', job=''):
    HATA[:] = [(gr, gh)]
    f = O.write_skill if dy is None else O.propose_skill
    return yap('beceri yazma' + ('' if dy is None else ' ' + (dy if dy in ('repeat', 'requested', 'costly') else '?')), lambda: f(ad, nz, az, ky, tz, pr, kod, ot, tur, yd, **({} if dy is None else dict(basis=dy)), evidence=kn, job=job, reuse=yn, necessity=gk, next_use=sn, benefit=fy),
        'beceri_yaz', ad=ad, ne_zaman=nz, adimlar=az, kaynak=ky, tuzaklar=tz, proje=pr, kod=kod, oturum=ot, tur=tur, yeni_ders=yd, dayanak=dy, kanit=kn, yeniden=yn, gerek=gk, sonraki=sn, fayda=fy, gorev=gr, gorev_hatasi=gh, isli=bool(job))
IYI = dict(yn='likely', gk='useful', sn=SN[0], fy=SN[3])
def iki_kez(**k): yaz_(**{**IYI, 'dy': 'repeat', 'ot': OT[1], 'gr': GR[2], **k}); return yaz_(**{**IYI, 'dy': 'repeat', 'ot': OT[2], 'gr': GR[3], **k})
def kural(m, pr='', ot=''): return yap('kural', lambda: O.add_rule(m, pr, ot), 'kural_ekle', metin=m, proje=pr, oturum=ot)
def al(ot=''): return yap('geri alma', lambda: O.unlearn(ot), 'geri_al', oturum=ot)
def bildir(ad, s, ot='', pr='', gr='', gh='', job=''):
    HATA[:] = [(gr, gh)]; return yap('geri bildirim ' + (s if s in L.OUTCOMES else '?'), lambda: O.feedback(ad, s, ot, pr, job), 'geri_bildir', ad=ad, tur=s, oturum=ot, proje=pr, gorev=gr, gorev_hatasi=gh, isli=bool(job))
def goster(ys, ot=''): yap('gösterildi', lambda: O.note_pointed(ys, ot), 'gosterildi', yollar=ys, oturum=ot)
def ac_(y): yap('açıldı', lambda: O.note_opened(y), 'acildi', yol=y)
def kaldir(ys, w, ot=''): return yap('depoya kaldırma', lambda: K.retire(ys, w, ot), 'depoya_kaldir', yollar=ys, neden=w, oturum=ot)
def birles(ys, h, w='', ot=''): return yap('birleştirme', lambda: K.merge(ys, h, w, ot), 'beceri_birlestir', yollar=ys, hedef=h, neden=w, oturum=ot)
def getir(ys): return yap('depodan getirme', lambda: K.restore(ys), 'depodan_getir', yollar=ys)
def kritik(ys, a): return yap('kritik işareti', lambda: K.mark(ys, a), 'kritik_yap', yollar=ys, acik=a)
def gunluk(): yap('günlük düzen', K.notice, 'raf_gunluk')
def bak():
    an = ZAMAN[0].astimezone().isoformat(timespec='seconds')
    esit('raf raporu', K.report, 'raf_raporu', an=an); gun = r.choice([7, 7, 1, 0.5, 60]); esit('özet', lambda: O.summary(gun), 'ozeti', an=an, gun=float(gun)); esit('yeniden kullanım', O.reuse, 'yeniden_kullanim', an=an)
    for y in r.sample(yollar() + TERS_Y, 3):
        esit('nereye gitti', lambda: K.gone(y), 'gittigi', yol=y)
        if L.is_skill(y): n = r.choice([0, 1, 39]); esit('raf dolu mu', lambda: K.full(y, n), 'raf_dolu', yol=y, kac=n)
TERS_Y = ['', ' ', '/', 'yok.md', 'skills/yok.md', '../x.md', 'skills\\kisa.md', '/skills/butce-raporu.md', ' skills/butce-raporu.md ', 'skills/./butce-raporu.md', 'projects/x/skills/retired/a.md', 'core.md', 'a\0.md']
def yollar(): return sorted(str(f.relative_to(KA)) for f in KA.glob('**/skills/**/*.md')) or ['skills/yok.md']
def canli(): return [y for y in yollar() if 'retired' not in y] or ['skills/yok.md']
def koy(y, m, ham=b''):
    for k in (KA, KB): f = k / y; f.parent.mkdir(parents=True, exist_ok=True); f.write_bytes(m.encode() + ham)
def not_(ad, nz='her zaman', az='adım', ust='', durum='candidate', son='kullanıcı'): return f'# {ad}\n\n- **When:** {nz}\n- **Status:** {durum}\n{ust}\n## Steps\n{az}\n\n## Learned from\n{son}\n'

def bicim():   # ters ad, adım, zaman, boy
    for a in TERS_AD: yaz_(ad=a); yaz_(pr=a, ad='Proje becerisi')
    for a in TERS_AZ:
        for alan in ('az', 'tz', 'ky'): yaz_(ad='Ters adım', **{alan: a})
    for n in ('', ' ', 'a\nb', '\na\n', 'a\rb', 'a' * 200, 'a' * 201, 'token = abc123'): yaz_(ad='Ters zaman', nz=n)
    for t in ('recipe', 'lesson', 'ders'): yaz_(ad='Türlü ' + t, nz='tür ' + t, tur=t, ot=OT[1])
    for n in (3000, 3001, 3999, 4000, 4001): yaz_(ad=f'Boy {n}', nz=f'boy {n}', az='a' * (n - 20), tz='b' * 10, ky='é' * 10)
    bak()

def deger():   # yazmaya değer mi
    for d in ('repeat', 'requested', 'costly', 'x', ''):
        for kn in ('', ' ', 'kullanıcı istedi bunu açıkça', 'a' * 400, 'a' * 401, 'parola: abc123', 'yanlış rapor müdüre gitti'):
            yaz_(ad='Dayanak', nz='dayanak denenirken', az='dayanak adımı', dy=d, kn=kn, **IYI)
    for yn in ('', 'unlikely', 'possible', 'likely', 'x'):
        for gk in ('', 'low', 'useful', 'critical', 'x'):
            for d in ('repeat', 'requested', 'costly'): yaz_(ad=f'Değer {yn} {gk} {d}', nz=f'değer {yn} {gk} {d}', az=f'adım {yn}{gk}{d}', dy=d, kn='yanlış rapor müdüre gitti', yn=yn, gk=gk, sn=SN[0], fy=SN[3], ot=r.choice(OT))
    for a in SN:
        for b in SN[:5] + SN[-1:]: yaz_(ad='Söz', nz=NZ[3], az='toprağı yokla', dy='costly', kn=r.choice(SN[:4]), yn='likely', gk='critical', sn=a, fy=b); al()

def gorulus():   # ikinci görülüş, düzeltme, dönen beceri, kurallar
    # ikinci görülüş: oturum ve görev başka olmalı
    for i, (o1, g1, o2, g2) in enumerate([(1, 2, 2, 3), (1, 2, 1, 3), (1, 2, 2, 2), (1, 0, 2, 3), (1, 2, 2, 0), (1, 0, 2, 0), (0, 2, 2, 3), (1, 2, 0, 3)]):
        for o, g in ((o1, g1), (o2, g2), (3, 4)): yaz_(ad=f'Görülüş {i}', ky='.Kullanıcı düzeltti?' if i % 2 else KY[0], nz=f'görülüş {i} sırasında', az=f'görülüş adımı {i}' + (' é漢👍\x7f' if i % 2 else ''), dy='repeat', ot=OT[o], gr=GR[g], **IYI)
    yaz_(ad='Görev hatası', nz='g', az='h', dy='repeat', ot=OT[1], gh='resume your job', **IYI); yaz_(ad='Görev hatası', nz='g', az='h', dy='repeat', gh='resume your job', **IYI); yaz_(ad='Görev hatası', nz='g', az='h', dy='repeat', gh='use your own', job='j', **IYI)
    # düzeltme, derse çevirme, geri alma
    k = yaz_(ad='Düzelt', nz='düzeltme denenirken')['sha']; yaz_(ad='Düzelt', nz='düzeltme denenirken'); yaz_(ad='Düzelt', nz='x', kod='yanlis'); k = yaz_(ad='Düzelt', nz='düzeltme denenirken', az='yeni adım', kod=k, ot=OT[1], dy='repeat')['sha']
    yaz_(ad='Olmayan', kod=k); yaz_(ad='Düzelt', nz='düzeltme denenirken', az='ders adımı', kod=k, tur='lesson'); al(OT[1]); al(); al(); al(OT[5])
    for i in range(3): yaz_(ad=f'Ders {i}', nz='büyük dosyaları okurken önce boyuna bak', az=f'boyuna bak {i}', tur='lesson', yd=i == 2); yaz_(ad=f'Ders {i}', nz='büyük dosyaları okurken önce boyuna bakınca', tur='lesson', dy='requested', kn='kullanıcı istedi', yd=i == 2)
    k = yaz_(ad='Tarif ders', nz='büyük dosyaları okurken önce boyuna')['sha']
    for yd in (False, True): yaz_(ad='Tarif ders', nz='büyük dosyaları okurken önce boyuna', tur='lesson', kod=k, yd=yd)
    # geri dönen beceri
    yaz_(ad='Dönen', nz='dönerken', tur='lesson', yd=True); kaldir(['skills/donen.md'], 'gereksiz'); esit('nereye gitti', lambda: K.gone('skills/donen.md'), 'gittigi', yol='skills/donen.md')
    for d in ('repeat', 'requested'): yaz_(ad='Dönen', nz='dönerken', dy=d, kn='kullanıcı istedi', **IYI)
    al(); al(); getir(['skills/donen.md']); getir(['skills/donen.md']); kaldir(['skills/donen.md'], 'yine'); al(); al()
    # değişen not geri alınmaz; geri alınan becerinin sayaçları da gider
    yaz_(ad='Elle', nz='elle', az='bir'); koy('skills/elle.md', not_('Elle', 'elle', 'iki')); al(); koy('skills/elle.md', not_('Elle', 'elle', 'bir'))
    yaz_(ad='Sayılı', nz='sayılı', az='say'); bildir('Sayılı', 'helped', 'o1'); al()
    # benzerlik: liste işareti, pay, başka raf, iki ortak söz
    R_ = dict(dy='requested', kn='istendi')
    yaz_(ad='Liste', nz='listelenirken', az='- toprak'); yaz_(ad='Liste 2', nz='listelenirken', az='* toprak', **R_)
    yaz_(ad='Meyve', nz='meyve ayıklarken', az='elma armut kiraz muz'); yaz_(ad='Meyve 2', nz='meyve ayıklarken', az='elma armut kiraz incir', **R_); yaz_(ad='Meyve 3', nz='meyve ayıklarken', az='elma armut kiraz muz incir', **R_)
    yaz_(ad='Meyve 4', nz='meyve ayıklarken', az='elma armut kiraz muz', pr='bahce', **R_)
    yaz_(ad='Çilek', nz='portakal limon', tur='lesson'); yaz_(ad='Kavun', nz='portakal limon', tur='lesson'); yaz_(ad='Karpuz', nz='çilek portakal limon', tur='lesson')
    yaz_(ad='Giden', nz='giderken', az='git'); birles(['skills/giden.md'], 'skills/meyve.md'); yaz_(ad='Giden', nz='giderken', az='git', **R_)
    yaz_(ad='Geri ders', nz='bambaşka zeytin üzüm', tur='lesson', yd=True); kaldir(['skills/geri-ders.md'], 'x'); yaz_(ad='Geri ders', nz='bambaşka zeytin üzüm')
    # kurallar
    for m in ('', ' ', 'a\nb', 'x' * 300, 'x' * 301, 'parola: abc123', 'raporu göndermeden önce tabloyu kontrol et', 'raporu göndermeden önce tabloyu iki kez kontrol et', 'bambaşka', 'iki: nokta: var', 'tabloyu kontrol et raporu'):
        kural(m); kural(m, r.choice(PR), r.choice(OT))
    koy('rules.md', '# Kurallar\n\n- 2026-01-01: a: b\n- ٢٠٢٦-٠١-٠١: başka rakam\nson satır'); kural('dosyanın ortasına'); koy('rules.md', 'satır sonu yok'); kural('sona'); koy('rules.md', '- 2026-01-01: dikey\x0b- 2026-01-02: raporu göndermeden önce tabloyu kontrol et\n'); kural('raporu göndermeden önce tabloyu kontrol et'); al(); koy('rules.md', '', b'\xff'); kural('bozuk'); al(); koy('rules.md', '# K\n')
    k = kural('iki kez olan'); koy('rules.md', (KA / 'rules.md').read_text() * 2); al(); kural('geri gidecek', ot=OT[1]); al(OT[1])

def yerlesme():
    for i in range(3): yaz_(ad=f'Ders {i}', nz=f'ders konusu {i}', az=f'boyuna bak {i}', tur='lesson', yd=True)
    for ot in ('o1', 'o1', 'o2', '', '', 'o' * 20, 'o' * 17): goster(['skills/ders-0.md', 'skills/ders-1.md'], ot)
    ac_('skills/ders-0.md'); goster(['skills/ders-0.md', 'skills/ders-1.md'], 'o1')
    # geri bildirim: yerleşme, emeklilik, yazanın kendi oturumu
    for s_, kac in (('helped', 4), ('not_helped', 6), ('wrong', 3), ('applied', 2), ('x', 1)):
        for kr in (False, True):
            ad = f'Bildirim {s_} {kr}'; yaz_(ad=ad, nz=ad, az=ad, ot='o0', gr=GR[2]); y = f'skills/bildirim-{s_.replace("_", "-")}-{str(kr).lower()}.md'
            if kr: kritik([y], True)
            for i in range(kac): bildir(r.choice([ad, y, y.replace('/', '\\'), f' {y} ']), s_, f'o{i}', gr=f'g{i}' if i % 2 else ''); bildir(ad, s_, f'o{i}'); ZAMAN[0] += dt.timedelta(minutes=7)
    bildir('Ders 0', 'helped', ' ', gr='gorev-9'); bildir('Ders 0', 'helped', gr='gorev-8'); bildir('Ders 0', 'helped', job='j', gr='gorev-7'); yaz_(ad='Boş oturum', nz='boş oturum', az='boş', dy='requested', kn='istendi', ot=' ', gr='gorev-9', **IYI)
    bildir('yok', 'helped'); bildir("ol'maz", 'helped'); bildir('', 'helped'); bildir('Ders 0', 'helped', 'o9', gh='hata'); bildir('Ders 0', 'helped', 'o8', gh='hata', job='j'); bildir('Ders 0', 'not_helped'); bildir('Ders 0', 'not_helped')
    bak()

def tersler():   # raf düzenine ters not ve ters yol
    for i in range(3): yaz_(ad=f'Ders {i}', nz=f'ders konusu {i}', az=f'boyuna bak {i}', tur='lesson', yd=True)
    for i, m in enumerate([not_('Çift', ust='- **Status:** candidate\n'), not_('İki nokta', durum='candidate  '), not_('Kritikli', ust='- **Critical:** no\n- **Critical:** yes\n'), not_('CRLF').replace('\n', '\r\n'), not_('Alıntı', az='- **Status:** retired'), not_('Yasak', az='parola: abc123')]):
        y = f'skills/ters-{i}.md'; koy(y, m); kritik([y], True); kritik([y], False); birles([y], 'skills/ders-0.md'); koy(y, m); kaldir([y], 'x'); getir([y]); getir([y.replace('skills/', 'skills/retired/')])
    for g in TERS_Y: kaldir([g], 'x'); getir([g]); kritik([g], True); birles([g], 'skills/ders-0.md'); birles(['skills/ders-1.md'], g); ac_(g); goster([g, 'skills/ders-0.md'], 'o1')
    for w in ('', ' ', 'x' * 300, 'x' * 301, 'parola: abc123'): kaldir(['skills/ders-1.md'], w); getir(['skills/ders-1.md']); birles(['skills/ders-1.md'], 'skills/ders-0.md', w); getir(['skills/ders-1.md'])
    for ys in ([], ['skills/ders-1.md'] * 2, ['skills/ders-0.md']): birles(ys, 'skills/ders-0.md'); kaldir(ys, 'x'); getir(ys); kritik(ys, True)
    kaldir(['skills/ders-0.md'], 'kritik'); kritik(['skills/ders-0.md'], False); al()
    yaz_(ad='Raftan', nz='r', az='r1', pr='bahce'); yaz_(ad='Raftan', nz='r', az='r2', pr='x'); birles(['projects/bahce/skills/raftan.md'], 'projects/x/skills/raftan.md'); birles(['projects/x/skills/raftan.md', 'skills/ders-1.md'], 'skills/ders-0.md', 'aynı iş', OT[1]); yaz_(ad='Raftan', nz='r', az='r2', pr='x', dy='requested', kn='istendi'); al(OT[1])

def bozuklar():   # elle bozulmuş learning.json
    yaz_(ad='Sayaç', nz='sayarken', az='say'); y = 'skills/sayac.md'; temel = (A / L.STATE_FILE).read_text(); d = json.loads(temel)
    deger = [None, 3, True, 'yazı', [], {}, [None], [3, 'x', []], {'a': 1}]
    hal = ['', '[', '[]', 'null', '{}', '{"a": NaN}', b'\xff', '{"a": "\\ud83d"}', '[' * 100000, '{"ledger": [], "ledger": [{"id": "x", "kind": "rule"}]}']
    for alan in ('ledger', 'skills', 'feedback', 'observations', 'skill_redirects', 'librarian', 'reviews'): hal += [json.dumps({**d, alan: v}) for v in deger]
    for alan in ('helped', 'not_helped', 'wrong', 'wrong_sessions', 'creator_helped', 'unopened', 'pointer_sessions', 'opened'): hal += [json.dumps({**d, 'skills': {y: {alan: v}}}) for v in [*deger, 1.5, -1, 1, 4, 'o1', ['o1'], {'o1': 1}]]
    son = d['ledger'][-1]
    for alan in son: hal += [json.dumps({**d, 'ledger': [{**son, alan: v}]}) for v in deger] + [json.dumps({**d, 'ledger': [{k: v for k, v in son.items() if k != alan}]})]
    for v in [*deger, 0, [{}], [{'to': None}], [{'to': ''}], [{'to': 0}], [{'to': 5}], [{'to': 'skills/x.md'}], [{'from': y, 'to': 'skills/retired/sayac.md', 'status': 5}]]: hal += [json.dumps({**d, 'ledger': [{'id': 'q', 'kind': 'skill_retired', 'moved': v}, *d['ledger']]}), json.dumps({**d, 'ledger': [{'id': 'q', 'kind': 'skill_retired', 'moved': v}]})]
    for alan in ('ts', 'path', 'outcome', 'session'): hal += [json.dumps({**d, 'feedback': [{'ts': '2026-11-03T09:05:00+03:00', 'path': y, 'outcome': 'helped', 'session': 'o1', alan: v}]}) for v in [*deger, '2020']]
    for alan in ('checked', 'since', 'full'): hal += [json.dumps({**d, 'librarian': {alan: v}}) for v in [*deger, '20260101', '2026-W01', ['general'], 20260101]]
    for h in r.sample(hal, min(ADIM, len(hal))):   # her tohum başka bozuklukları dener
        durum_koy(h); bak(); islem = r.sample([lambda: bildir('Sayaç', 'helped', 'o1'), lambda: bildir('Sayaç', 'wrong', 'o1'), lambda: bildir('Sayaç', 'not_helped'), lambda: goster([y], 'o1'), lambda: goster([y]), lambda: ac_(y), gunluk, lambda: yap('inceleme', O.note_review_asked, 'inceleme_istendi'), al, lambda: yaz_(ad='Yeni', nz='yeni', az='yeni', dy='repeat', ot='o1', **IYI), lambda: kaldir([y], 'x'), lambda: (kaldir([y], 'x'), getir([y]))], 3)
        for f in islem:
            f()
            if farkli[5:]: return
        koy(y, not_('Sayaç', 'sayarken', 'say')); (KA / 'skills/retired/sayac.md').unlink(missing_ok=True); (KB / 'skills/retired/sayac.md').unlink(missing_ok=True)
    durum_koy(temel)
    for d_ in (A, B): (d_ / L.STATE_FILE).unlink(); (d_ / L.STATE_FILE).mkdir()
    ac_(y); bak()
    for d_ in (A, B): (d_ / L.STATE_FILE).rmdir()

def zamanlar():   # elle yazılmış saatlerin her biçimi
    yaz_(ad='Saat', nz='saat', az='say', ot='o1'); d = json.loads((A / L.STATE_FILE).read_text()); temel = (A / L.STATE_FILE).read_text(); son = d['ledger'][-1]; y = 'skills/saat.md'
    def an(): z = ZAMAN[0] - dt.timedelta(days=r.choice([0, 5, 7, 31, 45, 70]), seconds=r.randint(-90, 90)); return z
    gun = [lambda z: f'{z:%Y-%m-%d}', lambda z: f'{z:%Y%m%d}', lambda z: f'{z:%G-W%V-%u}', lambda z: f'{z:%G}W{z:%V%u}', lambda z: f'{z:%G-W%V}', lambda z: f'{z:%G}W{z:%V}', lambda z: f'{z:%d.%m.%Y}', lambda z: f'{z:%Y%m%d}xx']
    saat = [lambda z: f'{z:%H:%M:%S}', lambda z: f'{z:%H%M%S}', lambda z: f'{z:%H:%M}', lambda z: f'{z:%H%M}', lambda z: f'{z:%H}', lambda z: f'{z:%H:%M:%S}.{r.randint(0, 10 ** 8)}', lambda z: f'{z:%H%M%S},5', lambda z: f'{z:%H:%M%S}', lambda z: '24:00', lambda z: '23:59:60', lambda z: f'{z:%H:%M}x', lambda z: f'{z:%H:%M:%S}:12', lambda z: f'{z:%H%M%S}123', lambda z: f'{z:%H:%M:%S}.', lambda z: f'{z:%H:%M},5']
    dilim = ['+00:00', 'Z', '+03:00', '-0330', '+05', '', '+03:00:30', '+24:00', '-23:59', 'z', '+03:00:00.5', ' +03:00', '-00:00', '+03:60']
    ozel = ['2024-02-29T10:00:00+03:00', '2026-02-29T10:00:00+03:00', '2026-W53-1T10:00Z', '2025-W53-1T10:00Z', '2020-W53-7T10:00Z', '0001-01-01T00:00:00+00:00', '9999-12-31T23:59:59+00:00', '0000-01-01', '2026-13-01', '2026-11-31T10:00Z', '2026-11-00', '٢٠٢٦-١١-٠١T10:00Z', '', 'T', '2026-11-01é10:00Z', '2026-11-01  10:00Z']
    def soz():
        if r.random() < .08: return r.choice(ozel)
        if r.random() < .04: return f'{an():%G-W%V}-{r.randint(0, 23):02}:00Z'   # haftanın günü değil, saat
        z = an(); agir = lambda c: r.choice(c[:1] * 4 + c); s = agir(gun)(z)
        if r.random() < .9: s += r.choice('TTTTT t_👍') + agir(saat)(z) + agir(dilim)
        if r.random() < .15: i = r.randrange(len(s) + 1); s = s[:i] + r.choice(['', '0', '-', ':', ' ', 'W']) + s[i + r.randint(0, 1):]
        return s
    for _ in range(max(ADIM, 1) * 5):
        ts = soz(); d['ledger'] = [{**son, 'ts': ts, 'task': ''}]; d['feedback'] = [{'ts': soz(), 'path': y, 'outcome': 'helped', 'session': 'o2'}]
        d['skills'] = {y: {'opened': r.choice([soz(), None, 5]), 'kept': soz()}}; d['librarian'] = {'since': soz()}; d['reviews'] = [soz(), ts]
        durum_koy(json.dumps(d)); koy(y, not_('Saat', 'saat', 'say', ust=f'- **Source:** {soz()}\n'))
        i = ZAMAN[0].astimezone().isoformat(timespec='seconds'); esit('özet', lambda: O.summary(7), 'ozeti', an=i, gun=7.0); esit('yeniden kullanım', O.reuse, 'yeniden_kullanim', an=i); esit('raf raporu', K.report, 'raf_raporu', an=i)
        if farkli[5:]: break
    durum_koy(temel)

def tasimalar():   # elle bozulmuş taşıma kaydı
    for m in ({}, '', 'abc', 0, None, [], [{'to': None}], [{'to': ''}], [{'to': 0}], [{'to': []}], [{'to': 5}], [{}], ['x'], [{'to': 'skills/retired/bir.md'}]):
        for basa in (True, False):
            yaz_(ad='Bir', nz='a', az='x'); kaldir(['skills/bir.md'], 'n'); d = durumu(); d['ledger'].insert(0 if basa else len(d['ledger']), {'id': 'q', 'kind': 'skill_retired', 'moved': m}); durum_koy(json.dumps(d))
            getir(['skills/bir.md']) if basa else al(); bak(); durum_koy('{}')
            for k in (KA, KB): (k / 'skills/bir.md').unlink(missing_ok=True); (k / 'skills/retired/bir.md').unlink(missing_ok=True)

def gunler():   # altmışıncı gün, günde bir süpürme, kritiklik ve yerleşikliğin taşınması
    for i, ad in enumerate(('Bir', 'İki', 'Üç', 'Dört')): yaz_(ad=ad, nz=f'konu {i}', az=f'adım {i}')
    kritik(['skills/uc.md'], True); birles(['skills/uc.md'], 'skills/dort.md')
    for o in ('o1', 'o2', 'o3'): bildir('Bir', 'helped', o)
    kaldir(['skills/bir.md'], 'x'); getir(['skills/bir.md']); ac_('skills/iki.md'); gunluk()
    for g in (45, 1, 1, 12):   # 46. gün 14, 47. gün 13 gün kalır
        ZAMAN[0] += dt.timedelta(days=g); ac_('skills/bir.md') if g == 45 else None; gunluk(); bak()
    koy('skills/eski.md', not_('Eski', ust='- **Source:** 2026-01-01\n')); ZAMAN[0] += dt.timedelta(days=1); gunluk(); bak()
    koy('skills/eski-2.md', not_('Eski 2', ust='- **Source:** 2026-01-01\n')); gunluk(); bak(); ZAMAN[0] += dt.timedelta(days=1); gunluk(); bak()

def dolular():   # dolu raf, günlük süpürme
    def rafa(k, i, **u): koy(f'{k}/dolu-{i}.md', not_(f'Dolu {i}', f'dolu {i}', f'adım {i}', **u))
    for i in range(39): rafa('skills', i, ust='- **Source:** 2026-10-20\n' if i % 3 else f'- **Revised:** 2026-0{i % 9 + 1}-01\n')
    for i in (7, 8): yaz_(ad=f'Sığar {i}', nz=f'sığar {i}', az=f'sığar {i}', dy='costly', kn='yanlış rapor müdüre gitti', yn='likely', gk='critical', sn=SN[0], fy=SN[3], ot=OT[1])   # kırkıncı sığar, kırk birinci sığmaz
    for i in range(3): yaz_(ad=f'Sığar {i}', nz=f'sığar {i}', az=f'sığar {i}', dy='costly', kn='yanlış rapor müdüre gitti', yn='likely', gk='critical', sn=SN[0], fy=SN[3], ot=OT[1]); yaz_(ad=f'Yine {i}', nz=f'yine {i}', az=f'yine {i}', dy='requested', kn='istendi')
    bak(); gunluk(); gunluk()
    for i in range(79): rafa(f'projects/p{i % 3}/skills', i, ust=r.choice(['- **Kind:** lesson\n', '- **Critical:** yes\n', '', '']))
    iki_kez(ad='Kütüphane', nz='kütüphane dolunca', az='yer aç', pr='yeni'); bak()
    koy(R.RECALL, '## Geri çekilen konular\n## Kalıcı\n- `projects/p1/` · 2026-01-01 · dursun\n## Geçmiş\n')
    for g in (1, 1, 50, 9, 1, 1, 1, 1): ZAMAN[0] += dt.timedelta(days=g); gunluk(); bak(); ac_(r.choice(canli())); al() if g == 9 else None; getir([y for y in yollar() if 'retired' in y][:2])
    for i in range(22): rafa('skills', i, ust='- **Kind:** lesson\n')
    yaz_(ad='Son ders', nz='bambaşka bir konu', az='y', tur='lesson', yd=True)

def rastgele():
    for adim in range(ADIM):
        if farkli[5:]: break
        ZAMAN[0] += dt.timedelta(minutes=r.choice([1, 60, 3000, 30000])); k = r.random(); y = r.choice(canli()); ot = r.choice(OT); pr = r.choice(PR[:6])
        if k < .4:
            kod = ''; ad = r.choice(AD)
            if r.random() < .35 and (KA / y).is_file() and not pr.strip():
                try: n = P.read(y); ad = L.parse_skill(n.text)['title']; kod = n.sha; pr = y.split('/')[1] if y.startswith('projects') else ''
                except (StoreError, UnicodeDecodeError): pass
            yaz_(ad, r.choice(NZ), r.choice(AZ), r.choice(KY), r.choice(['', '', 'dikkat et']), pr, kod, ot, r.choice(['', '', 'recipe', 'lesson']), r.random() < .2, r.choice([None, 'repeat', 'repeat', 'requested', 'costly']), r.choice(['kullanıcı açıkça istedi', 'yanlış rapor müdüre gitti']), r.choice(['likely'] * 6 + ['possible']), r.choice(['critical'] * 3 + ['useful']), r.choice(SN[:4]), r.choice(SN[:4]), r.choice(GR))
        elif k < .5: kural(r.choice(NZ) + r.choice(['', ' dikkat', ': not']), pr, ot)
        elif k < .6: al(r.choice(['', '', ot]))
        elif k < .75: bildir(y, r.choice(['helped', 'helped', 'helped', 'not_helped', 'wrong', 'applied']), r.choice([ot, f'o{r.randint(0, 9)}']), gr=r.choice(GR))
        elif k < .8: goster(r.sample(canli(), 1) + [y], ot); ac_(r.choice(yollar()))
        elif k < .84: kaldir(list({y, r.choice(canli())}), 'gereksiz', ot)
        elif k < .88: birles([r.choice(canli())], y, 'aynı', ot)
        elif k < .92: getir([r.choice([x for x in yollar() if 'retired' in x] or ['skills/yok.md'])])
        elif k < .94: kritik([y], r.random() < .6)
        elif k < .96: gunluk()
        elif k < .98: koy(y, not_(r.choice(AD), r.choice(NZ), r.choice(AZ), ust=r.choice(['', '- **Kind:** lesson\n'])), r.choice([b''] * 9 + [b'\xff']))
        else: koy(r.choice(['rules.md', 'projects/bahce/rules.md']), f'# K\n- 2026-01-01: {r.choice(NZ)}\n')
        if adim % 4 == 0: bak()
for ad, f in (('bicim', bicim), ('deger', deger), ('gorulus', gorulus), ('yerlesme', yerlesme), ('ters', tersler), ('bozuk', bozuklar), ('zaman', zamanlar), ('tasima', tasimalar), ('gunler', gunler), ('dolu', dolular), ('rastgele', rastgele)):
    if PARCA in ('', ad): f()
bitir()
