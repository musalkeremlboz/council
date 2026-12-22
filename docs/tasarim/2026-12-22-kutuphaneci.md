# Kütüphaneci: beceri denetimi (22.12)

Kaynak: kullanıcının isteği. COUNCIL bir kütüphane, notlar, beceriler ve kurallar kitap sayılırsa, rafları denetleyen
ve gelene doğru kitabı veren bir kütüphaneci gerekir.

## Sorun

Beceri sayısını sınırlayan bir şey yok. Aynı işi farklı sözlerle anlatan beceriler birikiyor, eskiyenler rafta
kalıyor. Bir mesaja iki beceri birden önerilebiliyor; yardımcı yanlış olanı açabiliyor. Beceri birleştirmenin ya da
rafa geri koymanın bir aracı da yok: birleştirme kaydı (`skill_redirects`) kodda okunuyor, hiçbir yerden yazılmıyor.

## Değişen karar

20.12 tasarımı "eskiliğe göre emekliye ayırma kaldırılır" diyordu. Kullanıcı 22.12'de 60 gün kuralını onayladı, bu
karar değişti. Eskisinden farkları: süre 30 değil 60 gündür, kritik beceriler ve dersler hiç taşınmaz, taşınan her
beceri kullanıcıya söylenir ve tek cümleyle geri gelir.

## Tasarım

- **Raf:** genel beceriler bir raf, her projenin becerileri kendi rafıdır.
- **Sınır:** toplam 120, raf başına 40 canlı beceri. Dolu rafa kendiliğinden yeni beceri yazılmaz; yanıt, önce
  birleştirmeyi ya da depoya kaldırmayı söyler. Kullanıcı açıkça isterse (`basis=requested`) yazılır ve rafın dolu
  olduğu belirtilir. Var olan becerinin düzeltilmesi sınıra takılmaz.
- **Kritik işareti:** beceri notunun başında `- **Critical:** yes` satırı. Kritik beceriyi kütüphaneci kendiliğinden
  kaldırmaz, `wrong` bildirimleri de kaldırmaz; bildirim yanıtı düzeltmeyi ister. Satır yoksa not eskisi gibi kalır.
- **Depo:** `skills/retired/`. Hiçbir şey silinmez. Kaldırılan ya da birleştirilen becerinin nereye gittiği
  `learning.json` içindeki `skill_redirects` tablosuna yazılır; eski adresi okuyan yardımcı yeni adresi öğrenir.
- **60 gün:** açılmayan, işe yaradığı bildirilmeyen ve düzeltilmeyen tarif depoya iner. Sayaç, kütüphanecinin ilk
  çalıştığı günden önce başlamaz: kurulum günü hiçbir şey topluca kalkmaz. Denetim günde bir kez, ilk oturum
  başında yapılır ve bir günde en çok 10 beceri taşır.
- **Doğru kitap:** mesaja tek beceri önerilir. İkincisi ancak puanı birincinin en az %85'iyse gelir.
- **Araç:** `council_librarian(action, paths, into, why)`: `report`, `merge`, `retire`, `restore`, `critical`,
  `uncritical`. Kaldırma ve birleştirme `council_unlearn` ile de geri alınır.
- **Birleştirme sırası:** yardımcı önce üyelerden birini ötekileri kapsayacak biçimde yazar, sonra kalanları ona
  birleştirir. Bir projenin becerisi başka projeye değil, yalnız kendi rafına ya da genel rafa birleşir.
- **Komut:** `council check skills` aynı raporu basar, hiçbir şeyi değiştirmez.

## Yapılmayanlar

- Birleştirme metnini COUNCIL yazmaz: iki yöntemi tek metne indirmek yargı ister, bunu yardımcı yapar.
- Anlamca benzerlik ölçülmez; tekrar ölçütü 14.12 tasarımındaki sözcük köküdür.
