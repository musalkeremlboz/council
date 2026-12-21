# Yaşayan Atölye · 0.5.0

Kurulumdan sonra `council workshop` çalıştırın. İlk açılışta sahip parolanızı belirleyin. Terminal açıkken [Atölye](http://127.0.0.1:8766/panel/) bu bilgisayarda çalışır. Hafıza hizmetine başka bir kapı seçtiyseniz `--service-port` ile belirtin. Sunucuda mevcut parola ve panel adresi geçerlidir.

- Proje adını seçerek notlarına ve bu işten çıkan derslere gidin. Bir notu açtığınızda Atlas bağlantıları görünür. Hafızadan geri çekilen konuların dosyaları korunur. Geri getirmek için geri çekilenler görünümünü kullanın.
- Yardımcıyı seçerek işlerini ve deneyimlerini görün. Aynı görevi üstlenenler varsayılan olarak ortak deneyimi okur. Ayırdığınız yardımcı bundan sonra kendi geçmişini görür. Eski ortak kayıtlar ortak kalır. OpenBot yardımcıları ve Konsey üyeleri kalıcı adlarıyla ayrı çalışır.
- Bekleyen işte onay, erteleme veya ret seçin. Yardımcı kararı kontrol eder. Panel sizin adınıza komut çalıştırmaz.
- İlk ihtiyaç oturum kartında kalır. İkinci bağımsız ihtiyaçta benzer bir kayıt aranır. Doğrudan talebiniz veya maliyeti yüksek bir hata için gerekçeli istisna vardır. Tarif aynı işte, ders birden fazla işte kullanılır.

## Projeler

```sh
council project create atlas
council project link pusula /path/to/existing-folder
council project list
```

İlk komut veri klasöründeki `workspace/atlas` dizinini açar. İkincisi var olan bir dizinin yolunu yalnızca o cihazdaki `project-links.json` dosyasına kaydeder. Her iki projede notlar `vault/projects/` altında yaşar. Kaynak dosyaları taranmaz ve hafıza yedeğine girmez. Kodunuzu ayrıca Git veya kendi depolama alanınızla taşıyın. Diğer cihazda klasörü tekrar bağlayın. [Durum yedeği ve kurtarma](state-backup.md) öğrenme geçmişini, kararları ve deneyimleri not sürümüyle eşleştirir.

## Yardımcılar

Her konuşma ayrı bir `session_id` kullanır. `council_context` çağrısına `app`, gerekirse `role` ve `member` ekleyin. Deneyimi önemli bir kararın sonucu belli olduğunda `council_experience` ile yazın. Bu kimlikler aynı sahibin yardımcılarını düzenler. Uygulamalar ortak erişim yetkisine sahiptir.

İşten önce `council_work` ile `start` yapın. Proje adı, göreli dosya veya dizin ve amacı belirtin. `.` tüm projeyi kapsar. Süre 15 dakika. Devam eden iş için `renew`, biten iş için `finish` kullanın. Beklerken başka alanda çalışabilirsiniz. `resume` ile değişen notları alın, kaynak dosyalardaki farkları ayrıca inceleyin. İş hâlâ geçerliyse dönen sürümü ve değerlendirmenizi vererek devam edin. Aksi halde `cancel` yapın.

`propose` ve `agree` uzlaşıyı kaydeder. Yön değişikliği için `ask` ile sahibine sorun, yanıtını `status` ile kontrol edin. Çakışma denetimi aynı sunucudaki MCP proje notu yazmalarına uygulanır. Harici dosya düzenleyicileri ve bağımsız depolar için yardımcıların bu protokole uyması gerekir.

## English

Run `council workshop` after installation. Set your owner password on first launch and open http://127.0.0.1:8766/panel/. Select a project to read notes and related lessons, an assistant to separate its experience, or a pending decision to approve, defer or decline. Decisions never execute commands.

Use `council project create NAME` for a new local workspace or `council project link NAME DIRECTORY` for an existing folder. Back up source files separately and link them again after migration. The encrypted state archive covers the workshop, learning and usage history alongside a specific vault commit. Keep its key separately.

Identify each session using `council_context`. Use `council_work` to reserve an area for 15 minutes, renew, resolve conflicts and finish. Check changed notes and external files before resuming. External editors rely on cooperation. These identities share owner access.
