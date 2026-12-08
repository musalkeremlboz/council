# Gemini işçileri: `council delegate`

**Durum:** taslak. Proje sahibi yönü onayladı (2026-12-08 00:05, "Evet, belgeyi yaz"): çekirdek `council delegate` komutu, kancada işçi anahtarı, yöneten oturuma kısa not. Dört açık soru da karara bağlandı (2026-12-08 00:15, "Dört soruda da varsayımlarınla devam et"). Sonda ve iki ölçüm yapıldı; ölçüm kapandı, varsayılan işçi Hydrogen (2026-12-08 15:27). Kod yazılmadı; kod yazmak ayrı onay ister.
**Ad:** `council delegate` (proje sahibi, 2026-12-08 00:15).
**Dal ve sürüm:** çalışma `main`'den açılan bir dalda yapılır; `main`'e birleşme ve yayın ayrı onayla.
**Önceki iş:** `2026-11-23-model-kademesi.md` (Claude alt ajanları için model kademesi). Bu belge onun Gemini karşılığı değildir; nedenini "Model kademesinden ne taşınır" anlatır.

## Amaç ve neden

Proje sahibinin Gemini aboneliği var ve Mac'te `agy` (Antigravity'nin komut satırı programı) kurulu. Bağımsız iş parçalarını Gemini modellerine yaptırmak, yöneten modelin pahalı bağlamını ve kullanım hakkını korur. 07.12.2026'da bu, elle izlenen bir tarif (beceri) olarak yazıldı: yöneten ajan `agy --model … -p "<görev>"` komutunu kendisi kurar.

Tarifin üç açığı var:

1. İşçiye hafızayı kapatmak için `COUNCIL_CONFIG=/nonexistent/…` dolambacı kullanılıyor. Kanca o zaman "COUNCIL memory is unreachable" notu ekliyor ve işçi bunu bazen cevabına yazıyor.
2. `agy -p` (etkileşimsiz kip) izin soramıyor; izin kuralını her seferinde yöneten ajan elle yazıyor.
3. Hiçbir çağrı kaydedilmiyor: hangi iş hangi modele gitti, ne kadar sürdü, ne harcadı bilinmiyor.

İstenen: bu üçünü tek bir yerde çözen, hangi ajan çağırırsa çağırsın aynı çalışan bir COUNCIL parçası.

(İşçi: yöneten ajanın tek bir iş için başlattığı, kendi bağlamıyla çalışan ve kısa bir rapor döndüren ayrı oturum. Kanca: yardımcının belirli anlarda kendiliğinden çalıştırdığı küçük program; hafıza bağlamını o getirir. MCP aracı: yardımcının hafızaya ulaşmak için çağırdığı araç.)

## Proje sahibinin kararları

- 2026-12-07 · "Şimdilik beceri olarak ekle. Sonrasında bunu konsolun içine entegre edebileceğiniz bir özellik üzerine araştırma yapalım."
- 2026-12-08 00:05 · Araştırmanın önerisi sunuldu (üç seçenek, önerilen birleşim, ilk sürümün kapsamı); cevap: "Evet, belgeyi yaz".
- 2026-12-08 00:15 · "Dört soruda da varsayımlarınla devam et" (ana oturumda söylendi; bu belgeyi yazan oturuma o oturum aktardı). Kapsamı yalnız şu dört karardır:
  1. Gemini oturumunun kendi içinde kademelenmesi ertelenir.
  2. Ölçüm kotası: pilot 24 çağrı; asıl ölçüm ayrı onayla.
  3. İşçi varsayılan olarak hafızayı okumaz; `--memory read` ile yalnız okur.
  4. Komutun adı `council delegate`.
- 2026-12-08 00:20 · "Sonda ve pilot ölçümü başlatsın" (ana oturumda söylendi, bu oturuma aktarıldı).
- 2026-12-08 14:47 · "Daha zor işlerle ölç".
- 2026-12-08 15:27 · "Evet, kapat" (soru: "Ölçümü kapatıp Hydrogen'i varsayılan işçi yapalım mı?"). Ölçüm kapandı: asıl ölçüm yapılmayacak. Varsayılan işçi Hydrogen.

## Nasıl işler

```
Yöneten ajan (Claude, Codex ya da Gemini)
        │  council delegate --model hydrogen "<görev>"
        ▼
council delegate ── boş klasör · COUNCIL_WORKER=1 · izin · süre sınırı
        │                         (hafıza işçiye kapalı)
        ▼
agy -p  ──►  Hydrogen (varsayılan) │ Neon (ikinci görüş, zor iş) │ Carbon düşük (biçim işi)
        │
        ▼
Sonuç + karar kaydı (model, süre, belirteç, durum)
        │
        ▼
Yöneten ajan sonucu kendisi denetler
```

