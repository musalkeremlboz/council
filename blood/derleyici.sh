#!/bin/sh
# Blood derleyicisini indirir, sağlamasına bakar, verilen klasöre açar: derleyici.sh KLASÖR
# Linux'ta Clang 16 ya da yenisi, Mac'te Xcode komut satırı araçları gerekir.
set -eu
SURUM=0.0.28
YER=${1:?kullanım: derleyici.sh KLASÖR}
case "$(uname -s)-$(uname -m)" in
  Linux-x86_64) AD=linux-x86_64; OZET=6722f48ec0407017595c0539682077132385607710f1657e3766884a6483365b ;;
  Linux-aarch64) AD=linux-arm64; OZET=657610f36a2c0b04148a651f2f1308f58ef304e11f2991a4b7e0ad2207db1bce ;;
  Darwin-arm64) AD=macos-arm64; OZET=67037f4b13d6e8eacfd9f320dac2a02f9f6fe393263bed06d02ba281db2d9ee1 ;;
  *) echo "bu bilgisayar için derleyici yok: $(uname -sm)" >&2; exit 1 ;;
esac
[ -x "$YER/blood" ] && { "$YER/blood" --version; exit 0; }
mkdir -p "$YER"
PAKET="$YER/blood.tar.gz"
curl -fsSL --retry 3 -o "$PAKET" "https://github.com/anomalyco/blood/releases/download/v$SURUM/blood-$SURUM-$AD.tar.gz"
if command -v sha256sum >/dev/null; then BULUNAN=$(sha256sum "$PAKET"); else BULUNAN=$(shasum -a 256 "$PAKET"); fi
[ "${BULUNAN%% *}" = "$OZET" ] || { echo "sağlama tutmadı: $PAKET" >&2; exit 1; }
tar -xzf "$PAKET" -C "$YER"
rm "$PAKET"
# paket tek bir klasörün içinde gelirse onu bir üste al
[ -x "$YER/blood" ] || for k in "$YER"/*/; do [ -x "$k/blood" ] && mv "$k"* "$YER/" && rmdir "$k"; done
"$YER/blood" --version
