#!/bin/sh
# Siteyi Blood kaynağından üretir: canli/ -> site.wasm, sayfa/ -> index.html
# Gerekli: Blood 0.0.28 ve wasm-ld. Yerleri BLOOD ve BLOOD_WASM_LD ile verilir.
set -e
cd "$(dirname "$0")"
B="${BLOOD:-blood}"
(cd canli && "$B" check .)
(cd canli && "$B" build council.main --target wasm32-unknown-unknown --emit cdylib --opt s -o ../../site.wasm)
(cd sayfa && "$B" run sayfa.main) > ../index.html.yeni
mv ../index.html.yeni ../index.html
ls -l ../site.wasm ../index.html
