# COUNCIL kurulum rehberi

[English](setup.md) · [Ana sayfa](../README.md)

İki kullanım biçimi var. Çoğu kişiye birincisi yeter.

| | Kimler bağlanabilir | Ne gerekir |
|---|---|---|
| **[Bu bilgisayar](#bilgisayar)** | Bu bilgisayardaki yardımcılar | Python 3.11+, git |
| **[Kendi sunucun](#sunucu)** | Bütün cihazların, claude.ai ve telefon dahil | Alan adı olan bir Linux sunucu |

<a id="bilgisayar"></a>
## 1. Bu bilgisayara kur

**En kolay yol, kurulumu yardımcına yaptırmaktır.** Şu cümleyi yapay zekâ yardımcına yapıştır:

```text
Şu yönergeyi oku ve COUNCIL'i kur:
https://raw.githubusercontent.com/musalkeremlboz/council/main/INSTALL.md
```

Yardımcın [INSTALL.md](../INSTALL.md) dosyasını okur ve aşağıdaki adımları senin yerine uygular. Kendin kurmak istersen:

**macOS ve Linux**

```sh
curl -fsSL https://raw.githubusercontent.com/musalkeremlboz/council/main/install.sh | sh
```

**Windows** (PowerShell)

```powershell
irm https://raw.githubusercontent.com/musalkeremlboz/council/main/install.ps1 | iex
```

Kurulum yönetici yetkisi istemez ve dört iş yapar:

1. **Hafıza.** COUNCIL'i `~/.council` klasörüne, kendi Python ortamıyla kurar. Notların `~/.council/vault/` klasöründe durur. Bilgisayarında var olan yardımcı hafızasını içeri alır ([ayrıntı](#aktarim)).
2. **Servis.** Hafıza servisini `127.0.0.1:8765` adresinde başlatır. Servis oturum açtığında kendiliğinden çalışır ve yalnız bu bilgisayardan erişilir.
3. **Claude Code.** Hook'ları (Claude Code'un belirli anlarda kendiliğinden çalıştırdığı küçük betikler) ve MCP araçlarını bağlar. `~/.claude/settings.json` ve `~/.claude.json` dosyalarındaki öteki ayarlarını korur. Değiştirmeden önce `.before-council` uzantılı birer yedek alır. Şimdiye kadar başlattığın oturumların da kısa birer kaydını gönderir ([ayrıntı](#oturumlar)); bilgisayarında bir `~/.codex` klasörü varsa Codex'i de bağlar ([ayrıntı](#codex)).
4. **Güncelleme.** Günlük güncelleme denetimini açar ([ayrıntı](#guncelleme)).

Bittiğinde yeni bir Claude Code oturumu aç.

### Seçenekler

Seçenekler komutun sonuna `sh -s --` ile eklenir:

```sh
curl -fsSL https://raw.githubusercontent.com/musalkeremlboz/council/main/install.sh | sh -s -- --no-auto-update
```

| Seçenek | Ne yapar |
|---|---|
| `--no-auto-update` | Otomatik güncellemeyi kapatır |
| `--no-import` | Var olan hafızayı aramaz |
| `--from KLASÖR` | Bulunanlar yerine bu klasörü içe alır |
| `--port 8765` | Servisin dinlediği kapıyı değiştirir |
| `--force` | Bu bilgisayar başka bir COUNCIL hafızasına bağlıysa bağlantıyı yerel hafızaya çevirir |

Bu bilgisayar zaten başka bir COUNCIL hafızasına bağlıysa kurulum hiçbir şeyi değiştirmeden durur ve bunu söyler.

### Doğrula

```sh
~/.council/venv/bin/council status
```

Windows'ta kurulum `council` komutunu kullanıcının PATH'ine ekler: kurulumdan sonra açılan her terminalde `council` yazmak yeter. Kurulumu yapan pencerede komut henüz bulunmaz; orada tam yolu kullan: `%USERPROFILE%\.council\venv\Scripts\council.exe`.

```text
version      0.4.2
service      running on http://127.0.0.1:8765 (0.4.2)
hooks        installed
auto-update  on
notes        /Users/sen/.council/vault
```

### Kaldır

```sh
~/.council/venv/bin/council uninstall
```

Servisi, güncelleme denetimini, hook'ları ve MCP bağlantısını kaldırır. Başka araçların ayarlarına dokunmaz. Notların `~/.council/vault/` klasöründe kalır.

<a id="aktarim"></a>
## 2. Var olan hafızanın aktarımı

Hiçbir hafıza sistemi listesi tam olamayacağı için aktarım iki katmanlıdır.

**Kurulum sırasında, dosyalardan tanınanlar kopyalanır:**

| Kaynak | Nereden okunur | Nereye gider |
|---|---|---|
| Claude Code | `~/.claude/CLAUDE.md`, `~/.claude/projects/*/memory/*.md` | `imported/claude-code/` |
| Codex | `~/.codex/AGENTS.md`, `~/.codex/memories/` | `imported/codex/` |
| Gemini | `~/.gemini/GEMINI.md` | `imported/gemini/` |
| Düzeni tanınan not kasaları | Claude Code'da açtığın klasörler | Doğrudan `core.md`, `rules.md`, `threads.md` ve proje notlarına |

`imported/` altındaki notlar aranabilir, ama her oturumda yüklenmez. Bir not kasası yalnız hafıza henüz boşken doğrudan yerleştirilir; kullanılan bir hafızanın üstüne yazılmaz.

**İlk oturumda, gerisini yardımcın tamamlar.** Kurulum hafızaya bir görev bırakır. Yardımcın:

1. Bu bilgisayarda başka bir hafıza sistemi kullanılıp kullanılmadığına bakar: not klasörleri, yönerge dosyaları, hafıza MCP sunucuları, bağlam ekleyen hook'lar. Varsa okur ve hâlâ geçerli olanı taşır.
2. `imported/` altındakileri yerlerine dağıtır: kalıcı bilgiler ve tercihler `core.md` dosyasına, düzeltmeler `rules.md` dosyasına, proje bilgisi `projects/<ad>/` altına.
3. Neyi taşıdığını sana söyler ve görevi kapatır.

Kaynak dosyalar hiçbir adımda değiştirilmez ya da silinmez. Aynı kaynak ikinci kez içe alınmaz.

Sonradan bir klasörü içe almak için:

```sh
council import ~/Belgeler/Notlarım    # bir not klasörü
council import                         # bu bilgisayarda bulunan her şey
```

<a id="guncelleme"></a>
## 3. Otomatik güncelleme

Günde bir kez bu deponun yayınlanmış son sürümüne bakılır. Yenisi varsa:

1. Yeni sürüm COUNCIL'in kendi Python ortamına kurulur.
2. Hook betiği yenilenir, servis yeniden başlatılır.
3. Yardımcın bir sonraki oturumda sürümün değiştiğini sana söyler.

Notlarına dokunulmaz. Yalnız yayınlanmış sürümler kurulur, depodaki ara değişiklikler kurulmaz. Güncelleme arka arkaya başarısız olursa yardımcın bunu da bildirir.

| | |
|---|---|
| Hemen güncelle | `council update` |
| Durumu gör | `council status` |
| Kapat | `council install --no-auto-update` |
| Yeniden aç | `council install` |

Otomatik güncelleme, bu depoyu yayınlayanın bilgisayarında kod çalıştırmasına izin vermek demektir. Bunu istemiyorsan kapat ve sürümleri kendin gözden geçir.

<a id="sunucu"></a>
## 4. Kendi sunucuna kur

Telefonunu, claude.ai'yi ve birden çok bilgisayarı aynı hafızaya bağlamak için hafızanın internetten erişilen bir adreste durması gerekir. Komutlar Debian ya da Ubuntu içindir ve yönetici yetkisi ister.

```sh
sudo mkdir -p /opt/council /var/lib/council
sudo python3 -m venv /opt/council/.venv
sudo /opt/council/.venv/bin/pip install git+https://github.com/musalkeremlboz/council
sudo COUNCIL_DATA=/var/lib/council /opt/council/.venv/bin/council token
sudo COUNCIL_DATA=/var/lib/council /opt/council/.venv/bin/council set-password --generate
```

Dördüncü komut erişim anahtarını, beşincisi sahip şifresini bir kez gösterir. İkisini de güvenli bir yere yaz.

**Servis.** [`deploy/council.service`](../deploy/council.service) dosyasını `/etc/systemd/system/` altına kopyala. İçindeki `memory.example.com` yerine kendi alan adını, `Europe/Istanbul` yerine kendi saat dilimini yaz. Sonra:

```sh
sudo systemctl daemon-reload
sudo systemctl enable --now council
```

**HTTPS.** Alan adının A kaydını sunucunun adresine yönlendir. [Caddy](https://caddyserver.com) kur, [`deploy/Caddyfile`](../deploy/Caddyfile) içeriğini alan adınla birlikte `/etc/caddy/Caddyfile` dosyasına yaz ve `sudo systemctl reload caddy` çalıştır. Caddy sertifikayı kendisi alır.

Servis yalnız `127.0.0.1` adresini dinler. Dışarıya açılan tek kapı Caddy'dir. `curl https://alan-adin/health` komutu `{"ok":true,...}` yazmalı.

**Notları taşı.** Bilgisayarında bir hafıza varsa `~/.council/vault/` klasörünü sunucuda `/var/lib/council/vault/` olarak kopyala ve `council reindex` çalıştır.

### Bilgisayarlarını sunucuya bağla

Claude Code kullandığın her bilgisayarda:

**Ayar dosyası.** `~/.config/council/config.json`:

```json
{"url": "https://alan-adin", "token": "ANAHTARIN", "timezone": "Europe/Istanbul"}
```

`timezone` isteğe bağlıdır. Notlara yazılan saatin, saat dilimi farklı bir makinede de doğru çıkmasını sağlar.

`history` isteğe bağlıdır. `false` olursa bu bilgisayar oturum kayıtlarını göndermez ([ayrıntı](#oturumlar)); başka bir değer ya da eksik anahtar bunu açık bırakır. `council sessions off` bunu senin için yazar.

`delegation` isteğe bağlıdır ve alt ajanların hangi modelle çalışacağını belirler. Değerler: `enforce` (varsayılan), `advise`, `off`. `enforce`: oturum başında bağlama kısa bir yönerge eklenir (işi ne zaman devredeceği, nasıl yönlendirip kontrol edeceği) ve alt ajanlar oturumun modelinden en çok bir kademe aşağıda çalışır; hook daha yüksek bir model istenirse onu düşürür. `advise`: yalnız yönerge eklenir, modele dokunulmaz. `off`: ikisi de kapalıdır. Bunların dışındaki bir değer ya da eksik anahtar `enforce` sayılır.

**Hook betiği.**

```sh
mkdir -p ~/.council
curl -fsSL https://raw.githubusercontent.com/musalkeremlboz/council/main/council/hook.py -o ~/.council/hook.py
curl -fsSL https://raw.githubusercontent.com/musalkeremlboz/council/main/council/transfer.py -o ~/.council/transfer.py
curl -fsSL https://raw.githubusercontent.com/musalkeremlboz/council/main/council/codex_link.py -o ~/.council/codex_link.py
chmod 600 ~/.config/council/config.json
```

Hook yan yana duran üç dosyadır: `hook.py` bir oturumun üç anında işi yapar, `transfer.py` oturum kayıtlarını hazırlar ([ayrıntı](#oturumlar)), `codex_link.py` Codex'i bağlar ([ayrıntı](#codex)). Diğer ikisi yoksa hook yine çalışır; `sessions` ya da `connect` istenince hangi parçanın eksik olduğunu söyler.

**Hook kaydı.** `~/.claude/settings.json` dosyasındaki `hooks` bölümüne şunları ekle. Dosyada başka hook'lar varsa onları silme, yanlarına ekle.

```json
{
  "hooks": {
    "SessionStart": [
      {"hooks": [{"type": "command", "command": "python3 ~/.council/hook.py", "timeout": 10}]}
    ],
    "UserPromptSubmit": [
      {"hooks": [{"type": "command", "command": "python3 ~/.council/hook.py", "timeout": 8}]}
    ],
    "Stop": [
      {"hooks": [{"type": "command", "command": "python3 ~/.council/hook.py", "timeout": 5}]}
    ],
    "PreToolUse": [
      {"matcher": "Agent|Task|mcp__ccd_session__start_session", "hooks": [{"type": "command", "command": "python3 ~/.council/hook.py", "timeout": 5}]}
    ]
  }
}
```

| Hook | Ne zaman çalışır | Ne yapar |
|---|---|---|
| `SessionStart` | Oturum açılınca | Başlangıç bağlamını yükler |
| `UserPromptSubmit` | Her mesajında | Mesajla ilgili notları ekler |
| `Stop` | Yardımcı cevabını bitirince | Kaydedilmemiş iş varsa bir kez hatırlatır |
| `PreToolUse` (`Agent\|Task`) | Yardımcı bir alt ajan başlatınca | Alt ajanı oturumun modelinin en çok bir kademe altında tutar (daha ucuz bir istek olduğu gibi kalır) (yukarıdaki `delegation` ayarına bak) |

**MCP araçları.**

```sh
claude mcp add --scope user --transport http council https://alan-adin/mcp \
  --header "Authorization: Bearer ANAHTARIN"
```

**Doğrula.**

```sh
echo '{"hook_event_name":"SessionStart","session_id":"deneme"}' | python3 ~/.council/hook.py
```

Çıktıda `COUNCIL session=deneme` ile başlayan bir bağlam görünmeli.

Antigravity'de doğrudan çalışan bir agent için `~/.gemini/config/hooks.json` dosyasında bir `council` girişi gerekir:

```json
{
  "council": {
    "SessionStart": [{"type": "command", "command": "python3 ~/.council/hook.py", "timeout": 10}],
    "PreInvocation": [{"type": "command", "command": "python3 ~/.council/hook.py", "timeout": 10}],
    "Stop": [{"type": "command", "command": "python3 ~/.council/hook.py", "timeout": 10}]
  }
}
```

### claude.ai'yi ve telefonu bağla

1. claude.ai'de Ayarlar → Bağlayıcılar → Özel bağlayıcı ekle.
2. Adres olarak `https://alan-adin/mcp` yaz. Gelişmiş ayarları boş bırak.
3. Bağlan'a basınca COUNCIL'in giriş sayfası açılır. Sahip şifresini gir ve onayla.

Bağlayıcı aynı hesapla açtığın masaüstü ve telefon uygulamalarında da görünür. Bu yardımcılarda hook yoktur; hafızayı oturum başında bir araç çağrısıyla kendileri yükler.

Claude Duet de aynı bağlayıcıyı kullanır. `council duet` komutunu çalıştır (bir projenin kanalı için `council duet PROJE`) ve çıkan metni kanalın yönergesine yapıştır. Metin düz yazıdır; Duet'e hafızayı yüklerken kendini tanıtmasını ve hatırlatmaları nottan okumasını söyler.

<a id="codex"></a>
### ChatGPT'yi ve Codex'i bağla

Codex (ChatGPT masaüstü uygulamasının içindeki de) hafızanın nerede olduğuna göre iki yoldan biriyle bağlanır.

**Hafıza bu bilgisayarda.** Yapacak bir şey yok: `~/.codex` klasörü varsa `council install` Codex'i kendiliğinden bağlar. Codex'i sonradan kurduysan yardımcına şunu söyle ya da aşağıdaki komutu kendin çalıştır:

```text
Codex'i COUNCIL hafızama bağla.
```

```sh
python3 ~/.council/hook.py connect codex
```

Komut bağlantıyı, erişim anahtarıyla birlikte, Codex'in `~/.codex/config.toml` dosyasına (dosya yalnız senin okuyabileceğin hâle getirilir) ve `~/.codex/AGENTS.md` dosyasına işaretli bir blok olarak yazar. Blok Codex'e her konuşmanın başında hafızayı yüklemesini söyler; anahtarı hiç içermez. Her dosya ilk değişiklikten önce bir kez `<ad>.before-council` adıyla yedeklenir. `council uninstall` yalnız kendi eklediklerini geri alır.

**Hafıza bir sunucuda.** Yardımcına şunu söyle ya da komutu kendin çalıştır:

```text
Codex'i sunucudaki COUNCIL hafızama bağla.
```

```sh
python3 ~/.council/hook.py connect codex
```

Bu bilgisayara anahtar yazılmaz. Komut, ardından çalıştırman gereken tek giriş komutunu yazdırır; komut COUNCIL'in giriş sayfasını açar, sahip şifresini girip onaylarsın:

```bash
codex mcp add council --url https://alan-adin/mcp
```

İki durumda da `AGENTS.md` hook'un eksikliğini giderir: Codex, bir konuşmanın başında `council_context` aracını kendisi çağırır.

Elle kurduğun bir düzene dokunulmaz; komut neyi olduğu gibi bıraktığını söyler. `config.toml` bir COUNCIL sunucusunu zaten başka bir adrese ayarlıyorsa komut orada durur; `--force` onu bu hafızaya çevirir. `AGENTS.md` içinde elle yazdığın COUNCIL yönergeleri varsa yalnız blok eklenmez, gerisi yine yapılır (`config.toml` içindeki bağlantı, oturum kayıtlarının gönderilmesi); `--replace` o yönergelerin yerine yönetilen bloğu koyar.

ChatGPT'nin web sürümünde özel MCP sunucusu [Plugins](https://chatgpt.com/plugins) sayfasından, aynı adresle eklenir. Bu yol henüz denenmedi.

### Yedeği kur

Notların zaten bir git deposudur. Yedek, bu depoyu senin özel bir uzak depona gönderir.

1. GitHub'da ya da başka bir git sunucusunda **özel** bir depo aç. İçinde kişisel hafızan duracak.
2. Sunucunun bu depoya yazabilmesi için bir SSH anahtarı tanımla.
3. Uzak depoyu `backup` adıyla ekle ve dene:

```sh
git -C /var/lib/council/vault remote add backup git@github.com:HESABIN/DEPON.git
sudo COUNCIL_DATA=/var/lib/council /opt/council/.venv/bin/council backup
```

`backup ok` yazmalı. Düzenli yedek için [`deploy/council-backup.service`](../deploy/council-backup.service) ve [`deploy/council-backup.timer`](../deploy/council-backup.timer) dosyalarını `/etc/systemd/system/` altına kopyala:

```sh
sudo systemctl enable --now council-backup.timer
```

Zamanlayıcı 15 dakikada bir çalışır. Yedek iki gün başarısız kalırsa yardımcın oturum başında seni uyarır. Yedeğe notlar ve `council check` için kaydettiğin sorular girer (soruların kopyası `vault/.council/` altında tutulur; orası not değildir, aranmaz). Erişim anahtarı, sahip şifresi ve giriş kayıtları `vault/` klasörünün dışında durur ve yedeğe girmez.

Aynı yedek kendi bilgisayarındaki hafıza için de kurulabilir: uzak depoyu `~/.council/vault` içine ekle ve `council backup` komutunu çalıştır.

### Kendi sayfanı sahip şifresiyle koru

Bu bölüm isteğe bağlıdır; hafızanın çalışması için gerekmez. Aynı sunucuda yalnız senin görmen gereken başka bir sayfa varsa `council door` onun giriş kapısı olur. Sahip şifresini (`council set-password`) sorar, hafızadan hiçbir şey göstermez. Sayfayı açan vekil sunucu (gelen istekleri doğru programa ileten program, burada Caddy) her istekte kapıya giriş yapılıp yapılmadığını sorar.

```sh
sudo COUNCIL_DATA=/var/lib/council /opt/council/.venv/bin/council door --open /panel/sayfam/
```

| Seçenek | Varsayılan | Ne yapar |
|---|---|---|
| `--host` | `127.0.0.1` | Kapının dinlediği adres |
| `--port` | `8766` | Kapının portu |
| `--base-path` | `/panel` | Kapının adresteki yolu |
| `--open` | yok | Girişten sonra açılacak sayfanın bu sitedeki yolu |

Sürekli çalışması için [`deploy/council-door.service`](../deploy/council-door.service) dosyasını `/etc/systemd/system/` altına kopyala, `--open` yolunu kendi sayfana göre değiştir ve başlat:

```sh
sudo systemctl enable --now council-door.service
```

Caddy ayarının örneği [`deploy/Caddyfile`](../deploy/Caddyfile) dosyasının sonundadır. Korunan sayfanın yolu kapının yolunun altında olmalıdır (`/panel/sayfam/`), çünkü giriş çerezi yalnız o yolda geçerlidir. Kapı giriş yapılmışsa `/panel/check` isteğine 200, yapılmamışsa 401 yanıtı verir. `Host` başlığı kapıya değişmeden ulaşmalıdır; Caddy bunu kendiliğinden yapar.

Beş yanlış şifre girişi 15 dakika kilitler. Bu kilit giriş sayfasına ulaşabilen herkes için ortaktır; zaten açık oturumlar çalışmaya devam eder. Oturum 12 saat sonra, çıkış yapınca ya da sahip şifresi değişince biter. Oturumlar veri klasöründeki `panel.sqlite3` dosyasında durur.

### 0.5'ten geçiş

İzleme paneli, `council panel` ve `council workshop` komutları 0.6.0 ile kaldırıldı. Panel servisini kurduysan durdur ve dosyasını sil:

```sh
sudo systemctl disable --now council-panel.service
```

`/panel/` yolunun altında kendi sayfanı koruyorsan panel servisinin yerine `council door` kur. Eski giriş denetimi adresi `/panel/api/settings` de çalışır; vekil sunucunun ayarını değiştirmen gerekmez. Açık oturumlar bir kez kapanır, yeniden giriş yaparsın.

<a id="notion"></a>
## Notion'da görmek

İsteğe bağlıdır. İstemezsen hiçbir şey değişmez; `council notion no` dersen bir daha sorulmaz.

| Seçenek | Notion'da ne görünür | Nerede değiştirilir |
|---|---|---|
| `--show memory` | Notlar, beceriler, kurallar | COUNCIL'de. Notion'daki sayfalar kilitlidir |
| `--show personal` | Yukarıdakiler, ayrıca görevler, planlar, alışkanlıklar, sağlık, para (hesaplar ve bütçelerle), antrenman | Planlar COUNCIL'de, ötekiler iki tarafta da |

1. Notion'da yeni ve boş bir sayfa aç, adını COUNCIL koy.
2. https://app.notion.com/developers/connections adresinde New connection > API token ile bir bağlantı aç; okuma, güncelleme ve ekleme izni ver.
3. Sayfada sağ üstteki ••• > Connections > Add connection ile bu bağlantıyı seç.
4. Hafızanın durduğu bilgisayarda çalıştır. Anahtarı görünmeyen bir satırda sorar:

   ```sh
   council notion setup --show personal --lang tr
   ```

   Kendi sunucunda: `sudo COUNCIL_DATA=/var/lib/council /opt/council/.venv/bin/council notion setup --show personal --lang tr`
5. Komut neyin gideceğini proje proje yazar, Notion'a bir şey yazmaz. Uygunsa: `council notion start`

Kendi sunucunda bütün `council notion` komutları aynı ön ekle çalışır: `sudo COUNCIL_DATA=/var/lib/council /opt/council/.venv/bin/council notion start`

Bilmen gerekenler:

- Notion'da görünen her şey Notion'un sunucularında da durur. Bir listeyi `--without health`, bir klasörü `--exclude projects/is/` ile dışarıda bırakırsın; `setup` yeniden çalışınca da dışarıda kalır. Geri almak için `--with health` ve `--include projects/is/`. Önceden Notion'a gitmiş sayfa yalnız "Kaldırıldı" işaretini alır; içeriğini istemiyorsan Notion'da sen silersin.
- Şifre ya da anahtar içeriyor gibi duran not gönderilmez; adını `council notion preview` söyler.
- Servis dakikada bir bakar. Aynı alanı iki taraf da değiştirdiyse Notion'daki geçer; yalnız "Sıradaki adım" alanında COUNCIL'deki geçer.
- COUNCIL Notion'da hiçbir şeyi silmez. Kalkan notun satırı "Kaldırıldı" olur. Senin Notion'da sildiğin kayıt COUNCIL'de "Kaldırılan" başlığında kalır ve geri yazılmaz.
- Listeleri başka sayfaya taşıyabilir, sütunların adını değiştirebilir, istemediğin sütunu silebilirsin.
- Ücretsiz Notion alanlarında ömür boyu parça sınırı olabilir; `preview` ilk aktarımın büyüklüğünü söyler.
- Bir spor programı ya da ders planı `personal/plans/<ad>.md` notuna yazılır ve Planlar listesinde açılır.
- Alışkanlıklar listesinde her alışkanlık tek satırdır. Yaptığın gün "Bugün" kutusunu işaretlersin; gece yarısı kutu kendiliğinden açılır. "Bu hafta" (pazartesiden pazara, `#` yapılan gün) ve "Seri" (üst üste gün) sütunlarını COUNCIL doldurur.
- Sağlık listesinde tür ve değer yeter ("Uyku", 7,5): adı ve günü COUNCIL yazar. Sayıyı ad yerine yazsan da değer sayılır.
- Para listesine ad ve tutar yeter: COUNCIL tarihi bugün, türü "Gider" yapar. "Ödeme" türü yapılacak ödemedir; "Ödendi" işaretlenince sayılır. "Hedef hesap" doluysa para harcanmamış, hesaptan hesaba geçmiştir (kart borcu ödemek gibi).
- Hesaplar listesinde "Bakiye" bankada gördüğün, "Bakıldığı gün" gördüğün gündür; borç eksiyle yazılır. "Şimdi" sütununu COUNCIL, o günden sonraki para kayıtlarını ekleyerek bulur. Aynı günün kaydı bakiyenin içinde sayılır.
- Bütçeler listesinde ad, para kayıtlarındaki kategoridir; birkaç kategoriyi birlikte saymak için "Kategoriler" sütununa virgülle yaz. "Başlangıç günü" bütçe ayının başladığı gündür. Harcananı, kalanı ve doluluğu COUNCIL yazar. Özet listesinin tamamı hesaplanır.
- Egzersizler listesinde kaldırdığın kiloları setlere yazarsın; "En iyi" ve "Gidişat" sütunlarını COUNCIL doldurur. Antrenmanlar listesinde tarihsiz, günü yazılı satırlar haftalık düzendir: birini işaretlediğinde o günün tarihiyle yeni kayıt açılır, satır gelecek hafta için boşalır.
- COUNCIL yeni bir liste öğrendiyse `council notion setup` komutunu bir kez daha çalıştır; istemediğini `--without budgets` gibi dışarıda bırak.
- `council notion stop` eşitlemeyi durdurur, sayfalar olduğu gibi kalır. `council notion status` durumu ve sorunları yazar.

## 5. Komutlar

| Komut | Ne yapar |
|---|---|
| `council install` | Bu bilgisayara kurar: servis, Claude Code, içe aktarma, güncelleme |
| `council status` | Servis çalışıyor mu, hook'lar ve güncelleme açık mı |
| `council update` | Yayınlanmış son sürüm daha yeniyse kurar |
| `council uninstall` | Servisi ve bağlantıları kaldırır, notlara dokunmaz |
| `council import [KLASÖR]` | Bir not klasörünü ya da bulunan her şeyi içe alır |
| `council serve` | Servisi elle çalıştırır |
| `council token` | Erişim anahtarını gösterir; `--rotate` yenisini üretir |
| `council set-password` | Sahip şifresini belirler; `--generate` rastgele üretir |
| `council context "soru"` | Yardımcının göreceği bağlamı yazdırır |
| `council search "kelime"` | Notlarda arar; hiçbir notta geçmeyen sözcükleri de söyler |
| `council check` | Kayıtlı soruların notlarını hâlâ bulup bulmadığına ve notlar arası kırık bağlantılara bakar; hiçbir notu değiştirmez |
| `council check add "soru" NOT` | Bir soruyu ve getirmesi beklenen notu kaydeder (`remove "soru"` çıkarır) |
| `council reindex` | Arama indeksini notlardan yeniden kurar |
| `council usage --days 7` | Hafızanın son günlerde neyi verdiğini özetler |
| `council backup` | Notları `backup` adlı uzak depoya gönderir |
| `council door` | Kendi sayfan için sahip şifresiyle giriş kapısı çalıştırır (`--host`, `--port`, `--base-path`, `--open`) |
| `council sessions sync` | Yeni oturumlarının kayıtlarını gönderir (`--dry-run` yalnız ne göndereceğini söyler); `list`, `show NO`, `off` ve `on` öteki parçalarıdır ([ayrıntı](#oturumlar)) |
| `council connect codex` | Codex'i bu hafızaya bağlar (`--force`, `--replace`) ([ayrıntı](#codex)) |
| `council notion setup` | Hafızayı Notion'da gösterir; `preview`, `start`, `stop`, `status`, `no` öteki parçalarıdır ([ayrıntı](#notion)) |
| `council duet [PROJE]` | Claude Duet kanalının yönergesine yapıştırılacak düz metni yazdırır (`--lang tr` Türkçe); hafıza klasörü istemez |

Veri klasörü varsayılan olarak `~/.council` olur. Başka bir klasör için `--data KLASÖR` ya da `COUNCIL_DATA`.

<a id="oturumlar"></a>
## Oturumlar yardımcılar arasında

Claude Code'da başlattığın her oturum hafızada, `history/<yıl>-<ay>.md` dosyasında kısa bir kayıt bırakır. Başka bir yardımcı, önce Codex, başlarken son kayıtları görür; eskilerini arayarak bulur.

**Ne kaydedilir:** oturumun başlığı, başlangıç (ve bitiş) saati, klasör ve dal (branch: çalışılan sürüm kolu), ilk isteğin en çok 200 karaktere kesilmiş hâli ve konuşmanın tamamını, çalıştığı bilgisayarda açan komut. Gizli anahtar ya da şifreye benzeyen yazılar, bir şey gönderilmeden önce senin bilgisayarında `[hidden]` ile değiştirilir. Yalnız senin başlatıp yazdığın oturumlar kayıt alır.

**Bilgisayardan hiç çıkmayan:** konuşmanın kendisi; yardımcının sözleri, araç çıktıları ve dosya içerikleri. Hiçbir şey yüklenmez. `sessions show` konuşmayı bu bilgisayardaki dosyalardan yazdırır.

**Ne zaman çalışır:**

1. Şimdiye kadarki her şey için bir kez: `council install` ve `connect codex` bunu yapar, ya da sen `sessions sync` çalıştırırsın.
2. Bir oturumun ilk cevabında: kayıt, hook'un zaten yaptığı bir isteğe eklenir.
3. Oturum başlarken arka planda, kaçırılanlar için.

Hook bu yüzden hiçbir cevabı bozmaz ya da yavaşlatmaz.

**Başka bir yardımcının gördüğü:** başlarken, son 14 günden en çok 5 satırlık bir `Other assistants' sessions` bölümü. Aramada önce notlar gelir, ardından en çok 2 kayıt; `path="history/"` ile aramak eskileri bulur.

**Önce bakmak için şunu söyle:**

```text
COUNCIL'in oturumlarım hakkında ne göndereceğini, hiçbir şey göndermeden göster.
```

```sh
python3 ~/.council/hook.py sessions sync --dry-run
```

**Bir konuşmanın tamamını bu bilgisayarda okumak için şunu söyle:**

```text
3f9a1c2e ile başlayan COUNCIL oturumunu göster.
```

```sh
python3 ~/.council/hook.py sessions list
python3 ~/.council/hook.py sessions show 3f9a1c2e
```

`list` bu bilgisayardaki oturumlarını, yeniden eskiye, her birinin numarasının başıyla gösterir. `show` bu numaranın 8 ya da daha çok karakterini ister. Başka bir bilgisayardan gelen kayıt, konuşmanın hangi bilgisayarda durduğunu söyler.

**Kapatmak için şunu söyle:**

```text
Bu bilgisayardan COUNCIL'e oturum kaydı göndermeyi durdur.
```

```sh
python3 ~/.council/hook.py sessions off
```

Bu, `~/.config/council/config.json` dosyasına `"history": false` yazar ve yukarıdaki üç anı da kapatır; `sessions on` yeniden açar. Paket kuruluysa `council sessions …` (kısa adı `council oturumlar …`), `python3 ~/.council/hook.py sessions …` ile aynı işi yapar.

## Sorun giderme

| Belirti | Neden ve çözüm |
|---|---|
| Kurulum "Python 3.11 or later is needed" diyor | Bilgisayardaki Python eski. [python.org](https://www.python.org/downloads/) adresinden yenisini kur. |
| Kurulum "already connected to a COUNCIL memory" diyor | Bu bilgisayar başka bir hafızaya bağlı. Yerel hafızaya çevirmek için `council install --force`. |
| `council status` "not running" diyor | `~/.council/service.log` dosyasına bak. Yeniden kurmak için `council install`. |
| Hook `COUNCIL memory is unreachable` diyor | Servis kapalı ya da `config.json` içindeki adres yanlış. `council status` ile dene. |
| Linux'ta "systemd user services are not available" | Bu oturumda kullanıcı servisleri çalışmıyor. `council serve` komutunu elle çalıştır. |
| `401` ya da `unauthorized` | Anahtar yanlış. `council token` çıktısıyla `config.json` içindekini karşılaştır. |
| claude.ai giriş sayfası "Too many wrong attempts" diyor | Beş yanlış şifre denemesi girişi 15 dakika kilitler. Bekle ve yeniden dene. |
| Arama boş dönüyor | `council reindex` indeksi yeniden kurar. |
| Komut `no memory at KLASÖR` diyor | O klasörde hafıza yok: `--data` ya da `COUNCIL_DATA` yanlış, ya da bu bilgisayar bir sunucudaki hafızaya bağlı ve notlar orada. Komutu hafızanın durduğu yerde çalıştır. |
