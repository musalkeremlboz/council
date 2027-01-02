#!/bin/sh
# Siteyi Blood kaynağından üretir: canli/ -> site.wasm, sayfa/ -> index.html
# İngilizcesi aynı kaynağın ingilizce.py ile çevrilmiş kopyasından çıkar: site-en.wasm, en.html
# Gerekli: Blood 0.0.28, wasm-ld ve python3. Yerleri BLOOD ve BLOOD_WASM_LD ile verilir.
set -e
cd "$(dirname "$0")"
B="${BLOOD:-blood}"
YER="$(cd .. && pwd)"
uret() { # kaynak klasörü, program, sayfa
  (cd "$1/canli" && "$B" check .)
  (cd "$1/canli" && "$B" build council.main --target wasm32-unknown-unknown --emit cdylib --opt s -o "$YER/$2")
  (cd "$1/sayfa" && "$B" run sayfa.main) > "$YER/$3.yeni"
  mv "$YER/$3.yeni" "$YER/$3"
}
GECICI="$(mktemp -d)"
trap 'rm -rf "$GECICI"' EXIT
python3 ingilizce.py . "$GECICI"
uret . site.wasm index.html
uret "$GECICI" site-en.wasm en.html
ls -l ../site.wasm ../index.html ../site-en.wasm ../en.html
