# COUNCIL'in Blood ile yazılan parçaları

COUNCIL'in Python parçaları burada, aynı davranışla, [Blood](https://blood-lang.org) diliyle yeniden yazılır. Ölçü tektir: aynı girdiye aynı çıktı. Python'daki aslı yerinde durur ve cevap anahtarıdır.

| Parça | Klasör | Aslı | Durum |
|---|---|---|---|
| Not araması | `arama/` | `council/index.py` | Sonuç, sıra ve puan aynı. Eksik: tek nota göre süzme, geri çekilmiş notları gizleme, dizini tek not değişince parça parça yenileme |
| Kanca | `kanca/` | `council/hook.py` | Beş olay aynı. Geçmiş aktarımı (`transfer.py`), Antigravity, `sessions` ve `connect` için işi `~/.council/hook.py`'ye devreder. Mac'in vekil sunucu ayarını okuduğu için yalnız Mac'te derlenir |

## Çalıştırma

```sh
sh blood/derleyici.sh blood/derleyici                        # Blood 0.0.28'i indirir, sağlamasına bakar
BLOOD=$PWD/blood/derleyici/blood sh blood/dene.sh arama      # derle, denetle, Python ile karşılaştır
BLOOD=$PWD/blood/derleyici/blood sh blood/dene.sh kanca      # yalnız Mac
```

`dene.sh` fark bulursa hata koduyla biter. Aynısı GitHub'da `.github/workflows/blood.yml` ile çalışır. Karşılaştırmada uydurma notlar ve bu bilgisayarda açılan sahte bir sunucu kullanılır; gerçek hafızaya gidilmez.

## Kurallar

- Yeni parça: `blood/<ad>/` içinde kod ve denetimleri, `blood/olcum/<ad>/` içinde karşılaştırması, `dene.sh` ile `blood.yml` içinde satırı olur.
- Aslı değişirse Blood hâli de aynı değişiklikte güncellenir.
- Şifreleme, giriş ve sunucunun güvenli bağlantısı Blood'a taşınmaz: Blood 0.0.28 bu kısımlar için "canlıda kullanmayın" diyor. Kancada güvenli bağlantıyı `/usr/bin/curl` kurar, anahtar komut satırında görünmez.
- `arama/harf.blood` ve `kanca/sozler.blood` elle yazılmaz. Üretmek: `python3 blood/olcum/arama/harf_uret.py blood/arama/harf.blood` ve `python3 blood/olcum/kanca/soz_uret.py council/hook.py > blood/kanca/sozler.blood`.
- Blood'un kılavuzu derleyicinin içindedir: `blood guide`, `blood guide KONU`, `blood show SEMBOL`.

## Bilinen farklar

- Mesajdaki yarım emoji (`\ud83d` tek başına) Blood'da � olarak gider.
- Kanca mesajda 7 saniyede vazgeçer (Python 8'de, uygulama onu daha önce kapatır) ve başka adrese yönlendirilirse gitmez.
- Kayıtta bozuk harf varsa Python durur, Blood sürdürür.

`olcum/arama/` içindeki `eski.py`, `karsilastir.py`, `python_ayni.py` ve `olcum/kanca/` içindeki `gercek.py`, `sure.py` kişinin kendi notları ya da kayıtlarıyla elde çalıştırılır; notlar depoya konmaz.
