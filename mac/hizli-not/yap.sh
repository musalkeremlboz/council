#!/bin/sh
# Builds "cikti/Hızlı Not.app".
set -eu
cd "$(dirname "$0")"
app="cikti/Hızlı Not.app"
rm -rf "$app" cikti/ikon.iconset
mkdir -p "$app/Contents/MacOS" "$app/Contents/Resources"

swiftc -O -swift-version 5 -target "$(uname -m)-apple-macos14.0" -o "$app/Contents/MacOS/HizliNot" kaynak/*.swift

"$app/Contents/MacOS/HizliNot" --ikon cikti/ikon.iconset
iconutil -c icns -o "$app/Contents/Resources/ikon.icns" cikti/ikon.iconset
rm -rf cikti/ikon.iconset

cat > "$app/Contents/Info.plist" <<'PLIST'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>CFBundleName</key><string>Hızlı Not</string>
  <key>CFBundleDisplayName</key><string>Hızlı Not</string>
  <key>CFBundleIdentifier</key><string>systems.council.hizlinot</string>
  <key>CFBundleExecutable</key><string>HizliNot</string>
  <key>CFBundleIconFile</key><string>ikon</string>
  <key>CFBundlePackageType</key><string>APPL</string>
  <key>CFBundleShortVersionString</key><string>1.0</string>
  <key>CFBundleVersion</key><string>1</string>
  <key>CFBundleDevelopmentRegion</key><string>tr</string>
  <key>LSMinimumSystemVersion</key><string>14.0</string>
  <key>LSUIElement</key><true/>
  <key>NSHighResolutionCapable</key><true/>
</dict>
</plist>
PLIST

codesign --force -s - "$app"
echo "$app"
