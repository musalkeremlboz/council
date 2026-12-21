# Öğrenme durumunu taşıma ve kurtarma

Kasa geçmişi, özel Git deposunun `main` dalına gider. Notlar okunabilir Markdown olarak kalır. Yalnızca size ait ve erişimi sınırlandırılmış bir depo kullanın. Bu komut notları şifrelemez.

`backup --state-key` ayrıca aynı deponun `council-state` dalına şifreli bir dosya gönderir. Git iki dalı tek işlemde ilerletir. Bu işlem için uzak sunucunun atomik gönderimi desteklemesi gerekir. Öğrenme geçmişi, geri alma içeriği, geri bildirimler, kullanım verisi, atölye, soru ve işaret dosyaları, oturum kayıtlarının dizini ve benzerlik durumu bu dosyaya girer. Dosya şema sürümünü, kasanın tam Git kimliğini ve her kaydın SHA-256 özetini içerir. COUNCIL içeriği AES-256-GCM ile doğrular. Parolalar, bağlantı anahtarları ve açık oturumlar taşınmaz.

## İlk yedek

Kasa ve eşzamanlanan klasörler dışında, yalnızca sizin okuyabildiğiniz bir dizinde 32 rastgele bayttan oluşan bir anahtar üretin. Aşağıdaki örnek macOS ve Linux içindir. Windows'ta dizin izinlerini yalnızca hesabınız okuyabilecek şekilde sınırlayın.

```sh
umask 077
python -c 'import os, secrets; f=os.open("recovery.key",os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600); os.write(f,secrets.token_bytes(32)); os.close(f)'
council backup --state-key "$PWD/recovery.key"
```

Anahtarı ayrı bir yerde, örneğin 1Password'da dosya olarak saklayın. Anahtar olmadan özel durum kurtarılamaz. Zamanlayıcı sık çalışıyorsa `--state-daily` ekleyin. Kasa her çalışmada gönderilir, şifreli durum son başarılı durum yedeğinden 24 saat sonra yenilenir. Büyük değişikliklerin öncesinde günlük sınır olmadan yedek alın. Tanıdaki `state_backup` değeri 48 saat sonra `stale` olur. `unknown` doğrulanmış bir durum yedeği bulunmadığını belirtir.

## Boş klasörde sınama

```sh
council recover --source "$PRIVATE_VAULT_URL" --key-file "$PWD/recovery.key" --output ./kurtarma
council --data ./kurtarma reindex
council --data ./kurtarma check
council --data ./kurtarma usage
```

Önceki bir sürüm için `recover` komutuna `--revision` ile `council-state` dalındaki tam kayıt kimliğini verin. Yedek aynı anda alınan not sürümünü seçer. Hedef klasör önceden var olmamalıdır. Notların son değişiklik gününü, son işlemleri ve geri bildirim sayılarını kontrol edin. Geri alma denemesini yalnızca deneme kopyasında yapın. Kurtarılan kopyada uzak bağlantı yoktur. Yeni sunucuya geçerken sahip parolasını yeniden belirleyin, istemcileri yeniden bağlayın, özel uzak depoyu `backup` adıyla ekleyin ve zamanlayıcıyı doğrulayın. Eski sunucu aynı anda yazmasın.

Yerel bir geçişte `council snapshot --key-file ./recovery.key --output ./state.enc` yalnızca şifreli durumu yazar. Kasanın Git geçmişini de saklayın. `recover` komutunda `--source` için bu kasanın yolunu, `--archive` için şifreli dosyayı verin.

Mevcut bir `council backup` zamanlayıcısını değiştirmeden günlük durum yedeğini açmak için veri dizininde `state-key.path` oluşturabilirsiniz. Dosyaya yalnızca veri klasörü dışında tutulan anahtarın tam yolunu tek satır olarak yazın. Bu ayar ve anahtar kurtarılan kopyaya taşınmaz. Elle verilen `--state-key` önceliklidir.
