# Yardımcılar birlikte çalışırken · 0.8.0

COUNCIL sizden onay istemez ve açmanız gereken bir ekranı yoktur. Yardımcılar notları kendileri kaydeder. Silme, yayınlama ve projenin yönünü değiştirme gibi kararları size konuştuğunuz oturumda yazıyla sorarlar, siz de orada yanıtlarsınız.

## 0.8.0 ile değişenler

- Hafızaya boş bir bağdaştırıcı rafı gelir: `bagdastirici-rafi.md`. Kapalı tuttuğunuz bağdaştırıcıları "Kapalı duranlar" başlığının altına yazarsınız ya da yardımcınıza yazdırırsınız.
- Yazdıklarınız her oturumun başında tek satırla (en çok 400 karakter) hatırlatılır. İş birini gerektirince yardımcı açmak için size sorar. Raf boşken bu satır çıkmaz.
- COUNCIL bağdaştırıcıları kendisi açıp kapatmaz. Uygulamasında bunun aracı olmayan yardımcı, hangisini açacağınızı söyler.
- Raf, ana notlar gibi korunur. Öbür notlarınızda hiçbir şey değişmez.

## 0.7.1 ile değişenler

- Mesajınızla yalnız uzaktan ilgisi olan notlar eklenmez. Hafıza büyüdükçe bir iki gündelik sözcüğün tutması bir notu getirmeye yetiyordu. Artık not ya güçlü eşleşmeli ya da mesajdaki asıl sözcüklerin çoğunu içermelidir.
- Notlar yalnız sizin yazdığınız sözlerle aranır. OpenBot'un mesajın başına eklediği satırlar ve WhatsApp açıklamaları aramaya katılmaz. Bir alt yardımcının raporu geldiğinde not eklenmez.
- Yardımcı isterse her notu yine `council_search` ile bulur. Notlarda hiçbir şey değişmez.

## 0.7.0 ile değişenler

- Becerilere bir kütüphaneci bakar. Toplam 120, bir projede ya da genel rafta 40 beceri olabilir. Dolu rafa kendiliğinden yeni beceri yazılmaz. Siz açıkça isterseniz yazılır ve rafın dolduğu söylenir.
- Mesajınıza iki yerine tek beceri önerilir. İkincisi ancak birinciye yakın uyuyorsa gelir.
- 60 gün açılmayan, işe yaradığı bildirilmeyen ve düzeltilmeyen tarif depoya (`skills/retired/`) iner ve size söylenir. Süre bu sürümün kurulduğu günden başlar. Kritik işaretli beceriler, dersler ve kalıcı yaptığınız konular yerinde kalır.
- `council_librarian` aracı rafların durumunu bildirir, becerileri birleştirir, depoya kaldırır ve geri getirir. Birleştirilen becerinin eski adresi yenisini gösterir. `council check skills` aynı raporu komut satırında basar.
- Hiçbir beceri silinmez.

## 0.6.0 ile değişenler

- İzleme paneli ve Atölye ekranı kaldırıldı. `council panel` ve `council workshop` komutları artık yok.
- Proje izinleri ve yeni beceri onayı kaldırıldı. Eski izin, ret ve soru kayıtları yok sayılır. Daha önce bir yardımcıya kapattığınız projeler de açılır.
- `council project approve` ve `revoke`, `council delegation report`, `council import-avenox` ve `council watch-release` komutları kaldırıldı.
- Oturum başında bütün becerilerin listesi yerine en çok beş beceri ve kalanların sayısı gösterilir. Mesajınıza uyan beceri yine kendiliğinden önerilir.
- Notlarınız, beceriler, düzeltmeler, oturum kayıtları ve yedek aynen kalır.

