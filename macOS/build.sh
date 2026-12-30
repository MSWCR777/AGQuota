#!/bin/zsh
# Build AGQuota.app (menu-bar-less "Dynamic Island" quota widget for Antigravity)
set -e
cd "$(dirname "$0")"
ARCH=$(uname -m)
mkdir -p .build/manual
# Direct swiftc (SwiftPM in some CommandLineTools installs fails on PlatformPath lookup)
swiftc -O -target "$ARCH-apple-macos13.0" Sources/AGQuota/*.swift -o .build/manual/AGQuota
APP=AGQuota.app
rm -rf "$APP"
mkdir -p "$APP/Contents/MacOS"
cp .build/manual/AGQuota "$APP/Contents/MacOS/AGQuota"
cat > "$APP/Contents/Info.plist" <<'PLIST'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>CFBundleName</key><string>AGQuota</string>
  <key>CFBundleDisplayName</key><string>Antigravity Quota</string>
  <key>CFBundleIdentifier</key><string>local.agquota.island</string>
  <key>CFBundleExecutable</key><string>AGQuota</string>
  <key>CFBundlePackageType</key><string>APPL</string>
  <key>CFBundleShortVersionString</key><string>1.0</string>
  <key>LSMinimumSystemVersion</key><string>13.0</string>
  <key>LSUIElement</key><true/>
  <key>NSHighResolutionCapable</key><true/>
</dict>
</plist>
PLIST
codesign --force --sign - "$APP" >/dev/null 2>&1 || true
echo "Built $(pwd)/$APP"
