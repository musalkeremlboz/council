#!/bin/sh
# Bir parçayı derler, kendi denetimlerini çalıştırır, Python'daki aslıyla karşılaştırır: dene.sh arama | kanca
# BLOOD derleyiciyi gösterir (yoksa PATH'teki blood), PYTHON yorumlayıcıyı. Fark çıkarsa sıfırdan farklı döner.
set -eu
B=$(cd "$(dirname "$0")" && pwd); DEPO=$(dirname "$B"); PARCA=${1:?kullanım: dene.sh arama ya da kanca}
BLOOD=${BLOOD:-blood}; PYTHON=${PYTHON:-python3}; export PYTHONDONTWRITEBYTECODE=1
T=$(mktemp -d); SUNUCU=
temizle() {
  [ -z "$SUNUCU" ] || kill "$SUNUCU" 2>/dev/null || true
  rm -rf "$T"
}
trap temizle EXIT
cd "$B/$PARCA"
"$BLOOD" test
"$BLOOD" build --release -o "$T/$PARCA"
case $PARCA in
  arama)
    ln -s "$DEPO" "$T/eski"
    export ARAMA="$T"
    "$PYTHON" "$B/olcum/arama/uydurma.py"
    "$PYTHON" "$B/olcum/arama/boz.py" "$T/arama"
    "$PYTHON" "$B/olcum/arama/adimlar.py" "$T/arama"
    BLOOD=$(command -v "$BLOOD") "$PYTHON" "$B/olcum/arama/hata_koy.py" ;;
  kanca)
    KAPI=${KAPI:-8797}
    cp "$B"/olcum/kanca/*.py "$DEPO/council/hook.py" "$DEPO/council/transfer.py" "$T/"
    cd "$T"
    "$PYTHON" sunucu.py "$KAPI" & SUNUCU=$!
    sleep 1
    "$PYTHON" olaylar.py "$T/kanca" "$KAPI"
    "$PYTHON" karsilastir.py "$T/kanca" "$KAPI" ;;
  *) echo "bilinmeyen parça: $PARCA" >&2; exit 1 ;;
esac