### Komut

`council delegate` yerel bir komuttur: `agy`'nin kurulu olduğu bilgisayarda çalışır, sunucuya bağlanmaz. MCP aracı olarak yapılmaz, çünkü hafıza sunucusu uzakta çalışır ve yöneten ajanın bilgisayarındaki `agy`'yi başlatamaz.

Kullanım:

- Tek iş: `council delegate --model hydrogen "<görev>"`
- Görev uzunsa: `--task-file <yol>` ya da görev standart girdiden.
- Birden çok bağımsız iş: `--tasks <dosya.json>` (her satırda model ve görev); işler aynı anda başlar, en çok altı eşzamanlı (07.12'de altı eşzamanlı çağrı sorunsuz çalıştı).

Seçenekler:

- `--model`: `hydrogen` (varsayılan), `neon`, `carbon`. Tam model kimliği de yazılabilir.
- `--effort`: `low` ya da `medium`; varsayılan `hydrogen` ve `carbon` için `low`, `neon` için `medium`. `high` ve üstü yalnız `--allow-high` ile: 07.12 ölçümünde süreyi 2–7 kat artırdı, doğruluğu artırmadı.
- `--timeout`: saniye, varsayılan 180.
- `--dir`: işçinin çalışacağı klasör. Verilmezse komut boş bir geçici klasör açar ve iş bitince siler. Dosya okuyacak ya da yazacak işte yöneten ajan klasörü kendisi verir.
- `--memory read`: işçiye dört salt okunur hafıza aracını açar (aşağıda "İzin"). Varsayılan: hafıza yok.
- `--json`: sonucu tek JSON nesnesi olarak yazar (toplu işte iş başına bir satır).

Komutun yaptıkları, sırayla:

1. `agy`'yi bulur (`PATH`); yoksa ne kurulacağını söyleyip 1 ile çıkar.
2. İşçinin ortamına `COUNCIL_WORKER=1` koyar.
3. `agy --model <kimlik> --output-format json --print-timeout <süre> [--settings <izin>] -p "<görev>"` komutunu işçinin klasöründe çalıştırır.
4. Çıktıyı okur: `response`, `status`, `duration_seconds`, `usage`, `denied_actions`.
5. Karar kaydına bir satır yazar.
6. Cevabı standart çıktıya yazar. Çıkış kodu: 0 başarılı, 2 süre aşımı ya da boş cevap, 3 izin reddi, 1 başka hata.

Komut `COUNCIL_WORKER=1` ortamında çağrılırsa çalışmaz ve nedenini söyler: işçi yeniden işçi başlatamaz.

Komut görevi değiştirmez; sonuna yalnız şu satırı ekler: `Reply with the result only.` İşçi yöneten konuşmayı ve hafızayı görmediği için görevi eksiksiz yazmak yöneten ajanın işidir.

### İşçi anahtarı (kanca)

`council/hook.py` iki durumda "işçi" sayar ve hiçbir şey eklemez (hafıza bağlamı, saat ve oturum satırı, iş sonu sorusu, öğrenme sorusu yok; sunucuya istek gitmez):

1. Ortamda `COUNCIL_WORKER=1` varsa. Claude Code ve Antigravity olaylarının ikisinde de geçerlidir. (Denendi: `agy` komutuna verilen ortam değişkeni kancaya ulaşıyor.)
2. Antigravity olayında `rootConversationId` dolu ve `conversationId`'den farklıysa: bu, Antigravity'nin kendi alt ajanıdır. (Denendi: kancalar alt ajanın içinde de çalışıyor ve iki alan orada farklı.)

Çıktı: Claude Code'da hiçbir şey, çıkış 0. Antigravity'de `{}`. Kancamız Antigravity'de `PreToolUse` olayına kayıtlı değildir ve bu sürümde de olmayacaktır: orada `{}` cevabı araç çağrısını reddettirir (denendi).

İkinci durum bugünkü bir açığı da kapatır: `hook.py` alt ajanı ayırt etmediği için Gemini ile çalışan ajanların (OpenBot'ta Hephaistos) alt ajanları büyük olasılıkla tam oturum başı hafızasını yüklüyor. Canlıda ölçülmedi; sonda ölçer.

`COUNCIL_CONFIG=/nonexistent/…` dolambacı beceriden çıkarılır.

### İzin

Kalıcı izin kuralı yazılmaz. Komut her çağrıda yalnız o çalıştırma için `--settings` verir:

- Varsayılan: hiçbir MCP izni yok. İşçi kendi klasöründe dosya yazabilir ve salt okunur komut çalıştırabilir (`agy`'nin etkileşimsiz kipteki kendi davranışı).
- `--memory read`: `mcp(council/council_search)`, `mcp(council/council_read)`, `mcp(council/council_list)`, `mcp(council/council_context)`. Kural `mcp(<sunucu>/<araç>)` biçiminde yazılır; `mcp(council)` kabul edilir görünür ama araç yine reddedilir.
- Yazan hafıza araçları işçiye hiçbir seçenekle açılmaz: oturum kartını ve iş kaydını yöneten ajan yazar.
- `--dangerously-skip-permissions` hiçbir yolda kullanılmaz.

İzni kancadan vermek denendi ve olmadı: kanca `decision: allow` ve `permissionOverrides` döndürdü, etkileşimsiz kipte çağrı yine reddedildi. İzin yalnız kuralla verilebiliyor.

### Yöneten oturuma not

Claude Code oturumunun başında, model kademesi notunun ardından kısa bir blok eklenir. Koşul: `agy` bu bilgisayarda bulunuyor ve özellik kapalı değil. Metin kancadaki öteki yönergeler gibi İngilizcedir; en çok 600 karakter (oturum başı bağlamı 10.000 karakter sınırına yakın, bkz. `2026-11-30-openbot.md`). Taslak:

```
[Gemini workers] Independent pieces of work may also go to a Gemini model:
council delegate --model hydrogen|neon|carbon "<task>" (--tasks file.json for several at once).
- hydrogen: default worker (search, reading, summaries, well-specified code). neon: a second
  opinion or harder reasoning. carbon: format conversion only.
- The worker sees neither this conversation nor the memory. Write the task whole; no personal data.
- Check the result yourself. Run `agy usage` first: the quota drains fast.
```

Antigravity (Gemini) oturumuna bu sürümde not eklenmez; orada komut yine çalışır, yöneten ajan onu beceriden öğrenir.

### Kayıt ve rapor

Her çağrı, model kademesinin karar kaydına (`~/.council/state/delegation.jsonl`) tek satır yazar: zaman, `kind: "gemini"`, çağıran oturumun kimliği (ortamdan okunabiliyorsa), model, çaba, durum, süre, girdi/çıktı/düşünme belirteçleri, izin reddi. Görevin metni ve cevap yazılmaz.

`council delegation report` bu satırları ayrı bir bölümde gösterir: model başına çağrı sayısı, başarı oranı, ortalama süre, belirteç toplamı, süre aşımı ve izin reddi sayısı. Fiyat karşılığı gösterilmez (abonelik; liste fiyatı tablosu yok). Var olan Claude bölümü `kind` alanı olan satırları saymaz.

### Ayar

`~/.config/council/config.json` içinde `"gemini_workers"`: `"on"` (varsayılan; `agy` yoksa kendiliğinden etkisiz) ya da `"off"` (not eklenmez, komut çalışmayı reddeder). İşçi anahtarı ayardan bağımsızdır, her zaman çalışır.

## Model kademesinden ne taşınır

Claude'daki özellik üç parçadır: oturum başı notu, alt ajan çağrısında modeli bir alt kademeye çeken kanca, karar kaydı ile rapor.

- **Taşınan:** oturum başı notu (kısa hâliyle), karar kaydı, rapor.
- **Taşınmayan, "bir alt kademe" sırası:** Neon, Carbon ve Hydrogen arasında ölçülmüş bir kalite sırası yok. 07.12 ölçümünde orta çabada üçü de yedi işin yedisini çözdü; ayrılan yalnız hız ve davranıştı.
- **Taşınmayan, kancayla zorlama:** teknik olarak mümkün (aşağıda), ama bu sürümde yapılmıyor.

### Ertelenen seçenek: Gemini oturumunun kendi içinde kademelenmesi

Antigravity'nin kendi alt ajan aracı var (`invoke_subagent`) ve kanca onu görüp değiştirebiliyor. 08.12.2026'da `agy` 1.5.25 ile denendi:

- Kanca girdisinde ana modelin adı hazır geliyor (`modelName`).
- `PreToolUse` kancası `overwrite: {"Model": …}` ile alt ajanın modelini değiştirdi; alt ajan gerçekten o modelle çalıştı; ana ajan sonuçta argümanın kancaca değiştirildiği notunu gördü.
- Seçilebilen adlar yalnız dört tane ve gerçek karşılıkları: `flash_lite` → `gemini-3.5-flash-lite`; `flash` → `gemini-4-hydrogen-tiered-high`; `pro` → `gemini-4-hydrogen-tiered-xhigh`; boş ya da `inherit` → ana modelin aynısı.

Ertelenmesinin nedenleri: bu yolla Neon ve Carbon seçilemiyor, çaba ayarlanamıyor; `flash` yüksek çaba demek, ki ölçümde süreyi uzatıp doğruluğu artırmadı; kanca `PreToolUse`'ta açık bir karar vermek zorunda (`{}` reddettiriyor), yani izne dokunuyor. Sınama takımı modeller ve çaba düzeyleri arasında fark gösterirse ayrı bir tasarımla ele alınır.

### Kullanılmayan hazır araçlar

- **Orkestratör modelleri** (`gemini-pro-orchestrator`, `-neon`, `-argon`): iş dağıtmıyor. Denenen `-neon` aynı konuşmada önce Neon (yüksek çaba) ile plan yaptı, sonra Hydrogen (yüksek çaba) ile uyguladı.
- **`swarm`** (ortak ileti panosu üstünden çalışan işçiler) ve **`run_workflow`** (Python betiğiyle ajan dağıtma): denenmedi, yalnız belgeleri okundu. `swarm` kendi belgesinde ön izleme ve kotayı çok harcayan bir araç olarak tanımlanıyor.

## Kapsam dışı (bu sürümde yapılmayacak)

- Antigravity alt ajanlarında model zorlaması ve Gemini oturumuna dağıtım notu.
- `swarm`, `run_workflow`, orkestratör modelleri.
- Sunucu tarafında değişiklik; OpenBot ajanlarının ayarlarına dokunmak. (Yenilenen `hook.py` OpenBot'a ancak ayrı onayla, `council openbot connect` ile gider.)
- Gemini dışındaki işçiler (`agy` listesindeki Claude ve GPT modelleri, `claude -p`, Codex).
- İşçinin hafızaya yazması.
- Panelde gösterim.
- Yüksek çaba düzeylerinin varsayılan olması.

## Olmaması gerekenler

- İşçinin kişisel hafıza bağlamını habersiz yüklemesi.
- İşçi cevabında "hafızaya erişilemiyor" notunun görünmesi.
- Kalıcı izin kuralının kullanıcıya sorulmadan yazılması.
- İşçinin başka işçi başlatması.
- İşçi anahtarının, işçi olmayan bir oturumda hafızayı kesmesi.
- Komutun kotayı habersiz tüketmesi: toplu işte başlamadan kaç çağrı yapılacağı yazılır.
- Model kademesi raporundaki Claude sayılarının değişmesi.

## Sonda (yapımın ilk işi)

Kod yazılmadan önce, boş bir geçici klasörde ve düşük çabayla doğrulanır; sonuçlar bu belgeye yazılır. En çok 10 çağrı.

1. Kullanıcı düzeyindeki kanca (`~/.gemini/config/hooks.json`) `COUNCIL_WORKER=1` ile çalıştırılan `agy -p` çağrısında değişkeni görüyor mu. (Proje düzeyindeki kancada görüldü; kullanıcı düzeyinde bakılmadı.)
2. Anahtar açıkken işçinin girdi belirteci, anahtarsız çağrıya göre ne kadar düşüyor (beklenen: yaklaşık 5.500).
3. Gemini alt ajanı bugün gerçekten oturum başı hafızasını yüklüyor mu (kullanım kaydında `start` satırı).
4. `--settings` ile verilen dört okuma izni tek çağrıda çalışıyor mu; yazan bir araç reddediliyor mu.
5. Süre aşımında ve izin reddinde `agy`'nin çıkış kodu ve JSON çıktısı ne (`status`, `denied_actions`, boş `response`).
6. Çağıran oturumun kimliği işçi sürecinin ortamından okunabiliyor mu (Claude Code ve Antigravity'de).

Sonda bir maddeyi çürütürse o parça yeniden tasarlanır ve proje sahibine bildirilir.

## Sınama takımı

07.12'deki yedi iş modelleri ayıramadı: fazla kolaydı. Yeni takım `bench/gemini/` altında yaşar ve işçileri `council delegate` ile çalıştırır (ayrı betik yok).

- **İşler (yaklaşık 20):** hepsinin cevabı makineyle denetlenir.
  - Gizli testli, birden çok dosyaya dokunan hata düzeltme (puan: geçen test sayısı).
  - Her çalıştırmada tohumla yeniden üretilen, tek cevaplı mantık ve kısıt bulmacaları (ezber olmasın).
  - Dikkat dağıtıcılı uzun metinden çıkarma ve sayma.
  - Çok kısıtlı biçim işleri (doğrulayıcı betikle).
  - Bu depodaki gerçek eski hatalar: düzeltmeden önceki commit, o gün düşen test.
- **Pilot (onayla):** en zor 8 iş × 3 model × 1 tekrar = 24 çağrı. Hepsinin geçtiği ya da hepsinin kaldığı iş atılır; hedef, orta modelin %40–70 geçtiği işleri bulmak.
- **Asıl ölçüm (ayrı onayla):** kalan işler × 3 model × 3 tekrar, kota pencerelerine yayılarak. Ayrıca Hydrogen için düşük ve orta çaba yan yana.
- **Okuma kuralı:** iki model arasındaki fark, aynı modelin üç tekrarı arasındaki oynamadan büyükse sayılır. Rapor geçme oranını, süreyi ve belirteci verir.
- **Fark çıkmazsa:** "varsayılan işçi en hızlı olan, Hydrogen" kararı kesinleşir; bu da geçerli bir sonuçtur ve ertelenen kademelenme seçeneği kapanır.

Kota: 07.12'de yaklaşık 50 çağrı beş saatlik sınırın %27'sini harcadı. Her aşamadan önce `agy usage` okunur ve tahmini pay söylenir.

## Ölçüm ve "tamam" ölçütü

1. **Anahtar (kesin).** Testlerde: `COUNCIL_WORKER=1` ile her olayda kanca hiçbir bağlam üretmez ve ağa çıkmaz; Antigravity alt ajanı olayında da öyle; anahtarsız kök oturumda davranış bugünküyle aynıdır. Canlıda: 20 işçi çağrısında cevapta hafıza notu 0, işçi başına kullanım kaydında `start` satırı 0.
2. **Komut.** 20 gerçek çağrıda izin reddi 0 (izin istenmeyen işlerde), her çağrının kayıtta bir satırı var, süre aşımı doğru çıkış koduyla bildiriliyor.
3. **Kullanım (iki hafta).** Yöneten ajan Gemini işçisine iş verdiğinde komutu kullanıyor, elle `agy` kurmuyor; proje sahibinin "bunu Gemini'ye vermemeliydin" ya da "vermeliydin" düzeltmeleri kurala yazılıyor ve aynı düzeltme tekrarlanmıyor.
4. **Sınama takımı.** Pilot çalıştı ve sonucu yazıldı: ya ayıran işler bulundu ya da "fark yok" kararı verildi.

Dördü de tutmadan özellik "tamam" sayılmaz. Tutmayan ölçüt düşürülmez; neden aranır.

## Değişecek dosyalar

- `council/delegate.py` (yeni): komutun mantığı.
- `council/cli.py`: `delegate` alt komutu.
- `council/hook.py`: işçi anahtarı; Claude oturumuna "[Gemini workers]" bloğu; bölüm başlıkları düzenli ifadesine yeni başlık.
- `council/delegation.py`: raporda Gemini bölümü; Claude sayımında `kind` alanlı satırların atlanması.
- `tests/test_delegate.py` (yeni), `tests/test_antigravity.py`, `tests/test_delegation_hook.py`, `tests/test_delegation_report.py`.
- `bench/gemini/` (yeni): işler, denetleyiciler, çalıştırıcı.
- `docs/kurulum.md`, `docs/setup.md`, README'ler: tek satır.
- Beceri notu (`gemini-modellerini-agy-ile-isci-olarak-calistirma…`): adımlar komuta göre yenilenir.

## Aşamalar

1. Sonda.
2. Kancada işçi anahtarı; testler. Mac'teki kancaya konması (onay).
3. `council delegate`, karar kaydı, rapor bölümü; testler (Linux, macOS, Windows; `agy` olmayan sistemde komut açıklayıp çıkar).
4. Yöneten oturuma not; becerinin yenilenmesi.
5. Sınama takımı ve pilot (onay; kota harcar).
6. İki haftalık kullanım.
7. `main`'e birleşme ve yayın (onay). Yenilenen kancanın sunucuya ve OpenBot'a konması ayrı onayla.

## Sınırlar

- İşi Gemini'ye verip vermeme kararı yöneten modelindir; not yönlendirir, garanti etmez.
- `agy`'nin etkileşimsiz kipteki çıktı biçimi ve izin davranışı sürümle değişebilir (denenen sürüm 1.5.25). Komut tanımadığı çıktıyı hata olarak bildirir, tahmin etmez.
- Mac'teki `agy`, OpenBot'un indirdiği Antigravity'yi çalıştıran bir kabuktur; OpenBot güncellenince yol değişir, kabuk en yeni sürümü kendisi bulur.
- Kota aboneliğe bağlıdır ve hızlı erir; komut kotayı sınırlamaz, yalnız çağrı sayısını bildirir.
- Bir Gemini işçisi işi yöneten model kadar iyi yapmayabilir; karşılığı yöneticinin denetimi ve sınama takımıdır.
- Model önerileri (Hydrogen varsayılan, Neon ikinci görüş, Carbon biçim işi) tek bir ölçüme dayanır; kalite sıralaması değildir.

## Açık

Açık soru kalmadı: dördü de 2026-12-08 00:15'te karara bağlandı ("Proje sahibinin kararları"). Bekleyen onaylar: sondanın ve kodun başlaması, GitHub'a gönderme, pilot ölçüm.

## Yapım sırasında değişenler

- **2026-12-08 · İşçi anahtarı yazıldı (aşama 2).** `council/hook.py` içinde `worker()`: ortamda `COUNCIL_WORKER` tam olarak `1` ise, ya da Antigravity olayında `rootConversationId` dolu ve `conversationId`'den farklıysa oturum işçidir. İşçide Claude Code'a hiçbir şey yazılmaz, Antigravity'ye `{}` yazılır; hafızaya istek gitmez, durum dosyası açılmaz. Metinden ayrılan tek yer: Claude Code işçisinin kendi alt ajan çağrılarında model tavanı (`PreToolUse`) çalışmaya devam eder; tavan hafıza değil harcama korumasıdır (Claude'un kararı). Testler `tests/test_worker_switch.py` (21 test; iki koşul ayrı ayrı bozulunca 6 ve 3 test düşüyor). Bütün paket Mac'te 884 geçti / 4 atlandı / 1 xfail. Kanca hiçbir kuruluma konmadı (Mac, sunucu, OpenBot ayrı onayla).

## Sonda sonuçları

2026-12-08 00:30, `agy` 1.5.25, yedi çağrı (altısı Hydrogen düşük çaba, biri Neon orta), boş geçici klasör, olayları kaydeden bir deneme kancasıyla. Beş saatlik kota %68'de kaldı. Hafızaya iki deneme oturumu düştü (kimlikleri `ef172fca`, `2d0f954c` ve alt ajanı `a5510782` ile başlar); kullanım sayılarından düşülür.

1. **Ortam değişkeni kancaya ulaşıyor.** `COUNCIL_WORKER=1` ile başlatılan çağrıda kanca değişkeni gördü. Kullanıcı düzeyindeki kanca için kanıt dolaylı: aynı yolla verilen `COUNCIL_CONFIG` o kancanın davranışını değiştiriyor (2. madde).
2. **Hafızanın işçiye yükü 5.532 belirteç.** Aynı tek sözcüklük görev: hafıza açıkken 17.033 girdi belirteci, kesikken 11.501. Anahtar bu farkı ve "erişilemiyor" notunu kaldırır.
3. **Gemini alt ajanı bugün hafızayı yüklüyor: doğrulandı.** Alt ajan kendi bağlamındaki `COUNCIL session=…` satırını, kendi oturum kimliğiyle okudu. Yani her alt ajan ayrı bir oturum açıyor ve oturum başı bağlamını alıyor. İşçi anahtarının ikinci koşulu (kök konuşmadan farklı kimlik) bunu kapatır.
4. **İzin araç başınadır ve tek bir ret bütün cevabı siler.** Dört okuma kuralıyla `council_search` ve `council_list` çalıştı. Kural listesinde `council_list` yokken aynı görev: `status` yine `SUCCESS`, çıkış kodu 0, ama `response` boş ve `denied_actions` dolu. Komut bu durumu başarı saymamalı (çıkış 3) ve hangi iznin eksik olduğunu yazmalı. Yazan bir araç kasıtlı olarak denenmedi (reddedilmezse hafızaya yazardı); kural listesinde olmayan salt okunur araçla sınandı.
5. **Süre aşımı:** çıkış kodu 3, JSON'da `status: "ERROR"` ve `error: "print timeout after 4s…"`, hata çıktısında `AGY_ERROR` satırı (`status: DEADLINE_EXCEEDED`, `reason: print_timeout`). **İzin reddi:** çıkış kodu 0, `status: "SUCCESS"`, boş `response`, `denied_actions`. Komut ikisini `status`'a değil bu alanlara bakarak ayırır.
6. **Çağıranın kimliği:** Antigravity'de işçi süreci `ANTIGRAVITY_CONVERSATION_ID` değişkenini okuyabiliyor (etkileşimsiz kipte `printenv` çalıştı). Claude Code'da oturum kimliği ortamda yok; karar kaydında bu alan boş kalır ya da `--session` ile verilir.

Tasarımı değiştiren tek madde 4'tür: "Komut" bölümündeki çıkış kodları buna göre okunur (boş cevap + `denied_actions` → 3).

## Pilot sonuçları

2026-12-08 00:32–00:46, `agy` 1.5.25. Takım `bench/gemini/` (8 iş, özdenetim 177 denetim / 0 hata), tohum 20261208, tek tekrar, orta çaba, altı eşzamanlı çağrı, iş başına süre sınırı 240–360 sn. 8 iş × 3 model = 24 çağrı.

| Model (orta çaba) | Geçen | Ortalama süre | Belirteç |
|---|---|---|---|
| Hydrogen | 8/8 | 39 sn | 374 bin |
| Neon | 8/8 | 93 sn | 360 bin |
| Carbon | 7/8 | 174 sn | 477 bin |

- **Kalite farkı çıkmadı.** 24 çağrının 23'ü tam puan. Tek kayıp Carbon'un `fix_ledger` işinde süre sınırına takılması (dosyalar düzeltilmeden kaldı: 7/14 gizli test); bu bir hız kaybıdır, yanlış cevap değil. Sekiz işin yedisi "hepsi geçti".
- **Hız farkı açık ve tutarlı:** her işte sıra Hydrogen, Neon, Carbon. Carbon, Hydrogen'in yaklaşık 4,5 katı sürdü.
- **Zorluk hedefi tutmadı.** Hedef, güçlü modelin işlerin yarısını geçmesiydi; üçü de neredeyse hepsini geçti. Bu takım da modelleri kalitede ayıramıyor.
- **Kota bedeli beklenenden yüksek:** beş saatlik sınır %68 → %18, haftalık sınır %91 → %79. Yani 24 orta çabalı zor iş beş saatlik hakkın yarısını harcadı. Asıl ölçüm (kalan işler × 3 model × 3 tekrar) bu bedelle birkaç kota penceresi ister.
- **Bakılmayan:** işçilerin kod çalıştırıp çalıştırmadığı (istemde yasaktı; izin reddi kaydı yok, ama adım dökümü tutulmadı). Tek tekrar olduğu için tekrarlar arası oynama ölçülmedi.

**Okuma (Claude'un değerlendirmesi; karar proje sahibinin):** "Sınama takımı" bölümündeki "fark çıkmazsa" kuralı işliyor: varsayılan işçi en hızlı olan Hydrogen'dir; Neon ikinci görüş için kalır; Carbon'un orta çabada bir üstünlüğü görülmedi. Asıl ölçümü bu takımla çalıştırmak kota harcar ve yeni bilgi getirmesi beklenmez. Modelleri ayırmak yine istenirse yol, daha zor işler (bu depodaki gerçek eski hatalar, daha uzun çok adımlı işler) ve düşük çaba ile karşılaştırmadır.

## Zor takım sonuçları

2026-12-08 14:50–15:22, `agy` 1.5.26. Proje sahibinin kararı (2026-12-08 14:47): "Daha zor işlerle ölç". Takım `bench/gemini/` içindeki zor küme (`--set hard`, 6 iş; özdenetim 295 denetim / 0 hata): bu deponun geçmişinden iki gerçek hata düzeltmesi (`6ac5f4a`, `72d6f25`), 9 dosyalı altı hatalı bir stok motoru (30 gizli test), 6×6 kafes bulmacası, 3.130 satırlık üç akışlı hesap takibi, 22 kısıtlı çıktı dosyası. Tohum 20261208, tek tekrar, süre sınırı 600 sn, altı eşzamanlı çağrı. 6 iş × 4 ayar = 24 çağrı. Ham veri: `bench/gemini/results/hard-2026-12-08.jsonl`.

| Model ve çaba | Geçen | Ortalama süre | Belirteç |
|---|---|---|---|
| Hydrogen, orta | 6/6 | 86 sn | 658 bin |
| Neon, orta | 6/6 | 188 sn | 745 bin |
| Hydrogen, düşük | 5/6 | 50 sn | 450 bin |
| Carbon, orta | 4/6 | 334 sn | 1.127 bin |

- **Hydrogen ile Neon orta çabada yine ayrışmadı:** ikisi de altı işin altısını tam çözdü. Neon iki kattan fazla sürdü.
- **Çaba düzeyi ilk kez fark gösterdi:** Hydrogen düşük çabada uzun hesap takibinde 6 alanın 4'ünü doğru verdi; öteki beş işi tam çözdü.
- **Carbon'un iki kaybı kalite ölçümü sayılmaz.** Biri izin reddi: gerçek hata işinde bir dosya okuması (`read_file`) reddedildi, cevap boş geldi ve dosyalar düzeltilmedi (sondanın 4. maddesindeki davranış). Öteki kota: son çağrısı "Individual quota reached" hatasıyla kesildi. Çözdüğü dört işte tam puan aldı, ama en yavaş ve en çok belirteç harcayan oydu (iki işte 559 ve 595 sn, sınırın hemen altında).
- **İşçiler kod çalıştırmadı:** 24 oturum kaydında araç çağrıları `read_file` 246, `edit_file` 36, `write_file` 4, `update_steps` 4; `run_command` 0.
- **Kota bedeli:** beş saatlik sınır %100 → %1, haftalık sınır %76 → %49. İki ölçüm birlikte (48 çağrı) haftalık hakkın yaklaşık %39'unu harcadı.
- **Sınırlar:** tek tekrar (aynı modelin tekrarları arasındaki oynama ölçülmedi); gerçek hata işleri her çalıştırmada aynı ve depo herkese açık (işçilerin web araması yaptığı görülmedi: kayıtlarda `search_web` yok); zorluk hedefi (yarısının geçilmesi) yine tutmadı.

**Karar (proje sahibi, 2026-12-08 15:27):** ölçüm kapandı, varsayılan işçi Hydrogen. Aşağıdaki ayrıntı Claude'un değerlendirmesidir.

**Değerlendirme:** bu depodaki işlerin zorluğunda Hydrogen ile Neon arasında kalite farkı ölçülemiyor; ayıran hız ve çaba düzeyi. Varsayılan işçi Hydrogen: kısa ve iyi tarifli işte düşük çaba, uzun çok adımlı takipte orta çaba. Neon yalnız ikinci görüş için. Carbon işçi olarak önerilmez: yavaş, pahalı ve bir işte izin reddine takıldı. Daha fazla ölçüm kota bedeline değmez; asıl ölçümden vazgeçilmesi ve ertelenen kademelenme seçeneğinin kapatılması önerilir.

## Araştırmada denenenler (2026-12-08, `agy` 1.5.25)

Yedi çağrı, düşük çaba, boş geçici klasör, olayları kaydeden bir deneme kancasıyla; beş saatlik kota %69 → %68. Hafıza kancası bu çağrılarda `COUNCIL_CONFIG` dolambacıyla kesikti.

1. Alt ajan araçlarının parametreleri modelden soruldu, sonra kanca kaydıyla doğrulandı: `invoke_subagent` (`TypeName`, `Role`, `Prompt`, `Model`, `Workspace`).
2. `PreToolUse` kancası `{}` döndü: iki alt ajan çağrısı da "tool call denied by pre-tool hook" ile reddedildi.
3. Kanca `decision: allow` ve modelsiz çağrıya `overwrite: {"Model": "flash_lite"}` döndü: ikisi de çalıştı; alt ajanların kancasındaki `modelName` `gemini-4-hydrogen-tiered-high` (`flash`) ve `gemini-3.5-flash-lite`.
4. `pro` ve `inherit`: `gemini-4-hydrogen-tiered-xhigh` ve ana modelin aynısı (`gemini-4-hydrogen-low`).
5. Kanca izniyle MCP çağrısı: reddedildi, cevap boş.
6. `gemini-pro-orchestrator-neon`: `gemini-4-neon-high` plan, `gemini-4-hydrogen-high` uygulama; alt ajan yok.
7. Beşincinin `permissionOverrides` ile yinelenmesi: yine reddedildi (`denied_actions: mcp`).
