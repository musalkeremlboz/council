#!/bin/sh
# Bir parçayı derler, kendi denetimlerini çalıştırır, Python'daki aslıyla karşılaştırır: dene.sh arama | saklama | hatirlatma | ogrenme | ogrenme-yazma | baglam | aktarim | kanca
# BLOOD derleyiciyi gösterir (yoksa PATH'teki blood), PYTHON yorumlayıcıyı. Fark çıkarsa sıfırdan farklı döner.
set -eu
B=$(cd "$(dirname "$0")" && pwd); DEPO=$(dirname "$B"); PARCA=${1:?kullanım: dene.sh arama, saklama, hatirlatma, ogrenme, ogrenme-yazma, baglam, aktarim ya da kanca}
BLOOD=${BLOOD:-blood}; PYTHON=${PYTHON:-python3}; export PYTHONDONTWRITEBYTECODE=1
T=$(mktemp -d); SUNUCU=
temizle() {
  [ -z "$SUNUCU" ] || kill "$SUNUCU" 2>/dev/null || true
  rm -rf "$T"
}
trap temizle EXIT
cd "$B/${PARCA%-yazma}"
"$BLOOD" test
# arama, saklama, hatirlatma, ogrenme, baglam ve aktarim tek açık programın içindedir
[ "$PARCA" = kanca ] || cd "$B/program"
"$BLOOD" build --release -o "$T/$PARCA"
case $PARCA in
  arama)
    ln -s "$DEPO" "$T/eski"
    export ARAMA="$T"
    "$PYTHON" "$B/olcum/arama/uydurma.py"
    "$PYTHON" "$B/olcum/arama/boz.py" "$T/arama"
    "$PYTHON" "$B/olcum/arama/adimlar.py" "$T/arama"
    BLOOD=$(command -v "$BLOOD") "$PYTHON" "$B/olcum/arama/hata_koy.py" ;;
  saklama)
    for TOHUM in 1 2 3; do "$PYTHON" "$B/olcum/saklama/karsilastir.py" "$T/saklama" "$TOHUM" 400; done
    "$PYTHON" "$B/olcum/saklama/yazma.py" "$T/saklama" 1 & IS=$!
    "$PYTHON" "$B/olcum/saklama/yazma.py" "$T/saklama" 2
    wait "$IS"
    BLOOD=$(command -v "$BLOOD") "$PYTHON" "$B/olcum/saklama/hata_koy.py" ;;
  hatirlatma)
    for TOHUM in 1 2 3; do "$PYTHON" "$B/olcum/hatirlatma/karsilastir.py" "$T/hatirlatma" "$TOHUM" 300; done
    BLOOD=$(command -v "$BLOOD") "$PYTHON" "$B/olcum/hatirlatma/hata_koy.py" ;;
  ogrenme)
    "$PYTHON" "$B/olcum/ogrenme/karsilastir.py" "$T/ogrenme" 1 60 & IS=$!
    "$PYTHON" "$B/olcum/ogrenme/karsilastir.py" "$T/ogrenme" 2 60
    "$PYTHON" "$B/olcum/ogrenme/raf.py" "$T/ogrenme" 1 300
    wait "$IS"
    BLOOD=$(command -v "$BLOOD") "$PYTHON" "$B/olcum/ogrenme/hata_koy.py" oku ;;
  ogrenme-yazma)
    OGREN="$B/olcum/ogrenme/ogren.py"
    hepsi() {   # tohum, adım, gruplar: sırayla
      TOHUM=$1; ADIM=$2; shift 2
      for GRUP; do "$PYTHON" "$OGREN" "$T/$PARCA" "$TOHUM" "$ADIM" "$GRUP" || return 1; done
    }
    hepsi 1 120 bicim deger dolu & BIR=$!
    hepsi 1 300 zaman gorulus yerlesme ters gunler tasima & IKI=$!
    hepsi 2 100 bozuk rastgele
    "$PYTHON" "$B/olcum/ogrenme/kisa.py" "$T/$PARCA" 1 200
    wait "$BIR"
    wait "$IKI"
    BLOOD=$(command -v "$BLOOD") "$PYTHON" "$B/olcum/ogrenme/hata_koy.py" yazma ;;
  baglam)
    hepsi() {   # tohum, adım, gruplar: sırayla
      TOHUM=$1; ADIM=$2; shift 2
      for GRUP; do "$PYTHON" "$B/olcum/baglam/karsilastir.py" "$T/baglam" "$TOHUM" "$ADIM" "$GRUP" || return 1; done
    }
    hepsi 1 150 mesaj buyuk sinir & BIR=$!
    hepsi 1 150 basla suzme ders hafta & IKI=$!
    hepsi 1 60 gun bolme sinirlar oturum duzen
    hepsi 2 100 mesaj buyuk basla
    wait "$BIR"
    wait "$IKI"
    BLOOD=$(command -v "$BLOOD") "$PYTHON" "$B/olcum/baglam/hata_koy.py" ;;
  aktarim)
    hepsi() {   # tohum, sonra betik:adım:grup, sırayla
      TOHUM=$1; shift
      for X; do S=${X%%:*}; Y=${X#*:}; "$PYTHON" "$B/olcum/aktarim/$S.py" "$T/aktarim" "$TOHUM" "${Y%%:*}" "${Y#*:}" || return 1; done
    }
    hepsi 1 gizle:60000:karisik gizle:20000:harf gizle:20000:butun & BIR=$!
    hepsi 1 oturum:240:ekle oturum:300:uc durum:3000: & IKI=$!
    hepsi 1 gizle:20000:sir gizle:3000:uzun gizle:20000:soz oturum:3000:oku oturum:300:buyuk oturum:300:belli
    hepsi 2 gizle:100000:karisik gizle:20000:sir oturum:6000:oku durum:3000:
    wait "$BIR"
    wait "$IKI"
    BLOOD=$(command -v "$BLOOD") "$PYTHON" "$B/olcum/aktarim/hata_koy.py" ;;
  kanca)
    KAPI=${KAPI:-8797}
    cp "$B"/olcum/kanca/*.py "$DEPO/council/hook.py" "$DEPO/council/transfer.py" "$T/"
    cd "$T"
    "$PYTHON" sunucu.py "$KAPI" & SUNUCU=$!
    # sunucu cevap vermeden başlanırsa iki kanca da geri çevrilir ve fark görünmez
    i=0
    until curl -fs --noproxy 127.0.0.1 -o /dev/null "http://127.0.0.1:$KAPI/"; do
      i=$((i + 1)); [ "$i" -lt 60 ] && kill -0 "$SUNUCU" 2>/dev/null || { echo "sahte sunucu açılmadı" >&2; exit 1; }
      sleep 1
    done
    "$PYTHON" olaylar.py "$T/kanca" "$KAPI"
    "$PYTHON" karsilastir.py "$T/kanca" "$KAPI" ;;
  *) echo "bilinmeyen parça: $PARCA" >&2; exit 1 ;;
esac
