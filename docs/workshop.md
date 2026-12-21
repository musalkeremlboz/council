# Yaşayan Atölye · 0.5.3

Kurulumdan sonra `council workshop` çalıştırın. İlk açılışta sahip parolanızı belirleyin. Terminal açıkken [Atölye](http://127.0.0.1:8766/panel/) bu bilgisayarda çalışır. Hafıza hizmetine başka bir kapı seçtiyseniz `--service-port` ile belirtin. Sunucuda mevcut parola ve panel adresi geçerlidir.

- Proje adını seçerek notlarına ve bu işten çıkan derslere gidin. Bir notu açtığınızda Atlas bağlantıları görünür. Hafızadan geri çekilen konuların dosyaları korunur. Geri getirmek için geri çekilenler görünümünü kullanın.
- Yardımcıyı seçerek işlerini ve deneyimlerini görün. Aynı görevi üstlenenler varsayılan olarak ortak deneyimi okur. Ayırdığınız yardımcı bundan sonra kendi geçmişini görür. Eski ortak kayıtlar ortak kalır. OpenBot yardımcıları ve Konsey üyeleri kalıcı adlarıyla ayrı çalışır.
- Bekleyen işte onay, erteleme veya ret seçin. Yardımcı kararı kontrol eder. Panel sizin adınıza komut çalıştırmaz.
- Yardımcı yeni bir beceri önermeden önce tekrar kullanım olasılığını ve sağlayacağı faydayı değerlendirir. Tek seferlik ayrıntılar oturum kartında kalır. Tarif aynı işte, ders birden fazla işte kullanılır.

## Projeler

```sh
council project create atlas
council project link pusula /path/to/existing-folder
council project list
```

İlk komut veri klasöründeki `workspace/atlas` dizinini açar. İkincisi var olan bir dizinin yolunu yalnızca o cihazdaki `project-links.json` dosyasına kaydeder. Her iki projede notlar `vault/projects/` altında yaşar. Kaynak dosyaları taranmaz ve hafıza yedeğine girmez. Kodunuzu ayrıca Git veya kendi depolama alanınızla taşıyın. Diğer cihazda klasörü tekrar bağlayın. [Durum yedeği ve kurtarma](state-backup.md) öğrenme geçmişini, kararları ve deneyimleri not sürümüyle eşleştirir.

## Yardımcılar

Her konuşma için ayrı ve tahmin edilemeyen bir `session_id` kullanın. Bu kimliği ortak notlara veya günlüklere yazmayın. `council_context` çağrısına `app`, gerekirse `role` ve `member` ekleyin. Deneyimi önemli bir kararın sonucu belli olduğunda `council_experience` ile yazın. Bu kimlikler aynı sahibin yardımcılarını düzenler. Uygulamalar ortak erişim yetkisine sahiptir.

İşten önce `council_work` ile `start` yapın. Proje adı, göreli dosya veya dizin ve amacı belirtin. `.` tüm projeyi kapsar. Yalnızca `active` durumunda düzenleme yapın. 15 dakika dolmadan `renew` ile süreyi uzatın. İsterseniz son tamamlanan adımı kısa, gizli bilgi içermeyen bir `message` ile kaydedin. Biten iş için `finish` kullanın.

### Projeye yazma izni

İlk `start` isteği izin yoksa `approval_required` döndürür. Atölye'de istek kodunu, uygulamayı ve tam yolu kontrol edin. İzin 24 saat geçerlidir. Sunucudaki sahip hesabı aynı işlemi `council project approve İSTEK_KİMLİĞİ` ve `council project revoke İSTEK_KİMLİĞİ` ile yapabilir. Onaydan sonra aynı oturumda yeniden `start` çağırın. Yön değişikliği için verilen onay yazma izni sağlamaz.

Proje notları, kurallar, beceriler, işaretler ve geri çekme işlemlerinde etkin alan kontrol edilir. Dosya düzenlerken okuduğunuz `sha` değerini `expected_sha` olarak verin. Ortak okuma devam eder. Bu kontrol aynı sahibin MCP oturumları arasında iş paylaşımını düzenler. Sunucu dosyalarına doğrudan erişimi, harici komutları ve ortak hesap anahtarlarını birbirinden ayırmaz.

İş devri için `council_work(action="assign", session_id=…, job=…, target_app=…, area="docs/plan.md", purpose=…)` kullanın. Yeni oturum kimliğini yalnızca görevi alan yardımcıya verin. OpenBot için `council_agent_send` çağrısına kendi `session_id`, `job` ve `area` alanlarınızı ekleyin. Düz mesaj izin vermez. Alt görev tek dosyayla sınırlıdır ve en fazla bir saat sürer. Ana izin kaldırılırsa bağlı izinler de kalkar.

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
- **Kullanıcı açıkça saklanmasını istediyse** `basis=requested` kullanın ve talebi `evidence` alanında belirtin. Önce uygulama ve oturum bilgisiyle `council_context` çağırın. `owner_required` yanıtı kaydın beklediğini gösterir. Atölye’de yardımcıyı, yolu, önerilen içeriği ve gerekçeyi inceleyin. Onaydan sonra yardımcı aynı öneriyi aynı oturumda 24 saat içinde bir kez tekrar gönderebilir. Ret halinde tekrar denemeyin. Proje izni, benzer kayıt ve gizli bilgi kontrolleri devam eder.

Eksik veya zayıf değerlendirme `deferred` ve gerekçesiyle döner. Bu durumda yeni gözlem oluşmaz. Kayıt yaptırmak için puanları yükseltmeyin. Eski istemciler de yeni alanları vermedikçe otomatik kayıt oluşturamaz. Mevcut bir beceriyi düzeltmek için `expected_sha` kullanabilirsiniz.

### Beceri incelemesi

Atölye’de dersler bölümünde dört öneride açılmayan veya son kaydından bu yana en az 30 gün geçtiği halde fayda bildirimi bulunmayan tarifler listelenir. Bu liste bilgi amaçlıdır ve dosyaları değiştirmez. Eski kayıtlarda ölçüm eksik olabilir. `council_read` ile açılış, `council_skill_feedback` ile uygulama (`applied`) ve sonuç (`helped`, `not_helped`, `wrong`) ayrı izlenir. Geri bildirimde kendi `job` kimliğinizi belirtin. Aynı görevde birden fazla yardımcının aynı yöndeki bildirimi bir kez sayılır.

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
2. Bekleme süresi dolsa bile sunucu sırayı izler. Kilit kalktığında sıradaki yardımcıya 45 saniyelik inceleme önceliği tanınır. Yardımcı dönmezse diğer işler ilerleyebilir. Tek bir `.md` dosyasını ilk kez bekleyen yardımcı, geçerli izin ve değişmemiş dosya ile proje geçmişi doğrulanırsa sonraki temasında otomatik olarak çalışmaya geçebilir. `start` çağrısında `auto_resume=false` verirseniz inceleme her zaman gerekir. Diğer durumlarda yardımcı değişiklikleri incelemelidir. Süre önce dolarsa `waiting` yanıtındaki `job` ile yeniden `resume` çağırın. Kullanıcıdan işi yeniden vermesini istemeyin. Sadece alan meşgul diye iptal etmeyin.
3. `review` yanıtında `changed` listesindeki notları ve projedeki harici değişiklikleri kontrol edin. Liste `null` ise fark belirlenememiştir. İlgili dosyaları yeniden okuyun. Bekleyen çağrıya inceleme için 45 saniye öncelik tanınır. Ardından başkaları da alanı alabilir.
4. İş hâlâ gerekiyorsa aynı `job`, `review=revision` ve değerlendirmenizi anlatan `message` ile `resume` çağırın. Sürüm değişirse incelemeyi tekrarlayın. İş gereksiz hâle geldiyse `cancel` yapın.

### Bağlantı kesildiğinde

Aynı `session_id` ve yardımcı kimliğiyle `council_context` çağırın. COUNCIL bu oturumun açık işlerini otomatik olarak kontrol eder ve sonucu `unfinished` içinde döndürür. Gerekirse tek bir işi `council_work(action="recover", job=…, session_id=…)` ile kontrol edin. `last_write` son dosyanın yolunu, özetini ve hâlâ aynı olup olmadığını gösterir. `permission_required` durumunda geçerli izin olmadan ilerlemeyin. Atölye’de **Devam bekleyen işler** bölümünü kontrol edebilirsiniz. Son ilerleme kaydı `checkpoint` alanındadır. Etkin bir işin süresi yenilenir. Süresi dolan iş tekrar incelemeden geçer. Başkası çalışıyorsa aynı bekleme akışı geçerlidir.

Yanıtı kaybolan yazma işlemini tekrarlamadan önce güncel notu okuyun. Sonuç kaydedildiyse o adımı atlayın. Eksikse güncel `expected_sha` ile devam edin. Son 256 kapanış için aynı oturum ve iş kimliğiyle `recover` veya aynı `finish` ya da `cancel` isteği önceki sonucu döndürür. Yeni bir oturum eski oturumun işini devralamaz. COUNCIL kapatılmış bir yardımcıyı başlatmaz ve harici komutları yeniden yürütmez.

`propose` ve `agree` uzlaşıyı kaydeder. Yön değişikliği için `ask` ile sahibine sorun, yanıtını `status` ile kontrol edin. Çakışma denetimi aynı sunucudaki MCP proje notu yazmalarına uygulanır. Harici dosya düzenleyicileri ve bağımsız depolar için yardımcıların bu protokole uyması gerekir.

## English

Run `council workshop` after installation. Set your owner password on first launch and open http://127.0.0.1:8766/panel/. Select a project to read notes and related lessons, an assistant to separate its experience, or a pending decision to approve, defer or decline. Decisions never execute commands.

Use `council project create NAME` for a new local workspace or `council project link NAME DIRECTORY` for an existing folder. Back up source files separately and link them again after migration. The encrypted state archive covers the workshop, learning and usage history alongside a specific vault commit. Keep its key separately.

Identify each session using `council_context`. Use `council_work` to reserve an area for 15 minutes, renew, resolve conflicts and finish. Check changed notes and external files before resuming. External editors rely on cooperation. These identities share owner access.

Before proposing a new skill, check existing guidance. Give `reuse` (unlikely, possible, likely), `necessity` (low, useful, critical), `next_use` (a foreseeable task and why it will recur) and `benefit` (the loss or rework avoided). Use at least three distinct descriptive words and at most 300 characters per explanation. Automatic recording normally requires likely reuse and useful or critical impact on two independent tasks. A critical cost with concrete evidence and at least possible recurrence can qualify on first use. For `basis=requested`, identify with `council_context`, describe the request in `evidence` and wait for owner approval in Workshop on `owner_required`. Retry the identical proposal in the same session once within 24 hours of approval. Respect a decline. Project permissions still apply. Missing or weak assessments count as zero observations.

Use an unpredictable private session ID. On `approval_required`, match the request ID and exact path in Workshop. The owner can approve for 24 hours and revoke at any time, including with `council project approve ID` or `council project revoke ID`. Retry start after approval. Reads remain shared. The active scope covers MCP project writes, including flags, recall, rules and skills. Direct filesystem access and shared credentials remain under the owner's control.

Delegate a single Markdown file via `council_work` with action `assign`, your job, target_app, area and purpose. Give the returned private session ID to that worker only. For OpenBot, send the session_id, job and area with the message. The worker inherits the task automatically for up to one hour. Revoking the parent permission revokes the worker's access. Supply expected_sha when editing. File jobs must change the assigned file. The optional required text must be newly added exactly once. Check the verified path and hash, then review the actual content. Directory jobs have no file receipt.

Pass your own job to council_skill and council_skill_feedback. Report applied after actual use and the outcome separately. Equal outcomes on one shared task count once. Workshop lists recipes ignored on four suggestions or lacking positive feedback after 30 days for manual review. The list never changes files. Related jobs count as one use. Concurrent jobs with the same project and purpose are grouped automatically. A repeat requires a separate verified task in another session. Unlinked observations cannot establish independent use.

Give each start a unique `request_id` and reuse it on retries with the same session and inputs. Pending work remains queued after a timeout. The server reserves a 45-second review turn and releases it if the worker stays away. On first acquisition of a single unchanged .md file with unchanged project history, a returning worker can continue automatically. Set `auto_resume=false` on start to require review. Expired leases and changed grants always require review.

On contention, `start`, `resume` and `recover` wait up to 15 seconds per call by default (set `wait_seconds` from 0 to 30). Keep calling `resume` with the same job on `waiting`. A live waiter gets 45 seconds of priority to review after release. Check changes and resume with the returned revision and your assessment. Only edit when active.

Save progress with an optional `renew` message. Reconnect using council_context with the same identity and session ID. The server checks unfinished work automatically. Inspect `unfinished`, including `last_write` and its current flag. Use `recover` for an individual job. Check the checkpoint and read current files before retrying a step. Expired jobs require review. For the last 256 closures, repeating the same finish or cancel returns the previous outcome. Closed clients must reconnect. COUNCIL does not launch clients or replay external actions.