Sunucuda paneli kurduysanız [kurulum rehberindeki geçiş bölümüne](kurulum.md#05ten-geçiş) bakın.

## Projeler

```sh
council project create atlas
council project link pusula /path/to/existing-folder
council project list
```

İlk komut veri klasöründeki `workspace/atlas` dizinini açar. İkincisi var olan bir dizinin yolunu yalnızca o cihazdaki `project-links.json` dosyasına kaydeder. Her iki projede notlar `vault/projects/` altında yaşar. Kaynak dosyaları taranmaz ve hafıza yedeğine girmez. Kodunuzu ayrıca Git veya kendi depolama alanınızla taşıyın. Diğer cihazda klasörü tekrar bağlayın. [Durum yedeği ve kurtarma](state-backup.md) öğrenme geçmişini, kararları ve deneyimleri not sürümüyle eşleştirir.

## Yardımcılar

Her konuşma için ayrı ve tahmin edilemeyen bir `session_id` kullanın. Bu kimliği ortak notlara veya günlüklere yazmayın. `council_context` çağrısına `app`, gerekirse `role` ve `member` ekleyin. Deneyimi önemli bir kararın sonucu belli olduğunda `council_experience` ile yazın. Bu kimlikler aynı sahibin yardımcılarını düzenler. Uygulamalar ortak erişim yetkisine sahiptir.

İşten önce `council_work` ile `start` yapın. Proje adı, göreli dosya veya dizin ve amacı belirtin. `.` tüm projeyi kapsar. Yalnızca `active` durumunda düzenleme yapın. Her not kaydı süreyi 15 dakika uzatır. Kayıt yapmadan uzun çalışacaksanız `renew` kullanın. Yalnızca mesajlaşmak süreyi uzatmaz. İsterseniz son tamamlanan adımı kısa, gizli bilgi içermeyen bir `message` ile kaydedin. Biten iş için `finish` kullanın.

### Çakışmayı önlemek

`council_work` bir izin değildir, yer ayırmadır. İki yardımcı aynı notu aynı anda değiştirmesin diye vardır. Yer boşsa iş hemen başlar. Doluysa yardımcı kısa süre bekler ve sırası gelince devam eder. Size bir şey sorulmaz.

Proje notlarını yazmak ve düzenlemek etkin iş ister. Dosya düzenlerken okuduğunuz `sha` değerini `expected_sha` olarak verin. Düzeltmeler (`council_rule`), yeni beceri, beceri geri bildirimi, işaretler, geri çekme ve deneyim kaydı iş açmayı gerektirmez.

Her konuşmanın başında okunan `core.md`, `rules.md` ve `threads.md` ile bağdaştırıcı rafı (`bagdastirici-rafi.md`) ayrıca korunur. Düzenlemek için güncel `expected_sha` gerekir. Satırlarının yarıdan fazlasını tek seferde silen değişiklik reddedilir. Devredilen oturumlar bu notları değiştiremez.

Ortak okuma devam eder. Bu kontrol aynı sahibin MCP oturumları arasında iş paylaşımını düzenler. Yardımcı adını kendisi bildirir. Sunucu dosyalarına doğrudan erişimi, harici komutları ve ortak hesap anahtarlarını birbirinden ayırmaz.

İş devri için `council_work(action="assign", session_id=…, job=…, target_app=…, area="docs/plan.md", purpose=…)` kullanın. Yeni oturum kimliğini yalnızca görevi alan yardımcıya verin. OpenBot için `council_agent_send` çağrısına kendi `session_id`, `job` ve `area` alanlarınızı ekleyin. Alt görev tek dosyayla sınırlıdır ve en fazla bir saat sürer. Görevi alan oturum başka dosyaya yazamaz.

Dosya işlerinde `finish`, oturumun değiştirdiği dosyanın son sürümünü kontrol edip `verified` içinde yol ve içerik özetini verir. İsteğe bağlı `required` metni dosyaya tam bir kez eklenmelidir. İçeriğin anlamını ayrıca kontrol edin. Dizin işlerinde dosya kanıtı üretilmez. OpenBot yanıtında `unverified` görürseniz teslimi kontrol edin.

### Yeni beceri kaydetme kararı

Önce mevcut notları kontrol edin. Bir sonraki somut kullanım ne olacak? Bu bilgiyi ayrıca saklamak hangi hatayı, kaybı veya tekrar çalışmayı önleyecek? Mevcut talimatlar yeterliyse ya da işlemi yeniden yapmak zaten kolaysa öneriyi atlayın.

| `council_skill` alanı | Nasıl değerlendirilir? |
|---|---|
| `reuse` | Tekrar beklenmiyorsa `unlikely`, yalnızca olasıysa `possible`, düzenli bir iş veya planlanmış ihtiyaç varsa `likely`. |
| `necessity` | Kolayca yeniden bulunabilen ayrıntı için `low`, anlamlı emek veya hata önleyen yöntem için `useful`, ciddi kaybı önleyen yöntem için `critical`. |
| `next_use` | Sıradaki somut işi ve neden beklendiğini yazın. Örneğin “Her ay arşivi harici diske aktarıyoruz.” |
| `benefit` | Kaydın mevcut bilgiye ne kattığını yazın. Örneğin “Kaynağı silmeden önce eksik kopyayı fark etmemizi sağlar.” |

İki açıklamanın her birinde en az üç farklı açıklayıcı kelime kullanın. Her alan en fazla 300 karakter alır. Başlıkları, tetikleyiciyi veya adımları kopyalamayın. Gizli bilgi yazmayın. Başarılı otomatik kaydın değerlendirmesi özel öğrenme günlüğünde tutulur. Öneri ertelenirse gerekçeler saklanmaz.

- **Normal akışta** `likely` ile birlikte `useful` veya `critical` gerekir. İlk uygun ihtiyaç gözlem olarak kalır. Ayrı bir görev ve oturumda aynı yönteme yeniden ihtiyaç duyulduğunda değerlendirmeyi tekrar yapın. İkinci kullanımda da koşullar sağlanırsa bir aday oluşur.
- **Ciddi kayıp istisnasında** `basis=costly`, en az `possible` ve `critical` gerekir. `evidence` alanında somut sonucu açıklayın. Örneğin “Doğrulanmayan tek kopya bozuksa arşivi geri getiremeyiz.” Yalnızca “risk” yazmak yeterli değildir. Bu istisna ilk ihtiyaçta aday oluşturabilir.
- **Kullanıcı açıkça saklanmasını istediyse** `basis=requested` kullanın ve talebi `evidence` alanında belirtin. Beceri hemen kaydedilir. Benzer kayıt ve gizli bilgi kontrolleri devam eder.

Eksik veya zayıf değerlendirme `deferred` ve gerekçesiyle döner. Bu durumda yeni gözlem oluşmaz. Kayıt yaptırmak için puanları yükseltmeyin. Eski istemciler de yeni alanları vermedikçe otomatik kayıt oluşturamaz. Mevcut bir beceriyi düzeltmek için `expected_sha` kullanabilirsiniz.

### Beceri incelemesi

Dört kez önerildiği halde hiç açılmayan beceri artık kendiliğinden önerilmez, aramayla bulunabilir. `council usage` becerilerin ne kadar kullanıldığını özetler. `council_read` ile açılış, `council_skill_feedback` ile uygulama (`applied`) ve sonuç (`helped`, `not_helped`, `wrong`) ayrı izlenir. Geri bildirimde kendi `job` kimliğinizi belirtin. Aynı görevde birden fazla yardımcının aynı yöndeki bildirimi bir kez sayılır.

### Aynı görevden öğrenme

Bir yardımcı arşivi taşır, diğeri dosyaları doğrularsa iki yardımcı da aynı görev üzerinde çalışır. Bu görevden çıkan aynı yöntem bir kez gözlemlenir. Yöntem başka bir oturumdaki ayrı bir görevde tekrar kullanıldığında aday beceri kaydedilir.

- Devredilen oturumlar ana işe otomatik bağlanır. Görevin kimliği tek başına yazma yetkisi vermez. Son 256 kapanış arasındaki tamamlanmış işler de kaynak gösterilebilir.
- Ana iş belirtilmezse aynı projedeki eşzamanlı işler aynı amaçla açıldığında COUNCIL bunları birlikte sayar. Farklı amaçlarla bölünmüş işleri bağlamak için `parent_job` kullanın.
- `council_skill` çağrısında kendi `job` kimliğinizi verin. Tek görev varsa COUNCIL bağlantıyı kendisi bulur. Birden çok görev eşleşirse hangi işin kaynak olduğunu belirtmeniz gerekir. Bekleyen, iptal edilen ve süresi dolan işler bağımsız kullanım kanıtı oluşturmaz.
- Görev bağı doğrulanamayan öneriler bağımsız tekrar sayılmaz. Ayrı bir göreve bağlı yeni kanıt gerekir.

### Görevi yeniden başlatmadan devam etmek

Yeni bir iş açarken `request_id` olarak benzersiz bir kimlik verin. Harf, rakam, alt çizgi veya kısa çizgiden oluşan en fazla 128 karakter kullanın. Yanıt kaybolduğunda aynı oturum, kimlik, amaç, alan, proje ve ana işle tekrar deneyin. COUNCIL açık işi veya saklanan son 256 kapanıştan ilgili sonucu döndürür. Başka iş için yeni bir kimlik kullanın.

### Sıra geldiğinde

1. `start`, `resume` ve `recover` çakışma olduğunda varsayılan olarak 15 saniyeye kadar bekler. `wait_seconds` 0–30 arasında ayarlanabilir. Sıfır, beklemeden durum almak içindir. Başka bir alandaki işler bu sırada devam edebilir.
2. Bekleme süresi dolsa bile sunucu sırayı izler. Kilit kalktığında sıradaki yardımcıya 45 saniyelik inceleme önceliği tanınır. Yardımcı dönmezse diğer işler ilerleyebilir. Tek bir `.md` dosyasını ilk kez bekleyen yardımcı, değişmemiş dosya ile proje geçmişi doğrulanırsa sonraki temasında otomatik olarak çalışmaya geçebilir. `start` çağrısında `auto_resume=false` verirseniz inceleme her zaman gerekir. Diğer durumlarda yardımcı değişiklikleri incelemelidir. Süre önce dolarsa `waiting` yanıtındaki `job` ile yeniden `resume` çağırın. Kullanıcıdan işi yeniden vermesini istemeyin. Sadece alan meşgul diye iptal etmeyin.
3. `review` yanıtında `changed` listesindeki notları ve projedeki harici değişiklikleri kontrol edin. Liste `null` ise fark belirlenememiştir. İlgili dosyaları yeniden okuyun. Bekleyen çağrıya inceleme için 45 saniye öncelik tanınır. Ardından başkaları da alanı alabilir.
4. İş hâlâ gerekiyorsa aynı `job`, `review=revision` ve değerlendirmenizi anlatan `message` ile `resume` çağırın. Sürüm değişirse incelemeyi tekrarlayın. İş gereksiz hâle geldiyse `cancel` yapın.

### Bağlantı kesildiğinde

Aynı `session_id` ve yardımcı kimliğiyle `council_context` çağırın. COUNCIL bu oturumun açık işlerini otomatik olarak kontrol eder ve sonucu `unfinished` içinde döndürür. Gerekirse tek bir işi `council_work(action="recover", job=…, session_id=…)` ile kontrol edin. `last_write` son dosyanın yolunu, özetini ve hâlâ aynı olup olmadığını gösterir. `assignment_expired` devredilen işin süresinin dolduğunu gösterir. Durumu işi veren oturuma bildirin. Son ilerleme kaydı `checkpoint` alanındadır. Etkin işin süresini `recover` veya `renew` uzatır, bağlanmak uzatmaz. Süresi dolan iş tekrar incelemeden geçer. Başkası çalışıyorsa aynı bekleme akışı geçerlidir.

Yanıtı kaybolan yazma işlemini tekrarlamadan önce güncel notu okuyun. Sonuç kaydedildiyse o adımı atlayın. Eksikse güncel `expected_sha` ile devam edin. Son 256 kapanış için aynı oturum ve iş kimliğiyle `recover` veya aynı `finish` ya da `cancel` isteği önceki sonucu döndürür. Yeni bir oturum eski oturumun işini devralamaz. COUNCIL kapatılmış bir yardımcıyı başlatmaz ve harici komutları yeniden yürütmez.

`propose` ve `agree` uzlaşıyı kaydeder. Yön değişikliğini kullanıcıya konuşmanın içinde sorun. Çakışma denetimi aynı sunucudaki MCP proje notu yazmalarına uygulanır. Harici dosya düzenleyicileri ve bağımsız depolar için yardımcıların bu protokole uyması gerekir.

## English

COUNCIL asks you for no approval and has no screen to open. Helpers save notes by themselves. They ask before deleting, publishing or changing a project's direction, in the conversation you are having with them.

**New in 0.8.0.** The memory gets an empty connector shelf, `bagdastirici-rafi.md`. Under its "Kapalı duranlar" heading (the ones kept off) you write, or have your agent write, the connectors you keep off. One line of at most 400 characters recalls them at every session start, and an agent asks you before turning one on. While the shelf is empty there is no such line. COUNCIL switches no connector itself: an agent whose app has no tool for it tells you which one to turn on. The shelf is protected like the main notes, and no other note changes.

**New in 0.7.1.** A note that touches your message only in passing is no longer added. In a grown memory, one or two everyday words were enough to bring a note along; now it must match strongly or hold most of the words that carry the message. Notes are matched to what you wrote: the lines OpenBot puts around a message and its explanations for WhatsApp chats are left out of the search, and the report of a helper brings no notes. Every note can still be found with `council_search`.

**New in 0.7.0.** A librarian looks after the skills. The library holds 120 and a shelf (one project, or the general one) 40; a new skill is not saved on a full shelf unless you ask for it directly. One skill is suggested with a message, a second only when it fits almost as well. A recipe not opened, rated or revised for 60 days, counted from the day this version is installed at the earliest, moves to the depot (`skills/retired/`) and you are told. Skills marked critical, lessons and topics you made permanent stay. `council_librarian` reports, merges, retires, restores and marks skills; `council check skills` prints the report. Nothing is deleted.

**New in 0.6.0.** The monitoring panel, the Workshop screen, project permissions and the approval of new skills were removed, with the commands `council panel`, `council workshop`, `council project approve` and `revoke`, `council delegation report`, `council import-avenox` and `council watch-release`. Earlier permissions, refusals and questions are ignored, so projects you had closed to a helper are open again. A session starts with at most five skills and a count of the rest. Notes, skills, corrections, session records and backups stay as they are. If you had set up the panel on a server, see [Moving from 0.5](setup.md#moving-from-05).

Use `council project create NAME` for a new local workspace or `council project link NAME DIRECTORY` for an existing folder. Back up source files separately and link them again after migration. The encrypted state archive covers jobs, learning and usage history alongside a specific vault commit. Keep its key separately.

Identify each session using `council_context`. Use `council_work` to reserve an area for 15 minutes, renew, resolve conflicts and finish. Check changed notes and external files before resuming. External editors rely on cooperation. These identities share owner access.

Before proposing a new skill, check existing guidance. Give `reuse` (unlikely, possible, likely), `necessity` (low, useful, critical), `next_use` (a foreseeable task and why it will recur) and `benefit` (the loss or rework avoided). Use at least three distinct descriptive words and at most 300 characters per explanation. Automatic recording normally requires likely reuse and useful or critical impact on two independent tasks. A critical cost with concrete evidence and at least possible recurrence can qualify on first use. For `basis=requested`, describe the request in `evidence`. The skill is saved at once. Missing or weak assessments count as zero observations.

Use an unpredictable private session ID. A job is a reservation, not a permission: it keeps two helpers from writing to the same place at once. It starts at once when the place is free and waits briefly when it is not. Writing and editing project notes needs an active job. Rules, skills, skill feedback, flags, recall and experiences do not. Changes to core.md, rules.md, threads.md and the connector shelf (bagdastirici-rafi.md) need a current expected_sha, cannot drop more than half of the lines at once, and are not open to delegated sessions. Saving a note extends the job by 15 minutes. Reconnecting or chatting does not. Reads remain shared. Direct filesystem access and shared credentials remain under the owner's control.

Delegate a single Markdown file via `council_work` with action `assign`, your job, target_app, area and purpose. Give the returned private session ID to that worker only. For OpenBot, send the session_id, job and area with the message. The worker inherits the task automatically for up to one hour. It cannot write to any other file. Supply expected_sha when editing. File jobs must change the assigned file. The optional required text must be newly added exactly once. Check the verified path and hash, then review the actual content. Directory jobs have no file receipt.

Pass your own job to council_skill and council_skill_feedback. Report applied after actual use and the outcome separately. Equal outcomes on one shared task count once. A skill suggested four times without being opened is no longer suggested by itself; searching still finds it. Related jobs count as one use. Concurrent jobs with the same project and purpose are grouped automatically. A repeat requires a separate verified task in another session. Unlinked observations cannot establish independent use.

Give each start a unique `request_id` and reuse it on retries with the same session and inputs. Pending work remains queued after a timeout. The server reserves a 45-second review turn and releases it if the worker stays away. On first acquisition of a single unchanged .md file with unchanged project history, a returning worker can continue automatically. Set `auto_resume=false` on start to require review. Expired leases always require review.

On contention, `start`, `resume` and `recover` wait up to 15 seconds per call by default (set `wait_seconds` from 0 to 30). Keep calling `resume` with the same job on `waiting`. A live waiter gets 45 seconds of priority to review after release. Check changes and resume with the returned revision and your assessment. Only edit when active.

Save progress with an optional `renew` message. Reconnect using council_context with the same identity and session ID. The server checks unfinished work automatically. Inspect `unfinished`, including `last_write` and its current flag. Use `recover` for an individual job. Check the checkpoint and read current files before retrying a step. Expired jobs require review. For the last 256 closures, repeating the same finish or cancel returns the previous outcome. Closed clients must reconnect. COUNCIL does not launch clients or replay external actions.
