# OpenBot ajanına hafızadan iş gönderme

**Durum:** onaylandı. Proje sahibi yönü ve tasarımı sohbette gördü; 2026-12-14 17:19, "Evet, hazırla". Bu belge o tasarımın yazılı hâlidir. "Claude'un kararı" diye işaretli ayrıntılar uygulayanındır.

## Niyet

Claude Duet ön bürodur: sahiple ajanlar arasındaki tek kapı. Bugün Duet, sunucudaki OpenBot ajanlarına ulaşamıyor; ikisinin ortak noktası yalnız hafıza. Soru taşıyan pano 14.12'de kaldırıldı. İstenen: Duet (ve hafızaya bağlı başka bir uygulama) bir OpenBot ajanına iş verebilsin, cevabı aynı konuşmada geri alabilsin.

OpenBot buna hazır bir kapıyla geliyor. Ajan ayarında "Local scripts" açılınca OpenBot, yalnız aynı makineden ulaşılan bir HTTP arayüzü açar ve adresini ile anahtarını `<OpenBot veri klasörü>/automation/` altındaki `url` ve `token` dosyalarına yazar. 14.12 17:16'da denendi: Hephaistos'a gönderilen mesaja birkaç saniyede "tamam" cevabı geldi (`POST /v1/agents/<id>/messages`, sonra `GET /v1/agents/<id>/deliveries/<teslim>`).

Hafıza sunucusu OpenBot ile aynı makinede ve dosyaları okuyabilecek yetkiyle çalışıyor: Duet'e ya da sahibe ek kurulum gerekmez.

## Hedefler

1. Hafızaya bağlı bir uygulama, mesaj alabilen ajanları listeleyebilir.
2. Bir ajana metin gönderebilir. İş kısa sürede biterse cevap aynı çağrıda döner; bitmezse bir teslim numarası döner ve cevap sonra o numarayla alınır.
3. Ajan sahipten onay ya da cevap beklerse araç bunu söyler; onayı araç vermez.
4. Duet'in ön büro metni, bir ajana iş vermek gerektiğinde bu aracın kullanılacağını söyler.

## Hedef dışı

- Ajanın sorularını yanıtlamak, onayları kabul ya da reddetmek. OpenBot'un arayüzü bunu destekliyor ama sahip soru taşımayı 14.12'de panoyla birlikte kaldırdı. Onay OpenBot'ta verilir.
- Rutin çalıştırma, model değiştirme, yeni sohbet başlatma.
- Başka makinedeki bir OpenBot'a ulaşmak. Kapı yalnız aynı makineden açılıyor; uzaktan erişim ayrı bir güvenlik kararıdır.
- Oturum başı yönergesini (`INSTRUCTIONS`) uzatmak.
- `council delegate` (Gemini işçileri): ayrı iş.

## Başarısızlık sayılacaklar

- OpenBot'u olmayan ya da kapısı kapalı bir kurulumda başka bir aracın bozulması ya da yavaşlaması.
- Hangi ajanın mesaj alacağına sahibin değil hafızanın karar vermesi.
- Anahtarın (token) bir cevaba, kayda ya da günlüğe girmesi.
- Bir çağrının sunucuyu dakikalarca bekletmesi.
- Mesajın gönderildiğini söyleyip göndermemek, ya da bir mesajı iki kez göndermek.

## Yaklaşımlar

- **A. Hafıza sunucusu OpenBot'un yerel kapısına doğrudan iletir (seçilen).** Aynı makinede, ek kurulum yok, cevap aynı konuşmada döner. Bedeli: hafıza sunucusu OpenBot'un HTTP arayüzüne bağımlı olur; arayüz değişirse araç hata verir (testler sahte bir OpenBot ile, gerçek arayüz el denemesiyle sınanır).
- **B. Hafızada "gelen kutusu" notu, ajan zamanlanmış rutinle okur.** Kod az. Ama mesaj gecikir, cevap gönderene dönmez; ön büro işine yaramaz. Elendi.
- **C. Uygulama sunucuda komut çalıştırır (`openbot-cli run`).** Duet'in sunucuda kabuğu yok. Elendi.

## Tasarım

### Araçlar

Üç MCP aracı. Adlar Claude'un kararı:

| Araç | Ne yapar |
|---|---|
| `council_agents()` | Mesaj alabilen ajanların adlarını verir. Boşsa nedenini düz bir cümleyle söyler. |
| `council_agent_send(agent, text, app="")` | `agent` (ad ya da kimlik, büyük-küçük harf önemsiz) ajana `text`i gönderir, en çok `WAIT` saniye bekler. |
| `council_agent_reply(agent, delivery)` | Daha önce dönen teslim numarasının durumunu ve varsa cevabını verir. Beklemez. |

`council_agent_send` ve `council_agent_reply` aynı biçimde cevap verir:

