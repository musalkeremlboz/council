# Kancasız uygulamalar: Claude Duet ve Claude uygulaması

**Durum:** onaylandı. Proje sahibi yönü ve tasarımı sohbette gördü; 2026-12-14 11:27, "Şimdi başla". Bu belge o tasarımın yazılı hâlidir; ayrıntı kararları ("Claude'un kararı" diye işaretli) uygulayana aittir.

## Niyet

Proje sahibi üç uygulama kullanıyor: Claude Code, OpenBot ve Claude Duet. Modeller Claude ve Gemini. İstediği: hangisini açarsa açsın, bir şey söylemeden aynı hafıza, aynı kurallar, aynı pano.

Claude Code ve OpenBot ajanları (Claude ve Gemini) buna kancalarla ulaşıyor: kanca, oturum açılınca kendiliğinden çalışan küçük betiktir; hafızayı yükler, oturuma kimlik verir, iş bitince kaydı hatırlatır, panoya canlı işaret gönderir. Claude Duet'te ve Claude uygulamasında (web, telefon, masaüstü sohbeti) kanca yok; bunlar hafızaya yalnız bağlayıcıyla (MCP adresi) bağlanır. Bugün bu uygulamalarda:

| | Kancalı uygulamalar | Kancasız uygulamalar |
|---|---|---|
| Hafıza kendiliğinden yüklenir | evet | model `council_context` çağırırsa |
| İş bitince kayıt hatırlatılır | evet | hayır |
| Panoda canlı görünür | evet | hayır (kâğıt açılır, iki dakika sonra "durdu" görünür) |
| Hafıza uygulamayı tanır | evet | hayır |

İkinci niyet, Duet'in rolü: uzman değil, "ön büro". Sahibin tek kapısı olur; hatırlatır, ajanların sahipten beklediği soruları sorar ve cevabı geri taşır, özet verir. Ajanlar Duet'e doğrudan yazamaz; aradaki posta kutusu hafızanın kendisidir.

## Hedefler

1. Kancasız bir uygulama kendini tanıtabilir; hafıza ona kancanın söyleyeceklerini söyler.
2. Kendini tanıtan uygulamanın oturumu, hafızayı kullandığı sürece panoda çalışıyor görünür.
3. Bir oturumun panodaki sorusunu başka bir oturum (ön büro) sahibin cevabıyla kapatabilir; soran oturum cevabı bir sonraki mesajında bir kez görür.
4. Duet kanalının yönergesine yapıştırılacak metni bir komut verir.

## Hedef dışı

- `council delegate` (Gemini işçileri): ayrı iş, `2026-12-08-gemini-iscileri.md`.
- Duet'in ayarlarını dışarıdan yazmak: uygulamanın verisi işletim sistemi tarafından korunuyor. Yapıştırmayı sahip yapar.
- Pano sayfasında değişiklik. Sayfaya giden veri aynı kalır.
- Gemini modelleri için "bir alt kademe" kuralı: 08.12 ölçümünde aralarında kalite sırası çıkmadı.
- Oturum başı yönergesini (`INSTRUCTIONS`) uzatmak: her oturumun bütçesinden yer.

## Başarısızlık sayılacaklar

- Kancalı oturumların davranışının değişmesi (bir satır fazla bağlam bile).
- Pano kapalıyken sunucunun bugünkünden farklı davranması.
- Bir cevabın sayfaya, başka bir oturuma ya da iki kez gitmesi.
- Canlı işaretin bir araç çağrısını yavaşlatması ya da düşürmesi.

## Yaklaşımlar

Sorun: sunucu, bağlayıcıdan gelen çağrının hangi uygulamadan geldiğini bilmiyor.

- **A. Uygulama kendini söyler (seçilen).** `council_context` çağrısına `app` alanı. Bağlayıcının ne gönderdiğine bağlı değil; bugün denenebilir. Bedeli: modelin alanı doldurması gerekir; doldurmazsa bugünkü davranış sürer.
- **B. Sunucu, bağlantının kendini tanıttığı addan (MCP `clientInfo`) okur.** Model iş birliği gerekmez. Ama Claude uygulamaları hafızaya aynı arka uçtan bağlanır; adın uygulamaya göre değiştiği doğrulanmadı. Doğrulanırsa A'nın yanına yedek olarak eklenebilir.
- **C. Uygulama başına ayrı adres (`/mcp/duet`).** Bağlayıcılar hesaba bağlı: iki adres her uygulamada birden görünür, hangisinin kullanılacağı yine modele kalır. Elendi.

## Tasarım

### 1. Uygulamanın kendini tanıtması

`council_context(query="", session_id="", app="")`. Tanınan değerler:

| `app` | Uygulama | Panodaki ev sahibi adı |
|---|---|---|
| `duet` | Claude Duet | `duet` |
| `claude` | Claude uygulaması (web, telefon, masaüstü sohbeti) | `claude-app` |

Tanınmayan ya da boş değer yok sayılır; cevap bugünküyle aynıdır. Aracın açıklaması alanı ne zaman dolduracağını söyler (yönerge metni uzamaz).

Tanınan değerde cevap, zaman damgasından hemen sonra bir `[App]` notu taşır. Kancanın söyleyeceklerinin kısası:

