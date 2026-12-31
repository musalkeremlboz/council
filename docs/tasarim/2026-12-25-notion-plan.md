# Notion görünümü: yapım planı

Tasarım: `2026-12-25-notion.md`. Dış paket eklenmez (yalnız `urllib`). Python ≥ 3.11, üç işletim sistemi.

1. **`council/notion_api.py`**: `Client(token, stop)`; `call(method, path, body, query)`. İstek arası en az 0,4 sn. 429 ve
   529 `Retry-After` kadar beklenir; 5xx yalnız yinelenebilir istekte yinelenir, sayfa açmada `Unsure` olur. Anahtar
   hiçbir hata metninde geçmez, yönlendirme izlenmez.
2. **`council/items.py`**: `Items(store, lang)`: görev, sağlık ve para kayıtlarını notlardan okur, yazar. Anlamadığı
   satırı korur. `add`, `update`, `find`.
3. **`council/mirror.py`**: kasadan Notion'a gidecek sayfaları çıkarır (`docs`), metni Notion'un yazımına çevirir
   (`to_notion`), iki sürüm arasındaki farkı parça parça verir (`patches`).
4. **`council/notion.py`**: ayar, durum, şema, `Sync.run_once()`, oturum başı satırı, komutlar.
5. **Sunucu**: `lifespan` içinde döngü, `council_item` aracı, `bootstrap` satırı.
6. **Komut ve anlatım**: `council notion setup | preview | start | stop | status | no`; `INSTALL.md`, `docs/kurulum.md`,
   `docs/setup.md`.

## Önce bakılacak durumlar (her birinin testi var)

- Sayfa açma isteğinin cevabı kaybolur: ikinci sayfa açılmaz.
- Kişi satırı Notion'da çoğaltır: ikisi ayrı kayıt olur.
- Aynı görev iki yerde birden değişir: alan alan birleşir.
- Kişi bir sütunu siler ya da adını değiştirir: eşitleme sürer, veri boşalmaz.
- Bağlantının izni kalkar: kayıtlar silinmiş sayılmaz.