| Durum | Dönen |
|---|---|
| bitti | `{"status": "done", "agent": ad, "answer": metin}` |
| hâlâ çalışıyor | `{"status": "working", "agent": ad, "delivery": numara, "hint": "council_agent_reply ile sonra sor"}` |
| sahibi bekliyor | `{"status": "waiting_for_owner", "agent": ad, "delivery": numara, "hint": "sahip OpenBot'ta cevaplamalı"}` |
| başarısız | `{"status": "failed", "agent": ad, "error": metin}` |
| kapı yok / ajan yok / sınır doldu | `{"error": "<düz cümle>"}` |

- `WAIT` = 45 saniye (Claude'un kararı: bağlayıcıların çağrı zaman aşımının altında kalsın). Durum iki saniyede bir sorulur.
- "Sahibi bekliyor": teslim `running` ya da `queued` iken `GET /v1/agents/<id>/pending` içinde `prompts`, `approvals` ya da `browserTakeovers` doluysa.
- Bitmiş sayılanlar: `completed` (done), `failed`, `interrupted`, `cancelled` (failed).

### Mesajın başı

Gönderilen metnin başına bir satır eklenir: `[COUNCIL · <gönderen>]`. Gönderen, `app` tanınan bir uygulamaysa onun adı (`apps.APPS`: "Claude Duet", "Claude"), değilse "COUNCIL". Ajan mesajın sahipten doğrudan değil bir uygulama üzerinden geldiğini görür.

### Kapıyı bulmak

- Klasör: ortam değişkeni `COUNCIL_OPENBOT_AUTOMATION` verilmişse o. Yoksa sırayla (ilk var olan): `openbot` kullanıcısının ev klasörü altında `.config/OpenBot/automation` (Linux sunucu kurulumu), sunucuyu çalıştıran kullanıcının OpenBot klasörü (`openbot-cli`'nin kuralı: macOS `~/Library/Application Support/OpenBot/automation`, Linux `$XDG_CONFIG_HOME` ya da `~/.config` altında `OpenBot/automation`).
- `url` ve `token` her çağrıda dosyadan okunur (OpenBot her açılışta yeni adres ve anahtar yazar). Cevap 401 ise ya da bağlantı kurulamazsa dosyalar bir kez yeniden okunur ve bir kez daha denenir.
- `url` yalnız `http://127.0.0.1:<port>` ya da `http://localhost:<port>` olabilir; başka bir adres reddedilir (Claude'un kararı: anahtar makineden çıkmasın).
- Anahtar hiçbir cevaba, hata metnine ya da günlüğe yazılmaz.

### Mesaj kimliği ve tekrar

Her gönderim yeni bir `clientMessageId` (`council-<rastgele>`) taşır. Bağlantı gönderimden sonra koparsa yeniden deneme aynı kimlikle yapılır; OpenBot aynı kimliği tek mesaj sayar.

### Sınırlar

- `text` boş olamaz, en çok 20.000 karakter (Claude'un kararı).
- Ajan adı birden çok ajana uyuyorsa hata, kimlik istenir.
- OpenBot'un saatlik sınırı (429 ya da `localScriptsRateLimited`) düz bir cümleyle aktarılır.
- Her HTTP isteği en çok 20 saniye.

### Duet metni

`council duet` ön büro metnine (en ve tr) bir cümle eklenir: bir işi bir ajana vermek gerektiğinde mesaj alabilen ajanları listele, işi o ajana gönder, cevap gelmediyse sonra sor; ajan sahibini bekliyorsa sahibe OpenBot'ta cevaplamasını söyle. Araç adı yazılmaz (yönerge kutusu alt çizgiyi biçim sayıyor). `apps.py` notuna dokunulmaz.

### Belgeler

README'nin "Desteklenen yardımcılar" tablosunda OpenBot satırına bir cümle: ajanlarına, "Local scripts" açıksa hafıza üzerinden iş gönderilebilir. İngilizcesi de. Araç adları yalnız o bölümde.

## Uygulayana kalanlar

- Kodun yeri ve adı (öneri: `council/openbot_api.py`, ağ işi yalnız orada; araçlar `server.py`'de ince sarmalayıcı).
- HTTP için standart kütüphane (`urllib`) yeter; yeni bağımlılık eklenmez.
- Testler gerçek akışı sınar: sahte bir OpenBot (127.0.0.1'de iş parçacığında çalışan küçük HTTP sunucusu, geçici klasörde `url` ve `token`) ile listele → gönder → cevap; yavaş ajan → numara → sonra cevap; sahibi bekleyen ajan; OpenBot yeniden başladı (yeni adres ve anahtar) → tek yeniden okuma; kapı yok; ajan bulunamadı; iki ajan aynı adda; uzak adres reddi; anahtarın hiçbir dönüşte geçmediği.
- Sunucuda deneme: birleştirilip sunucu yeni koda geçince Hephaistos'a gerçek bir çağrı (sahibin onayıyla).