- İş sonunda kimse hatırlatmayacak: anlamlı bir iş bitince `council_session`, ilgili konu, sonra `council_log` (`agent` = uygulamanın adı).
- Pano açıksa: gerçek işte kâğıt aç, sahibin cevabını beklerken `ask`, bitince `finish`.
- Yalnız `duet`: kanal yönergesi, rutinler ve hatırlatma saatleri uygulamada kalır; sahibin söylediği, kararı ve düzeltmesi hafızaya yazılır. Bir hatırlatma içeriğini her seferinde nottan okur, önceki sohbetten değil. Ön büro: bekleyen sorular `council_board_read` ile görülür, sahibin cevabı `council_board(action="answer")` ile yazılır.

Sunucu oturumun uygulamasını oturum kimliğinin ilk sekiz hanesiyle hatırlar: bellekte (sınırlı bir sözlük) ve pano açıksa panonun canlı satırındaki ev sahibi adında. Sunucu yeniden başlarsa pano satırından geri okunur; pano kapalıysa hatırlamaya gerek yoktur (2. parça panoya aittir).

### 2. Panoda canlı görünme

`HOSTS` listesine `duet` ve `claude-app` eklenir (kanca tarafındaki eş liste de).

Kendini tanıtmış bir oturumun her hafıza çağrısı panoya bir işarettir: aile `claude`, ev sahibi yukarıdaki ad, iş türü çağrıya göre:

| Çağrı | İş türü |
|---|---|
| `council_context`, `council_board` | `think` |
| `council_search` | `search` |
| `council_read`, `council_list` | `read` |
| yazan araçlar (`council_write`, `_edit`, `_session`, `_log`, `_skill`, `_rule`, `_skill_feedback`, `_unlearn`) | `write` |

İşaret yalnız oturum kimliği verilen çağrılarda gider (`council_list`, `council_write`, `council_edit` kimlik almıyor; onlara `session_id` alanı eklenmez, işaret gitmez: Claude'un kararı, araç imzaları büyümesin). İşaret, kâğıdı olmayan oturumda yalnız canlı satırı günceller; kâğıt `council_board(action="start")` ile açılır. İşaretin hatası kayda yazılır, çağrıyı etkilemez. Kancalı oturumlara (uygulaması tanınmayan) işaret gönderilmez: onların işaretini kanca gönderir.

"Durdu" işareti yok: iki dakika çağrı gelmeyince pano kâğıdı zaten durmuş gösterir.

### 3. Soruya başka oturumdan cevap

`council_board(action="answer", paper=<kâğıt kimliği>, answer=<metin>, agent=<cevabı taşıyan>, session_id=<taşıyanın kimliği>)`.

- Kâğıt yoksa ya da soru beklemiyorsa okunur bir hata döner.
- Cevap ayrı bir tabloda tutulur: kâğıt, soran oturum, soru, cevap, taşıyan, zaman, teslim edildi mi. Cevap en çok 1000 karakter.
- Kâğıt soru beklemekten çıkar (bir işaretin yaptığı gibi: durum `working`, soru boş). Sonra sessiz kalınca sayfa onu durmuş gösterir. Yeni durum eklenmez; sayfa değişmez.
- Soran oturum cevabı bir kez alır: bir sonraki `/api/context` cevabında (kanca yolu, iki kipte de) ya da `council_context` cevabında, `[Board] The owner answered your question through <taşıyan>: <soru> → <cevap>` satırıyla. Teslim edilen bir daha gönderilmez. Yedi günde teslim edilmeyen silinir.
- Sayfaya giden veride (`council_board_read`) cevap yoktur; bekleyen soru zaten vardır ve ön büro onu oradan okur.

Cevabı soran oturum hiç dönmeyebilir (oturum kapanmış olabilir). Bu yüzden ön büro metni, cevabı ayrıca projenin notuna ya da konusuna yazmayı söyler; projenin bir sonraki oturumu oradan okur.

### 4. `council duet`

`council duet [PROJE] [--lang tr|en]`: Duet kanal yönergesine yapıştırılacak metni basar. Sunucuya bağlanmaz, hiçbir şey yazmaz.

- `PROJE` yoksa ön büro metni: rol, bekleyen soruları okuma ve cevabı yazma, hatırlatmaların nottan okunması, uzman işinin uzmanda kalması.
- `PROJE` varsa o projenin kanal metni: hangi klasörün okunacağı, kaydın nereye yazılacağı.
- Metin düz yazıdır: biçimlendirme, bağlantı ve dosya uzantısı yok (Duet yönerge kutusu bunları kabul etmiyor). Tarih ve saat yazılmaz; metin notta yazana gönderme yapar.
- Her iki metin de `council_context` çağrısında `app` alanına `duet` yazmayı söyler.
- Varsayılan dil İngilizce (komutların dili); `--lang tr` Türkçe.

### 5. Belgeler

- `README.md`, `README.en.md`: "desteklenen yardımcılar" tablosuna Duet satırı. Araç adı yalnız bu bölümde geçer.
- `docs/kurulum.md`, `docs/setup.md`: "claude.ai'yi ve telefonu bağla" bölümüne Duet ve `council duet`.

## Uygulayana kalanlar

- `[App]` notunun ve iki Duet metninin tam sözleri; kısa tutulur.
- Bellekteki sözlüğün sınırı ve cevap tablosunun şeması.
- Kanca tarafındaki ev sahibi listesinin sunucudakiyle aynı kaldığını denetleyen test var mı; yoksa eklenir.
- README ve site testlerinin (içerik denetimleri) yeni satırla geçmesi.
