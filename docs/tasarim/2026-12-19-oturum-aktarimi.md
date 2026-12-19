# Oturum aktarımı: bir yardımcıda yapılan oturumlar ötekinde de görünür

**Durum:** onay bekliyor. Proje sahibi isteği ve iki kararı sohbette verdi (2026-12-19): oturumlar "COUNCIL üzerinden" görünecek (15:46), aktarım "sürekli olsun" (15:50). Yapım yolu ve "Claude'un kararı" diye işaretli ayrıntılar Claude'a aittir; sahip bunları henüz onaylamadı.

## Niyet

Proje sahibinin sözü: Claude Code'daki oturumları, Codex'e geçtiğinde orada da görünsün. Claude Code kullanan biri COUNCIL'i kurduktan sonra Codex'e geçer ve orada COUNCIL'i yeniden kurarsa, Claude Code'daki oturumları oraya aktarılsın. (Sahip "ChatGPT" derken Codex'i kastediyor: ChatGPT masaüstü uygulamasının içindeki, bilgisayarda çalışan yardımcı.)

Neden: COUNCIL'in vaadi, yardımcı değişse de hafızanın kesilmemesi. Bugün notlar ve kurallar taşınıyor, ama "geçen gün ne yapmıştık" bilgisi yalnız yardımcı kendi oturum kartını yazdıysa hafızada. Kart yazılmamış ya da COUNCIL kurulmadan önce yapılmış oturumlar öteki yardımcıya görünmüyor.

Bugünkü durum (kod):

- Kurulum yalnız talimat ve not dosyalarını içe alır (`council/migrate.py`, `AGENT_FILES`); oturumları almaz.
- Yardımcının kendi yazdığı oturum kartları `sessions.md`'de durur (en yeni 10; eskiler `sessions/<YYYY-AA>.md`), oturum başında "Latest sessions" olarak yüklenir. Kart ancak yardımcı `council_session` çağırırsa vardır.
- Claude Code her oturumu `~/.claude/projects/<klasör>/<oturum kimliği>.jsonl` dosyasında tutar. Dosyada oturum kimliği, zaman damgaları, çalışılan klasör (`cwd`), dal (`gitBranch`), başlık satırları (`custom-title`) ve kullanıcının mesajları vardır. Yani bir oturumun künyesi model çağırmadan çıkarılabilir.
- Claude Code'a kurulu kanca (`council/hook.py`; SessionStart, UserPromptSubmit, Stop) bu dosyanın yolunu (`transcript_path`) zaten alır ve okur; Stop'ta sunucuya `/api/session` ile zaten bir istek atar.
- Codex'i bağlamak bugün elle: `~/.codex/config.toml` içine `[mcp_servers.council]` (tek satır `url`), `~/.codex/AGENTS.md` içine "her konuşmanın başında `council_context` çağır" satırı. Kurulum bunların hiçbirini yapmaz.

## Hedefler

1. Bu bilgisayardaki Claude Code oturumlarının her biri hafızada kısa bir kayıt olarak durur: ne zaman, hangi yardımcıda, hangi klasörde, başlığı ne, ilk istek neydi.
2. Aktarım süreklidir: eski oturumlar bir kez toplu girer; sonraki her Claude Code oturumu kendiliğinden girer. Sahip bir komut çalıştırmak zorunda kalmaz.
3. Hafızaya bağlanan başka bir yardımcı (ilk hedef Codex) oturum başında öteki yardımcıların son oturumlarını görür, gerisini arayarak bulur.
4. Aynı bilgisayardaki yardımcı, bir oturumun tam konuşmasını istendiğinde düz metin olarak açabilir. Tam konuşma hafızaya kopyalanmaz.
5. Codex'i hafızaya bağlamak tek komuttur ve kurulum Codex'i bulursa bunu kendisi yapar; bağlanınca toplu aktarım o anda çalışır.
6. Hem "bu bilgisayar" kurulumunda hem hafızanın uzak sunucuda durduğu kurulumda (bilgisayarda yalnız kanca dosyası varken) çalışır.

## Hedef dışı

- **Ters yön:** Codex'in kendi oturumlarını okuyup Claude Code'a göstermek. Okuyucu arayüzü buna yer bırakır (aşağıda), ama Codex okuyucusu ayrı iş.
- Oturumları Codex'in kendi oturum listesine yazmak (sahip bunu eledi: "COUNCIL üzerinden").
- Bulut ChatGPT sohbetleri: OpenAI'da durur, bilgisayarda dosyası yoktur.
- Oturumların model ile özetlenmesi. COUNCIL kendisi model çağırmaz; kayıt dosyadaki hazır bilgiden kurulur. Zengin özet, yardımcının kendi yazdığı oturum kartıdır ve olduğu gibi kalır.
- Yeni MCP aracı. Araç sayısı değişmez (site ve README "12 temel araç" der).
- Anlatım videoları (site ve GitHub) ve öteki yardımcılara "tam destek": ikisi de sahibin istediği ayrı işler; bu iş bittikten sonra kendi tasarımlarıyla yapılır. Bu işte yalnız yazılı belge güncellenir.
- Panelde yeni ekran. Yalnız sürüm yayınlanırken `releases.json` kaydı.

## Başarısızlık sayılacaklar

- Bir oturum kaydına kullanıcının ilk isteği dışında konuşma içeriği girmesi: yardımcının cevapları, araç çıktıları, dosya içerikleri kayda hiçbir zaman yazılmaz.
- Kayda parola, anahtar ya da belirteç girmesi.
- Oturum kayıtlarının normal aramaları doldurması: bir not sorulduğunda cevap, eski oturumların ilk istek cümleleri arasında kaybolmamalı.
- Oturum başının ya da her cevabın gözle fark edilir biçimde yavaşlaması.
- Her cevapta hafızaya (ve git geçmişine) bir yazma düşmesi.
- Claude Code'un ya da Codex'in kendi dosyalarının bozulması: oturum dosyaları yalnız okunur; `config.toml` ve `AGENTS.md` yedeklenir, yalnız kendi bloğumuz yazılır.

## Yaklaşımlar

1. **Yalnız kanca.** Claude Code oturumu bitince kanca kaydı yazar. Anında ve basit. Eksikleri: eski oturumlar hiç girmez; kancanın çalışmadığı durumlar (çökme, kanca kurulmadan önce) kaçar; kancası olmayan yardımcılar için yol yok.
2. **Servisin arka planda taraması.** Yerel COUNCIL servisi birkaç dakikada bir oturum klasörlerine bakar. Kancaya ihtiyaç duymaz, eskileri de alır. Eksiği: hafıza uzak sunucudaysa servis bilgisayarda değildir, okuyacak kimse kalmaz; bu, sahibin kendi kurulumu.
3. **Tek aktarıcı, üç tetik (seçilen).** Oturum dosyalarını okuyup kayıt üreten tek bir kod parçası vardır ve bilgisayarda çalışır; kayıtları hafızaya (yerel ya da uzak) aynı API ile gönderir. Üç yerden tetiklenir: toplu (kurulum, Codex'i bağlama, elle komut), Stop kancası (kendi oturumu), SessionStart kancası (kaçanları tamamlama). İki kurulum biçiminde de aynıdır, eskileri alır, kaçanı sonradan yakalar.

Seçim: 3. Sahip yapım yolunu Claude'a bıraktı; bu Claude'un kararıdır.

## Tasarım

### 1. Oturum kaydı

Hafızada yeni bir not ailesi: `history/<YYYY-AA>.md` (oturumun başladığı aya göre). Her oturum bir `## ` başlığı ve birkaç satırdır. Etiketler, hafızanın öteki yapısal metinleri gibi İngilizcedir:

```
## 2026-12-19 14:53 · Claude Code · council · Site sürümü ve kurulum sürümü kontrolü · 60f5d01c
- First request: "COUNCIL'in web sitesi şu an hangi sürümde? Yerelde kuran biri 0.4.1 sürümünü mü kuruyor?"
- Span: 14:53–15:50, 9 requests
- Folder: ~/Projects/council · branch: main
- Transcript: on Musa-MacBook-Air · `council sessions show 60f5d01c-bd92-4240-931f-cbd4a7f40a96`
```

- Başlık: başlangıç zamanı (yerel saat), yardımcı adı, klasörün son parçası, oturum başlığı, kimliğin ilk 8 karakteri (`sessions.md` ile aynı kısaltma). Başlık yoksa ilk isteğin ilk 60 karakteri.
- `First request`: kullanıcının kendi ilk sözü, en çok 200 karakter, tek satır. Uygulamanın kendi eklediği sarmalayıcılar ve makinenin gönderdiği mesajlar ayıklanır (kancadaki `user_words` ve `machine_sent` bunun için var).
- `Span` satırı oturum bittikten sonra yazılır (aşağıda "bitmiş oturum").
- `Folder`: ev klasörü `~` ile yazılır.
- `Transcript`: bilgisayarın adı ve tam kimlikle açma komutu.
- Bir oturumun kaydı kimliğiyle bulunur ve yerinde güncellenir; iki kez eklenmez.

Kayda girmeyenler (Claude'un kararı): alt ajan ve yan zincir oturumları (`isSidechain`), kullanıcının hiç kendi sözü olmayan oturumlar.

### 2. Okuyucu

Bir yardımcının oturum dosyalarını okuyup kayıt alanlarını veren parça. İlk ve bu işteki tek okuyucu: Claude Code (`~/.claude/projects/*/*.jsonl`). Arayüz, ikinci bir okuyucunun (Codex: `~/.codex/sessions`) aynı aktarıcıya takılabileceği biçimde kurulur: "oturumları listele (şu zamandan sonra değişenler)", "bir oturumun künyesini ver", "bir oturumu düz metne çevir".

Kısıt: okuyucu ve aktarıcı yalnız standart kütüphaneyle çalışır ve yalnız kanca dosyasının kurulu olduğu bilgisayarda da (hafıza uzakta, `council` paketi yok) çalışabilmelidir. Bugün kanca tek dosya olarak `~/.council/hook.py`'ye kopyalanıyor; kodun kanca dosyasının içinde mi, yanına kopyalanan ikinci bir dosyada mı duracağı uygulayana kalır.

Dosya biçimi Claude Code sürümleriyle değişebilir: tanınmayan satır atlanır, okunamayan dosya o oturumu atlatır, aktarımın geri kalanını durdurmaz.

### 3. Aktarıcı ve üç tetik

Aktarıcı kayıtları hafızaya yeni bir uçtan gönderir: `POST /api/history`, öteki uçlarla aynı anahtarla; bir istekte en çok 200 kayıt; sunucu her kaydı kimliğiyle ekler ya da günceller ve bir istek için tek geçmiş kaydı (commit) yazar. Metni değişmeyen kayıt yazma üretmez.

Hangi oturumların gönderildiğini bilgisayardaki küçük bir durum dosyası tutar (kimlik, dosyanın son değişme zamanı, gönderilen kaydın özeti), böylece aynı iş yinelenmez.

- **Toplu:** `council sessions sync`. Bilgisayardaki bütün oturumları okur, eksik ve değişmiş olanları gönderir, sonunda sayıyı söyler. `council install` ve `council connect codex` bunu kendisi çalıştırır. `--dry-run` hiçbir şey göndermeden ne göndereceğini sayar.
- **Stop kancası:** kendi oturumunun kaydını gönderir, ama yalnız iki durumda: oturumun ilk cevabından sonra (kayıt ilk kez oluşur) ve başlık değiştiğinde. Böylece her cevapta yazma olmaz. Ayrı bir istek atmak yerine Stop'ta zaten giden `/api/session` isteğine eklenmesi tercih edilir.
- **SessionStart kancası:** kaçanları tamamlar. Durum dosyasına göre değişmiş, artık bitmiş oturumları (dosyası 30 dakikadır değişmemiş) bulur, `Span` satırıyla birlikte gönderir. Zaman bütçesi vardır; bitmeyen iş sonraki oturum başına kalır. Oturum başını bekletmemelidir (bağlam yazıldıktan sonra ya da ayrı süreçte).

Ölçüm (proje kuralı: özellikler ölçülerek eklenir): oturum başı ve Stop süreleri bu özellik açıkken ve kapalıyken ölçülür; kabul sınırı oturum başında en çok 0,3 saniye, Stop'ta en çok 0,1 saniye ek süredir. 100 oturumluk toplu aktarımın süresi de kaydedilir.

Kapatma: yapılandırmada tek anahtar (`history: false`) üç tetiği de kapatır; `council sessions off` / `on` bunu yazar. Varsayılan açık.

### 4. Oturum başında gösterim

Bağlamda yeni, kısa bir bölüm: öteki yardımcıların son oturumları. Çağıran yardımcının kendi oturumları ve "Latest sessions"ta zaten kartı görünen oturumlar listelenmez. En çok 5 satır, son 14 gün, toplam en çok 700 karakter; son satır geri kalanın nerede olduğunu söyler:

```
[Other assistants' sessions · history/2026-12.md]
- 19.12 14:53 · Claude Code · council · Site sürümü ve kurulum sürümü kontrolü · 60f5d01c
- 19.12 13:45 · Claude Code · council · Kanca "ulaşılamıyor" satırına hata sebebi · 6fef0bc1
(full conversation of one: `council sessions show <id>` on the computer it ran on; older ones: search with path="history/")
```

Çağıran yardımcı bilinmiyorsa hepsi aday olur. Codex kendini `council_context(app="codex")` ile tanıtır; `council/apps.py`'ye "codex" eklenir.

### 5. Arama

`history/` notları dizine girer, ama normal aramayı doldurmamalıdır (Claude'un kararı): `path` verilmeden yapılan aramada oturum kayıtları not sonuçlarından sonra gelir ve en çok 2 tanesi döner; `path="history/"` ile sınır yoktur. `imported/` notlarındaki "aranır ama oturum başında yüklenmez" davranışı örnektir.

### 6. Tam konuşmayı açma

`council sessions show <kimlik>`: o oturumu düz metin olarak yazar; kullanıcının ve yardımcının sözleri sırayla, araç çağrıları tek satırlık adlara indirilmiş, makine mesajları ayıklanmış. `--max-chars` ile sınırlanır (varsayılan 40.000; aşınca başı ve sonu verilir, ortası atlanır). Dosya bu bilgisayarda değilse hangi bilgisayarda olduğunu söyler. `council sessions list` son kayıtları sıralar.

Bu komut yalnız dosyanın durduğu bilgisayarda çalışır; tam konuşma hafızaya ve sunucuya hiçbir zaman gönderilmez.

### 7. Codex'i bağlama

`council connect codex` (Türkçe adı `bagla`):

1. `~/.codex` yoksa Codex'in bulunmadığını söyler, başka bir şey yapmaz.
2. `~/.codex/config.toml` içine `[mcp_servers.council]` bloğunu yazar ya da günceller (dosya bir kez yedeklenir, başka hiçbir satıra dokunulmaz). Adres, bu bilgisayarın bağlı olduğu hafızanın adresidir: yerel kurulumda `http://127.0.0.1:<kapı>/mcp`, uzak kurulumda sunucunun adresi.
3. `~/.codex/AGENTS.md` içine işaretli bir blok ekler ya da yeniler: her konuşmanın başında `council_context`'i `app="codex"` ve ilk mesajla çağır; iş bitince kaydet. İşaretlerin dışındaki metne dokunulmaz.
4. Toplu aktarımı çalıştırır ve sonucu söyler: kaç oturum hafızaya girdi.
5. `council status` Codex'in bağlı olduğunu ve hafızadaki oturum kaydı sayısını gösterir. `council uninstall` iki bloğu da geri alır.

`council install`, `~/.codex` varsa bu adımı kendisi yapar (Claude Code için yaptığı gibi). Sahibin anlattığı akış böyle karşılanır: Codex'e geçen kişi Codex'e kurulum cümlesini söyler; kurulum var olan hafızayı bulur, Codex'i bağlar, oturumları aktarır.

**En büyük teknik belirsizlik:** yerel kurulumda servis bir anahtarla korunur; Codex'in adresle bağlanan bir MCP sunucusuna sabit bir anahtar gönderip gönderemediği doğrulanmadı (bugünkü tek örnek uzak sunucu ve tarayıcıdan onaylı giriş). Uygulamanın ilk işi bunu kurulu Codex sürümünde denemektir. Olmuyorsa seçenekler sırayla: Codex'in desteklediği başka bir kimlik yolu; yerel servise yalnız bu bilgisayardan gelen bağlantılar için tarayıcıdan onaylı giriş. Hangisi olursa olsun anahtar `AGENTS.md`'ye ya da bir nota yazılmaz.

### 8. Gizlilik

- Kayda yalnız künye ve kullanıcının ilk sözü girer (en çok 200 karakter).
- İlk sözde parola, anahtar ya da belirteç gibi görünen parçalar (uzun rastgele diziler, `sk-`, `ghp_` gibi bilinen önekler, `password=` benzeri atamalar) kayda girmeden maskelenir. Örnek listesi ve testleri uygulayana kalır; şüphede maskelenir.
- Tam konuşma bilgisayardan çıkmaz.
- Özellik tek anahtarla kapatılabilir; belgede yazılır.

### 9. Belgeler ve kanıt

- `README.md`, `README.en.md`, `docs/kurulum.md`, `docs/setup.md`: oturum aktarımı bölümü, Codex'i bağlama adımı (elle anlatım yerine komut), kapatma anahtarı. Site verisi (`site/veri/yardimcilar.json`) Codex satırı güncellenir, çıktı yeniden üretilir.
- Sürüm: yeni özellik olduğu için 0.5.0; yayın ayrı onaydır.
- Sahibe kanıt (sahip teknik çıktı yerine gözle görmek ister): iş bitince üç ekran görüntüsü: toplu aktarımın sonucu (kaç oturum girdi), Codex'in "Claude Code'da en son ne yaptık?" sorusuna hafızadan verdiği cevap, hafızadaki `history/` notu.

## Uygulayana kalanlar

- Okuyucu ve aktarıcının kanca dosyasına göre yerleşimi (tek dosya mı, yanına ikinci dosya mı) ve uzak kurulumdaki bilgisayarlara nasıl ulaştırılacağı.
- Durum dosyasının yeri ve biçimi.
- SessionStart'ta tamamlama işinin oturumu bekletmeden nasıl çalıştırılacağı (bağlamdan sonra mı, ayrı süreç mi; Windows'ta gizli süreç yardımcısı `council/_process.py` var).
- Aramada oturum kayıtlarının geriye alınmasının dizindeki uygulanışı.
- Maskeleme kalıpları.
- `council sessions` alt komutlarının tam adları ve çıktı biçimi; Türkçe takma adlar.
- Claude Code dosya biçiminde başlığın ve ilk kullanıcı sözünün hangi satırlardan en sağlam biçimde alınacağı; sınır durumları (devam ettirilen, sıkıştırılan, yeniden adlandırılan oturum).
- Testler: örnek oturum dosyalarıyla okuyucu; aktarımın yinelenebilirliği (iki kez çalışınca değişiklik yok); kanca tetikleri; maskeleme; Windows yolları. CI üç sistemde.
